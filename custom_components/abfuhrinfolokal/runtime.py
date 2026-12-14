"""Single update pipeline. Durable occurrence status and reminder deduplication."""
import asyncio,logging
from datetime import timedelta,date
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval,async_track_state_change_event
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
_STATE_FIELDS=frozenset((SCHEMA_KEY,'history','sent','warnings','source','events','calendar_cache','auto_check','source_id','source_states','manual_history','manual_sent'))

class Runtime:
    def __init__(self,hass,entry):
        self.hass=hass; self.entry=entry; self.options=dict(entry.data)|dict(entry.options); self.store=Store(hass,1,f'{DOMAIN}.{entry.entry_id}'); self.events=self.options.get('snapshot',[]); self.history={}; self.sent={}; self.warnings={}; self.data={'rows':[],'upcoming':[],'next':[],'unknown':[],'last':None}; self.callbacks=[]; self.unsubs=[]; self.lock=asyncio.Lock(); self.available=False; self.last_fetch=None; self.task=None; self.closed=False; self.dirty=False; self.calendar_cache={}; self.auto_check={}; self.analysis_task=None; self.source_states={}; self.source_models={}; self.passive_available={}; self.last_passive_fetch=None; self.manual_history={}; self.manual_sent={}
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
        self.data,_=model(combined_events(self.events,self.options),dt_util.now(),self.options,self.history,language(self.hass),allow_assume=False); self.available=self.options['source']!='calendar'
        self.build_source_models(dt_util.now());self.merge_active_models()
    def start(self):
        self.unsubs.append(async_track_time_interval(self.hass,self.tick,timedelta(seconds=30)))
        calendars=list(dict.fromkeys(v['location'] for k,v in migrate(self.options)['sources'].items() if source_kind(k,v)=='calendar' and v.get('location')))
        if calendars:self.unsubs.append(async_track_state_change_event(self.hass,calendars,self.changed))
        self.task=self.hass.async_create_task(self.refresh(True,scheduled=False))
        from .url_analysis import SubmissionQueue, CONSENT, EVENTS
        def approvals():return (dict(self.entry.data)|dict(self.entry.options)).get(CONSENT,{})
        if approvals():
            queue=SubmissionQueue(Store(self.hass,1,f'{DOMAIN}.{self.entry.entry_id}.url_analysis'),approvals,events=lambda:(dict(self.entry.data)|dict(self.entry.options)).get(EVENTS,{}))
            self.analysis_task=self.hass.async_create_background_task(queue.run(),f'{DOMAIN} URL analysis')
    async def stop(self):
        self.closed=True
        if self.analysis_task:
            self.analysis_task.cancel();await asyncio.gather(self.analysis_task,return_exceptions=True)
        for f in self.unsubs: f()
        if self.task and not self.task.done(): self.task.cancel(); await asyncio.gather(self.task,return_exceptions=True)
        async with self.lock: pass
    def subscribe(self,cb):
        self.callbacks.append(cb)
        return lambda: self.callbacks.remove(cb) if cb in self.callbacks else None
    async def changed(self,event): await self.refresh(True,scheduled=False)
    async def tick(self,now): await self.refresh(False)
    async def save(self):
        sid=active_id(self.options)
        # Manual entries are shared across cards and sources; ordinary status is source-specific.
        manual_keys={f'{v["type"]}:{v["date"]}' for v in self.options.get('manual_collections',{}).values()}
        self.manual_history={k:v for k,v in self.history.items() if k in manual_keys}
        self.manual_sent={k:v for k,v in self.sent.items() if any(k.startswith(m+':') for m in manual_keys)}
        self.source_states[sid]={**self.source_states.get(sid,{}),'history':{k:v for k,v in self.history.items() if k not in manual_keys},'sent':{k:v for k,v in self.sent.items() if k not in self.manual_sent},'warnings':dict(self.warnings)}
        if self.options['source']=='calendar':self.calendar_cache[self.options['location']]=self.events
        await self.store.async_save({**self._extra_state,SCHEMA_KEY:current_version('runtime'),'history':self.history,'sent':self.sent,'warnings':self.warnings,'source':self.options['location'],'events':self.events if self.options['source']=='calendar' else [],'calendar_cache':self.calendar_cache,'auto_check':self.auto_check,'source_id':sid,'source_states':self.source_states,'manual_history':self.manual_history,'manual_sent':self.manual_sent})
    async def refresh(self,force=False,scheduled=True):
        if self.closed: return
        async with self.lock:
            if self.closed: return
            now=dt_util.now(); old_available=self.available
            if self.options['source']=='calendar' and (force or self.last_fetch is None or now-self.last_fetch>=timedelta(minutes=1)):
                self.last_fetch=now
                try:
                    new_events,_=await load(self.hass,self.options)
                    from .sources import future
                    from .engine import dedup
                    new_events=dedup([e for e in self.events if e['date']<now.date().isoformat()]+future(new_events,now.date())); self.dirty=self.dirty or new_events!=self.events; self.events=new_events; self.available=True; self.warned=False
                except Exception as exc:
                    if old_available or self.last_fetch==now and not getattr(self,'warned',False): _LOGGER.warning('Local calendar unavailable (%s)',type(exc).__name__)
                    self.warned=True; self.available=False
            elif self.options['source']!='calendar': self.available=True
            if force or self.last_passive_fetch is None or now-self.last_passive_fetch>=timedelta(minutes=1):
                self.last_passive_fetch=now
                for sid,src in migrate(self.options)['sources'].items():
                    if sid==active_id(self.options) or source_kind(sid,src)!='calendar':continue
                    try:
                        events,_=await load(self.hass,project(migrate(self.options),sid));loc=src['location']
                        self.dirty=self.dirty or events!=self.calendar_cache.get(loc);self.calendar_cache[loc]=events;self.passive_available[sid]=True
                    except Exception:self.passive_available[sid]=False
            await self.recompute(now,scheduled=scheduled)
    def build_source_models(self,now):
        from .schedule_rules import manual_events
        opts=migrate(self.options);sid=active_id(opts);lang=language(self.hass)
        from .sources import calendar_display_name
        from .source_switch import permitted_sources, switch_settings
        from .auto_update import url_update_modes
        from .engine import waste_group
        labels=source_labels(opts,lang,lambda loc:calendar_display_name(self.hass,loc));groups={}
        update_modes=url_update_modes(opts)
        def publish(key,label,data,available,active=False,kind=None):
            short=label.split(': ',1)[-1] if kind=='calendar' else label.split(' – ',1)[-1]
            if kind=='url':
                from .sources import find_source
                short=next((v['name'] for v in opts.get('url_favorites',{}).values() if find_source(opts,'url',v['url'],v.get('member'))==key),short)
            url_mode=update_modes.get(key)
            def rows(items):return [{**e,'waste_group':waste_group(e['type'],e.get('name',e['type']),lang),'source_id':key,'source_active':active,'source_switch_ready':ready,'url_update_mode':url_mode,'remaining_count':counts.get(e['type'],0),'source_auto_mode':((2 if opts.get('auto_update',{}).get('auto_import') else 1) if opts.get('auto_update',{}).get('enabled') else 0) if kind=='url' else None} for e in items]
            ready=bool(kind and switch_settings(opts)['enabled'] and permitted_sources(opts,key))
            counts=remaining_counts(data['upcoming'], (r['type'] for r in data['rows']))
            groups[key]={'source_switch_ready':ready,'url_update_mode':url_mode,'label':label,'short_name':short,'available':available,'active':active,'next':rows(data['next']),'rows':rows(data['rows']),'upcoming':rows(data['upcoming']),'remaining_counts':counts}
        for key,src in opts['sources'].items():
            if key not in labels:continue
            target=project(opts,key);target['enabled']=[]
            if key==sid:events=self.events;available=self.available;history=self.history
            elif target['source']=='calendar':events=self.calendar_cache.get(target['location'],[]);available=self.passive_available.get(key,target['location'] in self.calendar_cache);history=self.source_states.get(key,{}).get('history',{})
            else:events=target.get('snapshot',[]);available=True;history=self.source_states.get(key,{}).get('history',{})
            data,updated=model(events,now,target,history,lang,allow_assume=available)
            if key!=sid and updated!=history:
                self.source_states.setdefault(key,{})['history']=updated;self.dirty=True
            publish(key,labels[key],data,available,key in active_ids(opts),target['source'])
        manual_opts={**opts,'enabled':[],'mappings':{}}
        data,_=model(manual_events(opts),now,manual_opts,self.history,lang,allow_assume=self.available)
        publish('__manual__','Zusätzliche Abholtermine' if lang=='de' else 'Additional collections',data,True,True)
        from .sources import find_source
        for key,fav in opts.get('url_favorites',{}).items():
            matched=find_source(opts,'url',fav['url'],fav.get('member'))
            if matched in groups:
                groups['favorite:'+key]={**groups[matched],'alias_of':matched}
            elif matched is None:
                groups['favorite:'+key]={'label':fav['name']+(' (nicht importiert)' if lang=='de' else ' (not imported)'), 'short_name':fav['name'],'available':False,'active':False,'rows':[],'next':[],'upcoming':[]}
        # Group selection follows only the area's explicitly authorised active source.
        from .source_switch import validate_groups
        try:areas=validate_groups(opts.get('source_switch',{}).get('groups',[]),opts['sources'])
        except (ValueError,TypeError):areas=[]
        for area in areas:
            key=area['active']
            if key in groups:groups['area:'+area['id']]={**groups[key],'label':area['name'],'short_name':area['name'],'alias_of':key,'is_group':True}
        self.source_models=groups
    def source_context(self,key):
        """Independent collection and durable state for each selected source."""
        if key==active_id(self.options):return self.options,self.events,self.history,self.sent,self.warnings,self.available
        target=project(migrate(self.options),key);target['enabled']=[];target['manual_collections']={}
        record=self.source_states.setdefault(key,{})
        history=record.setdefault('history',{});sent=record.setdefault('sent',{});warnings=record.setdefault('warnings',{})
        if target['source']=='calendar':
            available=self.passive_available.get(key,False);events=self.calendar_cache.get(target['location'],[])
        else:available=True;events=target.get('snapshot',[])
        return target,events,history,sent,warnings,available
    def merge_active_models(self):
        """Expose a unified view while retaining source-specific occurrence identities."""
        ids=active_ids(self.options);primary=active_id(self.options)
        if not ids:return
        def annotate(row):
            sid='__manual__' if row.get('manual_id') else primary
            group=self.source_models.get(sid,{})
            return {**row,'source_id':sid,'source_switch_ready':group.get('source_switch_ready',False),'url_update_mode':group.get('url_update_mode'),'remaining_count':group.get('remaining_counts',{}).get(row['type'],0)}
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
        return self.available or any(self.source_models.get(k,{}).get('available') for k in active_ids(self.options) if k!=active_id(self.options))
    async def recompute(self,now,scheduled=False):
        prev=self.history.copy(); self.data,self.history=model(combined_events(self.events,self.options),now,self.options,self.history,language(self.hass),allow_assume=self.available)
        months=int(self.options.get('history_months',24)); today=now.date().isoformat()
        cutoff=(subtract_months(now.date(),months).isoformat() if months else '0001-01-01') if self.options.get('history_enabled',True) else today
        self.history={k:v for k,v in self.history.items() if max(v['date'],v.get('replacement_date',v['date']))>=cutoff or v.get('status') in ('missed','pending_override')}
        self.sent={k:v for k,v in self.sent.items() if v>=min(cutoff,(now.date()-timedelta(days=366)).isoformat())}
        sent_before=dict(self.sent); warnings_before=dict(self.warnings)
        if self.available or self.options.get('manual_collections'):
            await self.notifications(now,scheduled=scheduled)
        from .source_switch import check_switch
        try:
            if await check_switch(self,now):return
        except Exception as exc:self._delivery_warning('source_switch',exc)
        if self.available:
            if self.options.get('auto_update',{}).get('enabled'):
                from .auto_update import check
                try:await check(self,now)
                except Exception as exc:self._delivery_warning('auto_check',exc)
        elif self.options.get('auto_update',{}).get('enabled'):
            from .auto_update import check
            try:await check(self,now)
            except Exception as exc:self._delivery_warning('auto_check',exc)
        self.build_source_models(now)
        for sid in active_ids(self.options):
            if sid==active_id(self.options):continue
            o,events,history,sent,warnings,available=self.source_context(sid)
            if not available:continue
            before=(dict(history),dict(sent),dict(warnings))
            history_copy={k:v for k,v in history.items() if max(v['date'],v.get('replacement_date',v['date']))>=cutoff or v.get('status') in ('missed','pending_override')}
            history.clear();history.update(history_copy)
            for k,v in list(sent.items()):
                if v<min(cutoff,(now.date()-timedelta(days=366)).isoformat()):sent.pop(k,None)
            await self.notifications(now,scheduled=scheduled,source_id=sid)
            if before!=(history,sent,warnings):self.dirty=True
        self.merge_active_models()
        if prev!=self.history or sent_before!=self.sent or warnings_before!=self.warnings or self.dirty:
            await self.save(); self.dirty=False
        for cb in list(self.callbacks): cb()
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
        secondary=sid!=active_id(self.options);multi=len(active_ids(self.options))>1;suffix=f'_{sid}' if 'active_source_ids' in self.options or secondary or multi else ''
        if secondary:data,_=model(events,now,o,history,language(self.hass),allow_assume=False)
        else:data,_=model(combined_events(events,o),now,o,history,language(self.hass),allow_assume=False)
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
            except Exception as exc:self._delivery_warning(key,exc)
        for k in (set(warnings)-active if available else set()):
            key=warn_id if k=='all' else f'{warn_id}_{k}'
            try:
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':key},blocking=True);warnings.pop(k,None)
            except Exception as exc:self._delivery_warning(key,exc)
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
                if not reminder_applies(r,area,bool(e.get('manual_id'))):continue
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
                            await self._deliver(c,t,r['name'] or tr(self.hass,'reminder'),reminder_message,f'{DOMAIN}_{self.entry.entry_id}{suffix}_{key}',{**e,'source_id':sid});sent[key]=e['date'];await self.save()
                        except Exception as exc:self._delivery_warning(key,exc)
                    continue
                if r['channel']=='persistent' and any(x['manual_id']==e.get('manual_id') and x['lead']==r['lead'] and x['time'][:5]==r['time'][:5] for x in explicit):continue
                key=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if e.get('original_date'):key+=f':replacement:{e["date"]}'
                legacy=f'{e["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if key in sent or (not e.get('original_date') and legacy in sent):continue
                try:
                    await self._deliver(r['channel'],r.get('target'),r['name'] or tr(self.hass,'reminder'),reminder_message,f'{DOMAIN}_{self.entry.entry_id}{suffix}_{key}',{**e,'source_id':sid}); sent[key]=e['date'];await self.save()
                except Exception as exc:self._delivery_warning(key,exc)
    def _delivery_warning(self,key,exc):
        errors=getattr(self,'delivery_errors',set()); signature=(key,type(exc).__name__)
        if signature not in errors:_LOGGER.warning('AbfuhrInfoLokal notification failed (%s)',type(exc).__name__);errors.add(signature)
        self.delivery_errors=errors
    def history_records(self):
        """Display primary history and scoped secondary records without collisions."""
        result=dict(self.history)
        for sid in active_ids(self.options):
            if sid==active_id(self.options):continue
            result.update({sid+'|'+eid:record for eid,record in self.source_states.get(sid,{}).get('history',{}).items()})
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
    async def set_missed(self,eid,replacement=None):
        from .sources import missed_occurrences,history_record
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
    async def mark(self,k,status,source_id=None):
        async with self.lock:
            primary=active_id(self.options);sid=source_id or primary
            if sid=='__manual__':sid=primary
            if sid not in (active_ids(self.options) or [primary]):return
            o,events,history,_,_,available=self.source_context(sid)
            if not available:return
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
    def known(self): return {r['type'] for r in self.data['rows']}
    def row(self,k): return next((r for r in self.data['rows'] if r['type']==k),None)
