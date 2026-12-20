"""Serve the frontend and register the cards as a Lovelace resource safely."""
import asyncio
import logging
from time import monotonic
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN, REVISION
from .data_paths import ensure_data_folder

_LOGGER = logging.getLogger(__name__)
BASE = '/abfuhrinfolokal_static'
CARD_URL = f'{BASE}/cards.js'
KEY = f'{DOMAIN}_frontend_registration'


def _state(hass):
    return hass.data.setdefault(KEY, {'lock': asyncio.Lock(), 'static': False,
                                      'images': False, 'navigation': False, 'retry': None, 'warning': None, 'failure_since': None, 'retry_delay': 15})


def _retry(hass, state):
    if state['retry'] is not None:
        return

    async def run(_now):
        state['retry'] = None
        hass.async_create_task(async_register_frontend(hass))

    delay=state.get('retry_delay',15)
    state['retry'] = async_call_later(hass, delay, run)
    state['retry_delay']=min(delay*2,300)


def _finish(state):
    if state['retry'] is not None:
        state['retry']()
        state['retry'] = None
    state['warning'] = None
    state['failure_since'] = None
    state['retry_delay'] = 15


async def async_register_frontend(hass):
    """Idempotent registration; do not modify YAML or third-party resources."""
    state = _state(hass)
    async with state['lock']:
        try:
            if not state['static']:
                await hass.http.async_register_static_paths([
                    StaticPathConfig(BASE, Path(__file__).parent / 'www', False)])
                state['static'] = True
            if not state['images'] and hasattr(hass,'config'):
                folder=await hass.async_add_executor_job(ensure_data_folder,hass,'images')
                await hass.http.async_register_static_paths([StaticPathConfig('/abfuhrinfolokal_images',folder,False)])
                state['images']=True
            if not state['navigation']:
                add_extra_js_url(hass, f'{BASE}/flow-navigation.mjs?v={REVISION}')
                state['navigation'] = True
            lovelace = hass.data.get('lovelace')
            mode = getattr(lovelace, 'resource_mode', None)
            if mode == 'yaml':
                _finish(state)
                return True
            resources = getattr(lovelace, 'resources', None)
            if mode != 'storage' or resources is None:
                _retry(hass, state)
                return False
            # Load the existing collection before any writes. Never replace the collection.
            await resources.async_get_info()
            items = list(resources.async_items())
            matches = [item for item in items if str(item.get('url', '')).split('?', 1)[0] == CARD_URL]
            desired = {'url': f'{CARD_URL}?v={REVISION}', 'res_type': 'module'}
            if matches:
                current = matches[0]
                if any(current.get(key) != value for key, value in desired.items()):
                    await resources.async_update_item(current['id'], desired)
            else:
                await resources.async_create_item(desired)
            _finish(state)
            return True
        except Exception as exc:
            # A transient startup failure is not an incident. Never expose raw
            # exception text (it may contain private paths or identifiers).
            now = monotonic()
            if state['failure_since'] is None:
                state['failure_since'] = now
            if now - state['failure_since'] >= 120 and state['warning'] is None:
                _LOGGER.warning('AbfuhrInfoLokal frontend registration unavailable for at least 120 seconds')
                state['warning'] = True
            _retry(hass, state)
            return False


async def async_remove_frontend(hass):
    """Remove only our own stored resource and stop pending registration retries."""
    state=hass.data.get(KEY)
    if state:
        async with state['lock']:_finish(state)
    lovelace=hass.data.get('lovelace');resources=getattr(lovelace,'resources',None)
    if getattr(lovelace,'resource_mode',None)=='storage' and resources is not None:
        await resources.async_get_info()
        for item in list(resources.async_items()):
            if str(item.get('url','')).split('?',1)[0]==CARD_URL:await resources.async_delete_item(item['id'])
    # HA static routes are process-local; they disappear on the next restart.
    # Keep route-registration flags so re-adding the integration in this process does not duplicate routes.
    if state:
        try:
            from homeassistant.components.frontend import remove_extra_js_url
        except ImportError:return
        if state.get('navigation'):
            remove_extra_js_url(hass,f'{BASE}/flow-navigation.mjs?v={REVISION}');state['navigation']=False
