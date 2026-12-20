"""Remove one imported source and rebuild the shared calendar from survivors."""
from copy import copy, deepcopy
from hashlib import sha256
from pathlib import Path
import re

from .backup_guard import coordinated
from .calendar_discovery import same_calendar, same_member
from .data_paths import data_path
from .engine import classify, model
from .i18n import language
from .local_storage import atomic_write
from .schedule_rules import combined_events
from .sources import active_id, active_ids, source_kind, project, select_active
from .source_switch import validate_groups
from .url_analysis import CONSENT, EVENTS


def deletable(options, key):
    if not isinstance(key, str):
        return False
    src = options.get('sources', {}).get(key)
    return bool(src and src.get('location') and source_kind(key,src) in ('file','url')
                and key.split('_',1)[0] != 'calendar'
                and not (source_kind(key,src)=='url' and src['location'].startswith('calendar.')))


def remove_options(options, key):
    if not deletable(options,key):
        raise ValueError('Protected or missing calendar')
    target = deepcopy(options)
    sources = target['sources']
    groups = target.get('source_switch',{}).get('groups',[])
    validate_groups(groups,sources)
    selected = active_ids(options)
    removed = sources.pop(key)
    target.get('source_display_names',{}).pop(key,None)
    for group in list(groups):
        if key not in group['sources']:
            continue
        group['sources'].remove(key)
        if group['sources']:
            if group['active']==key:
                group['active']=group['sources'][0]
                selected=[group['active'] if sid==key else sid for sid in selected]
            continue
        groups.remove(group)
        gid='area:'+group['id']
        target.get('area_warnings',{}).pop(gid,None)
        for entry in target.get('manual_collections',{}).values():
            if entry.get('area_id')==group['id']:
                entry.pop('area_id')
        for rule in target.get('reminders',[]):
            if gid in rule.get('area_ids',[]):
                rule['area_ids'].remove(gid)
                if not rule['area_ids']:
                    rule['enabled']=False
    selected=[sid for sid in selected if sid!=key]
    validate_groups(groups,sources)
    if source_kind(key,removed)=='url':
        for address in (removed['location'],removed.get('discovery_url')):
            if address and not any(address in (s.get('location'),s.get('discovery_url')) for s in sources.values()):
                for field in (CONSENT,EVENTS):
                    target.get(field,{}).pop(address,None)
        # A saved favourite is independent. Prevent automatic recreation.
        for fav in target.get('url_favorites',{}).values():
            if same_calendar(fav['url'],removed['location']) and same_member(fav.get('member'),removed.get('member')):
                fav['auto_import_blocked']=True
    if selected:
        return select_active(target,selected)
    # Never activate an unrelated, previously inactive calendar.
    target.pop('discovery_url',None)
    target.update(source='file',location='',member=None,snapshot=[],mappings={},
                  active_source_id='__empty__',active_source_ids=[])
    if not sources:
        # The next first import may again become active by default.
        target.pop('active_source_ids')
    return target


def occurrence_ids(options,key,cache):
    src=project(options,key)
    events=cache.get(src['location'],[]) if src['source']=='calendar' else src['snapshot']
    return {kind+':'+event['date'] for event in events
            for kind in classify(event,src['mappings'],src.get('rules',[]))}


def prune(record, excluded):
    for eid in excluded:
        record.get('history',{}).pop(eid,None)
    record['sent']={k:v for k,v in record.get('sent',{}).items()
                    if not any(k.startswith(eid+':') for eid in excluded)}
    record['warnings']={}


def rebuild(rt, options, key, now):
    """Prepare a separate runtime so failed writes cannot leak partial results."""
    new=copy(rt)
    for field in ('source_states','manual_history','manual_sent','calendar_cache',
                  'auto_check','_extra_state','passive_available'):
        setattr(new,field,deepcopy(getattr(rt,field,{})))
    new.options=remove_options(options,key)
    new._area_ledgers={}
    new.passive_available.pop(key,None)
    new.source_models={}
    old=active_id(options)
    states=new.source_states
    states[old]=dict(history=deepcopy(rt.history),sent=deepcopy(rt.sent),warnings=deepcopy(rt.warnings))
    observed=new._extra_state.get('history_observed',{})
    observed.pop(key,None)
    removed=options['sources'][key]
    location=removed['location']
    if not any(s.get('location')==location for s in new.options['sources'].values()):
        new.calendar_cache.pop(location,None)
    excluded=occurrence_ids(options,key,new.calendar_cache)
    manual={v['type']+':'+v['date'] for v in options.get('manual_collections',{}).values()}
    for group in options.get('source_switch',{}).get('groups',[]):
        if key not in group['sources']:
            continue
        gid='area:'+group['id']
        survivors=[sid for sid in group['sources'] if sid!=key]
        for sid in survivors:
            excluded-=occurrence_ids(options,sid,new.calendar_cache)
        excluded-=manual
        if not survivors:
            record=states.pop(gid,states.get(key,{}))
            observed.pop(gid,None)
            for eid,value in record.get('history',{}).items():
                if eid in manual:
                    new.manual_history[eid]=value
        else:
            for eid in excluded:
                observed.get(gid,{}).pop(eid,None)
            record=states.setdefault(gid,deepcopy(states.get(group['active'],{})))
            record['member_ids']=sorted(survivors)
            prune(record,excluded)
            for sid in survivors:
                if sid in states:
                    prune(states[sid],excluded)
        new.auto_check.get('source_switch_unavailable',{}).pop(group['id'],None)
    states.pop(key,None)
    for scope,record in list(states.items()):
        if key in record.get('member_ids',[]):
            record['member_ids'].remove(key)
            if not record['member_ids']:
                states.pop(scope)
                observed.pop(scope,None)
            else:
                prune(record,excluded-manual)
    keys={key}
    if key=='url':
        keys.add('__active__')
    keys.update(k for k,v in new.options.get('url_favorites',{}).items() if v.get('auto_import_blocked'))
    for k in keys:
        new.auto_check.get('announced',{}).pop(k,None)
    if 'pending_notifications' in new.auto_check:
        new.auto_check['pending_notifications']=[v for v in new.auto_check['pending_notifications'] if v.get('key') not in keys]
    current=active_id(new.options)
    state=states.get(current,{})
    new.history={**state.get('history',{}),**new.manual_history}
    new.sent={**state.get('sent',{}),**new.manual_sent}
    new.warnings=state.get('warnings',{})
    live=new.options['source']=='calendar'
    new.events=new.calendar_cache.get(new.options['location'],[]) if live else new.options['snapshot']
    new.available=not live or (rt.available if current==old else new.passive_available.get(current,False))
    new.sync_area_state()
    target,events,_,_,_,_=new.source_context(current)
    new.data,_=model(combined_events(events,target),now,target,new.history,language(rt.hass),allow_assume=False)
    new.build_source_models(now)
    new.merge_active_models()
    return new


@coordinated
def remove_upload(folder, location):
    path=Path(location)
    if path.parent!=Path(folder) or not re.fullmatch(r'[0-9a-f]{64}\.(ics|zip)',path.name):
        return None
    if any(p.is_symlink() for p in (path,*path.parents)):
        raise ValueError('Unsafe calendar path')
    if not path.exists():
        return None
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=path.stem:
        raise ValueError('Calendar changed')
    path.unlink()
    return raw


async def commit(flow,rt,options,key,now):
    new=rebuild(rt,options,key,now)
    hass=flow.hass
    manager=hass.config_entries
    entry=flow.config_entry
    src=options['sources'][key]
    path=src['location']
    shared=any(v.get('location')==path for v in new.options['sources'].values())
    if not shared and hasattr(manager,'async_entries'):
        from .const import DOMAIN
        for other in manager.async_entries(DOMAIN):
            if other.entry_id==entry.entry_id:
                continue
            data=dict(other.data)|dict(other.options)
            if data.get('location')==path or any(v.get('location')==path for v in data.get('sources',{}).values()):
                shared=True
                break
    initial_data=deepcopy(dict(entry.data))
    await flow._backup('before_delete',options)
    raw=None
    try:
        await new.save()
        if source_kind(key,src)=='file' and not shared:
            raw=await hass.async_add_executor_job(remove_upload,data_path(hass,'calendars'),path)
        if dict(entry.options)!=flow.delete_entry_snapshot or dict(entry.data)!=initial_data:
            raise ValueError('Options changed during deletion')
        manager.async_update_entry(entry,data={},options=deepcopy(new.options))
    except BaseException:
        try:
            if raw is not None:
                await hass.async_add_executor_job(atomic_write,Path(path),raw)
        finally:
            await rt.save()
        raise
    for field in ('options','events','history','sent','warnings','calendar_cache','auto_check',
                  'source_states','manual_history','manual_sent','_extra_state','passive_available',
                  '_area_ledgers','source_models','available','data'):
        setattr(rt,field,getattr(new,field))
    flow.opts=deepcopy(new.options)
    for callback in list(rt.callbacks):
        try:callback()
        except Exception:continue  # HA will also reload the config entry.
