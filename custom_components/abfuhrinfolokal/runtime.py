"""Single update pipeline. Durable occurrence status and reminder deduplication."""
import asyncio,logging
from datetime import timedelta,date,time
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval,async_track_state_change_event
from homeassistant.util import dt as dt_util
from .source import load
from .engine import model, CATALOG
from .const import DOMAIN
from .i18n import language,tr
from .settings import reminders, subtract_months, warning_due, repeat_due, warning_settings, channels
_LOGGER=logging.getLogger(__name__)

class Runtime:
    def __init__(self,hass,entry):
        self.hass=hass; self.entry=entry; self.options=dict(entry.data)|dict(entry.options); self.store=Store(hass,1,f'{DOMAIN}.{entry.entry_id}'); self.events=self.options.get('snapshot',[]); self.history={}; self.sent={}; self.warnings={}; self.data={'rows':[],'upcoming':[],'next':[],'unknown':[],'last':None}; self.callbacks=[]; self.unsubs=[]; self.lock=asyncio.Lock(); self.available=False; self.last_fetch=None; self.task=None; self.closed=False; self.dirty=False; self.calendar_cache={}; self.auto_check={}
    async def initialize(self):
        saved=await self.store.async_load() or {}; self.history=saved.get('history',{}); self.sent=saved.get('sent',{}); self.warnings=saved.get('warnings',{}); self.calendar_cache=saved.get('calendar_cache',{}); self.auto_check=saved.get('auto_check',{});
        if saved.get('source') and saved.get('events'):self.calendar_cache.setdefault(saved['source'],saved['events'])
        if self.options['source']=='calendar':self.events=self.calendar_cache.get(self.options['location'],[])
        self.data,_=model(self.events,dt_util.now(),self.options,self.history,language(self.hass),allow_assume=False); self.available=self.options['source']!='calendar'
    def start(self):
        self.unsubs.append(async_track_time_interval(self.hass,self.tick,timedelta(seconds=30)))
        if self.options['source']=='calendar': self.unsubs.append(async_track_state_change_event(self.hass,[self.options['location']],self.changed))
        self.task=self.hass.async_create_task(self.refresh(True))
    async def stop(self):
        self.closed=True
        for f in self.unsubs: f()
        if self.task and not self.task.done(): self.task.cancel(); await asyncio.gather(self.task,return_exceptions=True)
        async with self.lock: pass
    def subscribe(self,cb):
        self.callbacks.append(cb)
        return lambda: self.callbacks.remove(cb) if cb in self.callbacks else None
    async def changed(self,event): await self.refresh(True)
    async def tick(self,now): await self.refresh(False)
    async def save(self):
        if self.options['source']=='calendar':self.calendar_cache[self.options['location']]=self.events
        await self.store.async_save({'history':self.history,'sent':self.sent,'warnings':self.warnings,'source':self.options['location'],'events':self.events if self.options['source']=='calendar' else [],'calendar_cache':self.calendar_cache,'auto_check':self.auto_check})
    async def refresh(self,force=False):
        if self.closed: return
        async with self.lock:
            if self.closed: return
            now=dt_util.now(); old_available=self.available
            if self.options['source']=='calendar' and (force or self.last_fetch is None or now-self.last_fetch>=timedelta(minutes=30)):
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
            await self.recompute(now)
    async def recompute(self,now):
        prev=self.history.copy(); self.data,self.history=model(self.events,now,self.options,self.history,language(self.hass),allow_assume=self.available)
        months=int(self.options.get('history_months',24)); today=now.date().isoformat()
        cutoff=(subtract_months(now.date(),months).isoformat() if months else '0001-01-01') if self.options.get('history_enabled',True) else today
        self.history={k:v for k,v in self.history.items() if max(v['date'],v.get('replacement_date',v['date']))>=cutoff or v.get('status') in ('missed','pending_override')}
        self.sent={k:v for k,v in self.sent.items() if v>=min(cutoff,(now.date()-timedelta(days=366)).isoformat())}
        sent_before=dict(self.sent); warnings_before=dict(self.warnings)
        if self.available:
            await self.notifications(now)
            from .source_switch import check_switch
            try:
                if await check_switch(self,now):return
            except Exception as exc:self._delivery_warning('source_switch',exc)
            if self.options.get('auto_update',{}).get('enabled'):
                from .auto_update import check
                try:await check(self,now)
                except Exception as exc:self._delivery_warning('auto_check',exc)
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
    async def notifications(self,now):
        from .engine import classify
        o=self.options; today=now.date(); warn_id=f'{DOMAIN}_{self.entry.entry_id}_expiry'; last=self.data['last']; scope=o.get('warning_scope','all'); dates={}
        if scope in ('all','both'):dates['all']=last
        if scope in ('per_type','both'):
            dates.update({r['type']:None for r in self.data['rows']})
            for e in self.events:
                for k in classify(e,o.get('mappings',{}),o.get('rules',[])):
                    if dates.get(k) is None or dates[k]<e['date']:dates[k]=e['date']
        active=set(); channel=o.get('warning_channels',o.get('warning_channel','persistent'));amount,unit,repeat=warning_settings(o)
        counts={k:sum(1 for e in self.data['upcoming'] if e['days']>=0 and (k=='all' or e['type']==k)) for k in dates}
        for k,last in dates.items():
            key=warn_id if k=='all' else f'{warn_id}_{k}'
            if not o.get('warning_enabled',True) or not (counts[k]<=amount if unit=='count' else warning_due(today,date.fromisoformat(last) if last else None,amount,unit)):continue
            active.add(k); previous=self.warnings.get(k,{})
            if previous.get('last')==last and previous.get('channel')==channel and not repeat_due(today,previous.get('sent'),repeat):continue
            if 'persistent' in channels(previous.get('channel')) and 'persistent' not in channels(channel):
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':key},blocking=True)
            message=tr(self.hass,'warning');row=self.row(k)
            if unit=='count':message+=(' Verbleibende Abholungen: ' if language(self.hass)=='de' else ' Remaining collections: ')+str(counts[k])
            if row:message=f'{row["name"]}: {message}'
            try:
                if isinstance(channel,list):
                    for c,t in self._delivery_targets(channel,{'mobile_targets':o.get('warning_mobile_targets',[]),'script_targets':o.get('warning_script_targets',[])}):
                        delivery_key=f'warning:{key}:{today}:{last}:{c}:{t or ""}'
                        if delivery_key in self.sent:continue
                        await self._deliver(c,t,'AbfuhrInfoLokal',message,key,{'event_kind':'calendar_warning','type':k,'last_date':last});self.sent[delivery_key]=today.isoformat();await self.save()
                else:await self._deliver(channel,o.get('warning_target'),'AbfuhrInfoLokal',message,key,{'event_kind':'calendar_warning','type':k,'last_date':last})
                self.warnings[k]={'last':last,'sent':today.isoformat(),'channel':channel}
            except Exception as exc:self._delivery_warning(key,exc)
        for k in set(self.warnings)-active:
            key=warn_id if k=='all' else f'{warn_id}_{k}'
            try:
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':key},blocking=True);self.warnings.pop(k,None)
            except Exception as exc:self._delivery_warning(key,exc)
        # Also remove a legacy persistent warning when the old configuration did not store its state.
        if 'all' not in active and not getattr(self,'legacy_warning_cleaned',False):
            try:
                await self.hass.services.async_call('persistent_notification','dismiss',{'notification_id':warn_id},blocking=True);self.legacy_warning_cleaned=True
            except Exception as exc:self._delivery_warning(warn_id,exc)
        # Normally use pending rows; explicitly unsuppressed rules may include completed occurrences.
        pending={e['id']:e for e in self.data['upcoming']}
        for r in reminders(o):
            if not r['enabled']:continue
            candidates=dict(pending)
            if not r['suppress_confirmed']:
                unfiltered,_=model(self.events,now,o,{},language(self.hass),allow_assume=False)
                candidates.update({e['id']:e for e in unfiltered['upcoming'] if e['id'] not in candidates})
            for e in candidates.values():
                if 'all' not in r['types'] and e['type'] not in r['types']:continue
                if e['days']!=r['lead'] or now.time()<time.fromisoformat(r['time']):continue
                if 'channels' in r:
                    for c,t in self._delivery_targets(r['channels'],r):
                        key=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{c}:{t or ""}'
                        if e.get('original_date'):key+=f':replacement:{e["date"]}'
                        legacy=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{c}'
                        if key in self.sent or legacy in self.sent or (c in ('persistent','event') and f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:both' in self.sent):continue
                        try:
                            await self._deliver(c,t,r['name'] or tr(self.hass,'reminder'),f'{e["name"]}: {e["text"]}',f'{DOMAIN}_{self.entry.entry_id}_{key}',dict(e));self.sent[key]=e['date'];await self.save()
                        except Exception as exc:self._delivery_warning(key,exc)
                    continue
                key=f'{e["id"]}:{r["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if e.get('original_date'):key+=f':replacement:{e["date"]}'
                legacy=f'{e["id"]}:{r["lead"]}:{r["time"]}:{r["channel"]}'
                if key in self.sent or (not e.get('original_date') and legacy in self.sent):continue
                try:
                    await self._deliver(r['channel'],r.get('target'),r['name'] or tr(self.hass,'reminder'),f'{e["name"]}: {e["text"]}',f'{DOMAIN}_{self.entry.entry_id}_{key}',dict(e)); self.sent[key]=e['date'];await self.save()
                except Exception as exc:self._delivery_warning(key,exc)
    def _delivery_warning(self,key,exc):
        errors=getattr(self,'delivery_errors',set()); signature=(key,type(exc).__name__)
        if signature not in errors:_LOGGER.warning('AbfuhrInfoLokal notification failed (%s)',type(exc).__name__);errors.add(signature)
        self.delivery_errors=errors
    async def confirm_today(self):
        from .sources import confirmation_occurrence,history_record
        async with self.lock:
            if not self.available:return
            now=dt_util.now(); candidate=confirmation_occurrence(self.events,self.options,self.history,now.date(),language(self.hass))
            if candidate is None:return
            _,eid=candidate;self.history[eid]=history_record(self.history,eid,'confirmed',now)
            await self.save();await self.recompute(now)
    async def set_missed(self,eid,replacement=None):
        from .sources import missed_occurrences,history_record
        async with self.lock:
            now=dt_util.now()
            if not self.available or eid not in missed_occurrences(self.events,self.options,self.history):return False
            if replacement is not None and date.fromisoformat(replacement)<now.date():return False
            old=dict(self.history)
            record=history_record(self.history,eid,'missed' if replacement else 'closed',now)
            if replacement:record['replacement_date']=replacement
            self.history[eid]=record
            try:await self.save()
            except Exception:self.history=old;raise
            await self.recompute(now);return True
    async def mark(self,k,status):
        async with self.lock:
            if not self.available: return
            now=dt_util.now(); today=now.date().isoformat(); eid=f'{k}:{today}'
            # Never operate on a future occurrence. A missed earlier occurrence can be confirmed.
            row=next((x for x in self.data['upcoming'] if x['type']==k and x['days']<=0),None)
            if status=='undo':
                candidates=[(key,v) for key,v in self.history.items() if key.startswith(k+':') and v['date']<=today]
                if not candidates: return
                eid,old=max(candidates,key=lambda x:x[1]['date']); self.history[eid]={'status':'pending_override','date':old['date'],'at':now.isoformat()}
            else:
                if status=='confirmed' and self.options.get('modes',{}).get(k,self.options.get('mode','either'))=='time':return
                if row: eid=row['id']
                elif eid not in self.history: return
                if self.history.get(eid,{}).get('status')=='confirmed' and status=='confirmed': return
                from .sources import history_record
                self.history[eid]=history_record(self.history,eid,status,now)
            await self.save(); await self.recompute(now)
    def known(self): return {r['type'] for r in self.data['rows']}
    def row(self,k): return next((r for r in self.data['rows'] if r['type']==k),None)
