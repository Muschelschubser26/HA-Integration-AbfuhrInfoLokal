"""Explicit, add-only export of verified collection dates to HA Local Calendar.

The preview is ephemeral. Never modify source settings or persist import receipts.
All writes from this integration are serialized and checked against the real target.
"""
import asyncio
from datetime import date, datetime, time, timedelta
from time import monotonic
from uuid import uuid4
from zoneinfo import ZoneInfo
import unicodedata
from .const import DOMAIN

KEY = DOMAIN + '_local_calendar_import'
TTL = 1800
MAX_PREVIEWS = 8
MAX_EVENTS = 10000


def _state(hass):
    return hass.data.setdefault(KEY, {'previews': {}, 'lock': asyncio.Lock(), 'analysis': {}, 'attempted': {}})


def targets(hass):
    from homeassistant.helpers import entity_registry as er
    from homeassistant.components.calendar import CalendarEntityFeature
    result = []
    for item in er.async_get(hass).entities.values():
        if item.domain != 'calendar' or item.platform != 'local_calendar' or item.disabled_by:
            continue
        state = hass.states.get(item.entity_id)
        if state is None or state.state in ('unknown', 'unavailable'):
            continue
        if int(state.attributes.get('supported_features', 0)) & CalendarEntityFeature.CREATE_EVENT:
            result.append({'id': item.entity_id, 'label': state.name})
    return sorted(result, key=lambda x: (x['label'].casefold(), x['id']))


def key(day, title):
    # Conservative match: case and insignificant whitespace only. No aliases.
    return day, ' '.join(unicodedata.normalize('NFC', title).casefold().split())


def issue_preview(hass, candidates, label, analysis_url=None, flow_id=None):
    """Store only verified, normalized pickup rows, never raw downloads or URLs."""
    if not hasattr(hass, 'data') or not candidates:
        return {}
    try:
        available = targets(hass)
    except (ImportError, AttributeError):
        return {}
    if not available:
        return {}
    if sum(len(c['events']) for c in candidates) > MAX_EVENTS:
        return {'error': 'limit'}
    rows = {}
    for i, candidate in enumerate(candidates):
        # Dates are already normalized into HA's timezone by the shared parser.
        events = {key(e['date'], e['title']): {k: e.get(k, '') for k in ('date','title','description','location')} for e in candidate['events']}
        rows[str(i)] = {'label': label(candidate), 'events': list(events.values())}
    previews = _state(hass)['previews']
    now = monotonic()
    for token, (stamp, _) in list(previews.items()):
        if now - stamp >= TTL: previews.pop(token, None)
    while len(previews) >= MAX_PREVIEWS:
        previews.pop(next(iter(previews)))
    token = uuid4().hex
    previews[token] = (now, rows)
    state=_state(hass)
    # The URL never comes from the websocket import request. Bind it to the
    # exact verified address and a short-lived, administrator-only preview.
    from .url_analysis import eligible, recognition
    analysis=state.setdefault('analysis',{})
    for old in list(analysis):
        if old not in previews:analysis.pop(old,None)
    if eligible(analysis_url):
        analysis[token]=(flow_id or token,analysis_url,{str(i):recognition(analysis_url,candidates,c) for i,c in enumerate(candidates)})
    return {'token': token, 'targets': available, 'calendars': [{'id': i, 'label': c['label']} for i, c in rows.items()]}


def _preview(hass, token):
    previews = _state(hass)['previews']
    stamp, rows = previews.get(token, (0, None))
    if rows is None or monotonic() - stamp >= TTL:
        previews.pop(token, None)
        raise ValueError('expired')
    return rows


def _event_day(raw, zone):
    if not isinstance(raw, str):
        raise ValueError('invalid_response')
    if len(raw) == 10:
        return date.fromisoformat(raw).isoformat()
    stamp = datetime.fromisoformat(raw.replace('Z', '+00:00'))
    if stamp.tzinfo is None: stamp = stamp.replace(tzinfo=zone)
    return stamp.astimezone(zone).date().isoformat()


async def _existing(hass, target, rows, context=None):
    if not any(t['id'] == target for t in targets(hass)):
        raise ValueError('target_unavailable')
    days = [date.fromisoformat(e['date']) for c in rows.values() for e in c['events']]
    if not days: return set()
    zone = ZoneInfo(hass.config.time_zone)
    start = datetime.combine(min(days), time.min, tzinfo=zone)
    end = datetime.combine(max(days) + timedelta(days=1), time.min, tzinfo=zone)
    result = await hass.services.async_call('calendar', 'get_events', {'entity_id': target, 'start_date_time': start.isoformat(), 'end_date_time': end.isoformat()}, blocking=True, return_response=True, context=context)
    events = result[target]['events']
    if not isinstance(events, list): raise ValueError('invalid_response')
    return {key(_event_day(e['start'], zone), e['summary']) for e in events}


def _counts(rows, existing):
    return [{'id': i, 'total': len(c['events']), 'existing': sum(key(e['date'],e['title']) in existing for e in c['events'])} for i,c in rows.items()]


def claim_analysis(hass, token, url=None):
    """A single submission attempt per checked URL and flow, across both buttons."""
    state=_state(hass);record=state.get('analysis',{}).get(token)
    if not record:return None
    flow,address,results=record
    if url is not None and address!=url:return None
    attempts=state.setdefault('attempted',{});now=monotonic()
    for k,t in list(attempts.items()):
        if now-t>=TTL:attempts.pop(k,None)
    key=(flow,address)
    if key in attempts:return None
    attempts[key]=now
    return address,results


def analysis_attempted(hass, token, url):
    state=_state(hass);record=state.get('analysis',{}).get(token)
    return bool(record and record[1]==url and (record[0],url) in state.get('attempted',{}))


async def execute(hass, token, target, selected=None, context=None, share_url=False):
    """Preview if selected is None, otherwise import selected calendars once.

    Re-read before writing. Stop on first failure; report partial success and
    permit retry from a fresh read (including a write with an uncertain result).
    """
    async with _state(hass)['lock']:
        rows = _preview(hass, token)
        if selected is not None and (not selected or any(i not in rows for i in selected)):
            raise ValueError('invalid_selection')
        existing = await _existing(hass, target, rows, context)
        if selected is None: return {'calendars': _counts(rows, existing)}
        created = 0
        failed = False
        for i in dict.fromkeys(selected):
            for event in rows[i]['events']:
                k = key(event['date'], event['title'])
                if k in existing: continue
                if not any(t['id'] == target for t in targets(hass)):
                    failed = True; break
                payload = {'entity_id': target, 'summary': event['title'], 'start_date': event['date'], 'end_date': (date.fromisoformat(event['date']) + timedelta(days=1)).isoformat()}
                for name in ('description','location'):
                    if event[name]: payload[name] = event[name]
                try:
                    await hass.services.async_call('calendar','create_event',payload,blocking=True,context=context)
                except Exception:
                    failed = True; break
                existing.add(k); created += 1
            if failed: break
        # Query the real result, not a local receipt. Failure is explicit.
        try: counts = _counts(rows, await _existing(hass, target, rows, context))
        except Exception: return {'created': created, 'failed': True, 'calendars': None}
        if not failed and any(c['id'] in selected and c['total']!=c['existing'] for c in counts):failed=True
        result={'created': created, 'failed': failed, 'calendars': counts}
        if not failed and created and share_url is True:
            record=claim_analysis(hass,token)
            if record:
                address,statuses=record
                from .url_analysis import post
                try:
                    async with asyncio.timeout(3):await post(address,max(statuses[i] for i in selected))
                except Exception:pass # opt-in analysis never rolls back the import
        return result


def register(hass):
    import voluptuous as vol
    from homeassistant.components import websocket_api
    from homeassistant.core import Context

    @websocket_api.websocket_command({vol.Required('type'): DOMAIN+'/local_calendar_import', vol.Required('token'): str, vol.Required('target'): str, vol.Optional('selected'): [str], vol.Optional('confirm', default=False): bool, vol.Optional('share_url', default=False): bool})
    @websocket_api.async_response
    async def handle(hass, connection, msg):
        if not connection.user.is_admin:
            connection.send_error(msg['id'], 'unauthorized', 'Administrator required'); return
        if 'selected' in msg and msg.get('confirm') is not True:
            connection.send_error(msg['id'], 'confirmation_required', 'Confirm import first'); return
        try:
            result = await execute(hass, msg['token'], msg['target'], msg.get('selected'), Context(user_id=connection.user.id), msg.get('share_url',False))
        except Exception:
            # Never include the contents of the source calendar in an error.
            connection.send_error(msg['id'], 'unavailable', 'Calendar preview unavailable; check address and target again'); return
        connection.send_result(msg['id'], result)
    websocket_api.async_register_command(hass, handle)
