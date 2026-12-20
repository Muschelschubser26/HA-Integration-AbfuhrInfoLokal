"""Validated scheduling and manual collection settings; no network or HA dependencies."""
from datetime import date, datetime, time, timedelta
from calendar import monthrange
import re

POSITIONS=('left','after_left','after_middle','after_right')
SIZES=('small','standard','large')
INTERVALS=(1,3,6,12,24,48,168)

def integer(value,lo,hi):
    if isinstance(value,float) and value.is_integer():value=int(value)
    if isinstance(value,bool) or not re.fullmatch(r'\d+',str(value)):raise ValueError('Invalid integer')
    n=int(value)
    if not lo<=n<=hi:raise ValueError('Integer out of range')
    return n

def clock(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{2}:\d{2}(:\d{2})?',value):raise ValueError('Invalid time')
    return time.fromisoformat(value).isoformat()

def month_day(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{2}-\d{2}',value):raise ValueError('Invalid month/day')
    # Store leap day, resolve to February 28 in non-leap years at runtime.
    return date.fromisoformat('2000-'+value).strftime('%m-%d')

def auto_settings(raw):
    cfg={**raw}
    for key,default in [('enabled',False),('auto_import',False),('seasonal',True),('notify_found',True),('notify_imported',True)]:
        value=cfg.get(key,default)
        if not isinstance(value,bool):raise ValueError('Invalid checkbox')
        cfg[key]=value
    for key,default in [('interval',24),('season_interval',6)]:
        cfg[key]=integer(cfg.get(key,default),1,168)
        if cfg[key] not in INTERVALS:raise ValueError('Invalid interval')
    cfg['season_start']=month_day(cfg.get('season_start','12-15'));cfg['season_end']=month_day(cfg.get('season_end','01-31'))
    if cfg['seasonal'] and cfg['season_interval']>cfg['interval']:raise ValueError('Seasonal interval must not be longer')
    return cfg

def next_check_stamp(now,cfg,last):
    """Absolute next URL deadline, using the current seasonal policy."""
    c=auto_settings(cfg)
    today=now.strftime('%m-%d');a,b=c['season_start'],c['season_end']
    if monthrange(now.year,2)[1]==28:a,b=('02-28' if x=='02-29' else x for x in (a,b))
    season=a<=today<=b if a<=b else today>=a or today<=b
    hours=c['season_interval'] if c['seasonal'] and season else c['interval']
    if not last:return now.timestamp()
    try:old=datetime.fromisoformat(last)
    except (ValueError,TypeError):return now.timestamp()
    if (old.tzinfo is None)!=(now.tzinfo is None):old=old.replace(tzinfo=now.tzinfo)
    return old.timestamp()+hours*3600

def check_due(now,cfg,last):
    return auto_settings(cfg)['enabled'] and now.timestamp()>=next_check_stamp(now,cfg,last)

def warning_schedule(o):
    return {'warning_time':clock(o.get('warning_time','09:00:00')),'warning_weekday':integer(o.get('warning_weekday',0),0,6),'warning_monthday':integer(o.get('warning_monthday',1),1,31)}

def scheduled_minute(now, value):
    """Never catch up a missed notification outside its configured local minute."""
    target=time.fromisoformat(clock(value))
    return (now.hour,now.minute)==(target.hour,target.minute) and now.second>=target.second


def warning_repeat_due(now,previous,repeat,o):
    cfg=warning_schedule(o); today=now.date()
    if not scheduled_minute(now,cfg['warning_time']):return False
    if repeat=='weekly' and today.weekday()!=cfg['warning_weekday']:return False
    if repeat=='monthly' and today.day!=min(cfg['warning_monthday'],monthrange(today.year,today.month)[1]):return False
    if previous is None:return True
    if repeat=='once':return False
    return date.fromisoformat(previous)<today

def manual_values(value,names,today):
    kind=value.get('type');day=value.get('date');note=value.get('note','');text=value.get('reminder_text','');enabled=value.get('reminder_enabled',False)
    if kind not in names:raise ValueError('Invalid type')
    if not isinstance(day,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day) or date.fromisoformat(day)<today:raise ValueError('Invalid date')
    if not isinstance(note,str) or len(note)>500 or not isinstance(text,str) or len(text)>500 or not isinstance(enabled,bool):raise ValueError('Invalid input')
    return dict(type=kind,date=day,cutoff=clock(value.get('cutoff','12:00:00')),note=note.strip(),reminder_enabled=enabled,lead=integer(value.get('lead',1),0,365),time=clock(value.get('time','18:00:00')),reminder_text=text.strip())

def manual_events(o):
    return [dict(id='manual:'+k,date=v['date'],title=v['type'],manual_type=v['type'],manual_id=k,cutoff=v['cutoff'],description=v.get('note','')) for k,v in o.get('manual_collections',{}).items()]

def combined_events(events,o):
    # Manual entries take precedence over a duplicate date/type, without modifying the source.
    from .engine import classify
    extra=manual_events(o);keys={(e['date'],e['manual_type']) for e in extra}
    return [e for e in events if not any((e['date'],k) in keys for k in classify(e,o.get('mappings',{}),o.get('rules',[])))]+extra
