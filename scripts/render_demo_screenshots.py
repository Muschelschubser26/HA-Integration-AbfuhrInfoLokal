"""Render sample card data in Chromium, not a live Home Assistant instance."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64, json, shutil
ROOT=Path(__file__).resolve().parents[1]
WWW=ROOT/'custom_components/abfuhrinfolokal/www'
ASSETS=ROOT/'assets'
rows=[dict(type=t,name=n,date=d,days=days,text='In %s Tagen'%days) for t,n,d,days in [('gelbe_tonne','Gelbe Tonne','2026-12-07',2),('restmuell','Restmüll','2026-12-09',4),('papiertonne','Papiertonne','2026-12-24',19),('biotonne','Biotonne','2026-12-30',25)]]
attrs=dict(abfuhrinfolokal=True,next=rows[:1],rows=rows+[dict(type='problemstoffsammlung',name='Problemstoffsammlung',date=None,days=None,text='Kein Termin bekannt')],upcoming=rows,remaining_counts={r['type']:1 for r in rows},status_icons={'show_warning':True,'warning_limit':2,'show_update':True},auto_mode=2)
html='''<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#f3f5f6;font-family:Arial,sans-serif;color:#212121;--divider-color:#d5d9dc;--card-background-color:#fff;--secondary-text-color:#535b60;--success-color:#65a64d;--primary-color:#258ab8}ha-card{display:block;border:1px solid #d5d9dc;border-radius:12px;background:white}main{width:370px}</style><main></main><script>customElements.define('ha-card',class extends HTMLElement{});customElements.define('ha-icon',class extends HTMLElement{connectedCallback(){this.innerHTML=this.getAttribute('icon')==='mdi:clock-outline'?'<svg viewBox="0 0 24 24" width="100%" height="100%" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg>':'<svg viewBox="0 0 24 24" width="100%" height="100%" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>'}});</script><script src="/cards.js"></script>'''
ASSETS.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':430,'height':1000},device_scale_factor=2)
    page.set_content(html.replace('<script src="/cards.js"></script>',''))
    page.add_script_tag(path=WWW/'cards.js')
    images={f.name:'data:image/svg+xml;base64,'+base64.b64encode(f.read_bytes()).decode() for f in WWW.glob('*.svg')}
    for mode,title in [('minimal','Minimalansicht'),('compact','Kompaktübersicht'),('preview','Abfuhrvorschau')]:
        page.evaluate('''([mode,title,attrs])=>{const el=document.createElement('abfuhrinfolokal-'+mode);el.setConfig(mode==='compact'?{title}:{});el.hass={locale:{language:'de'},states:{'sensor.demo':{state:'2',attributes:attrs}}};document.querySelector('main').replaceChildren(el);}''',[mode,title,attrs])
        page.evaluate("""images=>{for(const i of document.querySelector('main').firstChild.shadowRoot.querySelectorAll('img'))i.src=images[i.getAttribute('src').split('/').pop()];}""",images)
        page.wait_for_function("[...document.querySelector('main').firstChild.shadowRoot.querySelectorAll('img')].every(i=>i.complete&&i.naturalWidth>0)")
        page.locator('main').screenshot(path=ASSETS/f'{mode}.png')
    browser.close()
