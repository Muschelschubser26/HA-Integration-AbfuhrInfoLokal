"""Persist independent data sources; top-level fields are a projection for the runtime."""
from copy import deepcopy
from .engine import norm, classify, dedup
KINDS=('calendar','file','url')
FIELDS=('location','member','snapshot','mappings')

def migrate(options):
    o=deepcopy(options)
    if 'sources' not in o:
        k=o.get('source')
        o['sources']={k:{f:deepcopy(o[f]) for f in FIELDS if f in o}} if k in KINDS and o.get('location') else {}
    return o

def project(options,kind):
    o=deepcopy(options)
    o.update(location='',member=None,snapshot=[],mappings={})
    o.update(deepcopy(o.get('sources',{}).get(kind,{})))
    o['source']=kind
    return o

def commit_source(options,kind,active):
    o=deepcopy(options)
    o.setdefault('sources',{})[kind]={f:deepcopy(o[f]) for f in FIELDS if f in o}
    projected=project(o,active or kind)
    projected['enabled']=sorted(set(projected.get('enabled',[]))|{k for k in projected.get('mappings',{}).values() if k})
    return projected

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
