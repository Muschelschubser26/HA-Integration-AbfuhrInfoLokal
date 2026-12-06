from pathlib import Path
from playwright.sync_api import sync_playwright
import base64,shutil
p=Path(__file__).resolve().parents[1]/'custom_components/abfuhrinfolokal/www';img='data:image/svg+xml;base64,'+base64.b64encode((p/'gelbe_tonne.svg').read_bytes()).decode()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':430,'height':650},device_scale_factor=2)
 for lang in ('de','en'):
  page.set_content('''<style>body{font-family:Arial,sans-serif;background:#f8fafc;color:#222;margin:0;padding:12px;--card-background-color:white;--primary-text-color:#222;--secondary-text-color:#555;--divider-color:#d0d5da}main{width:360px;padding:8px}h4{font-size:13px;margin:12px 0 6px}ha-card{display:block;background:white}</style><main></main><script>customElements.define('ha-card',class extends HTMLElement{});customElements.define('ha-icon',class extends HTMLElement{});</script>''');page.add_script_tag(path=str(p/'cards.js'))
  page.evaluate('''([lang,img])=>{for(const [size,label] of [['small',lang==='de'?'Klein':'Small'],['standard','Standard'],['large',lang==='de'?'Groß':'Large']]){const title=document.createElement('h4');title.textContent=label;const card=document.createElement('abfuhrinfolokal-minimal');const row={type:'gelbe_tonne',name:lang==='de'?'Gelbe Tonne':'Recycling packaging',date:'2026-12-07',days:2,text:lang==='de'?'In 2 Tagen':'In 2 days'};card.setConfig({use_global:false,size});card.hass={locale:{language:lang},states:{'sensor.demo':{state:'2',attributes:{abfuhrinfolokal:true,next:[row],rows:[row],upcoming:[row]}}}};document.querySelector('main').append(title,card);card.shadowRoot.querySelector('img').src=img;}}''',[lang,img]);page.wait_for_function("[...document.querySelectorAll('abfuhrinfolokal-minimal')].every(c=>c.shadowRoot.querySelector('img').naturalWidth>0)");page.locator('main').screenshot(path=p/f'appearance-{lang}.png')
 b.close()
