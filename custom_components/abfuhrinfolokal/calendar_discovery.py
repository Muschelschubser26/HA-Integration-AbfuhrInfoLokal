"""Conservative, provider-independent year discovery. Never guess area IDs."""
import re
from calendar import monthrange
from urllib.parse import urlsplit, urlunsplit, unquote_plus, quote
from datetime import date

YEAR_KEYS={'year','jahr','periode','period','calendaryear','kalenderjahr','abfalljahr','saison','season','collectionyear','timeperiod','datefrom','dateto','startdate','enddate','from','to','y','yr','calendar','abfuhrjahr','abfuhrperiode','collectionperiod','yearfrom','yearto','startyear','endyear','date','dates','zeitraum','datum'}

def _pattern(url, reference=None):
    reference=reference or date.today().year
    try: u=urlsplit(url)
    except (ValueError,TypeError): return None
    parts=u.query.split('&'); hits=[]
    def detect(value,short=False):
        years=re.findall(r'(?<!\d)(?:19\d{2}|20\d{2}|21\d{2})(?:(?=\d{4}(?!\d))|(?!\d))',value)
        ys={int(y) for y in years if 1900<=int(y)<=2199}
        if len(ys)==1:return ys.pop(),False
        if short and re.fullmatch(r'\d{2}',value):
            y=min((reference//100*100+int(value)+i for i in (-100,0,100)),key=lambda y:abs(y-reference))
            if 1900<=y<=2199:return y,True
        return None
    for i,part in enumerate(parts):
        key,sep,val=part.partition('='); k=re.sub(r'[^a-z]','',unquote_plus(key).casefold())
        decoded=unquote_plus(val)
        if sep and k in YEAR_KEYS:
            if (hit:=detect(decoded,True)):hits.append((i,hit))
        elif sep and k in {'file','filename','calendarfile','kalenderdatei','ics','download','path'} and re.search(r'(?:abfall|abfuhr|calendar|kalender|collection|waste|schedule)[^/]*\.(?:ics|zip)$',decoded,re.I):
            if (hit:=detect(decoded)):hits.append((i,hit))
    if hits:
        if len({h[1][0] for h in hits})!=1:return None
        year=hits[0][1][0]
        for i,(_,short) in hits:
            key,_,val=parts[i].partition('='); decoded=unquote_plus(val)
            if short:changed='<YY>'
            else:changed=re.sub(r'(?<!\d)'+str(year)+r'(?=\d{4}(?!\d)|(?!\d))','<YYYY>',decoded)
            # Keep original encoded bytes when the digits themselves are unencoded.
            if short and val==decoded:val='<YY>'
            elif val==decoded:val=changed
            else:val=quote(changed,safe='<>')
            parts[i]=key+'='+val
        return year,urlunsplit((u.scheme,u.netloc,u.path,'&'.join(parts),u.fragment))
    # A standalone year in a path or a calendar-labelled filename is safer than an arbitrary ID.
    candidates=[]
    for m in re.finditer(r'(?<!\d)(19\d{2}|20\d{2}|21\d{2})(?!\d)',u.path):
        if (u.path[m.start()-1:m.start()]=='/' and (u.path[m.end():m.end()+1] in ('/','') or re.fullmatch(r'\.(?:ics|zip)',u.path[m.end():],re.I)) or re.search(r'(?:abfuhr|abfall|kalender|calendar|waste|collection|entsorgung|schedule)[_-]?$' ,u.path[:m.start()],re.I) or re.search(r'(?:calendar|kalender|abfuhr|abfall|waste|collection|schedule)[^/]*\.(?:ics|zip)$',u.path.rsplit('/',1)[-1],re.I)):
            candidates.append(m)
    if len(candidates)==1:
        m=candidates[0];return int(m.group()),urlunsplit((u.scheme,u.netloc,u.path[:m.start()]+'<YYYY>'+u.path[m.end():],u.query,u.fragment))
    m=re.search(r'(?:kalender|calendar|abfall|abfuhr|waste|collection)[_-](\d{2})(?=\.ics$|\.zip$|/)',u.path,re.I)
    if m and (hit:=detect(m.group(1),True)):
        a,b=m.span(1);return hit[0],urlunsplit((u.scheme,u.netloc,u.path[:a]+'<YY>'+u.path[b:],u.query,u.fragment))
    return None

def _period_pattern(url):
    """Only explicit adjacent-year periods, not unrelated numeric identifiers."""
    try:u=urlsplit(url)
    except (ValueError,TypeError):return None
    if u.scheme not in ('http','https') or not u.netloc:return None
    parts=u.query.split('&');hits=[]
    for i,part in enumerate(parts):
        key,sep,val=part.partition('=');name=re.sub(r'[^a-z]','',unquote_plus(key).casefold());decoded=unquote_plus(val)
        if not sep or name not in YEAR_KEYS|{'file','filename','calendarfile','kalenderdatei'}:continue
        ys=[int(x) for x in re.findall(r'(?<!\d)(?:19\d{2}|20\d{2}|21\d{2})(?=\d{4}(?!\d)|(?!\d))',decoded)]
        if ys:hits.append((i,key,decoded,ys,val))
    years=sorted({y for _,_,_,ys,_ in hits for y in ys})
    # A conflict such as year=2026&jahr=2027 is not a period.
    explicit=any(len(set(ys))==2 for _,_,_,ys,_ in hits) or any(re.sub(r'[^a-z]','',unquote_plus(k).casefold()) in {'from','to','datefrom','dateto','startdate','enddate','yearfrom','yearto','startyear','endyear'} for _,k,_,_,_ in hits)
    if len(years)==2 and years[1]==years[0]+1 and explicit:
        for i,k,d,ys,original in hits:
            out=re.sub(r'(?<!\d)('+str(years[0])+'|'+str(years[1])+r')(?=\d{4}(?!\d)|(?!\d))',lambda m:'<Y'+str(int(m.group())-years[0])+'>',d)
            parts[i]=k+'='+(out if original==d else quote(out,safe='<>'))
        return years[0],urlunsplit((u.scheme,u.netloc,u.path,'&'.join(parts),u.fragment))
    # Year spans in a calendar filename, including 2026-27 and 26-27.
    path=u.path; m=re.search(r'(?i)(?:calendar|kalender|abfuhr|abfall|waste|collection|schedule)[^/]*?(?<!\d)(\d{4}|\d{2})[-_](\d{4}|\d{2})(?=\.(?:ics|zip)$|/)',path)
    if m:
        a,b=m.groups();ref=date.today().year; y=int(a) if len(a)==4 else min((ref//100*100+int(a)+i for i in (-100,0,100)),key=lambda y:abs(y-ref));z=int(b) if len(b)==4 else y+1 if int(b)==(y+1)%100 else -1
        if 1900<=y<=2198 and z==y+1:
            path=path[:m.start(1)]+('<Y0>' if len(a)==4 else '<S0>')+path[m.end(1):m.start(2)]+('<Y1>' if len(b)==4 else '<S1>')+path[m.end(2):]
            return y,urlunsplit((u.scheme,u.netloc,path,u.query,u.fragment))
    return None

def _short_period(url):
    try:u=urlsplit(url)
    except (ValueError,TypeError):return None
    parts=u.query.split('&');ref=date.today().year
    for i,part in enumerate(parts):
        key,sep,val=part.partition('=');name=re.sub(r'[^a-z]','',unquote_plus(key).casefold())
        if name not in {'periode','period','season','saison','zeitraum','timeperiod','collectionperiod','abfuhrperiode','year','jahr'}:continue
        m=re.fullmatch(r'(\d{4}|\d{2})([-/])(\d{2})',unquote_plus(val))
        if not m:continue
        a,sep2,b=m.groups();y=int(a) if len(a)==4 else min((ref//100*100+int(a)+j for j in (-100,0,100)),key=lambda x:abs(x-ref))
        if int(b)!=(y+1)%100:continue
        replacement=('<Y0>' if len(a)==4 else '<S0>')+sep2+'<S1>';parts[i]=key+'='+ (replacement if unquote_plus(val)==val else quote(replacement,safe='<>'))
        return y,urlunsplit((u.scheme,u.netloc,u.path,'&'.join(parts),u.fragment))
    return None

def pattern(url):return _period_pattern(url) or _short_period(url) or _pattern(url)

def year_of_url(url):
    p=pattern(url);return p[0] if p else None

def next_year_url(url):
    p=pattern(url)
    if not p:return None
    year,template=p
    for marker,value in [('<YYYY>',str(year+1)),('<YY>',f'{(year+1)%100:02d}'),('<Y0>',str(year+1)),('<Y1>',str(year+2)),('<S0>',f'{(year+1)%100:02d}'),('<S1>',f'{(year+2)%100:02d}')]:template=template.replace(marker,value)
    # Preserve a valid leap-day range after advancing one year.
    template=re.sub(r'(?<!\d)(\d{4})(-?)02\2(29)(?!\d)',lambda m:m.group(1)+m.group(2)+'02'+m.group(2)+str(min(29,monthrange(int(m.group(1)),2)[1])).zfill(2),template)
    return template

def same_calendar(a,b):
    if not a or not b:return False
    if a==b:return True
    p,q=pattern(a),pattern(b)
    return bool(p and q and (p[1]==q[1] or next_year_url(a)==b or next_year_url(b)==a))

def _advertised_links(raw,url):
    """Follow only explicitly advertised, same-origin calendar links, never guess IDs."""
    from html.parser import HTMLParser
    from urllib.parse import urljoin
    if not isinstance(raw,bytes):return []
    # Explicit ICS URL properties may advertise another calendar, too.
    if b'BEGIN:VCALENDAR' in raw[:1024].upper():
        urls=[]
        for line in raw.decode('utf-8','replace').replace('\r\n ','').splitlines():
            if re.match(r'(?i)^(?:URL|X-WR-CALURL|LINK)(?:;[^:]*)?:',line):
                href=line.split(':',1)[1].strip();target=urljoin(url,href)
                try:u=urlsplit(target);base=urlsplit(url)
                except ValueError:continue
                if u.scheme==base.scheme and u.netloc==base.netloc and re.search(r'\.(?:ics|zip)(?:$|[?#])|/ical(?:endar)?(?:[/.?]|$)',target,re.I):urls.append(target)
        return list(dict.fromkeys(urls))[:16]
    if b'<' not in raw[:1024]:return []
    class Links(HTMLParser):
        def __init__(self):super().__init__();self.urls=[]
        def handle_starttag(self,tag,attrs):
            if tag not in ('a','link'):return
            attrs=dict(attrs);href=attrs.get('href','')
            if not href or not (re.search(r'\.(?:ics|zip)(?:$|[?#])|/ical(?:endar)?(?:[/.?]|$)',href,re.I) or attrs.get('type')=='text/calendar' or re.search(r'(?:abfallkalender|abfuhrkalender|collection|calendar|kalender).*(?:download|year=|jahr=|periode=)',href,re.I)):return
            try:target=urljoin(url,href);u=urlsplit(target);base=urlsplit(url)
            except ValueError:return
            if u.scheme==base.scheme and u.netloc==base.netloc and not u.username and not u.password:
                self.urls.append(target)
    parser=Links();parser.feed(raw.decode('utf-8','replace'));return list(dict.fromkeys(parser.urls))[:16]

async def discover(hass,url,download=None,diagnostics=None):
    """One bounded discovery/validation pipeline for interactive and automatic checks."""
    from .source import download as fetch,parse_raw
    download=download or fetch;result=[];seen=set();visited=set()
    try:
        from homeassistant.util import dt as dt_util
        current_year=dt_util.now().year
    except (ImportError,AttributeError):current_year=date.today().year
    try:
        u=urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password:return []
    except (TypeError,ValueError):return []
    year=year_of_url(url);following=next_year_url(url)
    queue=[(url,None)]+([(following,year+1)] if following else [])
    while queue and len(visited)<16:
        candidate,expected=queue.pop(0)
        if candidate in visited:continue
        visited.add(candidate)
        try:raw=await download(hass,candidate)
        except Exception:continue
        if diagnostics is not None:diagnostics.append('reachable')
        try:
            rows,members=await parse_raw(hass,raw,{})
            if members:
                parsed=[]
                for member in members:
                    try:
                        events,_=await parse_raw(hass,raw,{'member':member});parsed.append((member,events))
                    except Exception:continue
            else:parsed=[(None,rows)]
        except Exception:
            for link in _advertised_links(raw,candidate):
                if link in visited:continue
                queue.append((link,expected))
                linked_year=year_of_url(link)
                if expected is None and linked_year is not None and linked_year==(year or current_year):
                    following_link=next_year_url(link)
                    if following_link and following_link not in visited:queue.append((following_link,linked_year+1))
            continue
        for link in _advertised_links(raw,candidate):
            if link not in visited:
                queue.append((link,None))
                ly=year_of_url(link);nxt=next_year_url(link)
                if ly is not None and ly==(year or current_year) and nxt not in visited:queue.append((nxt,ly+1))
        for member,rows in parsed:
            years=sorted({int(e['date'][:4]) for e in rows})
            if expected:
                period=pattern(candidate);spans=bool(period and any(x in period[1] for x in ('<Y1>','<S1>')))
                if not (expected in years or spans and expected+1 in years):continue
                if spans and max(years,default=0)<expected+1 and any(c['member']==member and same_calendar(c['url'],candidate) and c['events']==rows for c in result):continue
            signature=tuple(sorted((e['date'],e['title'],e.get('location',''),str(e.get('categories','')),e.get('description','')) for e in rows))
            # Do not collapse distinct district URLs or named archive members merely because their dates coincide.
            identity=(pattern(candidate)[1] if pattern(candidate) else candidate,member,signature)
            if identity in seen and rows:continue
            seen.add(identity)
            result.append({'url':candidate,'member':member,'raw':raw,'events':rows,'years':years})
    return result

def same_member(old,new):
    if old==new:return True
    if not old or not new:return False
    return same_calendar('https://archive.invalid/'+old,'https://archive.invalid/'+new)
