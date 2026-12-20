"""Load only explicitly selected sources, with bounded input and date window."""
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util
from .data_paths import relocate_calendar
from .engine import parse_ics, unpack, LIMIT, day, event_id, dedup
from datetime import datetime, date
import asyncio
from aiohttp import ClientResponseError, ClientError

from collections.abc import Mapping

CALENDAR_TIMEOUT = 15

class CalendarReadError(ValueError):
    """Only fixed diagnostic codes may be logged."""
    def __init__(self, reason):
        self.reason = reason
        super().__init__('Calendar unavailable' if reason in ('missing','unknown','unavailable')
                         else 'Invalid calendar response')


async def _calendar_events(hass, value, start, end, now, zone):
    state = hass.states.get(value)
    if state is None:
        raise CalendarReadError('missing')
    if state.state in ('unavailable', 'unknown'):
        raise CalendarReadError(state.state)
    args = {'entity_id': value,
            'start_date_time': datetime.combine(start, datetime.min.time(), tzinfo=now.tzinfo).isoformat(),
            'end_date_time': datetime.combine(end, datetime.min.time(), tzinfo=now.tzinfo).isoformat()}
    async with asyncio.timeout(CALENDAR_TIMEOUT):
        result = await hass.services.async_call('calendar', 'get_events', args,
                                                blocking=True, return_response=True)
    payload = result.get(value) if isinstance(result, Mapping) else None
    rows = payload.get('events') if isinstance(payload, Mapping) else None
    if not isinstance(rows, (list, tuple)):
        raise CalendarReadError('invalid_response')
    events = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise CalendarReadError('invalid_event')
        title = row.get('summary')
        if title is None or isinstance(title, str) and not title.strip():
            continue
        if not isinstance(title, str):
            raise CalendarReadError('invalid_title')
        raw = row.get('start')
        try:
            if isinstance(raw, date):
                stamp = raw
            elif isinstance(raw, str):
                stamp = date.fromisoformat(raw) if len(raw)==10 else datetime.fromisoformat(raw)
            else:
                raise CalendarReadError('invalid_date')
            if isinstance(stamp, datetime) and stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=now.tzinfo)
            d = day(stamp, zone).isoformat()
        except (ValueError, OverflowError) as exc:
            raise CalendarReadError('invalid_date') from exc
        events.append(dict(id=event_id(value,d,title),date=d,title=title,
                           description=row.get('description') if isinstance(row.get('description'),str) else '',
                           location=row.get('location') if isinstance(row.get('location'),str) else '',categories=''))
    # A successful empty list is authoritative. Never commit a partial response.
    return dedup(events), None

async def load(hass, opts):
 now=dt_util.now(); zone=hass.config.time_zone; start=now.date()-timedelta(days=730); end=now.date()+timedelta(days=730)
 kind=opts['source']; value=opts['location']
 if kind=='calendar':
  return await _calendar_events(hass,value,start,end,now,zone)
 if kind=='file':
  def read():
   p=Path(relocate_calendar(hass,value)).expanduser(); p=p if p.is_absolute() else Path(hass.config.path(value))
   with p.open('rb') as f: return f.read(LIMIT+1)
  raw=await hass.async_add_executor_job(read)
 elif kind=='url':
  raw=await download(hass,value)
 else: raise ValueError('Invalid source')
 return await parse_raw(hass,raw,opts)

def validate_url(value):
  u=urlsplit(value)
  if u.scheme not in ('http','https') or not u.hostname or u.username or u.password: raise ValueError('Invalid URL')

async def download(hass,value):
  """Follow bounded HTTP(S) redirects only; never log the URL or query."""
  validate_url(value)
  headers={'User-Agent':'Mozilla/5.0 (compatible; AbfuhrInfoLokal/0.1.1; Home Assistant)','Accept':'text/calendar, application/zip, application/octet-stream, */*;q=0.5'}
  async with asyncio.timeout(30):
   for _ in range(6):
    async with async_get_clientsession(hass).get(value,allow_redirects=False,headers=headers) as r:
     if r.status in (301,302,303,307,308):
      target=r.headers.get('Location')
      if not target:raise ValueError('HTTP redirect without Location')
      target=urljoin(value,target);validate_url(target)
      if urlsplit(value).scheme=='https' and urlsplit(target).scheme!='https':raise ValueError('HTTPS downgrade refused')
      value=target;continue
     if r.status!=200:
      r.raise_for_status()
      raise ValueError(f'HTTP {r.status}')
     buf=bytearray()
     async for chunk in r.content.iter_chunked(65536):
      buf.extend(chunk)
      if len(buf)>LIMIT:raise ValueError('File exceeds size limit')
     return bytes(buf)
   raise ValueError('Too many HTTP redirects')

def error_detail(exc,lang='en'):
  """Localized, safe diagnostics; never disclose URL/query or response content."""
  de=lang=='de'
  if isinstance(exc,ClientResponseError):
   status=exc.status
   if status in (401,403):return f'HTTP {status} – '+('Server verweigert den Zugriff' if de else 'Server refused access')
   if status==404:return 'HTTP 404 – '+('Kalender nicht gefunden' if de else 'Calendar not found')
   if status==429:return 'HTTP 429 – '+('Zu viele Anfragen' if de else 'Too many requests')
   if status>=500:return f'HTTP {status} – '+('Serverfehler' if de else 'Server error')
   return f'HTTP {status} ({type(exc).__name__})' if status else type(exc).__name__
  if isinstance(exc,TimeoutError):return 'Zeitüberschreitung beim Abruf' if de else 'Download timed out'
  if isinstance(exc,ClientError):return ('HTTP-Verbindungsfehler' if de else 'HTTP connection error')+f' ({type(exc).__name__})'
  if isinstance(exc,ValueError):
   message=str(exc)
   known={
    'Invalid URL':'Ungültige URL', 'Invalid source':'Ungültige Datenquelle',
    'HTTP redirect without Location':'HTTP-Weiterleitung ohne Zieladresse',
    'HTTPS downgrade refused':'Unsichere Weiterleitung von HTTPS zu HTTP verweigert',
    'Too many HTTP redirects':'Zu viele HTTP-Weiterleitungen',
    'File exceeds size limit':'Datei überschreitet die zulässige Größe',
    'Calendar unavailable':'Lokaler Kalender nicht verfügbar',
    'Invalid calendar response':'Ungültige Antwort des lokalen Kalenders',
    'ZIP member not found':'Ausgewählte Kalenderdatei fehlt im Kalenderarchiv',
    'No ICS file':'Kalenderarchiv enthält keinen Kalender',
    'Invalid VCALENDAR':'Antwort enthält keinen gültigen Kalender',
    'Invalid ICS line':'Ungültige Zeile im Kalender',
    'Unbalanced ICS':'Ungültige Kalenderstruktur',
    'Unclosed ICS':'Unvollständige Kalenderstruktur',
    'Missing DTSTART':'Abfuhrtermin ohne Startdatum',
    'Event without usable title':'Abfuhrtermin ohne Titel',
    'Too many ZIP members':'Zu viele Dateien im Kalenderarchiv',
    'Unsafe ZIP member':'Unsicherer Dateieintrag im Kalenderarchiv',
    'ZIP size or duplicate member':'Kalenderarchiv zu groß oder doppelter Dateieintrag',
   }
   if message in known:return known[message] if de else {'Invalid VCALENDAR':'Response contains no valid calendar','No ICS file':'Archive contains no calendar file','ZIP member not found':'Selected calendar missing from archive'}.get(message,message.replace('ICS','calendar').replace('ZIP','archive'))
   if message.startswith('HTTP ') and message[5:].isdigit():return message
   return 'Ungültiger oder nicht unterstützter Kalender' if de else 'Invalid or unsupported calendar'
  return type(exc).__name__

async def parse_raw(hass,raw,opts):
 now=dt_util.now();zone=hass.config.time_zone;start=now.date()-timedelta(days=730);end=now.date()+timedelta(days=730)
 def parse():
  files=unpack(raw); member=opts.get('member')
  if len(files)>1 and not member:
   valid=[]
   for name,data in files.items():
    try:parse_ics(data,zone,start,end)
    except (ValueError,TypeError,KeyError,OverflowError):continue
    valid.append(name)
   if not valid:raise ValueError('Invalid VCALENDAR')
   if len(valid)>1:return [],valid
   member=valid[0]
  if member and member not in files: raise ValueError('ZIP member not found')
  return parse_ics(files[member] if member else next(iter(files.values())),zone,start,end),None
 return await hass.async_add_executor_job(parse)

async def inspect_calendars(hass,raw):
 """Validate every archive member with the same parser as the importer."""
 now=dt_util.now();zone=hass.config.time_zone;start=now.date()-timedelta(days=730);end=now.date()+timedelta(days=730)
 def inspect():
  files=unpack(raw);valid=[]
  for name,data in files.items():
   try:parse_ics(data,zone,start,end)
   except (ValueError,TypeError,KeyError,OverflowError):continue
   valid.append(name)
  if not valid:raise ValueError('Invalid VCALENDAR')
  return valid
 return await hass.async_add_executor_job(inspect)
