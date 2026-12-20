"""Explicit, admin-only import of a saved favourite from a dashboard editor.

No arbitrary URL is accepted by the websocket. Unknown or conflicting mappings
must be resolved through the regular import wizard, never guessed or discarded.
"""
from copy import deepcopy
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .data_paths import data_path
from .engine import classify, norm
from .sources import active_id, commit_source, find_source, future, importable, migrate, shared_mappings
from .source import load
from .local_storage import Backup

async def import_favorite(runtime, key):
    async with runtime.lock:
        h=runtime.hass;entry=runtime.entry;opts=dict(entry.data)|dict(entry.options)
        if runtime.closed or opts!=runtime.options:return 'conflict'
        favorite=opts.get('url_favorites',{}).get(key)
        if not favorite:return 'missing'
        url=favorite.get('url');member=favorite.get('member')
        current=migrate(opts)
        if find_source(current,'url',url,member):return 'already_imported'
        draft=deepcopy(current);draft.pop('discovery_url',None)
        draft.update(source='url',location=url,member=member,mappings=shared_mappings(current),snapshot=[])
        if favorite.get('discovery_url'):draft['discovery_url']=favorite['discovery_url']
        try:events,members=await load(h,draft)
        except Exception:return 'unavailable'
        if members:return 'mapping_required'
        today=dt_util.now().date();fresh=future(events,today)
        for event in fresh:
            types=classify(event,draft['mappings'],draft.get('rules',[]));title=norm(event['title'])
            if title in draft['mappings'] and draft['mappings'][title] is None:continue
            if len(types)!=1 or title in draft['mappings'] and draft['mappings'][title]!=types[0]:return 'mapping_required'
            draft['mappings'][title]=types[0]
        draft['snapshot']=importable(fresh,draft)
        updated=commit_source(draft,'url',active_id(current))
        # Backup before commit; a concurrently changed entry is never overwritten.
        backup=Backup(data_path(h,'backups',entry.entry_id,'before_import.json'),data_path(h,'images'),data_path(h,'calendars'))
        try:
            await h.async_add_executor_job(backup.write,{'options':deepcopy(opts),**{k:deepcopy(getattr(runtime,k,{})) for k in ('history','sent','warnings','auto_check','source_states','manual_history','manual_sent','calendar_cache')},'history_observed':deepcopy(getattr(runtime,'_extra_state',{}).get('history_observed',{})),'date':dt_util.now().isoformat()})
            if runtime.closed or (dict(entry.data)|dict(entry.options))!=opts:return 'conflict'
            h.config_entries.async_update_entry(entry,options=updated)
        except Exception:return 'unavailable'
        return 'imported'

def register(hass):
    import voluptuous as vol
    from homeassistant.components import websocket_api

    @websocket_api.websocket_command({vol.Required('type'):'abfuhrinfolokal/import_favorite',vol.Required('favorite_id'):str,vol.Required('confirm'):bool})
    @websocket_api.async_response
    async def handle(hass,connection,msg):
        if not connection.user.is_admin:
            connection.send_error(msg['id'],'unauthorized','Administrator required');return
        if msg.get('confirm') is not True:
            connection.send_error(msg['id'],'confirmation_required','Confirm import first');return
        runtimes=[getattr(entry,'runtime_data',None) for entry in hass.config_entries.async_entries(DOMAIN)]
        active=[r for r in runtimes if r is not None and not r.closed]
        status=await import_favorite(active[0],msg['favorite_id']) if len(active)==1 else 'unavailable'
        connection.send_result(msg['id'],{'status':status})
    websocket_api.async_register_command(hass,handle)
