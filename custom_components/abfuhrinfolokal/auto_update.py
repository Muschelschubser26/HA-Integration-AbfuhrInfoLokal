"""Opt-in daily calendar checks. Never replace an unrelated active source."""
from copy import deepcopy
from datetime import date,time
from urllib.parse import urlsplit,urlunsplit,unquote_plus
from .engine import classify,norm,match
from .sources import combine,commit_source,future,importable,migrate,project
from .settings import warning_settings


def next_year_url(url):
    """Change exactly one recognised year parameter; preserve other bytes."""
    u=urlsplit(url); parts=u.query.split('&'); hits=[]
    for i,part in enumerate(parts):
        key,sep,value=part.partition('=')
        if sep and unquote_plus(key).casefold() in ('year','jahr','calendar_year','calendaryear','kalenderjahr') and value.isascii() and len(value)==4 and value.isdigit() and 2000<=int(value)<2099:
            hits.append((i,key,int(value)))
    if len(hits)!=1:return None
    i,key,year=hits[0];parts[i]=f'{key}={year+1}'
    return urlunsplit((u.scheme,u.netloc,u.path,'&'.join(parts),u.fragment))


def year_of_url(url):
    candidate=next_year_url(url)
    if not candidate:return None
    old=urlsplit(url).query.split('&');new=urlsplit(candidate).query.split('&')
    return next(int(a.partition('=')[2]) for a,b in zip(old,new) if a!=b)


def new_events(events,opts,existing,today):
    """Use explicit known title mappings only for unattended import."""
    fresh=future(events,today); mapping=opts.get('mappings',{});rules=opts.get('rules',[])
    # Detection is useful for notification; new titles need the normal mapping wizard.
    candidates=importable(fresh,opts)
    _,counts=combine(existing,candidates,opts,True)
    unknown=any(norm(e['title']) not in mapping and not any(match(r['pattern'],e.get(r.get('field','title'),''),r.get('exact',False)) for r in rules) for e in fresh)
    unknown_new=any(norm(e['title']) not in mapping and not any(x['date']==e['date'] and norm(x['title'])==norm(e['title']) for x in existing) for e in fresh)
    return candidates,counts['new'] or int(unknown and unknown_new),unknown


def same_calendar(a,b):
    if not a or not b:return False
    if a==b:return True
    ay,by=year_of_url(a),year_of_url(b)
    if ay is None or by is None:return False
    # Compare scheme, path, all other parameters, and the year key, not unrelated numerical values.
    def normalized(u):
        a=urlsplit(u);n=urlsplit(next_year_url(u));return (a.scheme,a.netloc,a.path,tuple(x if x==y else x.partition('=')[0]+'=<year>' for x,y in zip(a.query.split('&'),n.query.split('&'))),a.fragment)
    return normalized(a)==normalized(b)

def check_cycle(today,last,state,years=()):
    """Resolve the calendar year of the check cycle for runtime and settings UI."""
    cycle=state.get('cycle')
    if cycle is None:
        cycle=int(last[:4]) if last else (max(years) if years else today.year-(today.month==1))
    elif state.get('stopped') and today.year>cycle+1:
        cycle=today.year-1 if today.month==1 else today.year
    return cycle

def schedule(now,last,settings,state,count,threshold=4,years=()):
    if not settings.get('enabled',False):return None,None
    if count>=threshold:return 'reset',None
    today=now.date();cycle=check_cycle(today,last,state,years)
    if state.get('stopped') and state.get('cycle')==cycle:return None,cycle
    if today>=date(cycle+1,1,int(settings.get('end_days',7))):return 'stop',cycle
    if state.get('checked')==today.isoformat() or now.time()<time.fromisoformat(settings.get('time','08:00:00')):return None,cycle
    return 'check',cycle


async def check(runtime,now):
    """Called in the existing update lock, with durable per-day attempt state."""
    opts=runtime.options; cfg=opts.get('auto_update',{}); state=runtime.auto_check
    if not cfg.get('enabled',False):return
    favorites=opts.get('url_favorites',{});today=now.date();amount,unit,_=warning_settings(opts);threshold=amount if unit=='count' else 4
    years=[y for f in favorites.values() if (y:=year_of_url(f['url']))]
    action,cycle=schedule(now,runtime.data.get('last'),cfg,state,sum(1 for e in runtime.data.get('upcoming',[]) if e['days']>=0),threshold,years)
    if action=='reset':
        if state:state.clear();await runtime.save()
        return
    if not action:return
    state.update(cycle=cycle,checked=today.isoformat(),stopped=action=='stop');await runtime.save()
    de=not getattr(runtime.hass.config,'language',None) or runtime.hass.config.language.startswith('de'); lines=[]
    if action=='stop':lines.append('Automatische Kalenderprüfung beendet. Bitte Kalender manuell prüfen.' if de else 'Automatic calendar check stopped. Please check the calendar manually.')
    else:
        from .source import download,parse_raw
        current=migrate(opts); proposed=deepcopy(favorites); matches=[]
        url_source=project(current,'url');url_location=url_source.get('location')
        # A match for the active URL is safe to import; other favourites may be other addresses.
        async def inspect(key,url,rolled):
            favorite=favorites[key]; original=favorite['url']; active=bool(url_location and same_calendar(url_location,original))
            try:
                raw=await download(runtime.hass,url)
                events,members=await parse_raw(runtime.hass,raw,{'member':url_source.get('member') if active and not rolled and url==url_location else None})
                if members:raise ValueError('Multiple calendars')
                existing=url_source.get('snapshot',[]) if active else []
                candidates,n,unknown=new_events(events,url_source if active else opts,existing,today)
                if not active:
                    # No comparison against a different address: only dates beyond active calendar.
                    n=sum(e['date']>(runtime.data.get('last') or today.isoformat()) for e in events if norm(e['title']) not in opts.get('mappings',{}) or opts['mappings'][norm(e['title'])] is not None)
                if n:
                    matches.append((key,url,active,candidates,unknown));return True
                return False
            except Exception:
                lines.append(f'{favorite["name"]}: '+('Kalender nicht verfügbar oder mehrdeutig.' if de else 'Calendar unavailable or ambiguous.'));return False
        for key,f in favorites.items():await inspect(key,f['url'],False)
        if not matches:
            for key,f in favorites.items():
                url=next_year_url(f['url'])
                if url:await inspect(key,url,True)
        imported=False
        for key,url,active,events,unknown in matches:
            proposed[key]['url']=url
            lines.append(f'{favorites[key]["name"]}: '+('Neue Termine gefunden.' if de else 'New dates found.'))
            if cfg.get('auto_import') and active and not unknown and not imported:
                target=project(current,'url');target['snapshot'],_=combine(target.get('snapshot',[]),events,target,True);target['location']=url
                if url!=url_location:target.pop('member',None)
                current=commit_source(target,'url',opts['source']);imported=True
            else:lines.append('Manueller Import erforderlich.' if de else 'Manual import required.')
        if not matches:lines.append('Keine neuen Kalendertermine gefunden.' if de else 'No new calendar dates found.')
        if proposed!=favorites or imported:
            # Never overwrite concurrent UI edits. Back up before changing any entry data.
            if (dict(runtime.entry.data)|dict(runtime.entry.options))==opts:
                from .local_storage import Backup
                from .const import DOMAIN
                h=runtime.hass;backup=Backup(h.config.path(DOMAIN,'backups',runtime.entry.entry_id,'before_auto_update.json'),h.config.path(DOMAIN,'images'),h.config.path(DOMAIN,'calendars'))
                try:
                    await h.async_add_executor_job(backup.write,{'options':deepcopy(opts),'history':runtime.history,'sent':runtime.sent,'warnings':runtime.warnings,'auto_check':state,'calendar_cache':runtime.calendar_cache,'date':now.isoformat()})
                    if (dict(runtime.entry.data)|dict(runtime.entry.options))!=opts:raise ValueError('Concurrent configuration change')
                    current['url_favorites']=proposed;h.config_entries.async_update_entry(runtime.entry,options=current)
                    if imported:lines.append('Kalender automatisch importiert.' if de else 'Calendar imported automatically.')
                except Exception:lines.append('Speichern fehlgeschlagen; bisherige Daten bleiben erhalten.' if de else 'Save failed; existing data retained.')
            else:lines.append('Konfiguration geändert; Import nicht ausgeführt.' if de else 'Configuration changed; import not performed.')
    selected=cfg.get('channels',['persistent'] if cfg.get('notify',True) else [])
    for channel,target in runtime._delivery_targets(selected,cfg):
        try:await runtime._deliver(channel,target,'AbfuhrInfoLokal','\n'.join(lines),f'abfuhrinfolokal_{runtime.entry.entry_id}_auto_check',{'event_kind':'calendar_check','result':'\n'.join(lines)})
        except Exception as exc:runtime._delivery_warning('auto_check',exc)
