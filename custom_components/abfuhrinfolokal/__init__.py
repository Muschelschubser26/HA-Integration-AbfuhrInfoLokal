"""Config entry lifecycle, local storage and card registration."""
from homeassistant.helpers import config_validation as cv

from .frontend import async_register_frontend
from .const import DOMAIN,PLATFORMS,REVISION
from .runtime import Runtime

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

async def async_setup(hass, config):
    await async_register_frontend(hass)
    return True

async def async_setup_entry(hass,entry):
    from .images import migrate_legacy_images
    from .sources import migrate
    old=dict(entry.data)|dict(entry.options)
    opts=await hass.async_add_executor_job(migrate_legacy_images,migrate(old),hass.config.path('www','abfuhrinfolokal'),hass.config.path(DOMAIN,'images'))
    if opts!=old:hass.config_entries.async_update_entry(entry,options=opts)
    runtime=Runtime(hass,entry)
    entry.runtime_data=runtime
    await runtime.initialize()
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    runtime.start()
    hass.async_create_task(async_register_frontend(hass))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True

async def _reload(hass,entry): await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass,entry):
    if not await hass.config_entries.async_unload_platforms(entry,PLATFORMS): return False
    await entry.runtime_data.stop()
    return True


async def async_remove_entry(hass,entry):
    """Purge integration-owned data on explicit config-entry removal only."""
    import shutil
    from pathlib import Path
    from homeassistant.helpers.storage import Store
    from .frontend import async_remove_frontend
    # The integration is single-instance; never remove a shared folder if an additional entry exists.
    others=[x for x in hass.config_entries.async_entries(DOMAIN) if x.entry_id!=entry.entry_id]
    for suffix in ('','backup','before_delete','before_restore','before_reset','before_full_reset','before_auto_update','before_source_switch','before_import'):
        await Store(hass,1,f'{DOMAIN}.{entry.entry_id}'+(f'.{suffix}' if suffix else '')).async_remove()
    root=Path(hass.config.path(DOMAIN));backups=root/'backups'/entry.entry_id
    def purge():
        for directory in ([backups] if others else [root]):
            if directory.is_symlink():directory.unlink()
            elif directory.exists():shutil.rmtree(directory)
    await hass.async_add_executor_job(purge)
    if not others:await async_remove_frontend(hass)
    # HA owns registry cleanup. Remove this entry's persistent notifications, not foreign ones.
    try:
        for nid in list(hass.data.get('persistent_notification',{})):
            if isinstance(nid,str) and nid.startswith(f'{DOMAIN}_{entry.entry_id}_'):
                await hass.services.async_call('persistent_notification','dismiss',{'notification_id':nid},blocking=True)
    except (TypeError,AttributeError):pass
