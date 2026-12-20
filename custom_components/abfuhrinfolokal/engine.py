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
SPECIAL_TYPES = {'restmuell_fortnight': ('Restmüll 2-/4-Radbehälter 14-täglich', 'Residual waste 2/4-wheel bin fortnightly', '#60656a', 'bin_gray'), 'restmuell_weekly': ('Restmüll 4-Radbehälter wöchentlich', 'Residual waste 4-wheel container weekly', '#60656a', 'container_gray'), 'biomuell_fortnight': ('Biomüll 2-/4-Radbehälter 14-täglich', 'Organic waste 2/4-wheel bin fortnightly', '#795035', 'bin_brown'), 'green_fortnight': ('Grüne Tonne plus 2-/4-Radbehälter 14-täglich', 'Green bin plus 2/4-wheel fortnightly', '#40894a', 'bin_green'), 'green_weekly': ('Grüne Tonne plus 4-Radbehälter wöchentlich', 'Green bin plus 4-wheel container weekly', '#40894a', 'container_green'), 'combined_weekly': ('Rest-/Biomüll 4-Radbehälter wöchentlich', 'Residual/organic waste 4-wheel container weekly', '#60656a', 'combined_container'), 'glassbox': ('Glasbox', 'Glass box', '#388d72', 'glassbox'), 'gruen_schnitt': ('Grünschnitt', 'Green cuttings', '#76983e', 'gruen_schnitt'), 'alttextilien': ('Alttextilien + Schuhe (2-wöchentlich)', 'Used textiles and shoes (fortnightly)', '#8265a4', 'alttextilien'), 'altholz': ('Altholz', 'Waste wood', '#795035', 'altholz'), 'bulky_wood': ('Sperrmüll + Altholz', 'Bulky waste and wood', '#8b7668', 'bulky_wood'), 'schadstoffe': ('Schadstoffe', 'Hazardous materials', '#bc4141', 'problemstoffsammlung')}
SPECIAL_TYPES.update({'green_bin': ('Grüne Tonne','Green bin','#40894a','bin_green'), 'biomuell_container': ('Biomüll 4-Radbehälter','Organic waste 4-wheel container','#795035','container_brown')})
for _key,_de,_en in [('restmuell_weekly','Restmüll 4-Radbehälter','Residual waste 4-wheel container'),('green_fortnight','Grüne Tonne plus','Green bin plus'),('green_weekly','Grüne Tonne plus 4-Radbehälter','Green bin plus 4-wheel container'),('alttextilien','Alttextilien + Schuhe','Used textiles and shoes')]:
    SPECIAL_TYPES[_key]=(_de,_en,*SPECIAL_TYPES[_key][2:])
LEGACY_TYPES={'restmuell_fortnight','biomuell_fortnight','combined_weekly','schadstoffe'}
CATALOG.update({k:(v[0],v[1],v[2],[]) for k,v in SPECIAL_TYPES.items()})
# Stable waste categories; custom names are classified for presentation only.
# Grouping never changes a mapping, entity ID or collection type.
TYPE_GROUPS = {
 'restmuell_fortnight':'restmuell','restmuell_weekly':'restmuell',
 'biomuell_container':'biotonne','green_bin':'green','biomuell_fortnight':'biotonne','green_fortnight':'green','green_weekly':'green',
 'combined_weekly':'combined','glassbox':'glas','gruen_schnitt':'gartenabfall',
 'bulky_wood':'sperrmuell','schadstoffe':'problemstoffsammlung',
}

def remaining_counts(upcoming, types=None):
    """Count pending non-manual collections in one pass, without changing row order.

    If types are supplied, keep their order and zero counts; otherwise return
    only types with pending collections (as used in the source preview).
    """
    counts = {} if types is None else dict.fromkeys(types, 0)
    for event in upcoming:
        kind = event['type']
        if types is not None and kind not in counts:
            continue
        if event['days'] >= 0 and not event.get('manual_id'):
            counts[kind] = counts.get(kind, 0) + 1
    return counts


def waste_group(kind, name, lang='de'):
    base=kind
    if kind not in CATALOG:
        matches=classify({'title':name},{},[])
        base=matches[0] if len(matches)==1 else 'other'
    group=TYPE_GROUPS.get(base,base)
    labels={'green':('Grüne Tonne','Green bin'),'combined':('Rest-/Biomüll','Residual/organic waste'), 'other':('Sonstige','Other')}
    return labels.get(group,CATALOG.get(group,labels['other']))[lang=='en']

def ordered_waste_names(options, lang='de'):
    idx=lang=='en'
    referenced=set(options.get('enabled',[]))|set(options.get('types',{}))|set(options.get('mappings',{}).values())
    referenced.update(r.get('type') for r in options.get('rules',[]))
    for src in options.get('sources',{}).values():referenced.update(src.get('mappings',{}).values())
    names={k:v[idx] for k,v in CATALOG.items() if k not in LEGACY_TYPES or k in referenced}
    names.update({k:v.get('name') or names.get(k,k) for k,v in options.get('types',{}).items()})
    def key(s):
        return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
    return dict(sorted(names.items(),key=lambda x:(key(waste_group(*x,lang)),key(x[1]),x[0])))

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
 if event.get('manual_type'):return [event['manual_type']]
 if '_ail_resolved_types' in event:return event['_ail_resolved_types']
 title=event['title']; key=norm(title)
 if key in mappings: return [mappings[key]] if mappings[key] else []
 custom=set()
 for r in rules:
  if match(r['pattern'],event.get(r.get('field','title'),''),r.get('exact',False)): custom.add(r['type'])
 if custom: return sorted(custom)
 # Specific container variants precede generic aliases; do not merge collection cycles.
 four='4radbehaelter' in key and '2/4radbehaelter' not in key
 fortnight='14taeglich' in key or '2woechentlich' in key
 if 'alttextilien' in key and 'schuhe' in key:return ['alttextilien']
 if 'glasbox' in key:return ['glassbox']
 if 'gruenschnitt' in key:return ['gruen_schnitt']
 if 'sperrmuell' in key and 'altholz' in key:return ['bulky_wood']
 if key=='altholz':return ['altholz']
 if key=='schadstoffe':return ['problemstoffsammlung']
 if 'rest' in key and 'biomuell' in key:return []
 if 'gruenetonneplus' in key:
  return ['green_weekly' if four else 'green_fortnight']
 if 'gruenetonne' in key:return ['green_bin']
 if 'restmuell' in key:
  if four:return ['restmuell_weekly']
 if 'biomuell' in key and four:return ['biomuell_container']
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
  unmapped=len(choices)!=1
  if unmapped:
   if (norm(e['title']) in mappings or e.get('_ail_ignored')) and not choices:continue
   unknown.add(e['title']);k='unmapped_'+hashlib.sha256(norm(e['title']).encode()).hexdigest()[:20]
  else:k=choices[0]
  d=date.fromisoformat(e['date']); eid=f'{k}:{d.isoformat()}'
  h=history.get(eid,{}); status=h.get('status')
  if status=='missed' and h.get('replacement_date'):d=date.fromisoformat(h['replacement_date'])
  mode=modes.get(k,options.get('mode','either'))
  event_cutoff=e.get('cutoff',per.get(k,cutoff)); due=d==today and now.time()>=time.fromisoformat(event_cutoff)
  if allow_assume and not status and due and mode in ('either','time'):
   status='assumed'; new_history[eid]={'status':status,'date':d.isoformat(),'at':now.isoformat()}
  if allow_assume and not status and d==today and mode=='confirmation':
   status='pending_override'; new_history[eid]={'status':status,'date':d.isoformat(),'at':now.isoformat()}
  if status in ('confirmed','assumed','closed') or (d<today and status not in ('missed','pending_override')): continue
  name,color=(custom.get(k,{}).get('name') or (e['title'] if unmapped or k in LEGACY_TYPES else CATALOG[k][0 if de else 1] if k in CATALOG else k), custom.get(k,{}).get('color') or (CATALOG[k][2] if k in CATALOG else '#78909c'))
  days=(d-today).days; txt=('Überfällig' if de else 'Overdue') if days<0 else (('Heute' if de else 'Today') if days==0 else ('Morgen' if de else 'Tomorrow') if days==1 else (f'In {days} Tagen' if de else f'In {days} days'))
  grouped[k].append(dict(type=k,name=name,original_title=e['title'],color=color,date=d.isoformat(),days=days,text=txt,id=eid,status=status or 'pending',cutoff=event_cutoff,manual_id=e.get('manual_id'),note=e.get('description','') if e.get('manual_id') else '',mode=mode,can_confirm=(not unmapped and d==today and mode!='time' and (mode=='confirmation' or not due)),image=custom.get(k,{}).get('image') or ('/abfuhrinfolokal_static/unmapped.svg' if unmapped else f'/abfuhrinfolokal_static/{SPECIAL_TYPES[k][3]}.svg' if k in SPECIAL_TYPES else ''),unmapped=unmapped,**({'source_id':e['_ail_source_id'],'source_ids':e.get('_ail_source_ids',[e['_ail_source_id']])} if '_ail_source_id' in e else {}),**({'original_date':eid.split(':',1)[1]} if h.get('replacement_date') else {})))
 known=set(grouped)|set(options.get('enabled',[]))|{x for x in mappings.values() if x}|{k for e in events if not e.get('manual_id') for k in classify(e,mappings,rules) if len(classify(e,mappings,rules))==1}
 upcoming=[]; rows=[]
 for k in sorted(known):
  entries=sorted({x['id']:x for x in grouped[k]}.values(),key=lambda x:x['date']); upcoming+=entries
  if entries: rows.append(entries[0]); continue
  rows.append(dict(type=k,name=custom.get(k,{}).get('name') or (CATALOG[k][0 if de else 1] if k in CATALOG else k),color=custom.get(k,{}).get('color') or (CATALOG[k][2] if k in CATALOG else '#78909c'),date=None,days=None,cutoff=per.get(k,cutoff),mode=modes.get(k,options.get('mode','either')),text='Kein Termin bekannt' if de else 'No known collection',image=custom.get(k,{}).get('image') or (f'/abfuhrinfolokal_static/{SPECIAL_TYPES[k][3]}.svg' if k in SPECIAL_TYPES else '')))
 upcoming.sort(key=lambda x:(x['date'],x['name'].casefold(),x['type'])); rows.sort(key=lambda x:(x['days'] is None,x['days'] or 0,x['name']))
 urgent=[x for x in upcoming if x['days']<=1]; next_rows=urgent or ([x for x in upcoming if x['date']==upcoming[0]['date']] if upcoming else [])
 return dict(rows=rows,upcoming=upcoming,next=next_rows,unknown=sorted(unknown),last=max((e['date'] for e in events),default=None)),new_history
