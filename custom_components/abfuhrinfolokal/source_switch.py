"""Switch only from a successfully read empty source to a verified alternative."""
from copy import deepcopy
from .sources import calendar_display_name, migrate, project, active_id, active_ids, select_active, source_labels
from .engine import model, classify, norm
from .i18n import language
from .local_storage import Backup
from .const import DOMAIN
from .data_paths import data_path

def switch_settings(options):
    """Single default and persisted state shared by dialogs and runtime."""
    return {"enabled": False, **options.get("source_switch", {})}


def update_switch(options, changes):
    """Preserve group and notification settings when editing activation alone."""
    options["source_switch"] = {**switch_settings(options), **changes}
    return options["source_switch"]


def validate_groups(raw, sources):
    """Explicit, disjoint allowlists. Missing and overlapping groups fail closed."""
    import json
    if isinstance(raw,str):raw=json.loads(raw)
    if not isinstance(raw,list) or len(raw)>100:raise ValueError("Invalid groups")
    result=[];used=set();ids=set()
    for group in raw:
        if not isinstance(group,dict):raise ValueError("Invalid group")
        name=group.get("name", "");members=group.get("sources",[]);active=group.get("active");gid=group.get("id")
        if not isinstance(name,str) or not name.strip() or len(name)>100 or not isinstance(gid,str) or not gid or gid in ids:raise ValueError("Invalid group name")
        if not isinstance(members,list) or not members or not all(isinstance(x,str) and x in sources and sources[x].get("location") for x in members) or len(members)!=len(set(members)) or used.intersection(members) or active not in members:raise ValueError("Invalid group members")
        extra={k:group[k] for k in ('url_auto','include_manual') if k in group}
        if any(type(v) is not bool for v in extra.values()):raise ValueError('Invalid area options')
        ids.add(gid);used.update(members);result.append(dict(id=gid,name=name.strip(),sources=members,active=active,**extra))
    return result

def permitted_sources(options, active):
    """Never infer equivalence from provider, type, label or remaining dates."""
    try:groups=validate_groups(options.get("source_switch",{}).get("groups",[]),migrate(options)["sources"])
    except (ValueError,TypeError):return set()
    return next((set(g["sources"])-{active} for g in groups if active in g["sources"]),set())

async def reserve_warnings(rt, cfg, missing, evaluated):
    """One notification per exhausted area and source until recovery; persist the state."""
    stored=rt.auto_check.setdefault('source_switch_unavailable',{})
    de=language(rt.hass)=='de';changed=False
    for gid,old in list(stored.items()):
        if gid in evaluated and missing.get(gid,('', ''))[0]!=old:
            try:
                await rt.hass.services.async_call('persistent_notification','dismiss',{'notification_id':f'{DOMAIN}_{rt.entry.entry_id}_no_reserve_{gid}'},blocking=True)
                stored.pop(gid);changed=True
            except Exception as exc:rt._delivery_warning('source_switch_unavailable',exc)
    for gid,(sid,area) in missing.items():
        if stored.get(gid)==sid:continue
        message=(f'{area}: Keine freigegebene Ersatzdatenquelle mit offenen Abholterminen verfügbar.' if de else f'{area}: No permitted replacement source with pending collections is available.')
        try:
            for channel,target in rt._delivery_targets(cfg.get('channels',['persistent']),cfg):
                await rt._deliver(channel,target,'AbfuhrInfoLokal',message,f'{DOMAIN}_{rt.entry.entry_id}_no_reserve_{gid}',{'event_kind':'source_switch_unavailable','source_id':sid,'area_id':gid})
            stored[gid]=sid;changed=True
        except Exception as exc:rt._delivery_warning('source_switch_unavailable',exc)
    if changed:await rt.save()

def read_source(rt, o, key, now, completed=None):
    """Use exactly the same verified data and history for status and switching."""
    global_id=active_id(o);h=rt.hass
    target=project(o,key);target['enabled']=[]
    _,events,history,_,_,available=rt.physical_context(key)
    if not available:return None
    # Only transfer completed occurrences which actually exist in the candidate.
    # Keep histories isolated between areas and never transfer manual entries.
    matching = {f"{types[0]}:{e['date']}" for e in events if not e.get('manual_id')
                for types in [classify(e,target.get('mappings',{}),target.get('rules',[]))] if len(types)==1}
    overlap = {k:v for k,v in (completed or {}).items() if k in matching and
               history.get(k,{}).get('status') not in ('confirmed','assumed','closed')}
    data,updated=model(events,now,target,{**history,**overlap},language(h),allow_assume=True)
    # Do not switch away from a source whose future titles need assignment.
    if any(e['date']>=now.date().isoformat() and len(classify(e,target.get('mappings',{}),target.get('rules',[])))!=1 and norm(e['title']) not in target.get('mappings',{}) for e in events):return None
    closed={k:v for k,v in updated.items() if k in matching and v.get('status') in ('confirmed','assumed','closed')}
    return data,closed,overlap


def candidate_options(rt, o, group, now, current, *, forecast=False):
    """Return ranked usable reserves. Forecast excludes dates consumed by the old source.

    This is based on currently verified data, never on a URL's configuration alone.
    The actual switch always rechecks the same sources at execution time.
    """
    old=group['active']
    pending_current=[e for e in current[0]['upcoming'] if e['days']>=0 and not e.get('manual_id')]
    horizon=max((e['date'] for e in pending_current),default='') if forecast else ''
    completed=dict(current[1])
    if forecast:
        # Forecast consumption of the existing schedule, not a persisted confirmation.
        completed.update({e['id']:{'status':'closed','date':e['date']} for e in pending_current})
    candidates=[]
    for key in group['sources']:
        if key==old:continue
        try:data=read_source(rt,o,key,now,completed)
        except Exception:continue
        if data is None:continue
        pending=[e for e in data[0]['upcoming'] if e['days']>=0 and not e.get('manual_id') and e['date']>=horizon]
        if pending:
            candidates.append((pending[0]['date'],-int(pending[-1]['date'].replace('-','')),-len(pending),key,data[2],pending))
    return sorted(candidates,key=lambda x:x[:4])


def switch_statuses(rt, o, now):
    """Per active area and waste type: a forecast of the actual switch decision.

    None means this area is not using source-switch automation; independent URL
    update status remains available to the cards. Never report an unread reserve
    or a different area's calendar as ready.
    """
    cfg=switch_settings(o)
    if not cfg['enabled']:return {}
    try:groups=validate_groups(cfg.get('groups',[]),o['sources'])
    except (ValueError,TypeError):return {key:('unavailable',set()) for key in active_ids(o)}
    result={}
    for group in groups:
        old=group['active']
        for key in group['sources']:
            if key!=old:result[key]=('inactive',set())
        if 'active_source_ids' in o and old not in active_ids(o):
            result[old]=('inactive',set());continue
        try:current=read_source(rt,o,old,now)
        except Exception:current=None
        if current is None:
            result[old]=('unavailable',set());continue
        candidates=candidate_options(rt,o,group,now,current,forecast=True)
        result[old]=('ready',{e['type'] for candidate in candidates for e in candidate[5]}) if candidates else ('no_reserve',set())
    for key in active_ids(o):result.setdefault(key,('no_group',set()))
    return result


def type_switch_status(status, types, kind):
    """A reserve for paper is not a verified reserve for residual waste."""
    return 'missing_type' if status=='ready' and kind not in types else status


async def check_switch(rt,now):
    """Evaluate each explicitly configured area independently. Never infer equivalence."""
    opts=rt.options;cfg=switch_settings(opts)
    if getattr(rt,'switch_pending',False):return False
    if not cfg.get('enabled',False):
        if rt.auto_check.get('source_switch_unavailable'):await reserve_warnings(rt,cfg,{},set(rt.auto_check['source_switch_unavailable']))
        return False
    o=migrate(opts);global_id=active_id(o);h=rt.hass
    try:groups=validate_groups(cfg.get('groups',[]),o['sources'])
    except (ValueError,TypeError):return False
    changes=[];missing={};evaluated=set()
    transferred={}
    for g in groups:
        old=g['active']
        if 'active_source_ids' in o and old not in active_ids(o):continue
        try:current=read_source(rt,o,old,now)
        except Exception:continue
        if current is None:continue
        evaluated.add(g['id'])
        if any(e['days']>=0 and not e.get('manual_id') for e in current[0]['upcoming']):continue
        candidates=candidate_options(rt,o,g,now,current)
        if not candidates:missing[g['id']]=(old,g['name']);continue
        day,_,negative_count,key,overlap,_=candidates[0];g['active']=key;changes.append((g['id'],g['name'],old,key,day,-negative_count));transferred[key]=overlap
    # An active source without a configured area must not silently switch or lose its warning.
    grouped={k for g in groups for k in g['sources']}
    labels=source_labels(o,language(h),lambda loc:calendar_display_name(h,loc))
    for sid in active_ids(o):
        if sid in grouped:continue
        try:current=read_source(rt,o,sid,now)
        except Exception:continue
        if current is None:continue
        gid='source_'+sid;evaluated.add(gid)
        if not any(not e.get('manual_id') for e in current[0]['upcoming']):missing[gid]=(sid,labels.get(sid,sid))
    current_ids={g['id'] for g in groups if 'active_source_ids' not in o or g['active'] in active_ids(o)}|{'source_'+sid for sid in active_ids(o) if sid not in grouped}
    evaluated.update(set(rt.auto_check.get('source_switch_unavailable',{}))-current_ids)
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:return False
    if missing or rt.auto_check.get('source_switch_unavailable'):await reserve_warnings(rt,cfg,missing,evaluated)
    if not changes:return False
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:return False
    backup=Backup(data_path(h,'backups',rt.entry.entry_id,'before_source_switch.json'),data_path(h,'images'),data_path(h,'calendars'))
    await h.async_add_executor_job(backup.write,{'options':deepcopy(opts),'history':rt.history,'sent':rt.sent,'warnings':rt.warnings,'auto_check':rt.auto_check,'source_states':getattr(rt,'source_states',{}),'manual_history':getattr(rt,'manual_history',{}),'manual_sent':getattr(rt,'manual_sent',{}),'history_observed':getattr(rt,'_extra_state',{}).get('history_observed',{}),'calendar_cache':rt.calendar_cache,'date':now.isoformat()})
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:return False
    # Persist matching completed statuses before activating the replacement, so a
    # confirmed same-day duplicate cannot reappear after reload. Roll back on save failure.
    previous_states={key:deepcopy(rt.source_states.get(key)) for key,overlap in transferred.items() if overlap}
    def rollback():
        for key,record in previous_states.items():
            if record is None:rt.source_states.pop(key,None)
            else:rt.source_states[key]=record
    try:
        for key in previous_states:
            rt.source_states.setdefault(key,{}).setdefault('history',{}).update(deepcopy(transferred[key]))
        await rt.save()
    except Exception:
        rollback()
        raise
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:
        if previous_states:
            rollback();await rt.save()
        return False
    new_global=next((key for _,_,old,key,_,_ in changes if old==global_id),global_id)
    target=project(o,new_global) if new_global!=global_id else deepcopy(o)
    target['source_switch']={**cfg,'groups':groups}
    if 'active_source_ids' in o:
        replacements={old:key for _,_,old,key,_,_ in changes}
        target=select_active(target,[replacements.get(k,k) for k in active_ids(o)])
    h.config_entries.async_update_entry(rt.entry,options=target)
    rt.switch_pending=True
    labels=source_labels(o,language(h),lambda loc:calendar_display_name(h,loc));de=language(h)=='de'
    for gid,area,old,key,day,count in changes:
        message=(f'Automatischer Datenquellenwechsel ({area}): {labels.get(old,old)} → {labels.get(key,key)}. Verfügbare Abholtermine: {count}. Nächste Abholung: {day}.' if de else f'Automatic source switch ({area}): {labels.get(old,old)} → {labels.get(key,key)}. Remaining collections: {count}. Next: {day}.')
        for channel,t in rt._delivery_targets(cfg.get('channels',['persistent']),cfg):
            try:await rt._deliver(channel,t,'AbfuhrInfoLokal',message,f'{DOMAIN}_{rt.entry.entry_id}_source_switch_{gid}',{'event_kind':'source_switch','old_source':old,'new_source':key,'count':count,'date':day})
            except Exception as exc:rt._delivery_warning('source_switch',exc)
    return True
