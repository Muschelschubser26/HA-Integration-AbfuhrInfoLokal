/* Scoped footer adapter, based on the VerbrauchsMonitor R0256 design.
 * Do not change any other integration's dialogs or bypass native validation.
 */
const states = new WeakMap();
const DOMAIN = 'abfuhrinfolokal';
const COMMAND = 'ail_navigation';
// BEGIN GENERATED BUTTON LABELS
export const labels = Object.freeze({
  "de": {
    "back": "Zurück",
    "cancel": "Abbrechen",
    "close": "Schließen",
    "next": "Weiter",
    "finish": "Fertigstellen",
    "ok": "OK",
    "save": "Speichern",
    "import": "Importieren",
    "error": "Zurückgehen fehlgeschlagen.",
    "add": "Hinzufügen",
    "backup": "Datensicherung erstellen",
    "delete": "Löschen",
    "show": "Anzeigen",
    "reset": "Zurücksetzen",
    "full_reset": "Vollständig zurücksetzen"
  },
  "en": {
    "back": "Back",
    "cancel": "Cancel",
    "close": "Close",
    "next": "Next",
    "finish": "Finish",
    "ok": "OK",
    "save": "Save",
    "import": "Import",
    "error": "Could not go back.",
    "add": "Add",
    "backup": "Create backup",
    "delete": "Delete",
    "show": "Show",
    "reset": "Reset",
    "full_reset": "Reset completely"
  }
});
const primaryKeys = Object.freeze({
  "source": "next",
  "location": "next",
  "member": "next",
  "mapping": "next",
  "preview": "import",
  "types": "next",
  "images": "next",
  "type_detail": "save",
  "image_detail": "save",
  "rules": "save",
  "times": "save",
  "about": "back",
  "no_calendar": "back",
  "import_error": "back",
  "image_upload": "next",
  "image_confirm": "save",
  "rule_remove": "next",
  "rule_confirm": "save",
  "mapping_reset": "save",
  "empty_list": "back",
  "warning": "save",
  "warning_target": "save",
  "reminder_edit": "next",
  "reminder_detail": "save",
  "reminder_target": "save",
  "reminder_delete": "next",
  "reminder_delete_confirm": "delete",
  "history_settings": "save",
  "backup_create": "backup",
  "backup_done": "back",
  "backup_restore": "save",
  "calendar_delete": "delete",
  "calendar_readonly": "back",
  "history_delete": "delete",
  "dashboard_minimal": "save",
  "dashboard_compact": "save",
  "dashboard_preview": "save",
  "reminder_new": "add",
  "reminder_target_new": "add",
  "source_active": "save",
  "location_file": "next",
  "image_assign": "next",
  "image_delete": "next",
  "image_delete_confirm": "delete",
  "history_config": "save",
  "history_filter": "next",
  "history_view": "show",
  "replacement_select": "next",
  "replacement_detail": "save",
  "missed_close": "next",
  "missed_close_confirm": "save",
  "dashboard_view": "save",
  "location_calendar": "next",
  "location_url": "next",
  "favorite_import_name": "next",
  "favorite_add": "save",
  "favorite_edit": "next",
  "favorite_detail": "save",
  "favorite_delete": "next",
  "favorite_delete_confirm": "delete",
  "auto_update": "save",
  "types_reset": "next",
  "types_reset_confirm": "reset",
  "reminder_edit_empty": "back",
  "reminder_delete_empty": "back",
  "source_switch": "save",
  "status_icons": "save",
  "full_reset": "full_reset"
});
// END GENERATED BUTTON LABELS
const returnOnly = new Set(['about','no_calendar','import_error','empty_list','backup_done','calendar_readonly','reminder_delete_empty','reminder_edit_empty']);
export function primaryButtonKey(step) {
  return step.type === 'create_entry' ? 'finish' : primaryKeys[step.step_id] || 'ok';
}
export function navigationPolicy(step) {
  const back = step?.description_placeholders?.[COMMAND] === 'back';
  if (step.type === 'menu' || returnOnly.has(step.step_id)) return {back,cancel:false,close:!back,primary:null};
  if (step.type === 'abort') return {back:false,cancel:false,close:true,primary:null};
  if (step.type === 'create_entry') return {back:false,cancel:false,close:false,primary:'finish'};
  return {back,cancel:true,close:false,primary:primaryButtonKey(step)};
}
export function ownsFlow(step, params, previousFlowId) {
  if (!step || (params?.domain && params.domain !== DOMAIN)) return false;
  return ['root','back'].includes(step.description_placeholders?.[COMMAND]) || params?.domain === DOMAIN || step.handler === DOMAIN || Boolean(step.flow_id && previousFlowId === step.flow_id);
}
export function navigationPayload(step, command, draft = {}) {
  return step.type === 'menu' ? {next_step_id:'ail_back'} : command === 'cancel' ? {[COMMAND]:'cancel'} : {[COMMAND]:'back',draft};
}
function actionButton(doc, text, kind) {
  const button = doc.createElement('button');
  button.type = 'button'; button.textContent = text; button.dataset.ailAction = kind;
  const background = kind === 'cancel' ? '#757575' : kind === 'close' ? '#43a047' : 'var(--primary-color,#039bc1)';
  button.style.cssText = `${kind === 'cancel' ? 'margin-inline-end:auto;' : ''}font:inherit;font-weight:500;min-height:40px;padding:8px 18px;border:0;border-radius:24px;cursor:pointer;background:${background};color:var(--text-primary-color,white);`;
  return button;
}
export function statusKind(step) {
  if (step.step_id === 'import_error' || step.errors?.base) return 'error';
  if (step.step_id === 'no_calendar') return 'warning';
  if (step.step_id === 'about' || step.step_id === 'preview') return 'info';
  if (step.step_id==='history' && step.description_placeholders?.status) return 'success';
  return null;
}
const statusIcons = {
  blocked:["mdi:alert-circle","var(--error-color,#db4437)"],
  error:["mdi:close-circle","var(--error-color,#db4437)"],
  warning:["mdi:alert","var(--warning-color,#e68a00)"],
  info:["mdi:information","var(--info-color,#2196f3)"],
  success:["mdi:check-circle","var(--success-color,#43a047)"],
  destructive:["mdi:delete","var(--error-color,#db4437)"],
};
function decorateStatus(dialog,state,root,step) {
  const kind=statusKind(step);
  if (!kind || state.status?.isConnected) return;
  const host=root.querySelector("step-flow-form,step-flow-menu");
  const content=host?.shadowRoot || host;
  const description=content?.querySelector(".description,ha-markdown,[slot=description],#description");
  if (!description) return;
  const parent=description.parentElement || content.host;
  if (!parent) return;
  // Render our own small SVG rather than relying on a lazy HA icon definition.
  const doc=dialog.ownerDocument, ns="http://www.w3.org/2000/svg";
  const icon=doc.createElementNS(ns,"svg");
  icon.setAttribute("viewBox","0 0 24 24");
  icon.setAttribute("data-ail-status",kind);
  icon.setAttribute("fill","none");icon.setAttribute("stroke","currentColor");
  icon.setAttribute("stroke-width","2");icon.setAttribute("stroke-linecap","round");
  icon.setAttribute("stroke-linejoin","round");
  const paths={blocked:["M12 8v5","M12 16h.01"],error:["m9 9 6 6","m15 9-6 6"],warning:["M12 9v4","M12 16h.01"],info:["M12 11v6","M12 7h.01"],success:["m7 12 3 3 7-7"],destructive:["M5 6h14M9 6V3h6v3M7 6l1 15h8l1-15M10 10v7m4-7v7"]};
  if (kind === "warning") {const path=doc.createElementNS(ns,"path");path.setAttribute("d","M12 3 2 21h20Z");icon.append(path);}
  else if (kind !== "destructive") {const circle=doc.createElementNS(ns,"circle");circle.setAttribute("cx","12");circle.setAttribute("cy","12");circle.setAttribute("r","10");icon.append(circle);}
  for(const d of paths[kind]) {const path=doc.createElementNS(ns,"path");path.setAttribute("d",d);icon.append(path);}
  // Use document flow rather than a stale pixel offset. Multi-line descriptions
  // align at the first line; single-line ones align with their text.
  icon.style.cssText=`flex:0 0 24px;color:${statusIcons[kind][1]};width:24px;height:24px;pointer-events:none;align-self:start;`;
  icon.setAttribute("aria-hidden","true");
  const wrapper=doc.createElement("div");
  wrapper.dataset.ailStatusRow="1";
  wrapper.style.cssText="display:flex;align-items:flex-start;gap:8px;min-width:0;";
  const oldMargin=description.style.margin, oldFlex=description.style.flex, oldMin=description.style.minWidth;
  description.before(wrapper);wrapper.append(icon,description);
  description.style.margin="0";description.style.flex="1 1 auto";description.style.minWidth="0";
  state.status=icon;
  state.statusCleanup=()=>{description.style.margin=oldMargin;description.style.flex=oldFlex;description.style.minWidth=oldMin;if(wrapper.isConnected)wrapper.before(description);wrapper.remove();};

}
const overflowCSS = `
  select, ha-select, ha-combo-box, mwc-select, ha-list-item, mwc-list-item, ha-md-list-item {min-width:0;max-width:100%;}
  select, .mdc-select__selected-text, .selected-text, [part="selected-text"], .mdc-list-item__primary-text, [slot="headline"] {overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;}
  :host(ha-select), :host(ha-combo-box), :host(mwc-select) {min-width:0;max-width:100%;}
  .mdc-select__selected-text {padding-inline-end:4px;box-sizing:border-box;}
`;
function decorateOverflow(dialog,state) {
  const seen=new Set(), queue=[dialog.shadowRoot];
  state.overflowStyles ||= [];
  while(queue.length && seen.size<120) {
    const root=queue.shift();if(!root || seen.has(root))continue;seen.add(root);
    if(!root.querySelector('style[data-ail-overflow]')) {
      const style=dialog.ownerDocument.createElement('style');style.dataset.ailOverflow='1';style.textContent=overflowCSS;root.append(style);state.overflowStyles.push(style);
    }
    for(const node of root.querySelectorAll('step-flow-form,step-flow-menu,ha-form,ha-selector,ha-selector-select,ha-select,ha-combo-box,mwc-select,ha-list-item,mwc-list-item,ha-md-list-item,md-filled-select,md-outlined-select'))if(node.shadowRoot)queue.push(node.shadowRoot);
  }
}

// Use the actual card component as a selectable preview. Keep the native
// select and static illustration as a safe fallback when HA internals differ.
let cardModule;
function findAppearanceImage(root) {
  const queue=[root],seen=new Set();
  while(queue.length && seen.size<40){const r=queue.shift();if(!r||seen.has(r))continue;seen.add(r);
    const img=[...r.querySelectorAll('img')].find(x=>/\/appearance-(de|en)\.png(?:$|\?)/.test(x.getAttribute('src')||''));if(img)return img;
    for(const n of r.querySelectorAll('ha-markdown,ha-markdown-element'))if(n.shadowRoot)queue.push(n.shadowRoot);
  }
}
export function decorateAppearance(dialog,state,root,step) {
  if(step.step_id!=='dashboard_view'||state.appearanceFailed)return;
  const form=root.querySelector('step-flow-form'),formRoot=form?.shadowRoot;
  const haForm=formRoot?.querySelector('ha-form');
  const field=[...(haForm?.shadowRoot?.querySelectorAll('ha-selector')||[])].find(n=>n.name==='size'||n.schema?.name==='size');
  const image=findAppearanceImage(formRoot);
  if(state.appearance?.form===haForm && state.appearance?.field===field && state.appearance?.group.isConnected){state.appearance.sync();return;}
  state.appearance?.cleanup();state.appearance=undefined;
  if(!haForm||!field||!image||!['small','standard','large'].includes(haForm.data?.size)){
    if(!state.appearanceTimer && (state.appearanceRetries||0)<30){state.appearanceRetries=(state.appearanceRetries||0)+1;state.appearanceTimer=setTimeout(()=>{state.appearanceTimer=undefined;if(dialog.isConnected&&state.step===step)decorateAppearance(dialog,state,root,step);},150);}return;
  }
  if(!customElements.get('abfuhrinfolokal-minimal')){
    const url=new URL('cards.js',import.meta.url);url.search=new URL(import.meta.url).search;
    if(!cardModule){cardModule=import(url.href).catch(()=>null);cardModule.then(()=>{if(state.step===step && customElements.get('abfuhrinfolokal-minimal'))decorateAppearance(dialog,state,root,step);});}return;
  }
  const doc=dialog.ownerDocument,english=String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en');
  const group=doc.createElement('div');group.dataset.ailAppearance='1';group.setAttribute('role','group');group.setAttribute('aria-label',english?'Display size':'Darstellungsgröße');group.style.cssText='display:flex;flex-direction:column;gap:12px;margin:12px 0 20px;';
  const buttons=[];const fieldDisplay=field.style.display,imageDisplay=image.style.display;
  const row={type:'gelbe_tonne',name:english?'Recycling packaging':'Gelbe Tonne',date:'2026-12-07',days:2,text:english?'In 2 days':'In 2 Tagen'};
  let selected;
  const sync=()=>{const v=form._stepData?.size??haForm.data?.size;if(v===selected)return;selected=v;
    for(const [key,button,check] of buttons){const active=key===v;button.setAttribute('aria-pressed',String(active));button.style.borderColor=active?'var(--primary-color,#039bc1)':'var(--divider-color,#aaa)';check.textContent=active?(english?'✓ Selected':'✓ Ausgewählt'):'';}
  };
  const cleanup=()=>{haForm.removeEventListener('value-changed',sync);group.remove();field.style.display=fieldDisplay;image.style.display=imageDisplay;};
  for(const [key,label] of [['small',english?'Small':'Klein'],['standard','Standard'],['large',english?'Large':'Groß']]){
    const button=doc.createElement('button');button.type='button';button.dataset.ailSize=key;
    button.style.cssText='width:100%;text-align:start;font:inherit;color:var(--primary-text-color);background:var(--card-background-color,transparent);border:2px solid var(--divider-color,#aaa);border-radius:12px;padding:8px;cursor:pointer;';
    const header=doc.createElement('div');header.style.cssText='display:flex;justify-content:space-between;align-items:center;font-weight:600;margin-bottom:6px;';
    const name=doc.createElement('span');name.textContent=label;const check=doc.createElement('span');check.style.cssText='font-size:12px;color:var(--primary-color,#039bc1)';header.append(name,check);
    const card=doc.createElement('abfuhrinfolokal-minimal');card.setConfig({use_global:false,size:key,date_format:'both'});card.hass={locale:{language:english?'en':'de'},states:{'sensor.ail_preview':{state:'2',attributes:{abfuhrinfolokal:true,next:[row],rows:[row],upcoming:[row]}}}};
    card.style.pointerEvents='none';card.setAttribute('aria-hidden','true');button.append(header,card);group.append(button);buttons.push([key,button,check]);
    button.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();button.click();}});
    button.addEventListener('click',()=>{
      if(form._loading||haForm.disabled)return;
      // Same value-changed event as HA's own selector. Native form still validates and saves.
      field.dispatchEvent(new CustomEvent('value-changed',{detail:{value:key},bubbles:true,composed:true}));
      if((form._stepData?.size??haForm.data?.size)!==key){cleanup();state.appearance=undefined;state.appearanceFailed=true;return;}
      sync();
    });
  }
  if(state.appearanceFailed)return;
  haForm.before(group);field.style.display='none';image.style.display='none';
  haForm.addEventListener('value-changed',sync);state.appearance={form:haForm,field,group,sync,cleanup};sync();
}
// Extra controls use the native form data and scoped flow transport.
export function decorateExtras(dialog,state,root,step){
  const form=root.querySelector('step-flow-form'),haForm=form?.shadowRoot?.querySelector('ha-form');
  if(!haForm?.shadowRoot)return;
  const english=String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en');
  const fields=()=>[...haForm.shadowRoot.querySelectorAll('ha-selector,ha-form-boolean,ha-form-string,ha-form-integer,ha-form-float,ha-form-select')];
  const field=name=>fields().find(n=>n.name===name||n.schema?.name===name);
  const values=()=>({...form._stepData,...haForm.data});
  const setField=(name,value)=>field(name)?.dispatchEvent(new CustomEvent('value-changed',{detail:{value},bubbles:true,composed:true}));
  const address=['location_url','favorite_add','favorite_detail'].includes(step.step_id),pulse=step.step_id==='dashboard_minimal',images=step.step_id==='image_detail',dynamic=['warning','auto_update','reminder_new','reminder_detail','type_detail','types_reset','source_switch','status_icons','rules','full_reset'].includes(step.step_id);
  const multiSchema=(step.data_schema||haForm.schema||[]);const multis=Array.isArray(multiSchema)?multiSchema.filter(x=>x.selector?.select?.multiple):[];
  if(!address&&!pulse&&!images&&!dynamic&&!multis.length)return;
  if(state.extras?.form===haForm&&state.extras?.step===step&&state.extras?.box.isConnected){state.extras.sync();return;}
  state.extras?.cleanup();state.extras=undefined;
  const doc=dialog.ownerDocument,box=doc.createElement('div');box.dataset.ailExtras='1';box.style.cssText='padding:8px 0;';
  let sync, cleanupExtra=()=>{}, addressPayload;
  if(address){
    const transport=dialog._params?.flowConfig||form.flowConfig;if(typeof transport?.handleFlowStep!=='function'||!field('location'))return;
    const b=actionButton(doc,english?'Check address':'Adresse überprüfen','check');b.style.cssText+='width:100%;min-height:68px;white-space:pre-line;background:#009bc2;color:white;';b.setAttribute('aria-live','polite');
    let favs={};try{favs=JSON.parse(step.description_placeholders?.favorite_urls||'{}');}catch{}
    let last=values(),busy=false,seq=0,verified=false;
    const status=(count,details)=>{const checked=count!==''&&count!=null;const n=Number(count);verified=checked&&n>0;b.style.background=checked?(n>0?'#429747':'#d32f2f'):'#009bc2';b.textContent=!checked?(english?'Check address':'Adresse überprüfen'):n===0?(english?'✕ No valid calendar was found':'✕ Es wurde kein gültiger Kalender gefunden'):n===1?(english?'✓ A valid calendar was found':'✓ Es wurde ein gültiger Kalender gefunden'):(english?`✓ ${n} valid calendars were found`:`✓ Es wurden ${n} gültige Kalender gefunden`);if(verified&&details){try{const d=JSON.parse(details);if(!d)return;const text=english?(d.new?`${d.new} new collection${d.new===1?'':'s'}`:'No new collections'):(d.new?(d.new===1?'1 neuer Abholtermin':`${d.new} neue Abholtermine`):'Keine neuen Abholtermine');b.textContent+='\n'+text+(d.changed?(english?` · ${d.changed} changed`:` · ${d.changed} geändert`):'')+(d.unmapped?(english?' · assignment required':' · Zuordnung erforderlich'):'');}catch{}}};
    status(step.description_placeholders?.address_count,step.description_placeholders?.address_details);
    sync=()=>{const v=values();if(v.favorite!==last.favorite){last={...v};setField('location',favs[v.favorite]||'');seq++;status('');}else if(v.location!==last.location){seq++;status('');}last=values();};
    b.addEventListener('click',async()=>{if(busy)return;sync();const draft=values(),token=++seq;busy=true;verified=false;state.inFlight=true;b.disabled=true;b.style.background='#808080';b.textContent=english?'Checking address …':'Die Adresse wird überprüft …';try{const result=await transport.handleFlowStep(dialog.hass,step.flow_id,{[COMMAND]:'check',draft});if(!box.isConnected||token!==seq||values().location!==draft.location||values().favorite!==draft.favorite){if(box.isConnected)status('');return;}status(result.description_placeholders?.address_count??0,result.description_placeholders?.address_details);}catch{if(box.isConnected&&token===seq)status(0);}finally{busy=false;state.inFlight=false;b.disabled=false;}});
    addressPayload=()=>{sync();return {[COMMAND]:'continue',draft:values(),verified};};
    box.append(b);
    // Locate directly below URL when the selector is accessible, otherwise below form.
    const loc=field('location');box.style.gridColumn='1 / -1';loc.after(box);
  }else if(images){
    let choices={};try{choices=JSON.parse(step.description_placeholders?.image_choices||'{}');}catch{}
    if(!field('image')||!Object.keys(choices).length)return;
    const info=doc.createElement('div');info.style.cssText='display:flex;align-items:center;gap:12px;margin-bottom:12px;font-weight:600;';const old=doc.createElement('img');old.src=step.description_placeholders?.current_image||'';old.style.cssText='width:44px;height:48px;object-fit:contain';const desc=doc.createElement('span');desc.textContent=(english?'Selected waste type: ':'Ausgewählte Abfallart: ')+(step.description_placeholders?.waste_name||'');const labels=doc.createElement('div');labels.append(desc);info.append(old,labels);box.append(info);
    const buttons=[];const group=(title,entries)=>{if(!entries.length)return;const heading=doc.createElement('div');heading.textContent=title;heading.style.cssText='font-weight:600;margin:12px 0 6px';box.append(heading);const grid=doc.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(78px,1fr));gap:6px;';box.append(grid);
      for(const [url,name] of entries){const button=doc.createElement('button');button.type='button';button.style.cssText='display:flex;flex-direction:column;align-items:center;gap:3px;padding:6px;border:2px solid var(--divider-color,#aaa);border-radius:8px;background:var(--card-background-color,transparent);color:var(--primary-text-color);font:inherit;cursor:pointer';
        const img=doc.createElement('img');img.src=url;img.alt='';img.style.cssText='width:44px;height:48px;object-fit:contain;';const text=doc.createElement('span');text.style.cssText='font-size:12px;max-width:100%;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:block';button.style.minWidth='0';text.title=name;text.textContent=name.includes(' – ')?name.split(' – ').at(-1):name;const check=doc.createElement('span');check.style.cssText='height:16px;color:var(--primary-color,#009bc2)';button.append(img,text,check);grid.append(button);buttons.push([url,button,check]);button.addEventListener('click',()=>{setField('image',url);queueMicrotask(sync);});}};
    const entries=Object.entries(choices);group(english?'Bins:':'Mülltonnen:',entries.filter(([url])=>url.includes('/bin_')));group(english?'Containers:':'Großcontainer:',entries.filter(([url])=>url.includes('/container_')));group(english?'Other images:':'Weitere Bilder:',entries.filter(([url])=>!url.includes('/bin_')&&!url.includes('/container_')));
    const upload=doc.createElement('button');upload.type='button';upload.textContent=english?'Upload own image':'Eigenes Bild hochladen';upload.style.cssText='margin-top:12px;padding:8px;color:var(--primary-color);background:none;border:1px solid var(--divider-color);border-radius:8px;font:inherit;cursor:pointer';upload.addEventListener('click',()=>{setField('image','__upload__');queueMicrotask(()=>{sync();const primary=state.custom?.querySelector('[data-ail-action="primary"]');primary?.click();});});box.append(upload);
    const summary=doc.createElement('div');summary.style.cssText='margin:2px 0 0;font-weight:600';labels.append(summary);
    sync=()=>{const v=values().image;if(choices[v]&&old.getAttribute('src')!==v)old.src=v;for(const [url,b,check] of buttons){b.setAttribute('aria-pressed',String(v===url));b.style.borderColor=v===url?'var(--primary-color,#009bc2)':'var(--divider-color,#aaa)';const text=v===url?'✓':'';if(check.textContent!==text)check.textContent=text;}const text=(english?'Selected image: ':'Ausgewähltes Bild: ')+(choices[v]||'');if(summary.textContent!==text)summary.textContent=text;};
    const staticGallery=form.shadowRoot.querySelector('ha-markdown'),display=staticGallery?.style.display,native=field('image'),nativeDisplay=native.style.display;if(staticGallery)staticGallery.style.display='none';native.style.display='none';cleanupExtra=()=>{if(staticGallery)staticGallery.style.display=display;native.style.display=nativeDisplay;};haForm.before(box);
  }else if(dynamic||multis.length){
    const replacements=[],hidden=new Map(),language=english?'en':'de';const visible=(name,show)=>{const n=field(name);if(!n)return;if(!hidden.has(n))hidden.set(n,n.style.display);n.style.display=show?hidden.get(n):'none';};
    const summary=doc.createElement('div');summary.style.cssText='margin:8px 0;color:var(--secondary-text-color);font-size:14px';box.append(summary);haForm.after(box);
    // Place the deadline beside its native input, not after notification controls.
    if(step.step_id==='auto_update'&&field('end_days')){field('end_days').after(summary);summary.style.cssText='grid-column:1/-1;margin:0;color:var(--secondary-text-color);font-size:14px';box.style.padding='0';}
    // Replace native chip selectors only when the serialized HA schema is available.
    for(const spec of multis){const n=field(spec.name),options=spec.selector.select.options||[];if(!n||!options.length||spec.name==='order')continue;
      const opts=options.map(x=>typeof x==='string'?{value:x,label:x}:x);const wrap=doc.createElement('div');wrap.style.cssText='grid-column:1/-1;margin:4px 0 12px;';const title=doc.createElement('div');title.style.fontWeight='600';title.textContent=n.label||n.schema?.label||({types:english?'Waste types:':'Abfallarten:',channels:english?'Notification types:':'Benachrichtigungsarten:',warning_channels:english?'Notification types:':'Benachrichtigungsarten:',mobile_targets:english?'Mobile devices:':'Mobile Geräte:',warning_mobile_targets:english?'Mobile devices:':'Mobile Geräte:',script_targets:english?'Scripts:':'Scripts:',warning_script_targets:english?'Scripts:':'Scripts:',fields:english?'Settings:':'Einstellungen:'}[spec.name]||spec.name);const chips=doc.createElement('div');chips.style.cssText='display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center';wrap.append(title,chips);n.after(wrap);const old=n.style.display;n.style.display='none';let prev='';
      const draw=(v,show)=>{wrap.style.display=show?'':'none';let selected=Array.isArray(v)?v:[];if(selected.includes('all'))selected=['all'];const key=JSON.stringify(selected);if(key===prev)return;prev=key;chips.replaceChildren();for(const id of selected){const chip=doc.createElement('button');chip.type='button';chip.textContent=(opts.find(x=>x.value===id)?.label||id)+' ×';chip.setAttribute('aria-label',(english?'Remove ':'Entfernen: ')+id);chip.style.cssText='border:0;border-radius:20px;padding:8px 12px;background:var(--secondary-background-color,#ddd);color:var(--primary-text-color);font:inherit;cursor:pointer';chip.addEventListener('click',()=>setField(spec.name,selected.filter(x=>x!==id)));chips.append(chip);}
      if(!selected.includes('all')&&opts.some(x=>x.value!=='all'&&!selected.includes(x.value))){
        const add=doc.createElement('button');add.type='button';add.dataset.ailAdd='1';add.textContent=english?'+ Add':'+ Hinzufügen';add.setAttribute('aria-expanded','false');add.style.cssText='max-width:100%;border:0;border-radius:20px;padding:8px 12px;background:var(--secondary-background-color,#e4f6fb);color:var(--primary-color,#009bc2);font:inherit;cursor:pointer';
        const choices=doc.createElement('div');choices.hidden=true;choices.dataset.ailChoices='1';choices.style.cssText='flex-basis:100%;border:1px solid var(--divider-color,#aaa);border-radius:8px;padding:4px';choices.setAttribute('role','group');
        for(const x of opts.filter(x=>!selected.includes(x.value))){const op=doc.createElement('button');op.type='button';op.dataset.value=x.value;op.textContent=x.label;op.style.cssText='display:block;width:100%;text-align:left;background:none;border:0;border-radius:4px;padding:8px;color:var(--primary-text-color);font:inherit;cursor:pointer';op.addEventListener('click',()=>setField(spec.name,x.value==='all'?['all']:[...selected,x.value]));choices.append(op);}
        add.addEventListener('click',()=>{choices.hidden=!choices.hidden;add.setAttribute('aria-expanded',String(!choices.hidden));});chips.append(add,choices);
      }};replacements.push({n,old,wrap,draw,name:spec.name});}
    let colorPreview;const colorField=field('color');if(step.step_id==='type_detail'&&colorField){const wrap=doc.createElement('div');wrap.style.cssText='display:flex;align-items:center;gap:8px;grid-column:1/-1';colorPreview=doc.createElement('input');colorPreview.type='color';colorPreview.setAttribute('aria-label',english?'Waste bin colour':'Tonnenfarbe');colorPreview.style.cssText='position:absolute;inset:0;width:44px;height:48px;opacity:0;cursor:pointer;';const icon=doc.createElement('span');icon.style.cssText='width:44px;height:48px;flex:none;position:relative';icon.innerHTML=step.description_placeholders?.shape==='container'?'<svg viewBox="0 0 48 56" width="44" height="48"><path fill="#30353a" d="M7 43h8v7H7zm26 0h8v7h-8z"/><path class="color" stroke="#444" d="M3 19h42l-4 25H7zM2 14h44v8H2z"/><path fill="none" stroke="#444" stroke-width="2" d="M9 14V9h30v5M13 25v15m7-15v15m8-15v15m7-15v15"/></svg>':'<svg viewBox="0 0 48 56" width="44" height="48"><path fill="#30353a" d="M10 49h7v5h-7zm21 0h7v5h-7z"/><path class="color" stroke="#444" d="M8 13h32l-4 36H12zM5 8h38v7H5z"/><path fill="none" stroke="#444" stroke-width="2" d="M18 8V5h12v3M17 21v20m7-20v20m7-20v20"/></svg>';icon.prepend(colorPreview);colorField.before(wrap);wrap.append(icon,colorField);colorField.style.flex='1';colorPreview.addEventListener('input',()=>setField('color',colorPreview.value));colorPreview.draw=c=>{if(/^#[0-9a-f]{6}$/i.test(c||'')){colorPreview.value=c;icon.querySelector('.color').setAttribute('fill',c);}};colorPreview.cleanup=()=>{wrap.before(colorField);wrap.remove();colorField.style.flex='';};}
    sync=()=>{const v=values(),warning=step.step_id==='warning',auto=['auto_update','source_switch'].includes(step.step_id),prefix=warning?'warning_':'',on=!warning||v.warning_enabled!==false,cs=v[prefix+'channels']||[];
      const show=name=>{if(warning&&name!=='warning_enabled'&&!on)return false;if(auto&&name!=='enabled'&&!v.enabled)return false;if(step.step_id==='status_icons'&&name==='warning_limit'&&!v.show_warning)return false;if(name.endsWith('mobile_targets'))return cs.includes('mobile');if(name.endsWith('script_targets'))return cs.includes('script');return true;};
      for(const n of fields()){const name=n.name||n.schema?.name;if(name)visible(name,show(name));}for(const r of replacements){r.n.style.display='none';r.draw(v[r.name],show(r.name));}
      if(warning){const unit=v.warning_unit||'count',amount=v.warning_amount??4;const amountField=field('warning_amount');if(amountField)amountField.label=unit==='count'?(english?'Remaining collections:':'Anzahl verbleibender Abholungen:'):(english?'Warning before last collection:':'Warnung vor letztem Abfuhrtermin:');const text=!on?'':unit==='count'?(english?`Warn when ${amount} or fewer collections remain.`:`Warnung, sobald ${amount} oder weniger Abholungen ausstehen.`):(english?`Warning ${amount} ${unit} before the last collection.`:`Warnung ${amount} ${unit==='days'?'Tage':unit==='weeks'?'Wochen':'Monate'} vor dem letzten Abfuhrtermin.`);if(summary.textContent!==text)summary.textContent=text;}
      if(step.step_id==='full_reset'){const b=state.custom?.querySelector('[data-ail-action="primary"]');if(b){b.disabled=!v.confirm;b.style.background=v.confirm?'#d32f2f':'#aaa';b.textContent=english?'Reset completely':'Vollständig zurücksetzen';}}if(step.step_id==='type_detail'){for(const k of ['control_confirm','control_missed']){const n=field(k);if(n){n.style.opacity=v.control_undo?'0.45':'';n.style.pointerEvents=v.control_undo?'none':'';n.disabled=!!v.control_undo;if(v.control_undo&&v[k])setField(k,false);}}}if(step.step_id==='auto_update'){const fieldEnd=field('end_days');if(fieldEnd){const inp=fieldEnd.shadowRoot?.querySelector('ha-selector-number');if(inp&&inp.selector?.number)inp.selector={number:{...inp.selector.number,mode:'box'}};}const day=Number(v.end_days??7),year=Number(step.description_placeholders?.deadline_year);const valid=Number.isInteger(day)&&day>=1&&day<=31&&Number.isInteger(year)&&year>0;const date=valid?`${String(day).padStart(2,'0')}.01.${year}`:'';const text=v.enabled&&valid?(english?`Automatic checks end by ${date}.`:`Automatische Prüfung endet spätestens am ${date}.`):'';summary.hidden=!text;if(summary.textContent!==text)summary.textContent=text;}if(colorPreview)colorPreview.draw(v.color);
    };
    cleanupExtra=()=>{summary.remove();for(const r of replacements){r.wrap.remove();r.n.style.display=r.old;}for(const [n,display] of hidden)n.style.display=display;for(const r of replacements)r.n.style.display=r.old;colorPreview?.cleanup();};
  }else{
    const label=doc.createElement('div');label.textContent=english?'Live preview' :'Live-Vorschau';label.style.cssText='font-weight:600;margin:0 0 8px;';box.append(label);
    let card,last='';const render=()=>{if(!box.isConnected||!customElements.get('abfuhrinfolokal-minimal'))return;if(!card){card=doc.createElement('abfuhrinfolokal-minimal');box.append(card);}
      const v=values(),key=JSON.stringify(v);if(key===last)return;last=key;const day=v.pulse_when==='tomorrow'?1:0;const row={type:'gelbe_tonne',name:english?'Recycling packaging':'Gelbe Tonne',date:'2026-12-07',days:day,text:day?(english?'Tomorrow':'Morgen'):(english?'Today':'Heute'),color:'#FFD700'};
      card.setConfig({...v,use_global:false,show_actions:false});card.hass={locale:{language:english?'en':'de'},states:{'sensor.ail_preview':{state:String(day),attributes:{abfuhrinfolokal:true,next:[row],rows:[row],upcoming:[row]}}}};};
    sync=()=>{const v=values();for(const n of fields())if(String(n.name||n.schema?.name||'').startsWith('pulse_'))n.style.display=v.pulse?'':'none';box.style.display=v.pulse?'':'none';render();};
    (field('pulse')||haForm).after(box);if(!customElements.get('abfuhrinfolokal-minimal')){const url=new URL('./cards.js',import.meta.url);url.search=new URL(import.meta.url).search;cardModule ||= import(url.href);cardModule.then(sync).catch(()=>{});}
    cleanupExtra=()=>{for(const n of fields())if(String(n.name||n.schema?.name||'').startsWith('pulse_'))n.style.display='';};
  }
  const changed=()=>queueMicrotask(sync);haForm.addEventListener('value-changed',changed);state.extras={form:haForm,step,box,sync,addressPayload,cleanup:()=>{haForm.removeEventListener('value-changed',changed);cleanupExtra();box.remove();}};sync();
}

function restoreNative(state) {
  state.extras?.cleanup();state.extras=undefined;
  clearTimeout(state.appearanceTimer);state.appearanceTimer=undefined;state.appearanceRetries=0;
  state.appearance?.cleanup();state.appearance=undefined;state.appearanceFailed=false;
  state.statusCleanup?.(); state.statusCleanup=undefined; state.status=undefined;
  for(const style of state.overflowStyles || []) style.remove(); state.overflowStyles=[];
  state.custom?.remove();
  if (state.native) state.native.style.display = state.nativeDisplay;
  for (const [node,display] of state.menuItems) node.style.display = display;
  state.menuItems=[]; state.custom=state.native=state.step=undefined;
}
function hideMenuBack(root,state) {
  const menuRoot = root.querySelector('step-flow-menu')?.shadowRoot;
  const items = Array.from(menuRoot?.querySelectorAll('ha-list-item,mwc-list-item,ha-md-list-item,ha-button,button,ha-menu-item,md-menu-item,ha-card,ha-md-button,ha-text-button') || []);
  const options = state.step?.menu_options || [];
  for (const [index,item] of items.entries()) {
    const route = String(item.step || item.value || item.getAttribute('value') || '');
    const back = route === 'ail_back' || /^(Zurück|Back)$/i.test(item.textContent.trim()) || /^(Zurück|Back)$/i.test(String(item.label || item.getAttribute('label') || '').trim()) || (items.length === options.length && options[index] === 'ail_back');
    if(back && !state.menuItems.some(([node])=>node===item)) {state.menuItems.push([item,item.style.display]);item.style.display='none';}
  }
}
function decorate(dialog,state) {
  const root=dialog.shadowRoot;
  const step=dialog._step || root?.querySelector('step-flow-form,step-flow-menu')?.step;
  const params=dialog._params;
  if(!root || !ownsFlow(step,params,state.ownedFlowId) || !['form','menu','abort','create_entry'].includes(step.type)) {restoreNative(state);return;}
  state.ownedFlowId=step.flow_id;
  const host=root.querySelector('ha-dialog'); if(!host) return;
  const native=host.querySelector('ha-dialog-footer:not([data-ail-footer])');
  const form=root.querySelector('step-flow-form');
  const nativePrimary=native?.querySelector('[slot="primaryAction"],ha-button');
  const flowConfig=params?.flowConfig || form?.flowConfig;
  const t=labels[String(dialog.hass?.locale?.language || dialog.hass?.language || 'de').startsWith('en')?'en':'de'];
  const policy=navigationPolicy(step);
  // Leave native controls intact whenever the expected HA transport is absent.
  if ((policy.primary && !nativePrimary && typeof form?.submit !== 'function') || (policy.back && typeof flowConfig?.handleFlowStep !== 'function') || ((policy.close || (policy.cancel && !policy.back)) && typeof dialog.closeDialog !== 'function')) {restoreNative(state);return;}
  if(state.step===step && state.custom?.isConnected && state.native===native) {hideMenuBack(root,state);decorateStatus(dialog,state,root,step);decorateOverflow(dialog,state);decorateAppearance(dialog,state,root,step);decorateExtras(dialog,state,root,step);return;}
  restoreNative(state); state.step=step;
  const doc=dialog.ownerDocument;
  const footer=doc.createElement('div');footer.slot='footer';footer.dataset.ailFooter='1';
  footer.style.cssText='display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:center;gap:8px;padding:12px 20px;box-sizing:border-box;width:100%;';
  const error=doc.createElement('span');error.setAttribute('role','alert');error.style.cssText='color:var(--error-color,#c62828);flex:1 0 100%;text-align:right;';error.hidden=true;footer.append(error);
  const busy=()=>state.inFlight || dialog._loading || dialog._formStepLoading || form?._loading || nativePrimary?.loading;
  const add=(token,kind,handler)=>{const button=actionButton(doc,t[token],kind);button.addEventListener('click',()=>{if(!busy())handler();});footer.append(button);};
  const navigate=async command=>{
    state.inFlight=true;error.hidden=true;
    for(const button of footer.querySelectorAll('button'))button.disabled=true;
    try {
      const draft=form?.shadowRoot?.querySelector('ha-form')?.data || form?._stepData || {};
      const result=await flowConfig.handleFlowStep(dialog.hass,step.flow_id,command==='address'&&state.extras?.addressPayload?state.extras.addressPayload():navigationPayload(step,command,draft));
      if(dialog.isConnected && dialog._step===step)dialog.dispatchEvent(new CustomEvent('flow-update',{detail:{step:result},bubbles:true,composed:true}));
    } catch {error.textContent=t.error;error.hidden=false;}
    finally{state.inFlight=false;for(const button of footer.querySelectorAll('button'))button.disabled=false;}
  };
  if(policy.cancel)add('cancel','cancel',()=>policy.back?navigate('cancel'):dialog.closeDialog());
  if(policy.close)add('close','close',()=>dialog.closeDialog());
  if(policy.back)add('back','back',()=>navigate('back'));
  if(policy.primary)add(policy.primary,'primary',()=>state.extras?.addressPayload?navigate('address'):nativePrimary?nativePrimary.click():form.submit());
  state.native=native;state.nativeDisplay=native?.style.display || '';
  if(native)native.style.display='none';
  state.custom=footer;host.append(footer);hideMenuBack(root,state);decorateStatus(dialog,state,root,step);decorateOverflow(dialog,state);decorateAppearance(dialog,state,root,step);decorateExtras(dialog,state,root,step);
}
export function watchFlowDialog(dialog) {
  if(dialog.localName !== 'dialog-data-entry-flow' || states.has(dialog) || !dialog.shadowRoot)return;
  const state={menuItems:[],scheduled:false,inFlight:false};states.set(dialog,state);
  const lifecycle=new AbortController();let nestedRoot;
  const schedule=()=>{if(state.scheduled)return;state.scheduled=true;requestAnimationFrame(()=>{state.scheduled=false;if(dialog.isConnected && !lifecycle.signal.aborted){observeStep();decorate(dialog,state);}});};
  const nested=new MutationObserver(schedule);
  const observeStep=()=>{const root=dialog.shadowRoot?.querySelector('step-flow-form,step-flow-menu')?.shadowRoot;if(root!==nestedRoot){nested.disconnect();nestedRoot=root;if(root)nested.observe(root,{childList:true,subtree:true});}};
  const observer=new MutationObserver(schedule);observer.observe(dialog.shadowRoot,{childList:true,subtree:true});
  dialog.addEventListener('flow-update',schedule,{signal:lifecycle.signal});
  dialog.addEventListener('keydown',event=>{
    if(event.key!=='Escape' || event.repeat || !state.custom?.isConnected || event.composedPath().some(node=>node?.matches?.('[aria-expanded="true"],ha-select[open],mwc-select[open],[role="listbox"],ha-combo-box[opened]')))return;
    const action=state.custom.querySelector('[data-ail-action="cancel"]') || state.custom.querySelector('[data-ail-action="close"]') || state.custom.querySelector('[data-ail-action="back"]');
    if(action){event.preventDefault();event.stopImmediatePropagation();if(!state.inFlight && !action.disabled)action.click();}
  },{capture:true,signal:lifecycle.signal});
  dialog.addEventListener('dialog-closed',()=>{observer.disconnect();nested.disconnect();lifecycle.abort();restoreNative(state);states.delete(dialog);},{once:true,signal:lifecycle.signal});
  schedule();
}
export function installFlowDiscovery(win=window) {
  const doc=win.document;let timer;
  const onShow=event=>{
    if(event.detail?.dialogTag !== 'dialog-data-entry-flow')return;
    const ha=doc.querySelector('home-assistant');if(!ha?.hass?.user?.is_admin)return;
    const params=event.detail.dialogParams || {};if(params.domain && params.domain!==DOMAIN)return;
    const initialRoots=[params.dialogParentElement?.getRootNode(),...event.composedPath().map(node=>node?.shadowRoot),ha.shadowRoot,doc].filter(Boolean);
    const deadline=win.performance.now()+10000;win.clearTimeout(timer);
    function attach(){
      const visited=new Set(),queue=[...initialRoots];let found=false;
      while(queue.length && visited.size<300){const root=queue.shift();if(!root?.querySelectorAll || visited.has(root))continue;visited.add(root);
        for(const dialog of root.querySelectorAll('dialog-data-entry-flow')){const step=dialog._step || dialog.shadowRoot?.querySelector('step-flow-form,step-flow-menu')?.step;if(dialog.shadowRoot && dialog.isConnected && ownsFlow(step,dialog._params)){watchFlowDialog(dialog);found=true;}}
        for(const node of root.querySelectorAll('*'))if(node.shadowRoot)queue.push(node.shadowRoot);
      }
      if(!found && win.performance.now()<deadline)timer=win.setTimeout(attach,80);
    }
    timer=win.setTimeout(attach,0);
  };
  win.addEventListener('show-dialog',onShow,{capture:true});
  return ()=>{win.clearTimeout(timer);win.removeEventListener('show-dialog',onShow,{capture:true});};
}
if(typeof window !== 'undefined')installFlowDiscovery(window);
