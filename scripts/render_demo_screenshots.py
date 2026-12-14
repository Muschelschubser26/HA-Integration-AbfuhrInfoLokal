"""Render the approved documentation overview using the shipped card renderer and SVG assets.

Fixed demo data; HA custom elements are simulated. No live HA or network required.
Use --language en to generate the English counterpart without touching the approved DE image.
"""
from pathlib import Path
import argparse, shutil
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
import base64, json
ROOT=Path(__file__).resolve().parents[1]
root=ROOT/'custom_components/abfuhrinfolokal/www'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--language',choices=('de','en'),default='de')
parser.add_argument('--output',type=Path,help='Override destination PNG')
parser.add_argument('--multi-output',type=Path,help='Override multi-source screenshot PNG')
args=parser.parse_args()
language=args.language
out=args.output or ROOT/'assets'/f'card-overview-{language}.png'
names={'Gelbe Tonne':'Yellow bin','Restmüll':'Residual waste','Papier':'Paper','Biotonne':'Organic waste','Altglas':'Glass','Wertstoffe':'Recyclables','Gartenabfälle':'Garden waste','Elektroschrott':'Electronic waste','Sperrmüll':'Bulky waste','Weihnachtsbäume':'Christmas trees','Problemstoffsammlung':'Hazardous waste'}
labels={'Minimalansicht':'Minimal view','Kompaktübersicht':'Compact overview','Abfuhrvorschau':'Collection preview','Behälterfarben und Bauformen':'Bin and container colours','Wenige verbleibende Abholungen':'Few remaining collections','Automatik aktiv':'Automatic updates enabled','Automatik inaktiv':'Automatic updates disabled','URL-Datenquelle fehlt':'URL source missing', 'Morgen · URL-Datenquelle fehlt':'Tomorrow · URL source missing','Heute · ohne Hinweise':'Today · no status indicators','Heute · Abholbestätigung':'Today · collection confirmation','Heute · Ausrufezeichen ohne A':'Today · warning without A','Morgen · Automatik deaktiviert':'Tomorrow · automatic updates disabled','Zukünftiger Termin · ausreichend Abholungen':'Future date · enough collections','Mehrere Abholungen am selben Tag':'Multiple collections on the same day','Kein Termin bekannt':'No known collection'}
colors=['blue','brown','gray','green','olive','purple','red','taupe','teal','yellow']
images={f.name:'data:image/svg+xml;base64,'+base64.b64encode(f.read_bytes()).decode() for f in root.glob('*.svg')}
def row(t,n,img,d):
 return dict(type=t,name=names.get(n,n) if language=='en' else n,image='/abfuhrinfolokal_static/'+img+'.svg',date=(date(2026,12,6)+timedelta(days=d)).isoformat() if d is not None else None,days=d,text=(('No known collection' if d is None else 'Today' if d==0 else 'Tomorrow' if d==1 else f'In {d} days') if language=='en' else ('Kein Termin bekannt' if d is None else 'Heute' if d==0 else 'Morgen' if d==1 else f'In {d} Tagen')))
y=row('gelbe_tonne','Gelbe Tonne','bin_yellow',0)
g=row('restmuell','Restmüll','container_gray',0)
p=row('papiertonne','Papier','container_blue',3)
b=row('biotonne','Biotonne','bin_brown',5)
a=row('glas','Altglas','glas',7)
w=row('wertstoffe','Wertstoffe','container_green',9)
j=row('gartenabfall','Gartenabfälle','gartenabfall',12)
e=row('elektroschrott','Elektroschrott','elektroschrott',15)
s=row('sperrmuell','Sperrmüll','sperrmuell',18)
x=row('weihnachtsbaum','Weihnachtsbäume','weihnachtsbaum',24)
u=row('problemstoffsammlung','Problemstoffsammlung','problemstoffsammlung',None)
def at(r,d):return row(r['type'],r['name'],r['image'].split('/')[-1][:-4],d)
def attrs(rows,low=(),auto=2,show_update=True,controls=False):
 return dict(abfuhrinfolokal=True,next=[r for r in rows if r['days'] is not None and r['days']==min((q['days'] for q in rows if q['days'] is not None),default=-1)],rows=rows,upcoming=[r for r in rows if r['days'] is not None],remaining_counts={r['type']:1 if r['type'] in low else 4 for r in rows},status_icons=dict(show_warning=True,warning_limit=2,show_update=show_update),auto_mode=auto,card_controls=controls,controls={r['type']:['confirm','missed'] for r in rows} if controls else {})
html='''<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;background:#fff;color:#212121;font-family:Arial,sans-serif;--primary-text-color:#212121;--divider-color:#d5d9dc;--card-background-color:#fff;--secondary-background-color:#f5f6f7;--secondary-text-color:#535b60;--success-color:#65a64d;--primary-color:#258ab8;--ha-card-border-radius:12px}main{width:1160px;padding:20px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;align-items:start}h2{font-size:20px;margin:0 0 12px;font-weight:600}h3{font-size:16px;margin:0 0 16px}.label{font-size:12px;color:#535b60;margin:0 0 8px}.sample{margin-bottom:10px}.palette{grid-column:1/-1;margin-top:3px}.palette-grid{display:grid;grid-template-columns:repeat(10,1fr);gap:8px;align-items:center;justify-items:center}.palette-grid img{width:48px;height:56px}.note{font-size:12px;color:#535b60;margin-top:10px}.legend{display:flex;gap:14px;align-items:center;flex-wrap:wrap;font-size:12px;color:#535b60;margin-top:14px}.legend span.badge{display:inline-grid;place-items:center;width:15px;height:15px;border-radius:50%;font-weight:bold;font-size:11px;color:white;margin-right:4px;background:#d32f2f}.legend span.green{background:#429747}ha-card{display:block}</style><main><section id="minimal"><h2>Minimalansicht</h2></section><section id="compact"><h2>Kompaktübersicht</h2></section><section id="preview"><h2>Abfuhrvorschau</h2></section><section class="palette"><h3>Behälterfarben und Bauformen</h3><div class="palette-grid"></div><div class="legend"><span><span class="badge">!</span>Wenige verbleibende Abholungen</span><span><span class="badge green">A</span>Automatik aktiv</span><span><span class="badge">A</span>Automatik inaktiv</span><span><span class="badge">X</span>URL-Datenquelle fehlt</span></div></section></main><script>customElements.define('ha-card',class extends HTMLElement{});customElements.define('ha-icon',class extends HTMLElement{});</script>'''
if language=='en':
 for de,en in labels.items(): html=html.replace(de,en)

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1160,'height':1400},device_scale_factor=2)
 page.route('**/abfuhrinfolokal_static/*.svg', lambda route: route.fulfill(status=200,content_type='image/svg+xml',body=(root/route.request.url.split('/')[-1]).read_bytes()))
 page.route('https://preview.local/', lambda route: route.fulfill(status=200,content_type='text/html',body=html))
 page.set_content(html)
 page.add_script_tag(path=root/'cards.js')
 def add(mode,label,atrs,config=None):
  return page.evaluate('''([mode,label,a,config,images,language])=>{const section=document.getElementById(mode);const sample=document.createElement('div');sample.className='sample';if(label){const p=document.createElement('div');p.className='label';p.textContent=label;sample.append(p);}const el=document.createElement('abfuhrinfolokal-'+mode);el.setConfig(config);el.hass={locale:{language},states:{'sensor.demo':{state:'0',attributes:a}}};sample.append(el);section.append(sample);const sr=el.shadowRoot;for(const i of sr.querySelectorAll('img')){const filename=i.getAttribute('src').split('/').pop();i.src=images[filename];}const base=document.createElement('style');base.textContent='ha-card:not(.minimal){border:1px solid var(--divider-color);border-radius:12px;background:var(--card-background-color)}';sr.prepend(base);return [...sr.querySelectorAll('.image-wrap')].map(w=>({warn:!!w.querySelector('.warn'),update:w.querySelector('.update')?.className||null,clock:!!w.querySelector('.clock')}));}''',[mode,labels.get(label,label) if language=='en' else label,atrs,config or {},images,language])
 normal=add('minimal','Heute · ohne Hinweise',attrs([y]));assert normal==[dict(warn=False,update=None,clock=False)]
 add('minimal','Heute · Abholbestätigung',attrs([y],['gelbe_tonne'],controls=True),dict(use_global=False,show_actions=True))
 only=add('minimal','Heute · Ausrufezeichen ohne A',attrs([row('biotonne','Biotonne','bin_brown',0)],['biotonne'],show_update=False));assert only==[dict(warn=True,update=None,clock=False)]
 red=add('minimal','Morgen · Automatik deaktiviert',attrs([at(g,1)],['restmuell'],auto=0));assert 'disabled' in red[0]['update']
 missing=add('minimal','Morgen · URL-Datenquelle fehlt',attrs([{**at(g,1),'url_update_mode':-1}],['restmuell']));assert 'disabled' in missing[0]['update']
 add('minimal','Zukünftiger Termin · ausreichend Abholungen',attrs([p]))
 add('minimal','Mehrere Abholungen am selben Tag',attrs([y,g],['gelbe_tonne']))
 add('minimal','Kein Termin bekannt',attrs([u]))
 compact=add('compact','',attrs([y,g,p,b,a,w,j,e,s,x,u],['gelbe_tonne','biotonne','gartenabfall','weihnachtsbaum']))
 assert any(q['update'] and 'enabled' in q['update'] for q in compact)
 prev=add('preview','',attrs([y,at(p,0),at(g,1),b,a,w,j,e,s,x],['gelbe_tonne','biotonne','gartenabfall','weihnachtsbaum'],show_update=False))
 assert any(q['warn'] and q['update'] is None for q in prev) and not any(q['update'] for q in prev)
 page.evaluate('''([images,colors])=>{const grid=document.querySelector('.palette-grid');for(const form of ['bin','container'])for(const c of colors){const i=document.createElement('img');i.src=images[form+'_'+c+'.svg'];i.alt=form+' '+c;grid.append(i);}}''',[images,colors])
 page.wait_for_function("[...document.querySelectorAll('img'),...Array.from(document.querySelectorAll('abfuhrinfolokal-minimal,abfuhrinfolokal-compact,abfuhrinfolokal-preview')).flatMap(e=>[...e.shadowRoot.querySelectorAll('img')])].every(i=>i.complete&&i.naturalWidth>0)")
 out.parent.mkdir(parents=True,exist_ok=True)
 page.locator('main').screenshot(path=out)
 # Additional synthetic screenshot, same shipped card renderer, no HA instance.
 page.evaluate("""document.querySelector('main').innerHTML='<section id=compact style="grid-column:1/-1;width:540px"></section>';document.querySelector('main').style.width='580px'""")
 aa=attrs([p,b]);bb=attrs([at(g,2),at(y,7)]);aa['label']='Musterkalender A' if language=='de' else 'Demo calendar A';bb['label']='Musterkalender B' if language=='de' else 'Demo calendar B';aa['available']=bb['available']=True
 for group,active in [(aa,True),(bb,False)]:
  for key in ('rows','next','upcoming'):group[key]=[{**r,'source_active':active,'remaining_count':4} for r in group[key]]
 demo=attrs([p,b]);demo.update(source_models={'file':aa,'url_demo':bb},active_source_id='file')
 add('compact','',demo,dict(entries=[{'source_id':'file','type':'papiertonne','count':1},{'source_id':'url_demo','type':'restmuell','count':1},{'source_id':'file','type':'biotonne','count':1},{'source_id':'url_demo','type':'gelbe_tonne','count':1}],show_source=True,source_names={'file':'Muster A' if language=='de' else 'Demo A','url_demo':'Muster B' if language=='de' else 'Demo B'},date_format='both',use_global=False,highlight=False))
 page.wait_for_function("[...document.querySelector('abfuhrinfolokal-compact').shadowRoot.querySelectorAll('img')].every(i=>i.complete&&i.naturalWidth>0)")
 page.locator('main').screenshot(path=args.multi_output or ROOT/'assets'/f'card-multi-{language}.png')
 browser.close()
print(out)
