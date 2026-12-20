"""Single update pipeline. Durable occurrence status and reminder deduplication."""
import asyncio,logging
from copy import deepcopy
from datetime import timedelta,date,datetime,time
from urllib.parse import urlsplit
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_call_later,async_track_state_change_event
from homeassistant.util import dt as dt_util
from .source import load
from .sources import migrate, project, active_id, active_ids, source_kind, source_labels
from .engine import model, remaining_counts
from .const import DOMAIN
from .migrations import SCHEMA_KEY, current_version, upgrade, version
from .i18n import language,tr,collection_warning
from .schedule_rules import combined_events, warning_repeat_due, scheduled_minute
from .settings import reminders, subtract_months, warning_due, warning_settings, channels, source_area, warning_profile, reminder_applies
_LOGGER=logging.getLogger(__name__)
_UNLOADED=object()
# Initial read plus three retries; delays measured from completion of each failure.
CALENDAR_RETRY_DELAYS=(30,60,120)
CALENDAR_SAFETY_INTERVAL=3600
_STATE_FIELDS=frozenset((SCHEMA_KEY,'history','sent','warnings','source','events','calendar_cache','auto_check','source_id','source_states','manual_history','manual_sent'))

class Runtime:
    def __init__(self,hass,entry):
        self.hass=hass; self.entry=entry; self.options=dict(entry.data)|dict(entry.options); self.store=Store(hass,1,f'{DOMAIN}.{entry.entry_id}'); self.events=self.options.get('snapshot',[]); self.history={}; self.sent={}; self.warnings={}; self.data={'rows':[],'upcoming':[],'next':[],'unknown':[],'last':None}; self.callbacks=[]; self.unsubs=[]; self.lock=asyncio.Lock(); self.available=False; self._calendar_failures={};self._calendar_reads={}; self.task=None; self.closed=False; self.dirty=False; self.calendar_cache={}; self.auto_check={}; self.analysis_task=None; self.source_states={}; self.source_models={}; self.passive_available={}; self.manual_history={}; self.manual_sent={}
        self._notification_retry=None;self._pending_settings=False;self._running=False;self._timer=None;self._pending_calendars=set();self._boundaries={};self._published=False;self._published_history={};self._url_retry=0;self._failure_retry=0
    async def initialize(self,saved=_UNLOADED):
        if saved is _UNLOADED:saved=await self.store.async_load()
        version('options',self.options)
        saved=await self.hass.async_add_executor_job(upgrade,'runtime',{} if saved is None else saved)
        self._extra_state={k:v for k,v in saved.items() if k not in _STATE_FIELDS}
        self.history=saved.get('history',{}); self.sent=saved.get('sent',{}); self.warnings=saved.get('warnings',{}); self.calendar_cache=saved.get('calendar_cache',{}); self.auto_check=saved.get('auto_check',{});
        # Legacy persisted status belongs to its previously selected source, never to a different district.
        opts=migrate(self.options); sid=active_id(opts);self.source_states=saved.get('source_states',{});self.manual_history=saved.get('manual_history',{});self.manual_sent=saved.get('manual_sent',{})
        previous=saved.get('source_id')
        if not previous and saved.get('source'):
            previous=next((k for k,v in opts['sources'].items() if v.get('location')==saved['source']),sid)
        if previous and previous!=sid:
            self.source_states.setdefault(previous,{'history':self.history,'sent':self.sent,'warnings':self.warnings})
            record=self.source_states.get(sid,{})
            self.history=dict(record.get('history',{}));self.sent=dict(record.get('sent',{}));self.warnings=dict(record.get('warnings',{}))
        self.history.update(self.manual_history);self.sent.update(self.manual_sent)
        from .url_analysis import CONSENT
        if not self.options.get(CONSENT):
            try:
                analysis_store=Store(self.hass,1,f'{DOMAIN}.{self.entry.entry_id}.url_analysis')
                if await analysis_store.async_load():await analysis_store.async_save({})
            except Exception:pass
        if saved.get('source') and saved.get('events'):self.calendar_cache.setdefault(saved['source'],saved['events'])
        if self.options['source']=='calendar':self.events=self.calendar_cache.get(self.options['location'],[])
        self.available=self.options['source']!='calendar';self.sync_area_state()
        target,events,_,_,_,_=self.source_context(sid)
        self.data,_=model(combined_events(events,target),dt_util.now(),target,self.history,language(self.hass),allow_assume=False)
        self.build_source_models(dt_util.now());self.merge_active_models()
    def start(self):
        self._running=True
        self._calendar_ids=self._calendar_locations()
        calendars=sorted(self._calendar_ids)
        if calendars:self.unsubs.append(async_track_state_change_event(self.hass,calendars,self.changed))
        self._settings_signature=(language(self.hass),dt_util.now().tzinfo)
        if hasattr(self.hass.bus,'async_listen'):self.unsubs.append(self.hass.bus.async_listen('core_config_updated',self._core_changed))
        self.task=self.hass.async_create_task(self.refresh(True,scheduled=True))
        from .url_analysis import SubmissionQueue, CONSENT, EVENTS
        def approvals():return (dict(self.entry.data)|dict(self.entry.options)).get(CONSENT,{})
        if approvals():
            queue=SubmissionQueue(Store(self.hass,1,f'{DOMAIN}.{self.entry.entry_id}.url_analysis'),approvals,events=lambda:(dict(self.entry.data)|dict(self.entry.options)).get(EVENTS,{}))
            self.analysis_task=self.hass.async_create_background_task(queue.run(),f'{DOMAIN} URL analysis')
    async def stop(self):
        self.closed=True;self._running=False
        if self._timer is not None:self._timer();self._timer=None
        if self.analysis_task:
            self.analysis_task.cancel();await asyncio.gather(self.analysis_task,return_exceptions=True)
        for f in self.unsubs: f()
        if self.task and not self.task.done(): self.task.cancel(); await asyncio.gather(self.task,return_exceptions=True)
        async with self.lock: pass
    def subscribe(self,cb):
        self.callbacks.append(cb)
        return lambda: self.callbacks.remove(cb) if cb in self.callbacks else None
    async def changed(self,event):
        if self.closed:return
        # The local calendar entity may also change only at an event boundary.
        # HA does not announce every edit to distant events; the hourly safety
        # read below covers this API limitation.
        if event is None:
            await self.refresh(True,scheduled=False,requested=self._calendar_locations());return
        loc=event.data.get('entity_id')
        if loc not in self._calendar_locations():return
        old,new=event.data.get('old_state'),event.data.get('new_state')
        renamed=old is not None and new is not None and getattr(old,'attributes',{}).get('friendly_name')!=getattr(new,'attributes',{}).get('friendly_name')
        if renamed:self._pending_settings=True
        failure=self._calendar_failures.get(loc)
        # A burst of state events must not bypass an active backoff. After
        # exhaustion only a genuine calendar change can initiate a new series.
        relevant=self._calendar_event_relevant(event.data)
        if relevant and (failure is None or failure[0]>len(CALENDAR_RETRY_DELAYS)):
            self._pending_calendars.add(loc)
        elif not renamed:return
        self._arm(dt_util.now())

    @staticmethod
    def _calendar_event_relevant(data):
        if 'old_state' not in data and 'new_state' not in data:return True
        old,new=data.get('old_state'),data.get('new_state')
        old_state,new_state=getattr(old,'state',None),getattr(new,'state',None)
        unavailable=(None,'unknown','unavailable')
        if old_state in unavailable and new_state in unavailable:return False
        if old_state!=new_state:return True
        # Display-only renames are handled separately; no read for metadata churn.
        old_attrs=getattr(old,'attributes',{})
        new_attrs=getattr(new,'attributes',{})
        return any(old_attrs.get(key)!=new_attrs.get(key) for key in
                   ('start_time','end_time','message','description','all_day','location','offset_reached'))

    async def _core_changed(self,event):
        if self.closed:return
        now=dt_util.now();signature=(language(self.hass),now.tzinfo)
        if signature==self._settings_signature:return
        if signature[1]!=self._settings_signature[1]:self._pending_calendars.update(self._calendar_locations())
        self._settings_signature=signature;self._pending_settings=True
        self._arm(now)

    async def tick(self,now):
        """Explicit refresh compatibility; no interval listener is installed."""
        await self.refresh(False)

    def _calendar_locations(self):
        if hasattr(self,'_calendar_ids'):return self._calendar_ids
        return {v['location'] for k,v in migrate(self.options)['sources'].items()
                if source_kind(k,v)=='calendar' and v.get('location')}

    def _calendar_deadline(self,loc,stamp):
        last=self._calendar_reads.get(loc)
        if last is None:return stamp
        if last>stamp:
            # A backwards clock adjustment must not turn a backoff into a hot loop.
            last=stamp;self._calendar_reads[loc]=last
        failure=self._calendar_failures.get(loc)
        interval=CALENDAR_RETRY_DELAYS[failure[0]-1] if failure and failure[0]<=len(CALENDAR_RETRY_DELAYS) else CALENDAR_SAFETY_INTERVAL
        return last+interval

    def _url_deadline(self,now):
        from .auto_update import url_checks_enabled
        from .schedule_rules import next_check_stamp
        if not url_checks_enabled(self.options):return None
        due=next_check_stamp(now,{**self.options.get('auto_update',{}),'enabled':True},self.auto_check.get('last_check'))
        if self.auto_check.get('pending_notifications'):
            due=min(due,self._url_retry or now.timestamp())
        return max(due,self._url_retry)

    def _plan_boundaries(self,now):
        from .deadlines import local_stamp, notification_times
        today=now.date();stamp=now.timestamp()
        self._boundaries={'date':{local_stamp(today+timedelta(days=1),time.min,now.tzinfo)},'cutoff':set(),'notification':set()}
        for group in self.source_models.values():
            if not group.get('available'):continue
            for row in group.get('upcoming',[]):
                if row.get('days')==0 and row.get('mode')!='confirmation':
                    target=local_stamp(today,time.fromisoformat(row['cutoff']),now.tzinfo)
                    if target>stamp:self._boundaries['cutoff'].add(target)
        for sid in active_ids(self.options):
            o,events,history,_,warnings,available=self.source_context(sid)
            area=source_area(self.options,sid);o=warning_profile(o,area)
            for value in notification_times(today,o,combined_events(events,o),history,area,available,regular_events=events,warnings=warnings,now=now):
                target=local_stamp(today,value,now.tzinfo)
                if target>stamp:self._boundaries['notification'].add(target)

    def _arm(self,now):
        """Exactly one cancellable one-shot timer per entry, never a polling loop."""
        if not self._running or self.closed:return
        if self._timer is not None:self._timer();self._timer=None
        if self.lock.locked() or getattr(self,'switch_pending',False):return  # the active operation rearms in its finally block
        stamp=now.timestamp()
        deadlines=[t for values in self._boundaries.values() for t in values]
        deadlines.extend(self._calendar_deadline(loc,stamp) for loc in self._calendar_locations())
        if self._pending_calendars or self._pending_settings:deadlines.append(stamp)
        url=self._url_deadline(now)
        if url is not None:deadlines.append(url)
        if self._failure_retry:deadlines.append(self._failure_retry)
        if self._notification_retry is not None:deadlines.append(self._notification_retry)
        if not deadlines:return
        delay=max(.1,min(deadlines)-stamp)
        async def run(_):
            self._timer=None
            if not self.closed:self.task=self.hass.async_create_task(self._run_due())
        self._timer=async_call_later(self.hass,delay,run)

    async def _run_due(self):
        try:
            async with self.lock:
                if self.closed:return
                now=dt_util.now();stamp=now.timestamp()
                due={kind for kind,values in self._boundaries.items() if any(t<=stamp for t in values)}
                if self._notification_retry is not None and self._notification_retry<=stamp:
                    self._notification_retry=None;due.add('notification')
                requested=set(self._pending_calendars);self._pending_calendars.clear()
                settings_changed=self._pending_settings;self._pending_settings=False
                # A due reminder must not wait behind an unrelated safety read.
                notified='notification' in due and not requested and not settings_changed and not due&{'date','cutoff'}
                if notified:await self._notify_due(now)
                changed=await self._read_calendars(now,requested)
                # Re-evaluate the real wall clock after potentially slow I/O.
                # Never deliver using the start time of an already elapsed minute.
                now=dt_util.now();stamp=now.timestamp()
                due.update(kind for kind,values in self._boundaries.items() if any(t<=stamp for t in values))
                retry=bool(self._failure_retry and self._failure_retry<=stamp)
                if retry:self._failure_retry=0
                if changed or settings_changed or retry or due&{'date','cutoff'}:
                    await self.recompute(now,scheduled=True)
                else:
                    if 'notification' in due and not notified:
                        await self._notify_due(now)
                    await self._check_url(now)
                # No calendar-model scan after a successful unchanged safety read.
                if not (changed or settings_changed or retry or due&{'date','cutoff'}):
                    for kind in due:
                        self._boundaries[kind]={t for t in self._boundaries.get(kind,()) if t>stamp}
        except Exception as exc:
            self._delivery_warning('scheduled_refresh',exc)
            self._failure_retry=dt_util.now().timestamp()+30
            # Consume expired boundaries; the recovery deadline replaces them.
            self._boundaries={}
        finally:self._arm(dt_util.now())

    async def _check_url(self,now):
        from .auto_update import check,url_checks_enabled
        due=self._url_deadline(now)
        if due is None or due>now.timestamp():return
        try:await check(self,now)
        except Exception as exc:
            self._delivery_warning('auto_check',exc)
            self._url_retry=now.timestamp()+30
        else:
            self._url_retry=0
            due=self._url_deadline(now)
            if self.auto_check.get('pending_notifications') or (due is not None and due<=now.timestamp()):self._url_retry=now.timestamp()+30

    async def _notify_due(self,now):
        for sid in active_ids(self.options):
            o,_,_,sent,warnings,available=self.source_context(sid)
            if not available and not o.get('manual_collections'):continue
            before=(dict(sent),dict(warnings))
            await self.notifications(now,scheduled=True,source_id=sid)
            if before!=(sent,warnings):self.dirty=True
        if self.dirty:await self.save();self.dirty=False

    async def save(self):
        self.sync_area_state()
        sid=active_id(self.options)
        # Manual entries are shared across cards and sources; ordinary status is source-specific.
        manual_keys={f'{v["type"]}:{v["date"]}' for v in self.options.get('manual_collections',{}).values() if not v.get('area_id')}
        self.manual_history={k:v for k,v in self.history.items() if k in manual_keys}
        self.manual_sent={k:v for k,v in self.sent.items() if any(k.startswith(m+':') for m in manual_keys)}
        self.source_states[sid]={**self.source_states.get(sid,{}),'history':{k:v for k,v in self.history.items() if k not in manual_keys},'sent':{k:v for k,v in self.sent.items() if k not in self.manual_sent},'warnings':dict(self.warnings)}
        if self.options['source']=='calendar':self.calendar_cache[self.options['location']]=self.events
        await self.store.async_save({**self._extra_state,SCHEMA_KEY:current_version('runtime'),'history':self.history,'sent':self.sent,'warnings':self.warnings,'source':self.options['location'],'events':self.events if self.options['source']=='calendar' else [],'calendar_cache':self.calendar_cache,'auto_check':self.auto_check,'source_id':sid,'source_states':self.source_states,'manual_history':self.manual_history,'manual_sent':self.manual_sent})
    async def _read_calendar(self, options, now, force, *, primary, requested=False):
        """Read one location; cap rapid retries independently of other sources."""
        from .source import CalendarReadError
        from .sources import future
        from .engine import dedup
        loc=options['location']
        stamp=dt_util.now().timestamp()
        failure=self._calendar_failures.get(loc)
        if self._calendar_deadline(loc,stamp)>stamp:
            # Generic forced refreshes cannot short-circuit failure backoff.
            if failure:
                if failure[0]<=len(CALENDAR_RETRY_DELAYS) or not requested:return None
            elif not (force or requested):return None
        try:
            events,_=await load(self.hass,options)
            previous=self.events if primary else self.calendar_cache.get(loc,[])
            if primary:
                events=future(events,now.date())
            merged=dedup([e for e in previous if e['date']<now.date().isoformat()]+events)
        except Exception as exc:
            stamp=dt_util.now().timestamp();self._calendar_reads[loc]=stamp
            reason=(exc.reason if isinstance(exc,CalendarReadError) else
                    'timeout' if isinstance(exc,TimeoutError) else type(exc).__name__)
            attempts=(failure[0] if failure and failure[0]<=len(CALENDAR_RETRY_DELAYS) else 0)+1
            warned=bool(failure and failure[1])
            if attempts>len(CALENDAR_RETRY_DELAYS) and not warned:
                _LOGGER.warning('Local calendar unavailable after %s attempts (%s, %s). Next read on calendar change or hourly safety check',
                                attempts,'primary' if primary else 'secondary',reason)
                warned=True
            self._calendar_failures[loc]=(attempts,warned)
            # Events received while awaiting this failed read cannot restart it.
            self._pending_calendars.discard(loc)
            return False
        self._calendar_reads[loc]=dt_util.now().timestamp()
        self._calendar_failures.pop(loc,None)
        self.dirty=self.dirty or merged!=self.calendar_cache.get(loc)
        self.calendar_cache[loc]=merged
        if primary:
            self.events=merged
        return True

    async def _read_calendars(self,now,requested=(),force=False):
        if not force and not any(loc in requested or self._calendar_deadline(loc,now.timestamp())<=now.timestamp() for loc in self._calendar_locations()):return False
        before=(self.available,dict(self.passive_available))
        dirty_before=self.dirty
        changed=False;seen={}
        async def read(opts,primary):
            nonlocal changed
            loc=opts['location']
            if loc not in seen:
                previous=self.calendar_cache.get(loc)
                seen[loc]=await self._read_calendar(opts,now,force,primary=primary,requested=loc in requested)
                changed |= previous!=self.calendar_cache.get(loc)
            return seen[loc]
        if self.options['source']=='calendar':
            ok=await read(self.options,True)
            if ok is not None:self.available=ok
        else:self.available=True
        options=migrate(self.options)
        for sid,src in options['sources'].items():
            if sid==active_id(self.options) or source_kind(sid,src)!='calendar':continue
            ok=await read(project(options,sid),False)
            if ok is not None:self.passive_available[sid]=ok
        return changed or before!=(self.available,self.passive_available) or (self.dirty and not dirty_before)

    async def refresh(self,force=False,scheduled=True,*,requested=()):
        if self.closed:return
        try:
            async with self.lock:
                if self.closed:return
                now=dt_util.now()
                await self._read_calendars(now,requested=requested,force=force)
                await self.recompute(dt_util.now(),scheduled=scheduled)
        except Exception as exc:
            if not self._running:raise
            self._delivery_warning('refresh',exc);self._failure_retry=dt_util.now().timestamp()+30
        finally:self._arm(dt_util.now())
    def observe_history(self,scope,events,options,history,now,available):
        """Only previously observed pending dates may be recovered after downtime.

        A fresh import of expired events is not evidence of a past collection.
        Consume observations once, even when retention suppresses the history row.
        The stable area ID, not its current physical leader, owns observations.
        """
        from .engine import classify
        if not available:return
        today=now.date().isoformat();observations=self._extra_state.setdefault('history_observed',{})
        before=observations.get(scope,{})
        months=int(self.options.get('history_months',24))
        cutoff=(subtract_months(now.date(),months).isoformat() if months else '0001-01-01') if self.options.get('history_enabled',True) else today
        for eid,record in before.items():
            if record['date']>=today or eid in history:continue
            mode=record['mode']
            if mode=='confirmation' or record['date']>=cutoff:
                history[eid]={'status':'pending_override' if mode=='confirmation' else 'assumed','date':record['date'],'at':now.isoformat()};self.dirty=True
        after={}
        for event in events:
            if event['date']<today:continue
            types=classify(event,options.get('mappings',{}),options.get('rules',[]))
            if len(types)!=1:continue
            k=types[0];eid=f'{k}:{event["date"]}'
            if eid in history:continue
            after[eid]={'date':event['date'],'mode':options.get('modes',{}).get(k,options.get('mode','either'))}
        if before!=after:
            observations[scope]=after;self.dirty=True

    def prune_history(self,now):
        months=int(self.options.get('history_months',24));today=now.date().isoformat()
        cutoff=(subtract_months(now.date(),months).isoformat() if months else '0001-01-01') if self.options.get('history_enabled',True) else today
        ledgers=[self.history,self.manual_history]+[v.get('history',{}) for v in self.source_states.values()]
        for ledger in ledgers:
            for k,v in list(ledger.items()):
                if max(v['date'],v.get('replacement_date',v['date']))<cutoff and v.get('status') not in ('missed','pending_override'):
                    del ledger[k];self.dirty=True

    def build_source_models(self,now):
        from .schedule_rules import manual_events
        self.sync_area_state()
        opts=migrate(self.options);sid=active_id(opts);lang=language(self.hass)
        from .sources import calendar_display_name
        from .source_switch import switch_statuses, type_switch_status
        from .auto_update import url_update_modes
        from .engine import waste_group
        labels=source_labels(opts,lang,lambda loc:calendar_display_name(self.hass,loc));groups={}
        update_modes=url_update_modes(opts)
        switch_modes=switch_statuses(self,opts,now)
        def publish(key,label,data,available,active=False,kind=None):
            custom=opts.get('source_display_names',{}).get(key)
            short=label.split(': ',1)[-1] if custom or kind=='calendar' else label.split(' – ',1)[-1]
            if kind=='url' and not custom:
                from .sources import find_source
                short=next((v['name'] for v in opts.get('url_favorites',{}).values() if find_source(opts,'url',v['url'],v.get('member'))==key),short)
            url_mode=update_modes.get(key)
            status,reserve_types=switch_modes.get(key,(None,set()))
            def rows(items):return [{**e,'waste_group':waste_group(e['type'],e.get('name',e['type']),lang),'source_id':key,'source_active':active,'source_switch_ready':type_switch_status(status,reserve_types,e['type'])=='ready','source_switch_status':type_switch_status(status,reserve_types,e['type']),'url_update_mode':url_mode,'remaining_count':counts.get(e['type'],0),'source_supply':([{'id':key,'name':short,'count':counts.get(e['type'],0)}] if counts.get(e['type'],0)>0 and not e.get('manual_id') else []),'source_auto_mode':((2 if opts.get('auto_update',{}).get('auto_import') else 1) if opts.get('auto_update',{}).get('enabled') else 0) if kind=='url' else None} for e in items]
            ready=status=='ready'
            counts=remaining_counts(data['upcoming'], (r['type'] for r in data['rows']))
            groups[key]={'source_switch_ready':ready,'source_switch_status':status,'source_switch_types':sorted(reserve_types),'url_update_mode':url_mode,'kind':kind,'label':label,'short_name':short,'available':available,'active':active,'next':rows(data['next']),'rows':rows(data['rows']),'upcoming':rows(data['upcoming']),'remaining_counts':counts}
        for key,src in opts['sources'].items():
            if key not in labels:continue
            from .engine import norm
            target,events,history,_,_,available=self.physical_context(key);target={**target,'enabled':[]}
            titles={norm(e['title']) for e in events}|set(src.get('mappings',{}))
            target['mappings']={k:v for k,v in target.get('mappings',{}).items() if k in titles}
            from .logical import area_for
            standalone=not area_for(opts,key)
            tracked=standalone and key in active_ids(opts)
            if tracked:self.observe_history(key,events,target,history,now,available)
            data,updated=model(events,now,target,history,lang,allow_assume=available)
            if tracked and updated!=history:
                history.clear();history.update(updated);self.dirty=True
            publish(key,labels[key],data,available,key in active_ids(opts),target['source'])
        manual_opts={**opts,'enabled':[],'mappings':{},'manual_collections':{k:v for k,v in opts.get('manual_collections',{}).items() if not v.get('area_id')}}
        self.observe_history('__manual__',manual_events(manual_opts),manual_opts,self.history,now,True)
        data,updated=model(manual_events(manual_opts),now,manual_opts,self.history,lang,allow_assume=True)
        if updated!=self.history:self.history.update(updated);self.dirty=True
        publish('__manual__','Zusätzliche Abholtermine' if lang=='de' else 'Additional collections',data,True,True)
        from .sources import find_source
        for key,fav in opts.get('url_favorites',{}).items():
            matched=find_source(opts,'url',fav['url'],fav.get('member'))
            if matched in groups:
                groups['favorite:'+key]={**groups[matched],'alias_of':matched}
            elif matched is None:
                groups['favorite:'+key]={'label':fav['name']+(' (nicht importiert)' if lang=='de' else ' (not imported)'), 'short_name':fav['name'],'available':False,'active':False,'rows':[],'next':[],'upcoming':[]}
        # Publish one consolidated model per authorised area, without replacing physical diagnostics.
        from .source_switch import validate_groups
        try:areas=validate_groups(opts.get('source_switch',{}).get('groups',[]),opts['sources'])
        except (ValueError,TypeError):areas=[]
        for area in areas:
            key=area['active']
            if key not in groups:continue
            from .logical import collect
            events,available=collect(self,area)
            target,_,history,_,_,_=self.physical_context(key)
            from .engine import norm
            target={**target,'enabled':[],'mappings':{k:v for k,v in target.get('mappings',{}).items() if k in {norm(e['title']) for e in events} or any(k in opts['sources'][m].get('mappings',{}) for m in area['sources'])}}
            target['manual_collections']={k:v for k,v in opts.get('manual_collections',{}).items() if v.get('area_id')==area['id'] and area.get('include_manual',True)}
            combined=combined_events(events,target)
            if key in active_ids(opts):self.observe_history('area:'+area['id'],combined,target,history,now,available or bool(target['manual_collections']))
            data,updated=model(combined,now,target,history,lang,allow_assume=available or bool(target['manual_collections']))
            if key in active_ids(opts) and updated!=history:
                history.clear();history.update(updated);self.dirty=True
            # Rebuild physical diagnostics after the authoritative area status changed.
            for member in area['sources']:
                if member not in groups:continue
                physical_target,physical_events,physical_history,_,_,physical_available=self.physical_context(member)
                physical_target={**physical_target,'enabled':[]}
                titles={norm(e['title']) for e in physical_events}|set(opts['sources'][member].get('mappings',{}))
                physical_target['mappings']={k:v for k,v in physical_target.get('mappings',{}).items() if k in titles}
                physical_data,_=model(physical_events,now,physical_target,physical_history,lang,allow_assume=False)
                publish(member,labels[member],physical_data,physical_available,member in active_ids(opts),physical_target['source'])
            regular,_=model(events,now,target,updated,lang,allow_assume=False)
            counts=remaining_counts(regular['upcoming'],(r['type'] for r in data['rows']))
            gid='area:'+area['id']
            def annotate(r):
                origin=r.get('source_id','__manual__' if r.get('manual_id') else key);physical=groups.get(origin,groups[key]);leader=groups[key];status=type_switch_status(leader.get('source_switch_status'),leader.get('source_switch_types',[]),r['type'])
                return {**r,'source_id':origin,'area_id':gid,'area_name':area['name'],'control_source_id':key,'source_active':key in active_ids(opts),'source_switch_status':status,'source_switch_ready':status=='ready','url_update_mode':leader.get('url_update_mode'),'central_supply':True,'remaining_count':counts.get(r['type'],0), 'source_supply':[{'id':m,'name':groups[m]['short_name'],'count':groups[m]['remaining_counts'].get(r['type'],0)} for m in sorted(area['sources']) if m in groups and groups[m]['remaining_counts'].get(r['type'],0)>0], 'url_sources':[{'name':groups[m]['short_name'],'host':urlsplit(opts['sources'][m]['location']).hostname} for m in area['sources'] if m in groups and source_kind(m,opts['sources'][m])=='url'],'logical_remaining_count':counts.get(r['type'],0),'waste_group':waste_group(r['type'],r.get('name',r['type']),lang)}
            groups[gid]={**data,**{f:[annotate(r) for r in data[f]] for f in ('rows','next','upcoming')},'label':area['name'],'short_name':area['name'],'member_ids':list(area['sources']),'active_source_id':key,'is_group':True,'available':available or bool(target['manual_collections']),'active':key in active_ids(opts),'remaining_counts':counts}
            # A physical filter still identifies the same logical occurrence.
            for member in area['sources']:
                if member not in groups:continue
                groups[member]['area_id']=gid
                for field in ('rows','next','upcoming'):
                    groups[member][field]=[{**annotate(r),**r,'area_id':gid,'area_name':area['name'],'control_source_id':key,'central_supply':False,'scope_filtered':True,'scope_url_update_mode':(r.get('url_update_mode') if source_kind(member,opts['sources'][member])=='url' else 0),'logical_remaining_count':r.get('remaining_count',0),'physical_remaining_count':r.get('remaining_count',0),'source_supply':[{'id':member,'name':groups[member]['short_name'],'count':r.get('remaining_count',0)}],'url_sources':([{'name':groups[member]['short_name'],'host':urlsplit(opts['sources'][member]['location']).hostname}] if source_kind(member,opts['sources'][member])=='url' else [])} for r in groups[member][field]]
        # Aliases must not retain pre-consolidation status or counts.
        for alias,value in list(groups.items()):
            member=value.get('alias_of')
            if member in groups:groups[alias]={**groups[member],'alias_of':member}
        self.sync_area_state()
        self.source_models=groups
    def raw_context(self,key):
        """Read the physical source and its legacy source-local ledger."""
        from .sources import shared_mappings
        if key==active_id(self.options):return {**self.options,'mappings':{**self.options.get('mappings',{}),**shared_mappings(self.options)}},self.events,self.history,self.sent,self.warnings,self.available
        target=project(migrate(self.options),key);target['enabled']=[];target['manual_collections']={}
        record=self.source_states.setdefault(key,{})
        history=record.setdefault('history',{});sent=record.setdefault('sent',{});warnings=record.setdefault('warnings',{})
        if target['source']=='calendar':
            available=self.passive_available.get(key,False);events=self.calendar_cache.get(target['location'],[])
        else:available=True;events=target.get('snapshot',[])
        return target,events,history,sent,warnings,available
    def sync_area_state(self):
        """One stable, durable area ledger; legacy source ledgers are read once.

        New members import only their own matching history. Subsequent refreshes
        use the active area's authoritative ledger (including explicit undo).
        """
        from .logical import areas,merge_history
        from .engine import classify
        manual={f'{v["type"]}:{v["date"]}' for v in self.options.get('manual_collections',{}).values() if not v.get('area_id')}
        primary=active_id(self.options)
        seen=getattr(self,'_area_ledgers',{});current={}
        for a in areas(self.options):
            leader=a['active']
            if leader not in active_ids(self.options):continue
            gid='area:'+a['id'];record=self.source_states.get(gid);_,_,h,s,w,_=self.raw_context(leader)
            if record is None or seen.get(gid)!=(id(record),leader,tuple(sorted(a['sources']))):
                histories=[record.get('history',{})] if record is not None else []
                sent=dict(record.get('sent',{})) if record is not None else {}
                old_members=set(record.get('member_ids',[])) if record is not None else set()
                for member in sorted(set(a['sources'])-old_members,key=lambda x:(x==leader,x)):
                    o,events,mh,ms,_,_=self.raw_context(member)
                    valid={f'{types[0]}:{e["date"]}' for e in events for types in [classify(e,o.get('mappings',{}),o.get('rules',[]))] if len(types)==1}
                    histories.append({k:v for k,v in mh.items() if k in valid and k not in manual})
                    sent.update({k:v for k,v in ms.items() if any(k.startswith(eid+':') for eid in valid) and not any(k.startswith(m+':') for m in manual)})
                # Preserve manual entries and the active source's legacy history on first migration.
                if record is None:
                    histories.append({k:v for k,v in h.items() if k not in manual});sent.update({k:v for k,v in s.items() if not any(k.startswith(m+':') for m in manual)})
                new_h={**merge_history(histories),**({m:h[m] for m in manual if m in h} if leader==primary else {})}
                new_s={**sent,**({m:v for m,v in s.items() if any(m.startswith(x+':') for x in manual)} if leader==primary else {})}
                if record is not None:
                    w.clear();w.update(deepcopy(record.get('warnings',{})))
                if h!=new_h:h.clear();h.update(new_h);self.dirty=True
                if s!=new_s:s.clear();s.update(new_s);self.dirty=True
            next_record={'member_ids':sorted(a['sources']),'history':{k:deepcopy(v) for k,v in h.items() if k not in manual},'sent':{k:v for k,v in s.items() if not any(k.startswith(m+':') for m in manual)},'warnings':deepcopy(w)}
            if record!=next_record:
                self.source_states[gid]=record=next_record;self.dirty=True
            current[gid]=(id(record),leader,tuple(sorted(a['sources'])))
        self._area_ledgers=current
    def physical_context(self,key):
        """Physical data, with shared occurrence status inside an active area."""
        from .logical import area_for
        o,events,h,s,w,available=self.raw_context(key)
        area=area_for(self.options,key)
        if area and area['active'] in active_ids(self.options) and area['active']!=key:
            _,_,h,s,w,_=self.raw_context(area['active'])
        return o,events,h,s,w,available
    def source_context(self,key):
        """All valid events from an active logical area, with the original ledger."""
        from .logical import active_area,collect
        o,events,history,sent,warnings,available=self.physical_context(key)
        area=active_area(self.options,key)
        if area:
            events,available=collect(self,area)
        primary=key==active_id(self.options)
        o={**o,'manual_collections':{k:v for k,v in self.options.get('manual_collections',{}).items() if (area and area.get('include_manual',True) and v.get('area_id')==area['id']) or (primary and not v.get('area_id'))}}
        return o,events,history,sent,warnings,available
    def merge_active_models(self):
        """Expose a unified view while retaining source-specific occurrence identities."""
        ids=active_ids(self.options);primary=active_id(self.options)
        if not ids:return
        from .logical import active_area,combine_models
        area_models=[self.source_models.get('area:'+a['id']) for k in ids if (a:=active_area(self.options,k))]
        if area_models:
            selected=[]
            for k in ids:
                a=active_area(self.options,k);m=self.source_models.get('area:'+a['id'] if a else k,{})
                if m.get('available'):selected.append(m)
            manual=self.source_models.get('__manual__',{})
            if manual.get('upcoming'):
                # Manual collections are an overlay on the primary logical area,
                # not an independent extra compact row for the same waste type.
                area=active_area(self.options,primary)
                base=self.source_models.get('area:'+area['id'] if area else primary,{})
                index=next((i for i,m in enumerate(selected) if m is base),None)
                if index is None:selected.append(manual)
                else:
                    first=dict(selected[index]);keys={r['id'] for r in manual['upcoming']}
                    upcoming=[r for r in first['upcoming'] if r['id'] not in keys]+manual['upcoming']
                    upcoming.sort(key=lambda r:(r['date'],r['name'].casefold(),r['type']))
                    known={r['type']:r for r in first['rows']+manual['rows']}
                    next_by_type={}
                    for row in upcoming:next_by_type.setdefault(row['type'],row)
                    first['upcoming']=upcoming;first['rows']=[next_by_type.get(k,v) for k,v in known.items()];selected[index]=first
            self.data=combine_models(selected)
            return
        def annotate(row):
            sid='__manual__' if row.get('manual_id') else primary
            group=self.source_models.get(sid,{})
            from .source_switch import type_switch_status
            row_status=type_switch_status(group.get('source_switch_status'),group.get('source_switch_types',[]),row['type'])
            return {**row,'source_id':sid,'source_switch_ready':row_status=='ready','source_switch_status':row_status,'url_update_mode':group.get('url_update_mode'),'remaining_count':group.get('remaining_counts',{}).get(row['type'],0),'source_supply':([{'id':sid,'name':group.get('short_name',group.get('label',sid)),'count':group['remaining_counts'][row['type']]}] if group.get('remaining_counts',{}).get(row['type'],0)>0 and not row.get('manual_id') else [])}
        if len(ids)==1:
            # Preserve single-source behavior including the shared manual overlay.
            for field in ('rows','next','upcoming'):
                self.data[field]=[annotate(r) for r in self.data[field]]
            return
        self.data['upcoming']=[annotate(r) for r in self.data['upcoming']] if self.available else []
        self.data['rows']=[annotate(r) for r in self.data['rows']] if self.available else []
        for sid in ids:
            if sid==primary:continue
            group=self.source_models.get(sid,{})
            if not group.get('available'):continue
            for field in ('rows','upcoming'):self.data[field].extend(group[field])
        if not self.available:
            for field in ('rows','upcoming'):self.data[field].extend(self.source_models.get('__manual__',{}).get(field,[]))
        self.data['last']=max((r['date'] for sid in ids for r in self.source_models.get(sid,{}).get('upcoming',[]) if r.get('date')),default=self.data['last'])
        self.data['rows'].sort(key=lambda r:(r['days'] is None,r['days'] or 0,r['name'],r.get('source_id','')))
        self.data['upcoming'].sort(key=lambda r:(r['date'],r['name'].casefold(),r['type'],r.get('source_id','')))
        upcoming=self.data['upcoming'];self.data['next']=[r for r in upcoming if r['days']<=1] or ([r for r in upcoming if r['date']==upcoming[0]['date']] if upcoming else [])
    @property
    def active_available(self):
        from .logical import active_area
        return self.available or any(self.source_models.get('area:'+a['id'] if (a:=active_area(self.options,k)) else k,{}).get('available') for k in active_ids(self.options))
    async def recompute(self,now,scheduled=False):
        old_data,old_models=self.data,self.source_models
        self.sync_area_state()
        o,events,_,_,_,available=self.source_context(active_id(self.options))
        prev=self.history.copy()
        from .logical import active_area
        primary=active_id(self.options);area=active_area(self.options,primary)
        combined=combined_events(events,o)
        self.observe_history('area:'+area['id'] if area else primary,[e for e in combined if not e.get('manual_id') or area and self.options.get('manual_collections',{}).get(e.get('manual_id'),{}).get('area_id')],o,self.history,now,available)
        self.data,self.history=model(combined,now,o,self.history,language(self.hass),allow_assume=available)
        months=int(self.options.get('history_months',24)); today=now.date().isoformat()
        cutoff=(subtract_months(now.date(),months).isoformat() if months else '0001-01-01') if self.options.get('history_enabled',True) else today
        self.history={k:v for k,v in self.history.items() if max(v['date'],v.get('replacement_date',v['date']))>=cutoff or v.get('status') in ('missed','pending_override')}
        self.sent={k:v for k,v in self.sent.items() if v>=min(cutoff,(now.date()-timedelta(days=366)).isoformat())}
        sent_before=dict(self.sent); warnings_before=dict(self.warnings)
        if available or self.options.get('manual_collections'):
            await self.notifications(now,scheduled=scheduled)
        from .source_switch import check_switch
        try:
            if await check_switch(self,now):return
        except Exception as exc:self._delivery_warning('source_switch',exc)
        await self._check_url(now)
        self.build_source_models(now)
        for sid in active_ids(self.options):
            if sid==active_id(self.options):continue
            o,events,history,sent,warnings,available=self.source_context(sid)
            if not available and not o.get('manual_collections'):continue
            before=(dict(history),dict(sent),dict(warnings))
            history_copy={k:v for k,v in history.items() if max(v['date'],v.get('replacement_date',v['date']))>=cutoff or v.get('status') in ('missed','pending_override')}
            history.clear();history.update(history_copy)
            for k,v in list(sent.items()):
                if v<min(cutoff,(now.date()-timedelta(days=366)).isoformat()):sent.pop(k,None)
            await self.notifications(now,scheduled=scheduled,source_id=sid)
            if before!=(history,sent,warnings):self.dirty=True
        self.prune_history(now);self.sync_area_state()
        from .logical import active_area
        scopes={'__manual__'}|{('area:'+a['id']) if (a:=active_area(self.options,sid)) else sid for sid in active_ids(self.options)}
        observed=self._extra_state.get('history_observed',{})
        for scope in set(observed)-scopes:
            del observed[scope];self.dirty=True
        self.merge_active_models()
        if prev!=self.history or sent_before!=self.sent or warnings_before!=self.warnings or self.dirty:
            await self.save(); self.dirty=False
        records=self.history_records()
        published_history=dict(sorted(records.items(),key=lambda x:x[1]['date'],reverse=True)[:100]) if self.options.get('history_enabled',True) else {}
        published_history.update({k:v for k,v in self.history_records(active_only=True).items() if v.get('status')=='confirmed' and v.get('replacement_date',v['date'])==now.date().isoformat()})
        if not self._published or getattr(self,'_published_date',None)!=now.date() or self._published_history!=published_history or old_data!=self.data or old_models!=self.source_models:
            self._published=True;self._published_date=now.date();self._published_history=deepcopy(published_history)
            for cb in list(self.callbacks):cb()
        if self._running:self._plan_boundaries(now)
    async def _deliver(self,channel,target,title,message,key,payload):
        if isinstance(channel,list):
            for c,t in self._delivery_targets(channel,target):await self._deliver(c,t,title,message,key,dict(payload))
            return
        if channel in ('event','both'): self.hass.bus.async_fire(f'{DOMAIN}_{payload.pop("event_kind","reminder")}',payload)
        if channel in ('persistent','both'):
            await self.hass.services.async_call('persistent_notification','create',{'notification_id':key,'title':title,'message':message},blocking=True)
        elif channel=='mobile':
            if not isinstance(target,str) or not target.startswith('notify.mobile_app_'):raise ValueError('Invalid notification target')
            await self.hass.services.async_call('notify',target.split('.',1)[1],{'title':title,'message':message},blocking=True)
        elif channel=='script':
            if not isinstance(target,str) or not target.startswith('script.'):raise ValueError('Invalid script target')
            await self.hass.services.async_call('script','turn_on',{'entity_id':target,'variables':{'message':message,'title':title}},blocking=True)
    def _delivery_targets(self,channel,target):
        target=target or {}
        for c in channels(channel):
            if c=='mobile':
                selected=target.get('mobile_targets',[])
                if 'all' in selected:selected=['notify.'+k for k in self.hass.services.async_services().get('notify',{}) if k.startswith('mobile_app_')]
                for t in dict.fromkeys(selected):yield c,t
            elif c=='script':
                for t in dict.fromkeys(target.get('script_targets',[])):yield c,t
            else:yield c,None
    async def notifications(self,now,scheduled=True,source_id=None):
        from .engine import classify
        sid=source_id or active_id(self.options);o,events,history,sent,warnings,available=self.source_context(sid);today=now.date()
        area=source_area(self.options,sid);o=warning_profile(o,area)
        secondary=sid!=active_id(self.options);multi=len(active_ids(self.options))>1;suffix=f'_{area.replace(":","_")}' if area else f'_{sid}' if 'active_source_ids' in self.options or secondary or multi else ''
        data,_=model(combined_events(events,o),now,o,history,language(self.hass),allow_assume=False)
        regular,_=model(events,now,o,history,language(self.hass),allow_assume=False);warn_id=f'{DOMAIN}_{self.entry.entry_id}{suffix}_expiry'; last=regular['last']; scope=o.get('warning_scope','all'); dates={}
        if scope in ('all','both'):dates['all']=last
        if scope in ('per_type','both'):
            dates.update({r['type']:None for r in regular['rows'] if not r.get('unmapped')})
            for e in events:
                for k in classify(e,o.get('mappings',{}),o.get('rules',[])):
                    if dates.get(k) is None or dates[k]<e['date']:dates[k]=e['date']
        active=set(); channel=o.get('warning_channels',o.get('warning_channel','persistent'));amount,unit,repeat=warning_settings(o)
        counts={k:sum(1 for e in regular['upcoming'] if e['days']>=0 and (k=='all' or e['type']==k)) for k in dates}
        for k,last in (dates.items() if available else []):
            key=warn_id if k=='all' else f'{warn_id}_{k}'
            if not available or not o.get('warning_enabled',True) or not (counts[k]<=amount if unit=='count' else warning_due(today,date.fromisoformat(last) if last else None,amount,unit)):continue
            active.add(k); previous=warnings.get(k,{})
            if 'warning_time' in o:
                if not scheduled or not warning_repeat_due(now,previous.get('sent'),repeat,o):continue
            elif previous and previous.get('channel')==channel and not warning_repeat_due(now,previous.get('sent'),repeat,o):continue
            if 'persistent' in channels(previous.get('channel')) and 'persistent' not in channels(channel):
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':key},blocking=True)
            message=tr(self.hass,'warning');row=next((r for r in data['rows'] if r['type']==k),None)
            if unit=='count':message=collection_warning(counts[k],language(self.hass))
            if row:message=f'{row["name"]}: {message}'
            if multi:message=f'{self.source_models.get(sid,{}).get("short_name",sid)}: {message}'
            try:
                if isinstance(channel,list):
                    for c,t in self._delivery_targets(channel,{'mobile_targets':o.get('warning_mobile_targets',[]),'script_targets':o.get('warning_script_targets',[])}):
                        delivery_key=f'warning:{key}:{today}:{last}:{c}:{t or ""}'
                        if delivery_key in sent:continue
                        await self._deliver(c,t,'AbfuhrInfoLokal',message,key,{'event_kind':'calendar_warning','type':k,'last_date':last,'source_id':sid});sent[delivery_key]=today.isoformat();await self.save()
                else:await self._deliver(channel,o.get('warning_target'),'AbfuhrInfoLokal',message,key,{'event_kind':'calendar_warning','type':k,'last_date':last,'source_id':sid})
                warnings[k]={'last':last,'sent':today.isoformat(),'channel':channel}
            except Exception as exc:self._notification_failure(now,key,exc,scheduled)
        for k in (set(warnings)-active if available else set()):
            key=warn_id if k=='all' else f'{warn_id}_{k}'
            try:
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':key},blocking=True);warnings.pop(k,None)
            except Exception as exc:self._notification_failure(now,key,exc,scheduled)
        # Also remove a legacy persistent warning when the old configuration did not store its state.
        if available and 'all' not in active and not secondary and not getattr(self,'legacy_warning_cleaned',False):
            try:
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':warn_id},blocking=True);self.legacy_warning_cleaned=True
            except Exception as exc:self._delivery_warning(warn_id,exc)
        # Normally use pending rows; explicitly unsuppressed rules may include completed occurrences.
        pending={e['id']:e for e in data['upcoming']}
        manual=o.get('manual_collections',{});rules=reminders(o)
        # Prefer the explicitly configured reminder over an identical general persistent notification.
        explicit=[dict(id='manual:'+k,name=tr(self.hass,'reminder'),types=[v['type']],lead=v['lead'],time=v['time'],channel='persistent',channels=['persistent'],enabled=True,suppress_confirmed=True,manual_id=k,reminder_text=v.get('reminder_text','')) for k,v in manual.items() if v.get('reminder_enabled')]
        for r in explicit+rules:
            if not r['enabled']:continue
            candidates=dict(pending)
            if not r['suppress_confirmed']:
                unfiltered,_=model(combined_events(events,o),now,o,{},language(self.hass),allow_assume=False)
                candidates.update({e['id']:e for e in unfiltered['upcoming'] if e['id'] not in candidates})
            for e in candidates.values():
                if e.get('unmapped'):continue  # display only until a waste type is assigned
                if not available and not e.get('manual_id'):continue
                if r.get('manual_id') and e.get('manual_id')!=r['manual_id']:continue
                if not reminder_applies(r,area,bool(e.get('manual_id')) and not manual.get(e.get('manual_id'),{}).get('area_id')):continue
                if 'all' not in r['types'] and e['type'] not in r['types']:continue
                if not scheduled or e['days']!=r['lead'] or not scheduled_minute(now,r['time']):continue
                reminder_message=r.get('reminder_text') or ((f'{e["name"]} bereitstellen: {e["text"]}' if language(self.hass)=='de' else f'Put out {e["name"]}: {e["text"]}') if r.get('manual_id') else f'{e["name"]}: {e["text"]}')
                if multi and not e.get('manual_id'):reminder_message=f'{self.source_models.get(sid,{}).get("short_name",sid)}: {reminder_message}'
                if 'channels' in r:
                    for c,t in self._delivery_targets(r['channels'],r):
                        if not r.get('manual_id') and c=='persistent' and any(x['manual_id']==e.get('manual_id') and x['lead']==r['lead'] and x['time'][:5]==r['time'][:5] for x in explicit):continue
                        key=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{c}:{t or ""}'
                        if e.get('original_date'):key+=f':replacement:{e["date"]}'
                        legacy=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{c}'
                        if key in sent or legacy in sent or (c in ('persistent','event') and f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:both' in sent):continue
                        try:
                            await self._deliver(c,t,r['name'] or tr(self.hass,'reminder'),reminder_message,f'{DOMAIN}_{self.entry.entry_id}{suffix}_{key}',{**e,'source_id':e.get('source_id',sid)});sent[key]=e['date'];await self.save()
                        except Exception as exc:self._notification_failure(now,key,exc,scheduled)
                    continue
                if r['channel']=='persistent' and any(x['manual_id']==e.get('manual_id') and x['lead']==r['lead'] and x['time'][:5]==r['time'][:5] for x in explicit):continue
                key=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if e.get('original_date'):key+=f':replacement:{e["date"]}'
                legacy=f'{e["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if key in sent or (not e.get('original_date') and legacy in sent):continue
                try:
                    await self._deliver(r['channel'],r.get('target'),r['name'] or tr(self.hass,'reminder'),reminder_message,f'{DOMAIN}_{self.entry.entry_id}{suffix}_{key}',{**e,'source_id':e.get('source_id',sid)}); sent[key]=e['date'];await self.save()
                except Exception as exc:self._notification_failure(now,key,exc,scheduled)
    def _notification_failure(self,now,key,exc,scheduled):
        self._delivery_warning(key,exc)
        if scheduled and dt_util.now().timestamp() < now.replace(second=59,microsecond=999999).timestamp()-1:
            stamp=dt_util.now().timestamp()
            self._notification_retry=min(stamp+15,now.replace(second=59,microsecond=0).timestamp())

    def _delivery_warning(self,key,exc):
        errors=getattr(self,'delivery_errors',set()); signature=(key,type(exc).__name__)
        if signature not in errors:_LOGGER.warning('AbfuhrInfoLokal notification failed (%s)',type(exc).__name__);errors.add(signature)
        self.delivery_errors=errors
    def history_records(self,active_only=False):
        """Show durable history, including former sources; one ledger per area."""
        from .logical import areas,merge_history
        primary=active_id(self.options);active=set(active_ids(self.options))
        result=dict(self.history);used={primary}
        for area in areas(self.options):
            leader=area['active'];gid='area:'+area['id'];record=self.source_states.get(gid,{})
            if active_only and leader not in active:continue
            members=set(area['sources']);used.update(members);used.add(gid)
            if leader==primary:continue
            ledger=self.source_states.get(leader,{}).get('history',{}) if leader in active else record.get('history',{})
            if leader not in active and not record:
                ledger=merge_history(self.source_states.get(m,{}).get('history',{}) for m in members)
            elif leader not in active:ledger=record.get('history',{})
            result.update({leader+'|'+eid:v for eid,v in ledger.items()})
        for sid,state in self.source_states.items():
            if sid in used or active_only and sid not in active:continue
            # Archived area ledgers may outlive their members. Prefer their copy
            # over former physical snapshots of the same logical occurrence.
            duplicates={eid for k,v in self.source_states.items() if k.startswith('area:') and sid in v.get('member_ids',[]) for eid in v.get('history',{})}
            result.update({sid+'|'+eid:v for eid,v in state.get('history',{}).items() if eid not in duplicates})
        for eid,value in self.manual_history.items():result.setdefault(eid,value)
        return result
    def missed_ids(self):
        from .sources import missed_occurrences
        result=[];primary=active_id(self.options)
        for sid in active_ids(self.options):
            o,events,history,_,_,available=self.source_context(sid)
            if available:result.extend((sid+'|' if sid!=primary else '')+eid for eid in missed_occurrences(combined_events(events,o),o,history))
        return result
    async def confirm_today(self):
        from .sources import confirmation_occurrence,history_record
        try:
            async with self.lock:
                now=dt_util.now();candidates=[];primary=active_id(self.options)
                for sid in active_ids(self.options) or [primary]:
                    o,events,history,_,_,available=self.source_context(sid)
                    if not available:continue
                    candidate=confirmation_occurrence(combined_events(events,o),o,history,now.date(),language(self.hass))
                    if candidate:candidates.append((candidate[0],sid,candidate[1],history))
                if not candidates:return
                # Primary choice retains legacy ordering for one source; across areas choose consistently.
                _,sid,eid,history=min(candidates,key=lambda x:(self.row(x[0])['name'].casefold() if self.row(x[0]) else x[0],x[1] or '',x[2]))
                history[eid]=history_record(history,eid,'confirmed',now)
                await self.save();await self.recompute(now)
        finally:self._arm(dt_util.now())

    async def set_missed(self,eid,replacement=None):
        from .sources import missed_occurrences,history_record
        try:
            async with self.lock:
                now=dt_util.now();sid,raw=eid.split('|',1) if '|' in eid else (active_id(self.options),eid)
                if sid not in (active_ids(self.options) or [active_id(self.options)]):return False
                o,events,history,_,_,available=self.source_context(sid)
                if not available or raw not in missed_occurrences(combined_events(events,o),o,history):return False
                if replacement is not None and date.fromisoformat(replacement)<now.date():return False
                old=dict(history);record=history_record(history,raw,'missed' if replacement else 'closed',now)
                if replacement:record['replacement_date']=replacement
                history[raw]=record
                try:await self.save()
                except Exception:history.clear();history.update(old);raise
                await self.recompute(now);return True
        finally:self._arm(dt_util.now())

    async def mark(self,k,status,source_id=None):
        try:
            async with self.lock:
                primary=active_id(self.options);sid=source_id or primary
                if sid=='__manual__':sid=primary
                from .logical import area_for
                area=area_for(self.options,sid)
                if area and area['active'] in active_ids(self.options):sid=area['active']
                if sid not in (active_ids(self.options) or [primary]):return
                o,events,history,_,_,available=self.source_context(sid)
                if not available and not o.get('manual_collections'):return
                now=dt_util.now();today=now.date().isoformat();eid=f'{k}:{today}'
                data,_=model(combined_events(events,o),now,o,history,language(self.hass),allow_assume=False)
                row=next((x for x in data['upcoming'] if x['type']==k and x['days']<=0),None)
                if status=='undo':
                    candidates=[(key,v) for key,v in history.items() if key.startswith(k+':') and v['date']<=today]
                    if not candidates:return
                    eid,old=max(candidates,key=lambda x:x[1]['date']);history[eid]={'status':'pending_override','date':old['date'],'at':now.isoformat()}
                else:
                    if status=='confirmed' and o.get('modes',{}).get(k,o.get('mode','either'))=='time':return
                    if row:eid=row['id']
                    elif eid not in history:return
                    if history.get(eid,{}).get('status')=='confirmed' and status=='confirmed':return
                    from .sources import history_record
                    history[eid]=history_record(history,eid,status,now)
                await self.save();await self.recompute(now)
        finally:self._arm(dt_util.now())

    def known(self): return {r['type'] for r in self.data['rows']}
    def row(self,k): return next((r for r in self.data['rows'] if r['type']==k),None)
