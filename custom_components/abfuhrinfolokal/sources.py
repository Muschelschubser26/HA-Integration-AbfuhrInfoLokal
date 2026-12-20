"""Persist independent data sources; top-level fields are a projection for the runtime."""
from copy import deepcopy
from .engine import norm, classify, dedup
KINDS=('calendar','file','url')
FIELDS=('location','member','snapshot','mappings','discovery_url')

def source_kind(key,src=None):
    return (src or {}).get('kind') or key.split('_',1)[0]


def active_id(options):
    return options.get('active_source_id') or options.get('source')


def active_ids(options):
    """Ordered selection. A legacy single-source entry needs no destructive migration."""
    sources=options.get('sources',{})
    raw=options.get('active_source_ids')
    if raw is None:
        sid=active_id(options)
        return [sid] if sid and (sid in sources or options.get('location')) else []
    if not isinstance(raw,list):return []
    return list(dict.fromkeys(k for k in raw if isinstance(k,str) and k in sources and sources[k].get('location')))


def validate_active_ids(options, selected):
    """No two selected calendars may be alternatives of the same area."""
    from .source_switch import validate_groups
    sources=options.get('sources',{})
    if not isinstance(selected,list) or not selected or not all(isinstance(k,str) and k in sources and sources[k].get('location') for k in selected) or len(set(selected))!=len(selected):raise ValueError('Invalid active sources')
    for group in validate_groups(options.get('source_switch',{}).get('groups',[]),sources):
        if len(set(selected).intersection(group['sources']))>1:raise ValueError('Multiple sources in one area')
    return selected


def select_active(options,selected):
    selected=validate_active_ids(options,selected)
    target=project(options,selected[0]);target['active_source_ids']=list(selected)
    for group in target.get('source_switch',{}).get('groups',[]):
        match=next((k for k in selected if k in group['sources']),None)
        if match:group['active']=match
    return target


def migrate(options):
    o=deepcopy(options)
    if 'sources' not in o:
        k=o.get('source')
        o['sources']={k:{f:deepcopy(o[f]) for f in FIELDS if f in o}} if k in KINDS and o.get('location') else {}
    if active_id(o) not in o['sources'] and o.get('location') and o.get('source') in KINDS:
        k=o['source'];o['sources'].setdefault(k,{f:deepcopy(o[f]) for f in FIELDS if f in o})
    if 'active_source_ids' in o:
        ids=active_ids(o)
        if ids and active_id(o)!=ids[0]:o=project(o,ids[0])
        o['active_source_ids']=ids
    return o


def find_source(options,kind,location,member=None):
    from .calendar_discovery import same_calendar,same_member
    for key,src in options.get('sources',{}).items():
        if source_kind(key,src)!=kind:continue
        if kind=='url':
            if same_calendar(src.get('location'),location) and same_member(src.get('member'),member):return key
        elif src.get('location')==location and src.get('member')==member:return key
    return None


def source_id(options,kind,location,member=None):
    from hashlib import sha256
    existing=find_source(options,kind,location,member)
    if existing:return existing
    if kind not in options.get('sources',{}):return kind
    return kind+'_'+sha256((location+'\0'+(member or '')).encode()).hexdigest()[:24]


def shared_mappings(options):
    """Derived global exact-title registry; no destructive migration of old records.

    Conflicting legacy assignments are left on their original source until the
    user resolves them. A new source never inherits an ambiguous assignment.
    """
    values={}
    for mapping in [options.get('mappings',{}),*(s.get('mappings',{}) for s in options.get('sources',{}).values())]:
        for title,kind in mapping.items():values.setdefault(title,set()).add(kind)
    return {**{title:next(iter(kinds)) for title,kinds in values.items() if len(kinds)==1},**options.get('title_mappings',{})}


def project(options,key):
    o=deepcopy(options);src=o.get('sources',{}).get(key,{})
    o.pop('discovery_url',None);o.update(location='',member=None,snapshot=[],mappings={})
    o.update({f:deepcopy(src[f]) for f in FIELDS if f in src})
    if key in o.get('sources',{}):o['mappings']={**o['mappings'],**shared_mappings(options)}
    o['source']=source_kind(key,src);o['active_source_id']=key
    return o


def commit_source(options,kind,active):
    o=deepcopy(options);location=o.get('location','')
    key=source_id(o,kind,location,o.get('member'))
    # Auto-update can move a source to a new URL in the same family. Keep its ID.
    draft=active_id(o);old=o.get('sources',{}).get(draft,{})
    if old and source_kind(draft,old)==kind and draft==key:key=draft
    o.setdefault('sources',{})[key]={f:deepcopy(o[f]) for f in FIELDS if f in o}
    if 'title_mappings' in o:o['title_mappings']=shared_mappings(o)
    selected=active_ids(o) if 'active_source_ids' in o else []
    projected=project(o,selected[0] if selected else active if active in o['sources'] else key)
    projected['enabled']=sorted(set(projected.get('enabled',[]))|{k for k in projected['sources'].get(active_id(projected),{}).get('mappings',{}).values() if k})
    return projected


def calendar_display_name(hass, location):
    """Resolve the friendly HA name, never change the underlying entity ID."""
    states=getattr(hass,'states',None)
    state=states.get(location) if states is not None and hasattr(states,'get') else None
    if getattr(state,'name',None):return state.name
    return location

def source_labels(options,lang='de',calendar_name=None):
    from pathlib import Path
    from urllib.parse import urlsplit
    from .calendar_discovery import same_calendar,same_member
    labels={};names={'calendar':('Lokaler Kalender','Local calendar'),'file':('Kalenderdatei','Calendar file'),'url':('Kalender-URL','Calendar URL')}
    for key,src in options.get('sources',{}).items():
        location=src.get('location');kind=source_kind(key,src)
        if not location or kind not in names:continue
        label=location if kind=='calendar' else Path(location).name if kind=='file' else urlsplit(location).hostname or 'ICS'
        if kind=='calendar' and calendar_name:label=calendar_name(location) or label
        if kind=='url':
            fav=next((v for v in options.get('url_favorites',{}).values() if same_calendar(v.get('url'),location) and same_member(v.get('member'),src.get('member'))),None)
            if fav:label=fav['name']
        if kind=='file' and len(Path(location).stem)==64:label=('Importierter Kalender' if lang=='de' else 'Imported calendar')
        custom=options.get('source_display_names',{}).get(key,'')
        labels[key]=names[kind][lang=='en']+(': ' if kind=='calendar' or custom else ' – ')+(custom or label)+((' – '+src['member']) if src.get('member') and not custom else '')
    # Different URLs from the same provider remain distinguishable without exposing query tokens.
    for label in set(labels.values()):
        keys=[k for k,v in labels.items() if v==label]
        if len(keys)>1:
            for i,key in enumerate(keys,1):labels[key]=f'{label} ({i})'
    return labels

def future(events,today):
    limit=today.isoformat()
    return [e for e in events if e['date']>=limit]

def importable(events,options):
    """Use exactly the same resolved collection identities as cards and sensors.

    Ignored or ambiguous titles are never imported. Multiple aliases for one
    type on one day represent one collection. Keep the original source title.
    """
    result={}
    for e in dedup(events):
        choices=classify(e,options.get('mappings',{}),options.get('rules',[]))
        if len(choices)==1:result.setdefault((e['date'],choices[0]),e)
    return list(result.values())


def combine(old,new,options,ignore=True):
    """Never delete unrelated or historic events. Match dates/type and stable source IDs."""
    def key(e):
        c=classify(e,options.get('mappings',{}),options.get('rules',[]))
        return (e['date'],c[0] if len(c)==1 else norm(e['title']))
    result=list(old); counts={'new':0,'existing':0,'changed':0}
    for e in new:
        matches=[i for i,x in enumerate(result) if key(x)==key(e) or (e.get('id') and e['id']==x.get('id')) or (e.get('source_uid') and e['source_uid']==x.get('source_uid'))]
        if matches:
            if any(result[i]['date']!=e['date'] or key(result[i])!=key(e) for i in matches):counts['changed']+=1
            else:counts['existing']+=1
            if not ignore:
                # Caller passes historical items separately; do not overwrite historical records.
                for i in reversed(matches):result.pop(i)
                result.append(e)
        else:counts['new']+=1;result.append(e)
    return dedup(result),counts

def confirmation_occurrence(events,options,history,today,lang='de'):
    from .engine import CATALOG
    day=today.isoformat(); found=set()
    for e in events:
        c=classify(e,options.get('mappings',{}),options.get('rules',[]))
        if len(c)!=1:continue
        k=c[0]; eid=f'{k}:{e["date"]}'; record=history.get(eid,{})
        if options.get('modes',{}).get(k,options.get('mode','either'))=='time':continue
        status=record.get('status'); effective=record.get('replacement_date',e['date']) if status=='missed' else e['date']
        if effective==day and status not in ('confirmed','closed'):found.add((k,eid))
    def order(item):
        k,eid=item;name=options.get('types',{}).get(k,{}).get('name') or CATALOG.get(k,(k,k))[0 if lang=='de' else 1]
        return name.casefold().replace('ä','a').replace('ö','o').replace('ü','u'),k,eid
    return min(found,key=order,default=None)

def confirmation_candidate(events,options,history,today,lang='de'):
    result=confirmation_occurrence(events,options,history,today,lang)
    return result[0] if result else None

def history_record(history,eid,status,at):
    result=dict(history.get(eid,{}));result.update(status=status,date=eid.split(':',1)[1],at=at.isoformat());return result

def missed_occurrences(events,options,history):
    available=set()
    for e in events:
        choices=classify(e,options.get('mappings',{}),options.get('rules',[]))
        if len(choices)==1:available.add(f'{choices[0]}:{e["date"]}')
    return sorted(k for k in available if history.get(k,{}).get('status')=='missed')
