"""Consolidated collection model per explicitly configured area.

Physical sources remain available for diagnostics and source switching. The
logical model shares occurrence identity only inside an authorised area.
"""
from copy import deepcopy
from .sources import active_id, active_ids, migrate, project, shared_mappings
from .source_switch import validate_groups
from .engine import classify, norm, model, remaining_counts


def areas(options):
    try:return validate_groups(options.get('source_switch',{}).get('groups',[]),migrate(options)['sources'])
    except (ValueError,TypeError):return []


def area_for(options,key):
    return next((a for a in areas(options) if key in a['sources']),None)


def active_area(options,key):
    a=area_for(options,key)
    return a if a and a['active']==key and key in active_ids(options) else None


def merge_history(records):
    """Newest explicit decision wins; stable tie-break, independent of order."""
    result={}
    def order(v):return (v.get('at',''),v.get('status') in ('confirmed','closed'),repr(sorted(v.items())))
    for record in records:
        for key,value in record.items():
            if key not in result or order(value)>order(result[key]):result[key]=deepcopy(value)
    return result


def collect(rt, area):
    """Validate/read every member, normalize aliases and keep all provenance.

    Prefer the active source for an identical occurrence; otherwise use stable
    source IDs, not user selection order. Unmapped titles remain visible for
    assignment. Ignored titles never become collections.
    """
    events={};available=False
    for sid in sorted(area['sources'],key=lambda x:(x!=area['active'],x)):
        o,raw,_,_,_,ok=rt.physical_context(sid)
        if not ok and not raw:continue
        available=available or ok
        for event in raw:
            if event.get('manual_id'):continue
            types=classify(event,o.get('mappings',{}),o.get('rules',[]))
            if not types and norm(event['title']) in o.get('mappings',{}):continue
            key=(event['date'],types[0] if len(types)==1 else 'unmapped:'+norm(event['title']))
            if key in events:
                if sid not in events[key]['_ail_source_ids']:events[key]['_ail_source_ids'].append(sid)
                continue
            events[key]={**event,'_ail_resolved_types':types,'_ail_source_id':sid,'_ail_source_ids':[sid]}
    return [events[k] for k in sorted(events)],available


def combine_models(models):
    """Combine independent areas, keeping their identities separate."""
    upcoming=[r for m in models for r in m.get('upcoming',[])];rows=[r for m in models for r in m.get('rows',[])]
    upcoming.sort(key=lambda r:(r['date'],r['name'].casefold(),r['type'],r.get('source_id','')))
    rows.sort(key=lambda r:(r['days'] is None,r['days'] or 0,r['name'],r.get('source_id','')))
    return {'upcoming':upcoming,'rows':rows,'next':[r for r in upcoming if r['days']<=1] or ([r for r in upcoming if r['date']==upcoming[0]['date']] if upcoming else []), 'unknown':sorted({x for m in models for x in m.get('unknown',[])}),'last':max((m['last'] for m in models if m.get('last')),default=None)}
