"""Config entry lifecycle, local storage and card registration."""
import logging
from homeassistant.helpers import config_validation as cv

_LOGGER = logging.getLogger(__name__)

from .frontend import async_register_frontend
from .const import DOMAIN,PLATFORMS,REVISION
from .data_paths import data_path, migrate_data_directory, relocate_options, recover_referenced_blobs
from .runtime import Runtime

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

async def async_setup(hass, config):
    from .favorite_import import register
    register(hass)
    from .local_calendar_import import register as register_local_calendar_import
    register_local_calendar_import(hass)
    from .local_file import register as register_local_file
    register_local_file(hass)
    await async_register_frontend(hass)
    return True

async def async_setup_entry(hass,entry):
    from .backup_guard import BackupInProgress
    reported=hass.data.setdefault(DOMAIN+'_setup_failure_reported',set())
    try:
        result=await _setup_entry(hass,entry)
    except BackupInProgress:
        # The HA backup barrier intentionally prevents writes; this is not a
        # migration failure or a data-integrity incident.
        raise
    except Exception:
        # Keep identifiers and private calendar data out of diagnostic messages.
        if entry.entry_id not in reported:
            _LOGGER.error("AbfuhrInfoLokal setup or migration failed; check the current backup before retrying")
            reported.add(entry.entry_id)
        raise
    else:
        if result:reported.discard(entry.entry_id)
        return result

async def _setup_entry(hass,entry):
    from .images import migrate_legacy_images
    from .sources import migrate
    from .migrations import entry_options, checkpoint_required, write_checkpoint, version
    old=dict(entry.data)|dict(entry.options)
    # Preflight both persisted schemas before the first migration write.
    runtime=Runtime(hass,entry)
    saved=await runtime.store.async_load()
    if saved is not None:version('runtime',saved)
    opts=await hass.async_add_executor_job(entry_options,dict(entry.data),dict(entry.options))
    await hass.async_add_executor_job(migrate_data_directory,hass)
    relocated=relocate_options(hass,opts)
    # Always audit references: a lost data/ directory also loses its receipts.
    missing=await hass.async_add_executor_job(recover_referenced_blobs,hass,relocated)
    reported=hass.data.setdefault(DOMAIN+'_recovery_reported',set())
    if missing and (entry.entry_id,missing) not in reported:
        _LOGGER.warning("AbfuhrInfoLokal: %d referenced runtime files are missing or invalid; current HA data retained. Check an independent backup.",len(missing))
        reported.add((entry.entry_id,missing))
    # Retire only the exact R0039/R0040 internal notification, never calendar reminders.
    cleaned=hass.data.setdefault(DOMAIN+'_legacy_recovery_cleaned',set())
    if entry.entry_id not in cleaned:
        try:
            await hass.services.async_call('persistent_notification','dismiss',{
                'notification_id':f'{DOMAIN}_{entry.entry_id}_runtime_recovery'},blocking=True)
        except Exception:
            pass  # The notification component may not be available yet.
        else:
            cleaned.add(entry.entry_id)
    if relocated!=opts or checkpoint_required(dict(entry.data),dict(entry.options),saved):
        await hass.async_add_executor_job(write_checkpoint,data_path(hass,'backups',entry.entry_id),dict(entry.data),dict(entry.options),saved)
    opts=await hass.async_add_executor_job(migrate_legacy_images,migrate(relocated),hass.config.path('www','abfuhrinfolokal'),data_path(hass,'images'))
    runtime.options=opts
    runtime.events=opts.get('snapshot',[])
    await runtime.initialize(saved=saved)
    if opts!=old:hass.config_entries.async_update_entry(entry,options=opts)
    entry.runtime_data=runtime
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
    for suffix in ('','backup','before_delete','before_restore','before_reset','before_full_reset','before_auto_update','before_source_switch','before_import','url_analysis'):
        await Store(hass,1,f'{DOMAIN}.{entry.entry_id}'+(f'.{suffix}' if suffix else '')).async_remove()
    root=Path(data_path(hass));backups=root/'backups'/entry.entry_id
    from .backup_guard import coordinated
    @coordinated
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
