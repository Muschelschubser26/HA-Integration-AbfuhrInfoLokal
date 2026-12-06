"""Pure calendar, mapping and presentation logic; no Home Assistant dependencies."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from collections import defaultdict
import re, io, zipfile, fnmatch, hashlib, unicodedata
from dateutil.rrule import rrulestr

CATALOG = {
 'restmuell': ('Restmüll','Residual waste','#60656a',['*rest*muell*','*rest*abfall*','*haus*muell*','rest','*rest*muell*','*reste*muell*','*residual*waste*','*schwarz*tonne*']),
 'gelbe_tonne': ('Gelbe Tonne','Recycling packaging','#FFD700',['*wertstoff*','*gelb*tonne*','*gelb*sack*','lvp','*leichtverpackung*','*packaging*']),
 'papiertonne': ('Papiertonne','Paper','#2876c8',['*papier*','*pappe*','*karton*','*paper*']),
 'biotonne': ('Biotonne','Organic waste','#795035',['*bio*abfall*','*bio*muell*','*bio*tonne*','*organic*waste*']),
 'problemstoffsammlung': ('Problemstoffsammlung','Hazardous waste','#bc4141',['*problemstoff*','*schadstoff*','*sonder*muell*','*hazardous*waste*']),
 'sperrmuell': ('Sperrmüll','Bulky waste','#8b7668',['*sperr*muell*','*sperr*abfall*','*sperrgut*','*bulky*waste*']),
 'glas': ('Altglas','Glass','#388d72',['*altglas*','*glas*abholung*','glass']),
 'weihnachtsbaum': ('Weihnachtsbäume','Christmas trees','#40894a',['*weihnachts*baum*','*tannen*baum*','*christmas*tree*']),
 'gartenabfall': ('Gartenabfälle','Garden waste','#76983e',['*garten*abfall*','*gruen*schnitt*','*gruen*abfall*','*garden*waste*']),
 'elektroschrott': ('Elektroschrott','Electronic waste','#8265a4',['*elektro*schrott*','*elektro*altgeraet*','*electronic*waste*']),
}
LIMIT=8*1024*1024

def norm(s):
 s=unicodedata.normalize('NFC',str(s)).casefold().translate(str.maketrans({'ä':'ae','ö':'oe','ü':'ue'}))
 return re.sub(r'[\s_\-]+','',s)

def match(pattern, value, exact=False):
 p=norm(pattern); v=norm(value)
 if not p or not p.strip('*?') or len(p)>256: return False
 if exact: return p==v
 if '*' not in p and '?' not in p: return p in v
 # Only two wildcard characters have special meaning.
 return fnmatch.fnmatchcase(v, ''.join('[[]' if c=='[' else '[]]' if c==']' else c for c in p))

def classify(event, mappings, rules):
 title=event['title']; key=norm(title)
 if key in mappings: return [mappings[key]] if mappings[key] else []
 custom=set()
 for r in rules:
  if match(r['pattern'],event.get(r.get('field','title'),''),r.get('exact',False)): custom.add(r['type'])
 if custom: return sorted(custom)
 def detected(values):
  return [k for k,(_,_,_,patterns) in CATALOG.items() if any(match(p,v,exact=p in ('rest','lvp','glass')) for p in patterns for v in values)]
 # Descriptions are often generic instructions. Use only as a fallback.
 return detected([title,event.get('categories','')]) or detected([event.get('description','')])

def unpack(raw):
 if len(raw)>LIMIT: raise ValueError('File exceeds size limit')
 if not raw.startswith(b'PK'): return {'calendar.ics':raw}
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  files={}; total=0; seen=set()
  if len(z.infolist())>200: raise ValueError('Too many ZIP members')
  for i in z.infolist():
   name=i.filename.replace('\\','/')
   if name.startswith('/') or '..' in name.split('/') or ':' in name or i.flag_bits&1: raise ValueError('Unsafe ZIP member')
   if not i.is_dir():
    total+=i.file_size
    if total>LIMIT or name in seen: raise ValueError('ZIP size or duplicate member')
    seen.add(name);data=z.read(i)
    stripped=data.lstrip(b'\xef\xbb\xbf \r\n\t').rstrip().upper()
    if name.lower().endswith('.ics') or (stripped.startswith(b'BEGIN:VCALENDAR') and stripped.endswith(b'END:VCALENDAR') and stripped.count(b'BEGIN:VEVENT')==stripped.count(b'END:VEVENT')):files[name]=data
  if not files: raise ValueError('No ICS file')
  return files

def unescape(s):
 return re.sub(r'\\([nN,;\\])',lambda m:'\n' if m[1].lower()=='n' else m[1],s)

def parse_dt(value, params, zone):
 if re.fullmatch(r'\d{8}',value): return datetime.strptime(value,'%Y%m%d').date()
 tz=timezone.utc if value.endswith('Z') else ZoneInfo(params.get('TZID',zone).strip('"'))
 return datetime.strptime(value.rstrip('Z'),'%Y%m%dT%H%M%S').replace(tzinfo=tz)

def day(value,zone):
 if isinstance(value,datetime): return value.astimezone(ZoneInfo(zone)).date()
 return value

def event_id(uid,occ,title):
 return hashlib.sha256(f'{uid}\0{occ}\0{title}'.encode()).hexdigest()[:24]

def parse_ics(raw,zone,start,end):
 """Expand a bounded window, reject unsupported recurrence and malformed calendars."""
 try: s=raw.decode('utf-8-sig')
 except UnicodeDecodeError: s=raw.decode('cp1252')
 s=re.sub(r'\r?\n[ \t]','',s.replace('\r\n','\n'))
 lines=s.splitlines()
 if not lines or lines[0].strip().upper()!='BEGIN:VCALENDAR' or lines[-1].strip().upper()!='END:VCALENDAR': raise ValueError('Invalid VCALENDAR')
 blocks=[]; stack=[]; props=None
 for line in lines:
  if not line.strip(): continue
  key,sep,val=line.partition(':')
  if not sep: raise ValueError('Invalid ICS line')
  parts=key.split(';'); name=parts[0].upper(); params=dict((p.split('=',1)[0].upper(),p.split('=',1)[1]) for p in parts[1:] if '=' in p)
  if name=='BEGIN':
   stack.append(val.upper())
   if val.upper()=='VEVENT': props=defaultdict(list)
  elif name=='END':
   if not stack or stack.pop()!=val.upper(): raise ValueError('Unbalanced ICS')
   if val.upper()=='VEVENT': blocks.append(props); props=None
  elif props is not None and stack[-1]=='VEVENT': props[name].append((val,params))
 if stack: raise ValueError('Unclosed ICS')
 def get(p,k,default=''): return p[k][-1][0] if p.get(k) else default
 def dt(p,k): return parse_dt(*p[k][-1],zone)
 def ident(p): return get(p,'UID') or hashlib.sha256(str(dict(p)).encode()).hexdigest()
 def seq(p): return (int(get(p,'SEQUENCE','0')),get(p,'DTSTAMP'))
 masters={}; overrides={}
 for p in blocks:
  u=ident(p); key=(u,dt(p,'RECURRENCE-ID').isoformat()) if p.get('RECURRENCE-ID') else u
  target=overrides if isinstance(key,tuple) else masters
  if key not in target or seq(p)>=seq(target[key]): target[key]=p
 out=[]
 def emit(p,u,occ,identity=None):
  if get(p,'STATUS').upper()=='CANCELLED': return
  d=day(occ,zone)
  if not start<=d<=end: return
  title=unescape(get(p,'SUMMARY')).strip() or unescape(get(p,'DESCRIPTION')).strip() or unescape(get(p,'CATEGORIES')).strip()
  if not title: raise ValueError('Event without usable title')
  out.append(dict(id=event_id(u,identity or occ.isoformat(),''),date=d.isoformat(),title=title,description=unescape(get(p,'DESCRIPTION')),categories=unescape(get(p,'CATEGORIES')),location=unescape(get(p,'LOCATION')),source_uid=event_id(u,identity or (occ.isoformat() if p.get('RRULE') or p.get('RDATE') else ''),'')))
 for u,p in masters.items():
  if get(p,'STATUS').upper()=='CANCELLED': continue
  if not p.get('DTSTART'): raise ValueError('Missing DTSTART')
  first=dt(p,'DTSTART'); occurrences=[first]
  if p.get('RRULE'):
   if len(p['RRULE'])!=1: raise ValueError('Multiple RRULE not supported')
   isdate=not isinstance(first,datetime); base=datetime.combine(first,time.min) if isdate else first
   bound1=datetime.combine(start-timedelta(days=2),time.min,tzinfo=base.tzinfo); bound2=datetime.combine(end+timedelta(days=2),time.max,tzinfo=base.tzinfo)
   rule=rrulestr(get(p,'RRULE'),dtstart=base)
   occurrences=[]
   for i,x in enumerate(rule.xafter(bound1, count=20001,inc=True)):
    if x>bound2: break
    if i>=20000: raise ValueError('Recurrence limit')
    occurrences.append(x.date() if isdate else x)
  for val,pa in p.get('RDATE',[]): occurrences.extend(parse_dt(v,pa,zone) for v in val.split(','))
  excluded={parse_dt(v,pa,zone).isoformat() for val,pa in p.get('EXDATE',[]) for v in val.split(',')}
  for occ in occurrences:
   k=(u,occ.isoformat())
   if k in overrides: continue
   if occ.isoformat() not in excluded: emit(p,u,occ)
 for (u,rid),p in overrides.items():
  if any(pa.get('RANGE') for _,pa in p['RECURRENCE-ID']): raise ValueError('RANGE overrides unsupported')
  if get(p,'STATUS').upper()!='CANCELLED': emit(p,u,dt(p,'DTSTART'),rid)
 return dedup(out)

def dedup(events):
 # A collection type on the same day is one collection in the UI.
 return sorted({(x['date'],norm(x['title'])):x for x in events}.values(),key=lambda x:(x['date'],x['title']))

def model(events, now, options, history, lang='de', allow_assume=True):
 today=now.date(); mappings=options.get('mappings',{}); rules=options.get('rules',[]); custom=options.get('types',{}); cutoff=options.get('cutoff','12:00'); modes=options.get('modes',{}); per=options.get('cutoffs',{}); de=lang=='de'
 grouped=defaultdict(list); unknown=set(); new_history=dict(history)
 for e in events:
  choices=classify(e,mappings,rules)
  if len(choices)!=1:
   if norm(e['title']) not in mappings or choices: unknown.add(e['title'])
   continue
  k=choices[0]; d=date.fromisoformat(e['date']); eid=f'{k}:{d.isoformat()}'
  h=history.get(eid,{}); status=h.get('status')
  if status=='missed' and h.get('replacement_date'):d=date.fromisoformat(h['replacement_date'])
  mode=modes.get(k,options.get('mode','either'))
  due=d==today and now.time()>=time.fromisoformat(per.get(k,cutoff))
  if allow_assume and not status and due and mode in ('either','time'):
   status='assumed'; new_history[eid]={'status':status,'date':d.isoformat(),'at':now.isoformat()}
  if allow_assume and not status and d==today and mode=='confirmation':
   status='pending_override'; new_history[eid]={'status':status,'date':d.isoformat(),'at':now.isoformat()}
  if status in ('confirmed','assumed','closed') or (d<today and status not in ('missed','pending_override')): continue
  name,color=(custom.get(k,{}).get('name') or (CATALOG[k][0 if de else 1] if k in CATALOG else k), custom.get(k,{}).get('color') or (CATALOG[k][2] if k in CATALOG else '#78909c'))
  days=(d-today).days; txt=('Überfällig' if de else 'Overdue') if days<0 else (('Heute' if de else 'Today') if days==0 else ('Morgen' if de else 'Tomorrow') if days==1 else (f'In {days} Tagen' if de else f'In {days} days'))
  grouped[k].append(dict(type=k,name=name,color=color,date=d.isoformat(),days=days,text=txt,id=eid,status=status or 'pending',image=custom.get(k,{}).get('image',''),**({'original_date':eid.split(':',1)[1]} if h.get('replacement_date') else {})))
 known=set(grouped)|set(options.get('enabled',[]))|{x for x in mappings.values() if x}|{k for e in events for k in classify(e,mappings,rules) if len(classify(e,mappings,rules))==1}
 upcoming=[]; rows=[]
 for k in sorted(known):
  entries=sorted({x['id']:x for x in grouped[k]}.values(),key=lambda x:x['date']); upcoming+=entries
  if entries: rows.append(entries[0]); continue
  rows.append(dict(type=k,name=custom.get(k,{}).get('name') or (CATALOG[k][0 if de else 1] if k in CATALOG else k),color=custom.get(k,{}).get('color') or (CATALOG[k][2] if k in CATALOG else '#78909c'),date=None,days=None,text='Kein Termin bekannt' if de else 'No known collection',image=custom.get(k,{}).get('image','')))
 upcoming.sort(key=lambda x:(x['date'],x['name'].casefold(),x['type'])); rows.sort(key=lambda x:(x['days'] is None,x['days'] or 0,x['name']))
 urgent=[x for x in upcoming if x['days']<=1]; next_rows=urgent or ([x for x in upcoming if x['date']==upcoming[0]['date']] if upcoming else [])
 return dict(rows=rows,upcoming=upcoming,next=next_rows,unknown=sorted(unknown),last=max((e['date'] for e in events),default=None)),new_history
