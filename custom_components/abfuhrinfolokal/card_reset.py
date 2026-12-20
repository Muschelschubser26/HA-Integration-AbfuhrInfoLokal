"""Reset only integration cards in HA-owned storage dashboards.

Use HA's Lovelace config API, never edit .storage or YAML directly. The
preflight and checkpoint are deliberately separate from applying changes.
"""
from copy import deepcopy

CARD_TYPES = frozenset('custom:abfuhrinfolokal-'+m for m in ('minimal','compact','preview'))
# HA-owned card placement and visibility are not integration preferences.
KEEP = frozenset(('type','visibility','layout_options','grid_options','view_layout'))


def reset_tree(value):
    if isinstance(value, list):
        return [reset_tree(x) for x in value]
    if isinstance(value, dict):
        if isinstance(value.get('type'), str) and value['type'] in CARD_TYPES:
            return {**{k:deepcopy(v) for k,v in value.items() if k in KEEP},
                    'source_ids':['__active__'],'use_global':True,'individual_selection':False}
        return {k:reset_tree(v) for k,v in value.items()}
    return deepcopy(value)


async def prepare(dashboards, not_found):
    plan=[]
    for key,dashboard in dashboards.items():
        try: original=deepcopy(await dashboard.async_load(False))
        except not_found: continue  # auto-generated dashboard, no stored card configuration
        updated=reset_tree(original)
        if original==updated:continue
        if dashboard.mode!='storage':
            raise ValueError('YAML dashboard contains individual card settings')
        plan.append((key,dashboard,original,updated))
    return plan


async def rollback(applied):
    # Never overwrite concurrent edits during rollback.
    failures=[]
    for key,dashboard,original,updated in reversed(applied):
        try:
            current=await dashboard.async_load(False)
            if current==updated:await dashboard.async_save(original)
            elif current!=original:failures.append(key)
        except Exception:failures.append(key)
    if failures:raise RuntimeError('Dashboard reset rollback incomplete; checkpoint retained')


async def apply(plan):
    from .backup_guard import frozen
    applied=[]
    try:
        for item in plan:
            _,dashboard,original,updated=item
            if frozen():raise RuntimeError('Home Assistant backup in progress')
            if await dashboard.async_load(False)!=original:raise RuntimeError('Dashboard changed during reset')
            applied.append(item)
            await dashboard.async_save(updated)
            if await dashboard.async_load(False)!=updated:raise RuntimeError('Dashboard save could not be verified')
    except Exception:
        await rollback(applied)
        raise
    return applied
