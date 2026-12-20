"""Optional, isolated URL analysis. Never send without explicit per-address consent.

Only the original, approved address and an integer result leave this module.
Recognition requires a downloaded and validated successor calendar.
"""
import asyncio
import ipaddress
import re
import time
from urllib.parse import urlsplit, parse_qsl
from .calendar_discovery import next_year_url, same_calendar, same_member, year_of_url

ENDPOINT = 'https://abfuhrinfolokal.gehtdoch.eu/url_analyse.php'
MAX_LENGTH = 255
MAX_ATTEMPTS = 5
RETRY_SECONDS = 900
TIMEOUT_SECONDS = 10
CONSENT = 'url_analysis_consent'
EVENTS = 'url_analysis_events'


def eligible(url):
    if not isinstance(url,str) or not 0<len(url)<=MAX_LENGTH or re.search(r'[^\x21-\x7e]',url):return False
    try:
        p=urlsplit(url); host=(p.hostname or '').rstrip('.').lower(); port=p.port
        if p.scheme not in ('http','https') or not host or '.' not in host or p.username is not None or p.password is not None or '#' in url or '\\' in url:return False
        try:ipaddress.ip_address(host);return False
        except ValueError:pass
        if not re.fullmatch(r'[a-z0-9.-]+',host) or host.endswith(('.local','.localhost','.internal','.test','.invalid','.lan','.home','.onion')):return False
        if any(re.search(r'token|password|passwd|secret|api.?key|auth|session|signature|email',k,re.I) for k,_ in parse_qsl(p.query.replace(';','&'),keep_blank_values=True)):return False
        return True
    except (ValueError,TypeError):return False


def recognition(url, candidates, chosen=None):
    if not candidates:return -1
    target=(chosen or {}).get('url',url)
    member=(chosen or {}).get('member')
    # The manually entered address is never evidence of automatic discovery.
    # A validated distinct successor is required, including when the old
    # calendar was already removed by the provider.
    bases=[url]+[c['url'] for c in candidates if c.get('url') and same_calendar(c['url'],target) and same_member(c.get('member'),member)]
    for base in dict.fromkeys(bases):
        year=year_of_url(base); successor=next_year_url(base)
        if not year or not successor or successor==url:continue
        if any(c.get('url')==successor and year+1 in c.get('years',[]) and same_member(c.get('member'),member) for c in candidates):return 1
    return 0


def set_consent(options,url,enabled,status):
    """Called exclusively at the final save; an unchecked address revokes it."""
    approvals=options.setdefault(CONSENT,{})
    events=options.setdefault(EVENTS,{})
    if enabled is True and eligible(url) and status in (-1,0,1):
        from uuid import uuid4
        approvals[url]=status
        record=events.get(url)
        if record is None:record=events[url]={'epoch':uuid4().hex,'results':[]}
        record['results'].append(status)
    else:
        approvals.pop(url,None);events.pop(url,None)


async def post(url,status):
    # Dedicated client: no HA cookies, proxy credentials, redirects or user identifiers.
    import aiohttp
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT_SECONDS),cookie_jar=aiohttp.DummyCookieJar(),trust_env=False,skip_auto_headers={'User-Agent'}) as session:
        async with session.post(ENDPOINT,json={'url':url,'status':status},headers={'X-AbfuhrInfoLokal':'URL-Submission'},allow_redirects=False) as response:
            return response.status


class SubmissionQueue:
    def __init__(self,store,approvals,send=post,clock=time.time,events=None):
        self.store=store; self.approvals=approvals; self.send=send; self.clock=clock; self.events=events; self.wakeup=asyncio.Event()

    async def tick(self):
        """Persist attempt before sending, so restart cannot reset retry budget."""
        state=await self.store.async_load() or {}; approved=self.approvals()
        current={u:s for u,s in approved.items() if eligible(u) and type(s) is int and s in (-1,0,1)}
        events={u:e for u,e in (self.events() if self.events else {}).items() if u in current}
        current={u:s for u,s in current.items() if u not in events}
        updated={u:state.get(u) if isinstance(state.get(u),dict) and state[u].get('status')==s else {'status':s,'attempts':0,'next':0,'done':False} for u,s in current.items()}
        # Event counters stay local. The wire protocol remains only URL + status.
        event_state={}
        for url,record in events.items():
            previous=state.get('_events',{}).get(url,{})
            event_state[url]=previous if previous.get('epoch')==record['epoch'] else {'epoch':record['epoch'],'completed':0,'attempts':0,'next':0}
        if event_state:updated['_events']=event_state
        if updated!=state:await self.store.async_save(updated)
        for url,item in updated.items():
            if url=='_events':continue
            if item['done'] or item['attempts']>=MAX_ATTEMPTS or item['next']>self.clock():continue
            if self.approvals().get(url)!=item['status']:continue
            item['attempts']+=1; item['next']=self.clock()+RETRY_SECONDS
            await self.store.async_save(updated)
            if self.approvals().get(url)!=item['status']:continue
            try:
                async with asyncio.timeout(TIMEOUT_SECONDS):code=await self.send(url,item['status'])
                if 200<=code<300 or code in (400,413,422):item['done']=True
            except Exception:pass
            if item['done']:await self.store.async_save(updated)

        for url,record in events.items():
            item=event_state[url];results=record['results']
            if item['completed']>=len(results) or item['next']>self.clock():continue
            status=results[item['completed']]
            def still_approved():
                return url in self.approvals() and self.events().get(url,{}).get('epoch')==record['epoch']
            if not still_approved():continue
            if item['attempts']>=MAX_ATTEMPTS:
                item.update(completed=item['completed']+1,attempts=0,next=0)
                await self.store.async_save(updated);continue
            item['attempts']+=1;item['next']=self.clock()+RETRY_SECONDS
            await self.store.async_save(updated)
            if not still_approved():continue
            try:
                async with asyncio.timeout(TIMEOUT_SECONDS):code=await self.send(url,status)
                if 200<=code<300 or code in (400,413,422):
                    item.update(completed=item['completed']+1,attempts=0,next=0)
                    await self.store.async_save(updated)
            except Exception:pass

        deadlines=[v['next'] for k,v in updated.items() if k!='_events'
                   and not v['done'] and v['attempts']<MAX_ATTEMPTS
                   and self.approvals().get(k)==v['status']]
        deadlines.extend(v['next'] for k,v in event_state.items()
                         if v['completed']<len(events[k]['results']) and k in self.approvals()
                         and self.events().get(k,{}).get('epoch')==events[k]['epoch'])
        return min(deadlines,default=None)

    def wake(self):
        self.wakeup.set()

    async def run(self):
        """Sleep until an actual approved submission is due, not every 30s."""
        while True:
            self.wakeup.clear()
            try:due=await self.tick()
            except Exception:due=self.clock()+RETRY_SECONDS
            if due is None:
                await self.wakeup.wait()
            else:
                try:await asyncio.wait_for(self.wakeup.wait(),max(.1,due-self.clock()))
                except TimeoutError:pass

# Localized strings mirrored in HA native fallback translations; parity covered by tests.
CONSENT_TEXT = {'de': ('Internet-URL an AbfuhrInfoLokal übermitteln, um die Analyse für Deinen Jahreswechsel optimieren zu können', 'Die Übermittlung ist freiwillig. Es werden ausschließlich die angegebene Kalender-URL und das Ergebnis der automatischen Jahreswechsel-Erkennung übermittelt. Es werden keine weiteren Daten aus Home Assistant, keine Geräteinformationen und keine Nutzungsdaten übertragen. Die übermittelten Informationen dienen ausschließlich der Verbesserung der automatischen Jahreswechsel-Erkennung. Die IP-Adresse kann technisch bedingt durch den Hosting-Provider in Serverprotokollen gespeichert werden. AbfuhrInfoLokal speichert und analysiert diese IP-Adresse nicht. Gib nur öffentlich zugängliche Kalender-URLs ohne persönliche Daten oder Zugangsdaten frei.'), 'en': ('Submit the internet URL to AbfuhrInfoLokal to improve the analysis for your year change', 'Submission is voluntary. Only the specified calendar URL and the result of automatic year-change recognition are transmitted. No other Home Assistant data, device information or usage data are transmitted. The information is used exclusively to improve automatic year-change recognition. The hosting provider may record the IP address in server logs for technical reasons. AbfuhrInfoLokal does not store or analyse this IP address. Only approve publicly accessible calendar URLs without personal data or credentials.')}

def consent_text(lang):
    return CONSENT_TEXT.get(lang,CONSENT_TEXT["de"])
