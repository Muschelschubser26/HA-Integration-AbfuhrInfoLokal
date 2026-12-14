"""Home Assistant backup platform (no database is introduced)."""
from .backup_guard import freeze, thaw


async def async_pre_backup(hass):
    await hass.async_add_executor_job(freeze)


async def async_post_backup(hass):
    await hass.async_add_executor_job(thaw)
