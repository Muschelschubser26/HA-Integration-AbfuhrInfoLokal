"""Independent periodic calendar discovery and safe import; never switch districts."""
from .data_paths import data_path
from copy import deepcopy
from datetime import date,time
from .engine import classify,norm,match
from .sources import calendar_display_name, combine,commit_source,future,importable,migrate,project,active_id,source_kind,find_source,source_labels,shared_mappings
from .calendar_discovery import next_year_url,year_of_url,same_calendar,discover

def url_update_modes(options):
    """Return scoped URL update status for all configured sources in one pass.

    0 disabled, 1 check, 2 check/import, -1 enabled without a suitable URL.
    Only an imported URL in the same explicitly assigned area can establish
    equivalence; unrelated or unassigned favourites cannot. This is a
    configuration status, not a network-health or discovery-success indicator.
    """
    from .source_switch import validate_groups
    cfg = options.get('auto_update', {})
    sources = options.get('sources')
    if sources is None:
        sources = migrate(options)['sources']
    global_enabled=cfg.get('enabled',False)
    enabled = 2 if cfg.get('auto_import', False) else 1
    modes = dict.fromkeys(sources, -1 if global_enabled else 0)
    url_ids=set()
    for key, src in sources.items():
        if source_kind(key, src) != 'url':continue
        from .source import validate_url
        try:validate_url(src.get('location') or '')
        except (ValueError,TypeError,AttributeError):continue
        url_ids.add(key)
        if global_enabled:modes[key]=enabled
    try:groups=validate_groups(options.get('source_switch',{}).get('groups',[]),sources)
    except (ValueError,TypeError):groups=[]
    for group in groups:
        group_enabled=group.get('url_auto',global_enabled)
        mode=(enabled if url_ids.intersection(group['sources']) else -1) if group_enabled else 0
        for key in group['sources']:modes[key]=mode
    return modes


def url_checks_enabled(options):
    if options.get('auto_update',{}).get('enabled'):return True
    return any(mode in (1,2) for mode in url_update_modes(options).values())

def url_update_mode(options, source_id):
    if source_id == '__manual__':
        return None
    default = -1 if options.get('auto_update', {}).get('enabled', False) else 0
    return url_update_modes(options).get(source_id, default)


def new_events(events,opts,existing,today):
    """Use explicit known title mappings only for unattended import."""
    fresh=future(events,today); mapping=opts.get('mappings',{});rules=opts.get('rules',[])
    # Detection is useful for notification; new titles need the normal mapping wizard.
    candidates=importable(fresh,opts)
    _,counts=combine(existing,candidates,opts,True)
    unknown=any(norm(e['title']) not in mapping and not any(match(r['pattern'],e.get(r.get('field','title'),''),r.get('exact',False)) for r in rules) for e in fresh)
    unknown_new=any(norm(e['title']) not in mapping and not any(x['date']==e['date'] and norm(x['title'])==norm(e['title']) for x in existing) for e in fresh)
    return candidates,counts['new'] or int(unknown and unknown_new),unknown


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
    """Independent periodic discovery; deliver only newly discovered/imported occurrences."""
    from .schedule_rules import auto_settings,check_due
    from .calendar_discovery import same_member
    from .url_analysis import CONSENT, EVENTS, recognition, set_consent
    from hashlib import sha256
    import json
    opts=runtime.options; cfg=auto_settings(opts.get('auto_update',{}));state=runtime.auto_check
    global_enabled=cfg['enabled']
    if not url_checks_enabled(opts):return
    cfg={**cfg,'enabled':True}
    if state.get('pending_notifications'):await deliver_pending(runtime,now)
    if not check_due(now,cfg,state.get('last_check')):return
    current=migrate(opts);modes=url_update_modes(current);labels=source_labels(current,getattr(runtime.hass.config,'language','de') or 'de',lambda loc:calendar_display_name(runtime.hass,loc));favorites=deepcopy(opts.get('url_favorites',{}))
    targets={}
    for key,favorite in favorites.items():
        if favorite.get('auto_import_blocked'):continue
        if not any(same_calendar(favorite['url'],f['url']) and same_member(favorite.get('member'),f.get('member')) for f in targets.values()):targets[key]=favorite
    for sid,src in current['sources'].items():
        if source_kind(sid,src)!='url' or not src.get('location'):continue
        if not any(same_calendar(src['location'],f['url']) and same_member(f.get('member'),src.get('member')) for f in targets.values()):
            targets['__active__' if sid=='url' else sid]={'name':labels.get(sid,'ICS'),'url':src['location'],'member':src.get('member'),'discovery_url':src.get('discovery_url')}
    state['last_check']=now.isoformat();await runtime.save()
    de=not getattr(runtime.hass.config,'language',None) or runtime.hass.config.language.startswith('de');today=now.date();seen=state.setdefault('announced',{});messages=[];changed=False
    for key,favorite in targets.items():
        original=favorite['url'];sid=find_source(current,'url',original,favorite.get('member'));active=sid is not None
        if (active and modes.get(sid) not in (1,2)) or (not active and not global_enabled):continue
        source=project(current,sid) if active else {**current,'mappings':shared_mappings(current),'member':favorite.get('member')}
        root=favorite.get('discovery_url') or original
        found=await discover(runtime.hass,root)
        if root!=original and not any(same_calendar(c['url'],original) and same_member(favorite.get('member'),c['member']) for c in found):found+=await discover(runtime.hass,original)
        eligible=[c for c in found if same_calendar(original,c['url']) and same_member(source.get('member') if active else favorite.get('member'),c['member'])]
        # Never choose an unselected district or a different ZIP member.
        existing=source.get('snapshot',[]) if active else []
        # For a favourite with no imported snapshot, the initially selected calendar is already known.
        if not active and key not in seen:
            existing=[e for c in eligible if c['url']==original for e in c['events']]
        for candidate in found:
            if candidate not in eligible and candidate['url']==original and candidate['member']==favorite.get('member'):eligible.append(candidate)
        # A portal may publish its next calendar at a completely new address. Report
        # explicitly advertised alternatives even while the old selected calendar works.
        baseline=max([year_of_url(original) or today.year]+[int(e['date'][:4]) for e in existing])
        options=[c for c in found if c not in eligible and max(c['years'],default=0)>baseline]
        if options and cfg['notify_found']:
            novel={sha256(json.dumps([key,c['url'],c['member'],c['years']]).encode()).hexdigest() for c in options}-set(seen.get(key,[]))
            novel-=set().union(*(set(x['novel']) for x in state.get('pending_notifications',[]) if x['key']==key))
            if novel:messages.append((key,(f'{favorite["name"]}: Weitere Kalender gefunden. Bitte Abfuhrgebiet manuell auswählen.' if de else f'{favorite["name"]}: Additional calendars found. Select the collection area manually.'),novel,0))
        if not eligible:continue
        approved=current.get(CONSENT,{})
        if root in approved:
            chosen=next((c for c in eligible if c['url']==original),eligible[0])
            status=recognition(root,eligible,chosen)
            # Refresh even a previously (incorrectly) positive result after a completed check.
            if status in (0,1) and approved[root]!=status:set_consent(current,root,True,status);changed=True
        if len({c['url'] for c in eligible})!=len(eligible):continue
        events=[e for c in eligible for e in c['events']]
        if not active:
            # New independent source: no mapping from another district. Only unique classifications.
            for e in future(events,today):
                types=classify(e,{},source.get('rules',[]))
                if len(types)==1:source['mappings'][norm(e['title'])]=types[0]
        candidates,n,unknown=new_events(events,source,existing,today)
        mapping=source.get('mappings',{});rules=source.get('rules',[])
        if not active and cfg['auto_import'] and not unknown and candidates:n=len(candidates)
        def identity(e):
            types=classify(e,mapping,rules);return (e['date'],types[0] if len(types)==1 else norm(e['title']))
        previous={identity(e) for e in existing};fresh=[e for e in future(events,today) if mapping.get(norm(e['title']),'__unknown__') is not None and identity(e) not in previous]
        if not n and not fresh:
            if not active and key not in seen:seen[key]=sorted({sha256(json.dumps([key,*identity(e)],ensure_ascii=False).encode()).hexdigest() for e in existing})
            continue
        newest=max(eligible,key=lambda c:max(c['years'],default=0))
        # Hash occurrences individually, so a moving date window or a later addition is not a repeated alert.
        fresh_by_fingerprint={sha256(json.dumps([key,*identity(e)],ensure_ascii=False).encode()).hexdigest():e for e in fresh}
        fingerprints=set(fresh_by_fingerprint)
        known=set(seen.get(key,[]))|{sha256(json.dumps([key,*identity(e)],ensure_ascii=False).encode()).hexdigest() for e in existing};seen[key]=sorted(known)[-20000:];novel=fingerprints-known
        novel-=set().union(*(set(x['novel']) for x in state.get('pending_notifications',[]) if x['key']==key))
        # A stable occurrence ID can establish a date/type change; a similar title alone cannot.
        changed_ids={('id',e['id']) for e in existing if e.get('id')}|{('source_uid',e['source_uid']) for e in existing if e.get('source_uid')}
        successor_years={y for c in eligible if c['url']!=original for y in c['years'] if y>baseline and year_of_url(c['url'])==y}
        years_by_kind={'year':set(),'changed':set(),'new':set()}
        for fingerprint in novel:
            event=fresh_by_fingerprint[fingerprint];year=int(event['date'][:4])
            kind='changed' if any((field,event.get(field)) in changed_ids for field in ('id','source_uid')) else 'year' if year in successor_years else 'new'
            years_by_kind[kind].add(year)
        found_text='\n'.join(calendar_found_message(favorite['name'],years,de,kind) for kind,years in years_by_kind.items() if years)
        imported_count=0
        if cfg['auto_import'] and not unknown and n:
            if not active:
                source=deepcopy(current);source.pop('discovery_url',None);source.update(source='url',location=original,member=favorite.get('member'),mappings=deepcopy(mapping),snapshot=[]);
                if favorite.get('discovery_url'):source['discovery_url']=favorite['discovery_url']
            merged,counts=combine(existing if active else [],candidates,source,True)
            if counts['new']:
                source.update(snapshot=merged,location=newest['url'],member=newest['member']);source[CONSENT]=deepcopy(current.get(CONSENT,{}));source[EVENTS]=deepcopy(current.get(EVENTS,{}));current=commit_source(source,'url',active_id(opts));changed=True;imported_count=counts['new']
        if key in favorites and newest['url']!=original and (active or not unknown):
            favorites[key]={**favorite,'url':newest['url']}
            if newest['member']:favorites[key]['member']=newest['member']
            else:favorites[key].pop('member',None)
            changed=True
        text=[]
        if novel and cfg['notify_found']:text.append(found_text)
        if imported_count and cfg['notify_imported']:
            from .i18n import collection_count
            text.append(collection_count(imported_count,'de' if de else 'en','new')+(' automatisch importiert.' if de else ' imported automatically.'))
        if novel and cfg['notify_found'] and cfg['auto_import'] and not imported_count:
            text.append(('Kein automatischer Import: Abfallarten zuordnen.' if de else 'No automatic import: assign waste types.') if unknown else ('Keine neuen importierbaren Abholtermine.' if de else 'No new importable collection dates.'))
        if text:messages.append((key,'\n'.join(text),novel,imported_count))
        elif fingerprints:seen[key]=sorted(known|fingerprints)[-20000:]
    if changed:
        from .local_storage import Backup
        from .const import DOMAIN
        h=runtime.hass;backup=Backup(data_path(h,'backups',runtime.entry.entry_id,'before_auto_update.json'),data_path(h,'images'),data_path(h,'calendars'))
        if (dict(runtime.entry.data)|dict(runtime.entry.options))!=opts:return
        try:
            await h.async_add_executor_job(backup.write,{'options':deepcopy(opts),'history':runtime.history,'sent':runtime.sent,'warnings':runtime.warnings,'auto_check':state,'source_states':getattr(runtime,'source_states',{}),'manual_history':getattr(runtime,'manual_history',{}),'manual_sent':getattr(runtime,'manual_sent',{}),'history_observed':getattr(runtime,'_extra_state',{}).get('history_observed',{}),'calendar_cache':runtime.calendar_cache,'date':now.isoformat()})
            if (dict(runtime.entry.data)|dict(runtime.entry.options))!=opts:return
            current['url_favorites']=favorites;h.config_entries.async_update_entry(runtime.entry,options=current)
        except Exception as exc:runtime._delivery_warning('auto_check_save',exc);return
    # Persist successful import/discovery announcements before delivering. Retry on later ticks.
    pending=state.setdefault('pending_notifications',[])
    selected=cfg.get('channels',['persistent'] if cfg.get('notify',True) else [])
    for key,message,novel,count in messages:
        ident=sha256(json.dumps([key,message,sorted(novel),count],ensure_ascii=False).encode()).hexdigest()
        if not any(p['id']==ident for p in pending):
            pending.append({'id':ident,'key':key,'message':message,'novel':sorted(novel),'count':count,'targets':[list(x) for x in runtime._delivery_targets(selected,cfg)],'done':[]})
    await runtime.save()
    await deliver_pending(runtime,now)

async def deliver_pending(runtime,now):
    """Deduplicate each target durably, and retry failed channels without repeating successes."""
    state=runtime.auto_check;pending=state.get('pending_notifications',[]);seen=state.setdefault('announced',{})
    for item in list(pending):
        for channel,target in item['targets']:
            delivery=[channel,target]
            if delivery in item['done']:continue
            try:
                await runtime._deliver(channel,target,'AbfuhrInfoLokal',item['message'],f'abfuhrinfolokal_{runtime.entry.entry_id}_auto_check_{item["key"]}',{'event_kind':'calendar_check','result':item['message'],'imported_count':item['count']})
                item['done'].append(delivery);await runtime.save()
            except Exception as exc:runtime._delivery_warning('auto_check',exc)
        if all(x in item['done'] for x in item['targets']):
            seen[item['key']]=sorted(set(seen.get(item['key'],[]))|set(item['novel']))[-20000:];pending.remove(item);await runtime.save()


def calendar_found_message(name, years, de, kind='new'):
    """Report confirmed discovery types and actual years without technical URL prefixes."""
    name=name.removeprefix('Kalender-URL – ').removeprefix('Calendar URL – ')
    years=sorted(set(years))
    if de:
        period=(' für das Jahr '+str(years[0])) if len(years)==1 else (' für die Jahre '+', '.join(map(str,years[:-1]))+' und '+str(years[-1])) if years else ''
        if kind=='year':return f'Für die Datenquelle {name} '+('wurde ein neuer Jahreskalender' if len(years)==1 else 'wurden neue Jahreskalender')+period+' gefunden.'
        return f'Für die Datenquelle {name} wurden '+('geänderte' if kind=='changed' else 'neue')+f' Abholtermine{period} gefunden.'
    period=(' for '+str(years[0])) if len(years)==1 else (' for '+', '.join(map(str,years[:-1]))+' and '+str(years[-1])) if years else ''
    if kind=='year':return ('A new annual calendar' if len(years)==1 else 'New annual calendars')+period+(' was' if len(years)==1 else ' were')+f' found for the data source {name}.'
    return ('Changed' if kind=='changed' else 'New')+f' collection dates{period} were found for the data source {name}.'
