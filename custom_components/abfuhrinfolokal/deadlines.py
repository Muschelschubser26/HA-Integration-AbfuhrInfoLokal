"""Pure local-time planning helpers. No I/O, no periodic background jobs."""
from datetime import datetime,time,timedelta
from calendar import monthrange
from .schedule_rules import warning_schedule
from .settings import reminders,reminder_applies,warning_settings,warning_due

def local_stamp(day,value,tz):
    """Use local civil time, not 24h elapsed time; first fold at fall-back.

    A nonexistent spring-forward cutoff normalizes to the first real minute
    at or after the configured wall time. Notification delivery still checks
    its exact configured minute and therefore does not catch up skipped times.
    """
    wall=datetime.combine(day,value)
    if tz is None:return wall.timestamp()
    for _ in range(181):
        aware=wall.replace(tzinfo=tz,fold=0)
        if datetime.fromtimestamp(aware.timestamp(),tz).replace(tzinfo=None)==wall:
            return aware.timestamp()
        wall=wall.replace(second=0,microsecond=0)+timedelta(minutes=1)
    return datetime.combine(day,value,tzinfo=tz).timestamp()

def notification_times(day,o,events,history,area,available,*,regular_events=(),warnings=None,now=None):
    """Only plan reminder times for occurrences with the matching lead date."""
    from .engine import classify
    times=set()
    if available and o.get('warning_enabled',True):
        from .engine import model
        from datetime import date
        cfg=warning_schedule(o);amount,unit,repeat=warning_settings(o)
        if ((repeat!='weekly' or day.weekday()==cfg['warning_weekday']) and
            (repeat!='monthly' or day.day==min(cfg['warning_monthday'],monthrange(day.year,day.month)[1]))):
            regular,_=model(regular_events,now,o,history,allow_assume=False)
            dates={};scope=o.get('warning_scope','all')
            if scope in ('all','both'):dates['all']=regular['last']
            if scope in ('per_type','both'):
                dates.update({r['type']:None for r in regular['rows'] if not r.get('unmapped')})
                for e in regular_events:
                    for k in classify(e,o.get('mappings',{}),o.get('rules',[])):
                        if dates.get(k) is None or dates[k]<e['date']:dates[k]=e['date']
            for k,last in dates.items():
                previous=(warnings or {}).get(k,{}).get('sent')
                if previous and (repeat=='once' or previous>=day.isoformat()):continue
                due=(sum(1 for e in regular['upcoming'] if e['days']>=0 and (k=='all' or e['type']==k))<=amount if unit=='count' else warning_due(day,date.fromisoformat(last) if last else None,amount,unit))
                if due:times.add(time.fromisoformat(cfg['warning_time']));break
    rules=[r for r in reminders(o) if r['enabled']]
    manual=o.get('manual_collections',{})
    for e in events:
        if not available and not e.get('manual_id'):continue
        types=classify(e,o.get('mappings',{}),o.get('rules',[]))
        if len(types)!=1:continue
        kind=types[0];record=history.get(f'{kind}:{e["date"]}',{})
        when=record.get('replacement_date',e['date'])
        days=(datetime.fromisoformat(when).date()-day).days
        manual_id=e.get('manual_id');spec=manual.get(manual_id,{})
        if spec.get('reminder_enabled') and days==spec['lead'] and record.get('status') not in ('confirmed','assumed','closed'):
            times.add(time.fromisoformat(spec['time']))
        for r in rules:
            original_days=(datetime.fromisoformat(e['date']).date()-day).days
            if (days!=r['lead'] and (r['suppress_confirmed'] or original_days!=r['lead'])) or ('all' not in r['types'] and kind not in r['types']):continue
            if not reminder_applies(r,area,bool(manual_id) and not spec.get('area_id')):continue
            if r['suppress_confirmed'] and record.get('status') in ('confirmed','assumed','closed'):continue
            times.add(time.fromisoformat(r['time']))
    return times
