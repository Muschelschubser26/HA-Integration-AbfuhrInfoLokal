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
    "full_reset": "Vollständig zurücksetzen",
    "restore": "Wiederherstellen",
    "revoke": "Freigaben widerrufen"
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
    "full_reset": "Reset completely",
    "restore": "Restore",
    "revoke": "Revoke permissions"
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
  "rule_confirm": "delete",
  "mapping_reset": "reset",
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
  "backup_restore": "restore",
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
  "full_reset": "full_reset",
  "image_catalog": "ok",
  "image_library_upload": "save",
  "rules_menu": "next",
  "rules_group": "next",
  "rules_unmapped": "save",
  "assignment_delete": "delete",
  "manual_detail": "save",
  "manual_manage": "next",
  "manual_delete": "delete",
  "rules_add": "save",
  "analysis_revoke": "revoke",
  "source_preview": "show",
  "warning_area": "next",
  "source_manage": "next",
  "source_rename": "save",
  "cards_reset": "reset",
  "backup_delete": "next",
  "backup_delete_confirm": "delete",
  "source_delete": "next",
  "source_delete_confirm": "delete",
  "source_delete_empty": "back"
});
// END GENERATED BUTTON LABELS
const returnOnly = new Set(['source_delete_empty','about','no_calendar','import_error','empty_list','backup_done','calendar_readonly','reminder_delete_empty','reminder_edit_empty']);
export function primaryButtonKey(step) {
  return step.type === 'create_entry' ? 'finish' : primaryKeys[step.step_id] || 'ok';
}
export function navigationPolicy(step) {
  const back = step?.description_placeholders?.[COMMAND] === 'back';
  if (step.type === 'menu' || returnOnly.has(step.step_id)) return {back,cancel:false,close:!back,primary:null};
  if (step.type === 'abort') return {back:false,cancel:false,close:true,primary:null};
  if (step.step_id==='history_view'&&step.description_placeholders?.has_close==='0') return {back,cancel:true,close:false,primary:null};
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
  if (['history','history_settings'].includes(step.step_id) && step.description_placeholders?.status) return 'success';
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
const FORM_GAP=24; // CSS pixels: reference gap between favorite and URL fields.
const overflowCSS = `
  :host(ha-form) {--ail-form-gap:${FORM_GAP}px;--ha-form-grid-gap:var(--ail-form-gap);}
  :host(ha-form) :is(.form,.grid,.container,ha-form-grid,.form-grid,.form-content,form) {row-gap:var(--ail-form-gap)!important;}
  :host(ha-form) > div {row-gap:var(--ail-form-gap)!important;}
  :host(ha-form) > :is(ha-selector,ha-form-boolean,ha-form-string,ha-form-select) {margin-block:0!important;}
  :host(ha-selector-select) :is(.radio-group,.options) {gap:4px!important;}
  :host(ha-selector-select) :is(ha-radio,ha-formfield,ha-md-radio) {margin-block:0!important;min-height:44px;}

  :host([data-ail-radio-idle]:not(:focus-visible)) .mdc-radio__ripple::before,
  :host([data-ail-radio-idle]:not(:focus-visible)) .mdc-radio__ripple::after {opacity:0!important;}
  :host([data-ail-radio-idle]:not(:focus-visible)) {--md-ripple-pressed-opacity:0;--md-ripple-hover-opacity:0;}
  select, ha-select, ha-combo-box, mwc-select, ha-list-item, mwc-list-item, ha-md-list-item {min-width:0;max-width:100%;}
  select, .mdc-select__selected-text, .selected-text, [part="selected-text"], .mdc-list-item__primary-text, [slot="headline"] {overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;}
  :host(ha-select), :host(ha-combo-box), :host(mwc-select) {min-width:0;max-width:100%;}
  .mdc-select__selected-text {padding-inline-end:4px;box-sizing:border-box;}
`;
function decorateOverflow(dialog,state) {
  const seen=new Set(), queue=[dialog.shadowRoot];
  state.overflowStyles ||= [];
  state.idleRadios ||= new Set();
  if(!state.radioCleanup){const release=event=>{if(event.type==='keydown'&&!['Tab','ArrowUp','ArrowDown','ArrowLeft','ArrowRight',' ','Enter'].includes(event.key))return;state.radioInteracted=true;for(const radio of state.idleRadios)radio.removeAttribute('data-ail-radio-idle');state.idleRadios.clear();};dialog.addEventListener('pointerdown',release,true);dialog.addEventListener('keydown',release,true);state.radioCleanup=()=>{dialog.removeEventListener('pointerdown',release,true);dialog.removeEventListener('keydown',release,true);for(const radio of state.idleRadios)radio.removeAttribute('data-ail-radio-idle');state.idleRadios.clear();state.radioInteracted=false;};}
  while(queue.length && seen.size<120) {
    const root=queue.shift();if(!root || seen.has(root))continue;seen.add(root);
    if(!root.querySelector('style[data-ail-overflow]')) {
      const style=dialog.ownerDocument.createElement('style');style.dataset.ailOverflow='1';style.textContent=overflowCSS;root.append(style);state.overflowStyles.push(style);
    }
    if(!state.radioInteracted)for(const radio of root.querySelectorAll('ha-radio,ha-md-radio,md-radio')){radio.setAttribute('data-ail-radio-idle','');state.idleRadios.add(radio);}
    for(const node of root.querySelectorAll('step-flow-form,step-flow-menu,ha-form,ha-selector,ha-selector-select,ha-selector-boolean,ha-form-boolean,ha-formfield,ha-radio,ha-md-radio,md-radio,ha-select,ha-combo-box,mwc-select,ha-list-item,mwc-list-item,ha-md-list-item,md-filled-select,md-outlined-select'))if(node.shadowRoot)queue.push(node.shadowRoot);
  }
}

// Use the actual card component as a selectable preview. Keep the native
// native selectors as a safe fallback when HA internals differ.
let cardModule;
function sampleDate(days){const d=new Date();d.setDate(d.getDate()+days);return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
export function decorateAppearance(dialog,state,root,step) {
  if(step.step_id!=='dashboard_view'||state.appearanceFailed)return;
  const form=root.querySelector('step-flow-form'),formRoot=form?.shadowRoot;
  const haForm=formRoot?.querySelector('ha-form');
  const field=[...(haForm?.shadowRoot?.querySelectorAll('ha-selector,ha-form-select')||[])].find(n=>n.name==='size'||n.schema?.name==='size');
  if(state.appearance?.form===haForm && state.appearance?.field===field && state.appearance?.group.isConnected){state.appearance.sync();return;}
  state.appearance?.cleanup();state.appearance=undefined;
  if(!haForm||!field||!['small','standard','large'].includes(haForm.data?.size)){
    if(!state.appearanceTimer && (state.appearanceRetries||0)<30){state.appearanceRetries=(state.appearanceRetries||0)+1;state.appearanceTimer=setTimeout(()=>{state.appearanceTimer=undefined;if(dialog.isConnected&&state.step===step)decorateAppearance(dialog,state,root,step);},150);}return;
  }
  if(!customElements.get('abfuhrinfolokal-minimal')){
    const url=new URL('cards.js',import.meta.url);url.search=new URL(import.meta.url).search;
    if(!cardModule){cardModule=import(url.href).catch(()=>null);cardModule.then(()=>{if(state.step===step && customElements.get('abfuhrinfolokal-minimal'))decorateAppearance(dialog,state,root,step);});}return;
  }
  const doc=dialog.ownerDocument,english=String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en');
  const group=doc.createElement('div');group.dataset.ailAppearance='1';group.setAttribute('role','group');group.setAttribute('aria-label',english?'Display size':'Darstellungsgröße');group.style.cssText='display:flex;flex-direction:column;gap:12px;margin:16px 0 20px;';
  const buttons=[];const fieldDisplay=field.style.display;
  const row={type:'gelbe_tonne',name:english?'Recycling packaging':'Gelbe Tonne',date:sampleDate(2),days:2,text:english?'In 2 days':'In 2 Tagen'};
  const draftState=state.appearanceDraft?.step===step?state.appearanceDraft:(state.appearanceDraft={step,positions:{},lastTargets:JSON.stringify(haForm.data?.card_types||[])});let stored={},busy=false,disposed=false;const appearanceDraft=draftState.positions;try{stored=JSON.parse(step.description_placeholders?.card_settings||'{}');}catch{}
  const find=name=>[...(haForm.shadowRoot?.querySelectorAll('ha-selector,ha-form-select')||[])].find(n=>n.name===name||n.schema?.name===name);
  const set=(name,value)=>{if(name==='size'||name.startsWith('position_'))appearanceDraft[name]=value;find(name)?.dispatchEvent(new CustomEvent('value-changed',{detail:{value},bubbles:true,composed:true}));};
  const sync=()=>{if(busy||disposed)return;busy=true;try{hidePositions();const values=()=>({...form._stepData,...haForm.data,...appearanceDraft});const targets=values().card_types||[],targetKey=JSON.stringify(targets);if(targetKey!==draftState.lastTargets){draftState.lastTargets=targetKey;if(targets.length===1&&stored[targets[0]]){const old=stored[targets[0]];set('size',old.size);for(const k of ['small','standard','large'])set('position_'+k,old.image_positions?.[k]||old.image_position||'left');}}const v=values(),primary=state.custom?.querySelector('[data-ail-action=primary]');if(primary){primary.disabled=!targets.length;primary.style.background=targets.length?'var(--primary-color,#039bc1)':'#808080';}for(const [key,button,check,card,select] of buttons){const p=v['position_'+key]||v.image_position||'left';select.value=p==='right'?'after_middle':p;card.setConfig({use_global:false,size:key,date_format:'both',image_position:p});const active=key===v.size;button.setAttribute('aria-pressed',String(active));button.style.borderColor=active?'var(--primary-color,#039bc1)':'var(--divider-color,#aaa)';check.textContent=active?(english?'✓ Selected':'✓ Ausgewählt'):'';}}finally{busy=false;}};
  const hiddenPositions=new Map();const hidePositions=()=>{for(const k of ['size','position_small','position_standard','position_large','image_position']){const n=find(k);if(n){if(!hiddenPositions.has(n))hiddenPositions.set(n,n.style.display);if(n.style.display!=='none')n.style.display='none';}}};const changed=()=>{sync();queueMicrotask(sync);};const observer=new MutationObserver(()=>{hidePositions();const anchor=find('position_small')||find('image_position');if(!group.isConnected&&anchor)anchor.before(group);});const cleanup=()=>{disposed=true;observer.disconnect();haForm.removeEventListener('value-changed',changed);group.remove();field.style.display=fieldDisplay;field.style.marginBlockStart=fieldMargin;for(const [n,style] of hiddenPositions)n.style.display=style;};const fieldMargin=field.style.marginBlockStart;
  for(const [key,label] of [['small',english?'Small':'Klein'],['standard','Standard'],['large',english?'Large':'Groß']]){
    const button=doc.createElement('div');button.setAttribute('role','button');button.tabIndex=0;button.dataset.ailSize=key;
    button.style.cssText='box-sizing:border-box;width:100%;text-align:start;font:inherit;color:var(--primary-text-color);background:var(--card-background-color,transparent);border:2px solid var(--divider-color,#aaa);border-radius:12px;padding:8px;cursor:pointer;';
    const header=doc.createElement('div');header.style.cssText='display:flex;justify-content:space-between;align-items:center;font-weight:600;margin-bottom:6px;';
    const name=doc.createElement('span');name.textContent=label;const check=doc.createElement('span');check.style.cssText='font-size:12px;color:var(--primary-color,#039bc1)';header.append(name,check);
    const card=doc.createElement('abfuhrinfolokal-minimal');card.setConfig({use_global:false,size:key,date_format:'both'});card.hass={locale:{language:english?'en':'de'},states:{'sensor.ail_preview':{state:'2',attributes:{abfuhrinfolokal:true,next:[row],rows:[row],upcoming:[row]}}}};
    card.style.pointerEvents='none';card.setAttribute('aria-hidden','true');const lab=doc.createElement('label');lab.textContent=english?'Image position:':'Position des Abfallbildes:';lab.style.cssText='display:block;margin:6px 0;font-size:13px;font-weight:400';const select=doc.createElement('select');select.style.cssText='display:block;width:100%;padding:8px;margin:4px 0;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;font:inherit';for(const [value,title] of [['left',english?'Before text':'Vor dem Text'],['after_left',english?'After text – Left':'Nach dem Text – Links'],['after_middle',english?'After text – Centre':'Nach dem Text – Mitte'],['after_right',english?'After text – Right':'Nach dem Text – Rechts']]){const opt=doc.createElement('option');opt.value=value;opt.textContent=title;select.append(opt);}for(const evt of ['click','keydown','pointerdown'])select.addEventListener(evt,e=>e.stopPropagation());select.addEventListener('change',()=>{set('position_'+key,select.value);sync();});lab.append(select);button.append(header,lab,card);group.append(button);buttons.push([key,button,check,card,select]);
    button.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();button.click();}});
    button.addEventListener('click',()=>{
      if(form._loading||haForm.disabled)return;
      // Same value-changed event as HA's own selector. Native form still validates and saves.
      set('size',key);
      if((haForm.data?.size??form._stepData?.size)!==key&&typeof (dialog._params?.flowConfig||form.flowConfig)?.handleFlowStep!=='function'){cleanup();state.appearanceFailed=true;state.appearance=null;return;}
      sync();
    });
  }
  if(state.appearanceFailed)return;
  const anchor=find('position_small')||find('image_position');if(anchor){group.style.gridColumn='1/-1';anchor.before(group);}else haForm.before(group);hidePositions();field.style.marginBlockStart='16px';observer.observe(haForm.shadowRoot,{childList:true,subtree:true});
  haForm.addEventListener('value-changed',changed);state.appearance={form:haForm,field,group,sync,cleanup,draft:()=>({...form._stepData,...haForm.data,...appearanceDraft})};sync();
}
// Extra controls use the native form data and scoped flow transport.
// Shared catalogue for browsing, assigning and editing waste types. Filters never alter the selection.
function imageCatalogue(doc,step,english,values,setField,{browse=false,inline=false,onUpload}={}){
  let choices={},meta={};try{choices=JSON.parse(step.description_placeholders?.image_choices||'{}');meta=JSON.parse(step.description_placeholders?.image_meta||'{}');}catch{}
  if(!Object.keys(choices).length)return null;
  const tr=(de,en)=>english?en:de, root=doc.createElement('div');root.dataset.ailCatalogue='1';
  const info=doc.createElement('div');info.style.cssText='display:flex;align-items:center;gap:12px;margin:8px 0;font-weight:600';
  const old=doc.createElement('img');old.style.cssText='width:44px;height:48px;object-fit:contain';old.alt='';
  const labels=doc.createElement('div'),desc=doc.createElement('div'),summary=doc.createElement('div');
  desc.textContent=browse?tr('Bilderkatalog','Image catalogue'):tr('Ausgewählte Abfallart: ','Selected waste type: ')+(step.description_placeholders?.waste_name||'');labels.append(desc,summary);info.append(old,labels);root.append(info);
  const groups=[['bin',tr('Klassische Mülltonnen','Classic bins')],['container',tr('Klassische Container','Classic containers')],['three_d_bin',tr('3D-Mülltonnen','3D bins')],['three_d_container',tr('3D-Container','3D containers')],['other',tr('Weitere Bilder','Other images')],['own',tr('Eigene Bilder','Own images')]];
  const groupFor=url=>meta[url]?.group|| (url.includes('/bin_')?'bin':url.includes('/container_')?'container':url.startsWith('/abfuhrinfolokal_images/')||url.startsWith('/local/')?'own':'other');
  const filters=doc.createElement('div');filters.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:12px 0';
  function input(label,options){const wrap=doc.createElement('label');wrap.style.cssText='display:flex;flex-direction:column;gap:4px;font-size:13px';wrap.append(doc.createTextNode(label));const el=doc.createElement(options?'select':'input');el.style.cssText='min-width:0;width:100%;box-sizing:border-box;padding:8px;border:1px solid var(--divider-color,#aaa);border-radius:6px;background:var(--card-background-color,#fff);color:var(--primary-text-color);font:inherit';if(options)for(const [v,t] of options){const opt=doc.createElement('option');opt.value=v;opt.textContent=t;el.append(opt);}else{el.type='search';el.placeholder=tr('Bildname suchen …','Search image names …');}wrap.append(el);filters.append(wrap);return el;}
  const type=input(tr('Typ:','Type:'),[['',tr('Alle Typen','All types')],...groups]);type.dataset.ailFilter='type';
  const palette=new Map();for(const m of Object.values(meta))if(m.color)palette.set(m.color,m.color_name);
  const colour=input(tr('Farbe:','Colour:'),[['',tr('Alle Farben','All colours')],...palette]);colour.dataset.ailFilter='color';
  const search=input(tr('Bildname:','Image name:'));search.dataset.ailFilter='name';root.append(filters);
  const content=doc.createElement('div'),empty=doc.createElement('div');empty.textContent=tr('Keine passenden Bilder gefunden.','No matching images found.');root.append(content,empty);
  const sections=[],buttons=[];const legacy=/^\/abfuhrinfolokal_static\/(?:restmuell(?:_fortnight|_weekly)?|gelbe_tonne|papiertonne|biotonne|biomuell_fortnight|green_fortnight|green_weekly|combined_container|combined_weekly|schadstoffe|shaded_[a-z_]+)\.svg$/;
  for(const [key,title] of groups){const entries=Object.entries(choices).filter(([url])=>groupFor(url)===key&&!legacy.test(url));if(!entries.length)continue;
    const section=doc.createElement('section');section.dataset.ailGroup=key;const heading=doc.createElement('div');heading.textContent=title+':';heading.style.cssText='font-weight:600;margin:12px 0 6px';const grid=doc.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(78px,1fr));gap:6px';section.append(heading,grid);content.append(section);const items=[];sections.push([section,items]);
    for(const [url,name] of entries){const button=doc.createElement('button');button.type='button';button.title=name;button.style.cssText='display:flex;flex-direction:column;align-items:center;gap:3px;padding:6px;min-width:0;border:2px solid var(--divider-color,#aaa);border-radius:8px;background:var(--card-background-color,transparent);color:var(--primary-text-color);font:inherit;cursor:pointer';
      const img=doc.createElement('img');img.src=url;img.alt='';img.loading='lazy';img.style.cssText='width:48px;height:52px;object-fit:contain';const text=doc.createElement('span');text.style.cssText='font-size:12px;max-width:100%;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:block';text.title=name;text.textContent=meta[url]?.color_name||(name.includes(' – ')?name.split(' – ').at(-1):name);const check=doc.createElement('span');check.style.cssText='height:16px;color:var(--primary-color,#009bc2)';button.append(img,text,check);grid.append(button);const item={url,name,button,check,key};items.push(item);buttons.push(item);
      button.style.touchAction='manipulation';button.addEventListener('pointerdown',e=>{e.stopPropagation();});button.addEventListener('mousedown',e=>e.preventDefault());button.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();setField('image',url);if(inline&&meta[url]?.hex)setField('color',meta[url].hex);queueMicrotask(sync);});}}
  function filter(){const q=search.value.trim().toLocaleLowerCase();let count=0;for(const [section,items] of sections){let visible=0;for(const i of items){const match=(!type.value||i.key===type.value)&&(!colour.value||meta[i.url]?.color===colour.value)&&(!q||i.name.toLocaleLowerCase().includes(q));i.button.style.display=match?'flex':'none';if(match)visible++;}section.hidden=!visible;count+=visible;}empty.hidden=count!==0;}
  for(const f of [type,colour,search])f.addEventListener(f===search?'input':'change',filter);
  if(!browse){const standard=doc.createElement('button');standard.type='button';standard.textContent=tr('Standardbild verwenden','Use default image');standard.style.cssText='margin-top:12px;padding:8px;color:var(--primary-color);background:none;border:1px solid var(--divider-color);border-radius:8px;font:inherit;cursor:pointer';standard.addEventListener('click',()=>{setField('image','__default__');queueMicrotask(sync);});root.append(standard);}
  if(onUpload){const upload=doc.createElement('button');upload.type='button';upload.textContent=tr('Eigenes Bild hochladen','Upload own image');upload.style.cssText='margin:12px 0 0 8px;padding:8px;color:var(--primary-color);background:none;border:1px solid var(--divider-color);border-radius:8px;font:inherit;cursor:pointer';upload.addEventListener('click',onUpload);root.append(upload);}
  function sync(){const v=values().image;const image=choices[v]?v:(v==='__default__'?step.description_placeholders?.default_image:step.description_placeholders?.current_image)||'';if(image&&old.getAttribute('src')!==image)old.src=image;old.hidden=!image;for(const {url,button,check} of buttons){button.setAttribute('aria-pressed',String(v===url));button.style.borderColor=v===url?'var(--primary-color,#009bc2)':'var(--divider-color,#aaa)';const t=v===url?'✓':'';if(check.textContent!==t)check.textContent=t;}const text=tr('Ausgewähltes Bild: ','Selected image: ')+(choices[v]||tr('Standardbild','Default image'));if(summary.textContent!==text)summary.textContent=text;summary.style.display=text?'':'none';}
  filter();sync();return {root,sync};
}

// Confirmation is a presentation gate; backend handlers independently validate it.
// BEGIN GENERATED CONFIRMATIONS
const CONFIRMATIONS={"source_delete_confirm":["Löschen","Delete",true],"backup_delete_confirm":["Löschen","Delete",true],"cards_reset":["Zurücksetzen","Reset",true],"favorite_delete_confirm":["Löschen","Delete",true],"image_delete_confirm":["Löschen","Delete",true],"assignment_delete":["Löschen","Delete",true],"rule_confirm":["Löschen","Delete",true],"manual_delete":["Löschen","Delete",true],"reminder_delete_confirm":["Löschen","Delete",true],"calendar_delete":["Löschen","Delete",true],"history_delete":["Löschen","Delete",true],"mapping_reset":["Zurücksetzen","Reset",true],"types_reset_confirm":["Zurücksetzen","Reset",true],"full_reset":["Zurücksetzen","Reset",true],"analysis_revoke":["Widerrufen","Revoke",true],"backup_restore":["Wiederherstellen","Restore",true],"backup_create":["Erstellen","Create",false],"preview":["Importieren","Import",false],"missed_close_confirm":["Bestätigen","Confirm",false]};
// END GENERATED CONFIRMATIONS
const RESET_STEPS=new Set(Object.keys(CONFIRMATIONS).filter(k=>CONFIRMATIONS[k][2]));
const DIRTY_STEPS=new Set(['auto_update','source_switch']);
const SWITCH_STEPS=new Set(['source_switch','source_active']);
// The native HA form gap is 24px; keep 40% of it at the explicitly approved boundaries.
const COMPACT_BEFORE={rules_add:['exact'],auto_update:['auto_import','notify_imported','season_start'],dashboard_minimal:['pulse'],dashboard_compact:['highlight','show_unknown','sort'],dashboard_preview:['show_days','group_month','days'],status_icons:['show_clock','show_warning','warning_limit'],reminder_new:['suppress_confirmed'],reminder_detail:['suppress_confirmed'],manual_detail:['cutoff','reminder_enabled','time']};
const GATED_STEPS=new Set([...Object.keys(CONFIRMATIONS),'backup_delete','types_reset']);
export function confirmationReady(step,v,word=CONFIRMATIONS[step]?.[0]){
  if(step==='backup_delete')return Array.isArray(v.backups)&&v.backups.length>0;
  if(step==='types_reset')return Array.isArray(v.types)&&v.types.length>0&&Array.isArray(v.fields)&&v.fields.length>0;
  if(step==='backup_restore'&&!v.backup_kind)return false;
  return step==='full_reset' ? typeof word==='string'&&v.confirm===word : Object.hasOwn(CONFIRMATIONS,step)&&v.confirm===true;
}
function syncConfirmation(state,step,v,word){
  if(!GATED_STEPS.has(step)&&!DIRTY_STEPS.has(step))return;
  const b=state.custom?.querySelector('[data-ail-action=primary]');if(!b)return;
  const ready=(DIRTY_STEPS.has(step)?JSON.stringify(v)!==state.initialSettings?.value:confirmationReady(step,v,word))&&!state.inFlight;
  b.disabled=!ready;b.style.background=ready?(RESET_STEPS.has(step)?'#d32f2f':'var(--primary-color,#039bc1)'):'#aaa';
  b.style.color='white';b.style.animation=ready&&step==='full_reset'?'ail-confirm-pulse 2s ease-in-out infinite':'';
}

// A single modal for every checked URL entry point. The original form stays mounted.
export function localCalendarPopup(parent, meta, english, onDone=()=>{}, shareUrl=false) {
  const doc=parent.ownerDocument, modal=doc.createElement('dialog');
  if(typeof modal.showModal!=='function'||typeof parent.hass?.callWS!=='function')return ()=>{};
  const t=(de,en)=>english?en:de;
  const previous=parent.inert, focused=parent.shadowRoot?.activeElement||doc.activeElement;
  let busy=false,writing=false,closed=false,sequence=0,counts=null,selection=new Set();
  modal.dataset.ailLocalCalendarPopup='1';modal.setAttribute('aria-labelledby','ail-local-calendar-heading');
  const win=doc.defaultView,theme=win.getComputedStyle(parent);
  for(const name of ['--primary-color','--primary-text-color','--secondary-text-color','--card-background-color','--divider-color','--error-color','--text-primary-color']){const value=theme.getPropertyValue(name);if(value)modal.style.setProperty(name,value);}
  modal.style.cssText+=';box-sizing:border-box;width:min(560px,calc(100vw - 32px));max-width:calc(100vw - 32px);max-height:calc(100dvh - 32px);overflow:auto;border:0;border-radius:20px;padding:24px;color:var(--primary-text-color,#202124);background:var(--card-background-color,#fff);font:inherit;box-shadow:0 12px 35px #0005;';
  const style=doc.createElement('style');style.textContent='dialog[data-ail-local-calendar-popup]::backdrop{background:rgba(0,0,0,.4)} dialog[data-ail-local-calendar-popup] button:disabled{background:#aaa!important;cursor:default!important;opacity:.7}';modal.append(style);
  const header=doc.createElement('div');header.style.cssText='display:flex;align-items:center;gap:12px;margin-bottom:24px;';
  const x=doc.createElement('button');x.type='button';x.textContent='×';x.setAttribute('aria-label',t('Schließen','Close'));x.style.cssText='border:0;background:none;color:inherit;font-size:28px;cursor:pointer;padding:0 8px;';
  const title=doc.createElement('h2');title.id='ail-local-calendar-heading';title.textContent=t('In lokalen Kalender importieren','Import into local calendar');title.style.cssText='font-size:20px;line-height:1.35;margin:0;';header.append(x,title);const closeHelp=popupHelp(modal,header,"local_calendar_popup",english);
  const intro=doc.createElement('p');intro.textContent=t('Wähle den Zielkalender und die zu importierenden Kalender. Abholtermine werden als Ganztagstermine angelegt. Vorhandene Termine bleiben unverändert.','Choose the target and the calendars to import. Collections are added as all-day events. Existing events remain unchanged.');intro.style.cssText='margin:0 0 16px;line-height:1.5;';
  const label=doc.createElement('label');label.textContent=t('Lokaler Zielkalender:','Local target calendar:');label.style.cssText='display:grid;gap:8px;font-weight:600;';
  const select=doc.createElement('select');select.style.cssText='width:100%;font:inherit;padding:12px;border:1px solid var(--divider-color,#aaa);border-radius:8px;background:var(--card-background-color,#fff);color:var(--primary-text-color,#202124);';
  for(const target of meta.targets){const o=doc.createElement('option');o.value=target.id;o.textContent=target.label;select.append(o);}label.append(select);
  const listTitle=doc.createElement('h3');listTitle.textContent=t('Gefundene Kalender:','Discovered calendars:');listTitle.style.cssText='font-size:16px;margin:20px 0 8px;';
  const list=doc.createElement('div');list.style.cssText='display:grid;gap:0;';
  const status=doc.createElement('p');status.setAttribute('role','status');status.setAttribute('aria-live','polite');status.style.cssText='line-height:1.5;min-height:1.5em;margin:16px 0;';
  const footer=doc.createElement('div');footer.style.cssText='display:flex;gap:8px;justify-content:space-between;margin-top:24px;';
  const cancel=actionButton(doc,t('Abbrechen','Cancel'),'cancel'), submit=actionButton(doc,t('Importieren','Import'),'primary');footer.append(cancel,submit);
  modal.append(header,intro,label,listTitle,list,status,footer);
  const available=()=>meta.calendars.filter(c=>{const r=counts?.find(v=>v.id===c.id);return r&&r.total>r.existing;});
  function updateButtons(){submit.disabled=busy||!counts||!available().some(c=>selection.has(c.id));select.disabled=busy;x.disabled=writing;cancel.disabled=writing;}
  function draw(){list.replaceChildren();for(const c of meta.calendars){const r=counts?.find(v=>v.id===c.id);const row=doc.createElement('label');row.style.cssText='display:flex;align-items:flex-start;gap:12px;padding:12px 0;border-bottom:1px solid var(--divider-color,#ddd);';const box=doc.createElement('input');box.type='checkbox';box.style.cssText='accent-color:var(--primary-color,#039bc1);margin-top:5px;width:18px;height:18px;';box.checked=selection.has(c.id);box.disabled=busy||!r||r.existing===r.total;box.addEventListener('change',()=>{if(box.checked)selection.add(c.id);else selection.delete(c.id);updateButtons();});const content=doc.createElement('div');content.style.cssText='display:grid;gap:4px;flex:1;min-width:0;overflow-wrap:anywhere;';const name=doc.createElement('strong');name.textContent=c.label;const state=doc.createElement('span');const detail=doc.createElement('small');if(!r){state.textContent=t('Wird geprüft …','Checking …');}else if(!r.total){state.textContent=t('Keine Abholtermine im Prüfzeitraum','No collections in the checked period');}else if(r.existing===r.total){state.textContent=t('Bereits vollständig importiert','Already fully imported');state.style.color='var(--success-color,#388e3c)';}else if(r.existing){state.textContent=t('Teilweise importiert','Partly imported');state.style.color='var(--warning-color,#b66a00)';}else{state.textContent=t('Noch nicht importiert','Not yet imported');}if(r)detail.textContent=t(`${r.existing} vorhanden · ${r.total-r.existing} neu`,`${r.existing} existing · ${r.total-r.existing} new`);content.append(name,state,detail);row.append(box,content);list.append(row);}updateButtons();}
  function close(force=false){if(closed||writing&&!force)return;closed=true;closeHelp();sequence++;if(modal.open)modal.close();modal.remove();parent.inert=previous;if(parent.isConnected){try{focused?.focus?.({preventScroll:true});}catch{}}}
  async function request(importing=false){const seq=++sequence,target=select.value;busy=true;writing=importing;status.textContent=importing?t('Abholtermine werden importiert …','Importing collections …'):t('Zielkalender wird geprüft …','Checking target calendar …');draw();try{const result=await parent.hass.callWS({type:'abfuhrinfolokal/local_calendar_import',token:meta.token,target,...(importing?{selected:available().filter(c=>selection.has(c.id)).map(c=>c.id),confirm:true,share_url:shareUrl===true}:{})});if(closed||sequence!==seq)return;if(!Array.isArray(result.calendars)){counts=null;selection.clear();status.textContent=t('Ergebnis konnte nicht überprüft werden. Bitte Adresse erneut prüfen.','Could not verify the result. Check the address again.');return;}counts=result.calendars;selection=new Set(available().map(c=>c.id));if(importing&&!result.failed){busy=false;writing=false;close();onDone(result.created);return;}status.textContent=importing?t(`${result.created} importiert. Import unterbrochen; bitte erneut versuchen.`,`${result.created} imported. Import interrupted; please retry.`):t('Wähle die gewünschten Kalender aus.','Select the calendars to import.');}catch{if(!closed&&sequence===seq){counts=null;selection.clear();status.textContent=t('Kalenderprüfung fehlgeschlagen. Schließe das Popup und überprüfe die Adresse erneut.','Calendar check failed. Close the popup and check the address again.');}}finally{if(!closed&&sequence===seq){busy=false;writing=false;draw();}}}
  x.addEventListener('click',()=>close());cancel.addEventListener('click',()=>close());submit.addEventListener('click',()=>{if(!submit.disabled)request(true);});select.addEventListener('change',()=>{counts=null;selection.clear();request();});modal.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();close();});modal.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close();}});modal.addEventListener('close',()=>close(true));
  doc.body.append(modal);try{modal.showModal();parent.inert=true;}catch{modal.remove();return ()=>{};}select.focus();request();return ()=>close(true);
}

// Admin-only HA server-side ICS browser. No client filesystem access or automatic choice.
export function localFilePopup(parent, start, english, onDone=()=>{}) {
  const doc=parent.ownerDocument, modal=doc.createElement('dialog'), t=(de,en)=>english?en:de;
  if(typeof modal.showModal!=='function'||typeof parent.hass?.callWS!=='function')return ()=>{};
  const oldInert=parent.inert, focused=parent.shadowRoot?.activeElement||doc.activeElement;
  let current=null, selected='', closed=false, seq=0, busy=false;
  modal.dataset.ailFilePopup='1';modal.setAttribute('aria-label',t('Lokale Kalenderdatei auswählen','Select local calendar file'));
  const theme=doc.defaultView.getComputedStyle(parent);
  for(const name of ['--primary-color','--primary-text-color','--secondary-text-color','--card-background-color','--divider-color','--error-color','--text-primary-color']){const value=theme.getPropertyValue(name);if(value)modal.style.setProperty(name,value);}
  modal.style.cssText+=';box-sizing:border-box;width:min(620px,calc(100vw - 32px));max-width:calc(100vw - 32px);max-height:calc(100dvh - 32px);overflow:auto;border:0;border-radius:20px;padding:24px;color:var(--primary-text-color,#202124);background:var(--card-background-color,#fff);font:inherit;box-shadow:0 12px 35px #0005;';
  const style=doc.createElement('style');style.textContent='dialog[data-ail-file-popup]::backdrop{background:#0006} dialog[data-ail-file-popup] button:disabled{opacity:.5;cursor:default}';modal.append(style);
  const header=doc.createElement('div');header.style.cssText='display:flex;align-items:center;gap:12px;margin-bottom:24px';
  const x=doc.createElement('button');x.type='button';x.textContent='×';x.setAttribute('aria-label',t('Schließen','Close'));x.style.cssText='border:0;background:none;color:inherit;font-size:30px;min-width:44px;min-height:44px;cursor:pointer';
  const title=doc.createElement('strong');title.textContent=t('Lokale Kalenderdatei auswählen','Select local calendar file');title.style.cssText='font-size:20px;flex:1';header.append(x,title);const closeHelp=popupHelp(modal,header,"local_file_popup",english);
  const intro=doc.createElement('p');intro.textContent=t('Navigiere zum gewünschten Ordner und wähle eine Kalenderdatei aus.','Navigate to the desired folder and select a calendar file.');
  const pathBox=doc.createElement('div');pathBox.style.cssText='display:flex;align-items:center;gap:12px;padding:12px;border-radius:8px;background:color-mix(in srgb,var(--primary-text-color,#222) 6%,transparent);margin:16px 0';
  const pathLabel=doc.createElement('div');pathLabel.style.cssText='flex:1;min-width:0;overflow-wrap:anywhere';const caption=doc.createElement('small');caption.textContent=t('Aktueller Ordner:','Current folder:');const pathText=doc.createElement('div');pathText.style.cssText='font-weight:500;margin-top:8px';pathLabel.append(caption,pathText);
  const up=doc.createElement('button');up.type='button';up.setAttribute('aria-label',t('Eine Ordnerebene nach oben','Up one folder'));up.style.cssText='width:48px;height:48px;border:0;background:none;color:var(--primary-color,#039bc1);cursor:pointer';up.append(folderGlyph(doc,true));pathBox.append(pathLabel,up);
  const list=doc.createElement('div');list.style.cssText='border:1px solid var(--divider-color,#ccc);border-radius:8px;min-height:180px;max-height:45dvh;overflow:auto;padding:6px;';
  const status=doc.createElement('div');status.setAttribute('role','status');status.style.cssText='font-size:13px;color:var(--secondary-text-color);margin:8px 0';
  const footer=doc.createElement('div');footer.style.cssText='display:flex;gap:8px;justify-content:space-between;margin-top:24px;flex-wrap:wrap';const cancel=actionButton(doc,t('Abbrechen','Cancel'),'cancel'), submit=actionButton(doc,t('Datei übernehmen','Select file'),'primary');footer.append(cancel,submit);modal.append(header,intro,pathBox,list,status,footer);
  const buttons=()=>{up.disabled=busy||!current?.parent;up.style.color=up.disabled?'#808080':'var(--primary-color,#039bc1)';submit.disabled=busy||!selected;submit.style.background=submit.disabled?'#aaa':'var(--primary-color,#039bc1)';};
  function close(value){if(closed)return;closed=true;closeHelp();seq++;if(modal.open)modal.close();modal.remove();parent.inert=oldInert;if(value)onDone(value);if(parent.isConnected)focused?.focus?.({preventScroll:true});}
  function render(){list.replaceChildren();if(!current?.entries?.length){const empty=doc.createElement('p');empty.textContent=t('Keine ICS-Dateien vorhanden.','No ICS files found.');list.append(empty);}for(const entry of current?.entries||[]){const folder=entry.kind==='folder', row=doc.createElement(folder?'button':'label');if(folder)row.type='button';row.style.cssText='box-sizing:border-box;display:flex;align-items:center;gap:12px;padding:10px;width:100%;min-height:48px;background:none;border:0;color:inherit;text-align:left;font:inherit;cursor:pointer';const glyph=folderGlyph(doc,false,!folder);glyph.style.color=folder?'#b18a28':'var(--primary-color,#039bc1)';row.append(glyph);const name=doc.createElement('span');name.textContent=entry.name;name.style.cssText='flex:1;min-width:0;overflow-wrap:anywhere';row.append(name);if(folder){const arrow=doc.createElement('span');arrow.textContent='›';row.append(arrow);row.addEventListener('click',()=>load(current.path.replace(/\/$/,'')+'/'+entry.name));}else{const radio=doc.createElement('input');radio.type='radio';radio.name='ail-ics-file';radio.checked=false;radio.style.cssText='accent-color:var(--primary-color,#039bc1);width:20px;height:20px;flex:none';radio.addEventListener('change',()=>{selected=radio.checked?entry.name:'';buttons();});row.append(radio);}list.append(row);}buttons();}
  async function load(path,fallback=false){const request=++seq;selected='';busy=true;list.replaceChildren();status.textContent=t('Ordner wird geladen …','Loading folder …');buttons();try{const result=await parent.hass.callWS({type:'abfuhrinfolokal/browse_ics',path});if(closed||request!==seq)return;if(!result||!Array.isArray(result.entries)||typeof result.path!=='string')throw Error('invalid response');current=result;pathText.textContent=current.path;status.textContent='';busy=false;render();}catch{if(closed||request!==seq)return;if(fallback&&path){load('');return;}busy=false;status.textContent=t('Ordner nicht verfügbar.','Folder unavailable.');render();}}
  x.addEventListener('click',()=>close());cancel.addEventListener('click',()=>close());up.addEventListener('click',()=>{if(current?.parent)load(current.parent)});submit.addEventListener('click',()=>{if(!submit.disabled)close(current.path.replace(/\/$/,'')+'/'+selected)});modal.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();close()});modal.addEventListener('close',()=>close());doc.body.append(modal);
  try{modal.showModal();parent.inert=true;}catch{modal.remove();return ()=>{};}
  load(start||'',true);return ()=>close();
}
function folderGlyph(doc, up=false, file=false){const svg=doc.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('width',up?'32':'24');svg.setAttribute('height',up?'32':'24');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','2');svg.setAttribute('stroke-linecap','round');svg.setAttribute('stroke-linejoin','round');svg.setAttribute('aria-hidden','true');svg.style.flex='none';const p=doc.createElementNS(svg.namespaceURI,'path');p.setAttribute('d',file?'M5 5h14v15H5z M5 10h14 M8 3v4 M16 3v4 M8 14h2 M14 14h2':up?'M3 7V5h6l3 3h9v12H3z M12 17V10 M8 14l4-4 4 4':'M3 7V5h6l3 3h9v12H3z');svg.append(p);return svg;}

export function decorateExtras(dialog,state,root,step){
  const form=root.querySelector('step-flow-form'),haForm=form?.shadowRoot?.querySelector('ha-form');
  if(!haForm?.shadowRoot)return;
  const english=String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en');
  const fields=()=>[...haForm.shadowRoot.querySelectorAll('ha-selector,ha-form-boolean,ha-form-string,ha-form-integer,ha-form-float,ha-form-select,[data-name]')];
  const field=name=>fields().find(n=>n.name===name||n.schema?.name===name||n.dataset?.name===name||n.getAttribute('name')===name);
  const values=()=>({...form._stepData,...haForm.data});
  if(DIRTY_STEPS.has(step.step_id)&&state.initialSettings?.step!==step)state.initialSettings={step,value:JSON.stringify(values())};
  const setField=(name,value)=>field(name)?.dispatchEvent(new CustomEvent('value-changed',{detail:{value},bubbles:true,composed:true}));
  const filePicker=step.step_id==='location_file',sourcePreview=step.step_id==='source_preview',assignments=step.step_id==='rules_menu',address=['location_url','favorite_add','favorite_detail'].includes(step.step_id),pulse=step.step_id==='dashboard_minimal',images=['image_detail','image_catalog'].includes(step.step_id),dynamic=['preview','analysis_revoke','mapping','types','image_assign','rules_unmapped','history_filter','history_view','backup_create','backup_restore','types_reset_confirm','mapping_reset','rules_add','rules_group','warning','auto_update','reminder_new','reminder_detail','type_detail','types_reset','source_switch','status_icons','rules','full_reset','manual_detail','dashboard_compact','dashboard_preview','source_active','favorite_delete','image_delete','reminder_delete','rule_remove','source_delete'].includes(step.step_id);
  const multiSchema=(step.data_schema||haForm.schema||[]);let wasteGroups={};try{wasteGroups=JSON.parse(step.description_placeholders?.waste_groups||'{}');}catch{}const multis=Array.isArray(multiSchema)?multiSchema.filter(x=>x.selector?.select?.multiple):[];
  if(!filePicker&&!sourcePreview&&!address&&!pulse&&!images&&!assignments&&!dynamic&&!GATED_STEPS.has(step.step_id)&&!multis.length)return;
  if(state.extras?.form===haForm&&state.extras?.step===step&&state.extras?.box.isConnected&&state.extras.fields.every(n=>n.isConnected)){state.extras.sync();return;}
  state.extras?.cleanup();state.extras=undefined;
  const doc=dialog.ownerDocument,box=doc.createElement('div');box.dataset.ailExtras='1';box.style.cssText='padding:0;';
  let sync, cleanupExtra=()=>{}, addressPayload, beforeSubmit;
  if(filePicker){
    const location=field('location'),remove=field('delete_local');if(!location)return;
    const parent=location.parentElement,oldStyle=location.style.cssText;let closePicker,lastPath=values().location||'',lastFile=values().file;
    const picker=doc.createElement('button');picker.type='button';picker.setAttribute('aria-label',english?'Select local calendar file':'Lokale Kalenderdatei auswählen');picker.style.cssText='min-width:44px;min-height:44px;border:0;background:transparent;color:var(--primary-color,#039bc1);cursor:pointer';picker.append(folderGlyph(doc));
    const line=doc.createElement('div');line.style.cssText='display:flex;align-items:center;gap:8px;min-width:0;grid-column:1/-1';location.before(line);line.append(location,picker);location.style.flex='1';location.style.minWidth='0';
    picker.addEventListener('click',()=>{if(state.inFlight)return;closePicker?.();const value=String(values().location||'');const start=value.includes('/')?value.slice(0,value.lastIndexOf('/')):step.description_placeholders?.file_picker_start||'';closePicker=localFilePopup(dialog,start,english,path=>{setField('location',path);if(values().file)setField('file',undefined);if(remove)setField('delete_local',false);});});
    const hint=doc.createElement('small');hint.textContent=english?'The original file is permanently deleted only after a successful import and a verified recovery copy.':'Die Originaldatei wird erst nach erfolgreichem Import und geprüfter Sicherung dauerhaft gelöscht.';hint.style.cssText='grid-column:1/-1;color:var(--secondary-text-color)';if(remove)remove.after(hint);
    sync=()=>{const v=values(),changed=v.location!==lastPath||v.file!==lastFile;lastPath=v.location;lastFile=v.file;const eligible=!v.file&&/\.ics$/i.test(String(v.location||'').trim());if(remove){remove.style.display=eligible?'':'none';if((changed||!eligible)&&v.delete_local)setField('delete_local',false);hint.hidden=!eligible||v.delete_local!==true||changed;}picker.disabled=typeof dialog.hass?.callWS!=='function'||state.inFlight;};
    cleanupExtra=()=>{closePicker?.();if(line.isConnected){line.before(location);line.remove();location.style.cssText=oldStyle;}if(remove)remove.style.display='';hint.remove();};haForm.after(box);box.hidden=true;
  }else if(sourcePreview){
    let rows=[],statusIcons={},previewDashboard={};try{rows=JSON.parse(step.description_placeholders?.preview_rows||'[]');statusIcons=JSON.parse(step.description_placeholders?.preview_status_icons||'{}');previewDashboard=JSON.parse(step.description_placeholders?.preview_dashboard||'{}');}catch{}
    const render=()=>{if(!box.isConnected||!customElements.get('abfuhrinfolokal-preview'))return;box.replaceChildren();if(!rows.length){box.textContent=step.description_placeholders?.preview_message||'';return;}const card=doc.createElement('abfuhrinfolokal-preview');const id=step.description_placeholders?.preview_selected||'__active__',label=step.description_placeholders?.preview_source_label||id;const scoped=rows.map(r=>({...r,display_source_id:id}));card.setConfig({...previewDashboard,use_global:false,show_actions:false,days:Number(step.description_placeholders?.preview_period)||7,source_ids:['__active__']});card.hass={locale:{language:english?'en':'de'},states:{'sensor.ail_preview':{state:String(rows.length),attributes:{abfuhrinfolokal:true,active_available:true,next:scoped,rows:scoped,upcoming:scoped,status_icons:statusIcons,source_models:{[id]:{label,short_name:label}}}}}};box.append(card);};haForm.after(box);
    if(customElements.get('abfuhrinfolokal-preview'))render();else{try{const url=new URL('cards.js',import.meta.url);url.search=new URL(import.meta.url).search;cardModule=cardModule||import(url.href).catch(()=>null);cardModule.then(render);}catch{}}
    sync=()=>{const v=values();const ready=step.description_placeholders?.preview_ready==='1'&&String(v.preview_source)===step.description_placeholders.preview_selected&&String(v.preview_period)===step.description_placeholders.preview_period;
      box.style.display=ready?'':'none';const b=state.custom?.querySelector('[data-ail-action=primary]');if(b)b.hidden=ready;};

  }else if(address){
    const transport=dialog._params?.flowConfig||form.flowConfig;if(typeof transport?.handleFlowStep!=='function'||!field('location'))return;
    const b=actionButton(doc,english?'Check address':'Adresse überprüfen','check');b.style.cssText+='width:100%;min-height:68px;white-space:pre-line;background:#009bc2;color:white;';b.setAttribute('aria-live','polite');
    let favs={},approved=[];try{favs=JSON.parse(step.description_placeholders?.favorite_urls||'{}');approved=JSON.parse(step.description_placeholders?.approved_urls||'[]');}catch{}const drafts=new Map();
    let last=values(),busy=false,seq=0,verified=false;const chooser=doc.createElement('select');chooser.style.cssText='width:100%;padding:12px;margin:0;font:inherit;background:var(--card-background-color);color:var(--primary-text-color)';const label=doc.createElement('label');label.textContent=english?'Available calendars:':'Verfügbare Kalender:';label.append(chooser);label.hidden=true;let choices=[],localMeta={},localButton,closeLocal,localResult;const updateChoices=p=>{try{choices=JSON.parse(p?.calendar_choices||'[]');localMeta=JSON.parse(p?.local_calendar_import||'{}');}catch{choices=[];localMeta={};}chooser.replaceChildren();for(const c of choices){const option=doc.createElement('option');option.value=c.id;option.textContent=c.label;chooser.append(option);}label.hidden=choices.length<2;chooser.value=p?.calendar_selected||choices[0]?.id||'';};updateChoices(step.description_placeholders);
    const status=(count,details,unreachable=false)=>{const checked=count!==''&&count!=null;if(!checked)updateChoices(null);const n=Number(count);verified=checked&&n>0;b.style.background=checked?(n>0?'#429747':'#d32f2f'):'#009bc2';b.textContent=!checked?(english?'Check address':'Adresse überprüfen'):n===0?(unreachable?(english?'✕ Address unreachable':'✕ Adresse nicht erreichbar'):(english?'✕ No valid calendar was found':'✕ Es wurde kein gültiger Kalender gefunden')):n===1?(english?'✓ A valid calendar was found':'✓ Es wurde ein gültiger Kalender gefunden'):(english?`✓ ${n} valid calendars were found`:`✓ Es wurden ${n} gültige Kalender gefunden`);if(verified&&details){try{const d=JSON.parse(details);if(!d)return;const text=english?(d.new?`${d.new} new collection${d.new===1?'':'s'}`:'No new collections'):(d.new?(d.new===1?'1 neuer Abholtermin':`${d.new} neue Abholtermine`):'Keine neuen Abholtermine');b.textContent+='\n'+text+(d.changed?(english?` · ${d.changed} changed`:` · ${d.changed} geändert`):'')+(d.unmapped?(english?' · assignment required':' · Zuordnung erforderlich'):'');}catch{}}};
    status(step.description_placeholders?.address_count,step.description_placeholders?.address_details,step.description_placeholders?.address_unreachable==='1');chooser.addEventListener('change',()=>status(choices.length,JSON.stringify(choices.find(c=>c.id===chooser.value)?.details||null)));const nativeChoice=field('calendar_choice');if(nativeChoice){const old=nativeChoice.style.display;nativeChoice.style.display='none';cleanupExtra=()=>{nativeChoice.style.display=old;};}
    const nativeShare=field('share_url');let shareLabel,shareCheck,shareHint,shareInitial;
    if(nativeShare){
      shareInitial=nativeShare.style.display;nativeShare.style.display='none';
      const area=doc.createElement('div');area.style.cssText='grid-column:1/-1;margin:0;';shareLabel=doc.createElement('label');shareLabel.style.cssText='display:flex;align-items:flex-start;gap:8px;cursor:pointer';shareCheck=doc.createElement('input');shareCheck.type='checkbox';shareCheck.style.marginTop='4px';const words=doc.createElement('span');shareLabel.append(shareCheck,words);shareHint=doc.createElement('div');shareHint.style.cssText='font-size:13px;color:var(--secondary-text-color);margin:8px 0;';area.append(shareLabel,shareHint);nativeShare.after(area);
      const labelText=step.description_placeholders?.analysis_label||nativeShare.label||'URL analysis';const hintText=step.description_placeholders?.analysis_hint||'';
      shareCheck.addEventListener('change',()=>{drafts.set(String(values().location||'').trim(),shareCheck.checked);setField('share_url',shareCheck.checked);words.textContent=labelText+(shareCheck.checked?'*':'');shareHint.hidden=!shareCheck.checked;});
      shareHint.textContent='*Hinweis: '+hintText;if(english)shareHint.textContent='*Note: '+hintText;
      shareLabel.update=()=>{shareCheck.checked=values().share_url===true;words.textContent=labelText+(shareCheck.checked?'*':'');shareHint.hidden=!shareCheck.checked;};shareLabel.update();
      const oldCleanup=cleanupExtra;cleanupExtra=()=>{oldCleanup();nativeShare.style.display=shareInitial;area.remove();};
    }
    if(step.step_id==='location_url'&&Object.hasOwn(favs,last.favorite)&&last.location===favs[last.favorite]&&field('save_favorite'))setField('save_favorite',true);last=values();
    const oldLocalCleanup=cleanupExtra;cleanupExtra=()=>{closeLocal?.();localButton?.remove();localResult?.remove();oldLocalCleanup();};
    const syncLocal=(valid)=>{
      const footer=state.custom, anchor=footer?.querySelector('[data-ail-action=back]')||footer?.querySelector('[data-ail-action=primary]');
      const show=valid&&verified&&localMeta.token&&localMeta.targets?.length&&localMeta.calendars?.length&&typeof dialog.hass?.callWS==='function'&&anchor;
      if(!show){localButton?.remove();localButton=undefined;localResult?.remove();localResult=undefined;return;}
      if(!localButton?.isConnected){localButton=actionButton(doc,english?'Import into local calendar':'In lokalen Kalender importieren','local-calendar-import');anchor.before(localButton);localButton.addEventListener('click',()=>{if(state.inFlight||localButton.disabled)return;closeLocal?.();localResult?.remove();localResult=undefined;closeLocal=localCalendarPopup(dialog,localMeta,english,created=>{if(!localButton?.isConnected)return;localResult=doc.createElement('span');localResult.setAttribute('role','status');localResult.style.cssText='flex:1 0 100%;text-align:right;color:var(--secondary-text-color);';localResult.textContent=english?`${created} collections imported into local calendar.`:`${created} Abholtermine in lokalen Kalender importiert.`;footer.prepend(localResult);localButton.focus();},values().share_url===true);});}
      localButton.disabled=busy||state.inFlight;
    };
    let syncing=false;sync=()=>{if(syncing)return;syncing=true;try{const v=values(),favoriteChanged=v.favorite!==last.favorite,locationChanged=v.location!==last.location;last={...v};if(favoriteChanged){setField('location',favs[v.favorite]||'');if(field('save_favorite'))setField('save_favorite',Object.hasOwn(favs,v.favorite));}else if(locationChanged&&Object.hasOwn(favs,v.favorite)&&String(v.location||'').trim()!==favs[v.favorite]){setField('favorite','__none__');if(field('save_favorite'))setField('save_favorite',false);}if(favoriteChanged||locationChanged){const url=String(values().location||'').trim();const wanted=false;if(nativeShare&&values().share_url!==wanted)setField('share_url',wanted);seq++;status('');}last=values();const url=String(last.location||'').trim();const complete=!!url&&(step.step_id==='location_url'||!!String(last.name||'').trim());let valid=false;try{const u=new URL(url);valid=complete&&['http:','https:'].includes(u.protocol)&&!!u.hostname&&!u.username&&!u.password&&!/\s/.test(url);}catch{}if(!valid&&nativeShare&&last.share_url)setField('share_url',false);if(shareCheck)shareCheck.disabled=!valid;shareLabel?.update();b.disabled=!valid||busy;if(!valid){b.style.background='#808080';b.textContent=!complete?(english?'Input incomplete':'Eingaben nicht vollständig'):(english?'Invalid address':'Ungültige Adresse');}else if(!verified&&!busy&&b.style.background==='rgb(128, 128, 128)'){status('');}const primary=state.custom?.querySelector('[data-ail-action=primary]');if(primary){const ready=valid&&verified&&!busy;primary.disabled=!ready;primary.style.background=ready?'var(--primary-color,#039bc1)':'#808080';}syncLocal(valid);}finally{syncing=false;}};
    b.addEventListener('click',async()=>{if(busy||b.disabled)return;sync();if(b.disabled)return;const draft=values(),token=++seq;busy=true;verified=false;state.inFlight=true;sync();b.disabled=true;b.style.background='#808080';b.textContent=english?'Checking address …':'Die Adresse wird überprüft …';try{const result=await transport.handleFlowStep(dialog.hass,step.flow_id,{[COMMAND]:'check',draft});if(!box.isConnected||token!==seq||values().location!==draft.location||values().favorite!==draft.favorite){if(box.isConnected)status('');return;}updateChoices(result.description_placeholders);status(result.description_placeholders?.address_count??0,result.description_placeholders?.address_details,result.description_placeholders?.address_unreachable==='1');}catch{if(box.isConnected&&token===seq)status(0,null,true);}finally{busy=false;state.inFlight=false;sync();}});
    addressPayload=()=>{sync();return {[COMMAND]:'continue',draft:{...Object.fromEntries(Object.entries(values()).filter(([k])=>k!=='calendar_choice')), ...(choices.length>1?{calendar_choice:chooser.value}:{})},verified};};
    box.append(label,b);
    // Locate directly below URL when the selector is accessible, otherwise below form.
    const loc=field('location');box.style.gridColumn='1 / -1';loc.after(box);
  }else if(assignments){
    const native=field('assignment_type');if(!native)return;let rows=[];try{rows=JSON.parse(step.description_placeholders?.assignment_rows||'[]');}catch{return;}
    const initial=native.style.display;native.style.display='none';let pending=values().assignment_type;
    const choose=id=>{pending=id;setField('assignment_type',id);queueMicrotask(()=>state.custom?.querySelector('[data-ail-action="primary"]')?.click());};
    for(const row of rows){const button=doc.createElement('button');button.type='button';button.style.cssText='display:flex;align-items:center;gap:12px;width:100%;text-align:left;background:none;border:0;border-bottom:1px solid var(--divider-color,#aaa);padding:12px 0;color:var(--primary-text-color);font:inherit;cursor:pointer';const img=doc.createElement('img');img.src=row.image;img.alt='';img.style.cssText='width:36px;height:44px;object-fit:contain;flex:none';const content=doc.createElement('div');content.style.flex='1';const title=doc.createElement('strong');title.textContent=row.name;const terms=doc.createElement('div');terms.style.cssText='font-size:13px;color:var(--secondary-text-color);margin-top:4px;overflow-wrap:anywhere';terms.textContent=row.terms.join(', ')||(english?'Automatic detection':'Automatische Erkennung');content.append(title,terms);const arrow=doc.createElement('span');arrow.textContent='›';button.append(img,content,arrow);button.addEventListener('click',()=>choose(row.id));box.append(button);}
    for(const [id,title] of [['__unmapped__',english?'Unassigned waste types':'Nicht zugeordnete Abfallarten'],['__reset__',english?'Reset assignments':'Zuordnungen zurücksetzen']]){const button=actionButton(doc,title,id);button.style.cssText+='width:100%;margin-top:12px;';if(id==='__reset__')button.style.background='#757575';button.addEventListener('click',()=>choose(id));box.append(button);}
    haForm.before(box);sync=()=>{native.style.display='none';};cleanupExtra=()=>{native.style.display=initial;};
  }else if(images){
    if(!field('image'))return;
    const browse=step.step_id==='image_catalog';
    let selected=values().image;const catalogue=imageCatalogue(doc,step,english,()=>({...values(),image:selected}),(k,v)=>{if(k==='image')selected=v;},{browse,onUpload:browse?null:()=>{selected='__upload__';queueMicrotask(()=>{state.custom?.querySelector('[data-ail-action="primary"]')?.click();});}});beforeSubmit=()=>{if(!browse&&selected!==values().image)setField('image',selected);};
    if(!catalogue)return;box.append(catalogue.root);sync=catalogue.sync;
    const staticGallery=form.shadowRoot.querySelector('ha-markdown'),display=staticGallery?.style.display,native=field('image'),nativeDisplay=native.style.display;if(staticGallery)staticGallery.style.display='none';native.style.display='none';cleanupExtra=()=>{if(staticGallery)staticGallery.style.display=display;native.style.display=nativeDisplay;};haForm.before(box);
  }else if(dynamic||multis.length||GATED_STEPS.has(step.step_id)){
    const replacements=[],hidden=new Map(),language=english?'en':'de';let assignmentHeader;
    if(['rules','rules_add'].includes(step.step_id)&&step.description_placeholders?.assignment_header){try{const row=JSON.parse(step.description_placeholders.assignment_header);const head=doc.createElement('div');head.style.cssText='display:flex;align-items:center;gap:12px;margin:8px 0';const img=doc.createElement('img');img.src=row.image;img.alt='';img.style.cssText='width:36px;height:44px;object-fit:contain';const name=doc.createElement('strong');name.textContent=row.name;head.append(img,name);haForm.before(head);assignmentHeader=head;}catch{}}
    const visible=(name,show)=>{const n=field(name);if(!n)return;if(!hidden.has(n))hidden.set(n,n.style.display);n.style.display=show?hidden.get(n):'none';};
    const summary=doc.createElement('div');summary.style.cssText='margin:0;color:var(--secondary-text-color);font-size:14px';box.append(summary);haForm.after(box);
    // Place the deadline beside its native input, not after notification controls.
    if(step.step_id==='auto_update'&&field('end_days')){field('end_days').after(summary);summary.style.cssText='grid-column:1/-1;margin:0;color:var(--secondary-text-color);font-size:14px';box.style.padding='0';}
    const enhanced=[];
    // Custom selector wrappers must retain the gap to the following native field.
    const separated=new Set(['dashboard_compact:sort_direction','history_filter:type']);
    function replaceField(name,make){const n=field(name);if(!n)return;const old=n.style.display;const wrap=doc.createElement('div');wrap.style.cssText='grid-column:1/-1;margin:0';if(separated.has(step.step_id+':'+name))wrap.style.marginBottom='16px';n.after(wrap);const draw=make(wrap);enhanced.push({name,n,old,wrap,draw});}
    const selectStyle='font:inherit;min-width:0;width:100%;padding:8px;min-height:44px;box-sizing:border-box;border:1px solid var(--divider-color,#aaa);border-radius:8px;color:var(--primary-text-color);background:var(--card-background-color)';
    if(step.step_id==='rules_group'&&field('assignment_entry')){
      let rows=[];try{rows=JSON.parse(step.description_placeholders?.assignment_sources||'[]');}catch{}
      if(Array.isArray(rows)&&rows.length){
        const t=(de,en)=>english?en:de,add={id:'__add__',title:t('Zuordnung hinzufügen','Add assignment'),sources:[]};
        const options=[add,...rows],byId=new Map(options.map(r=>[r.id,r]));
        const color=r=>r.sources?.length===1&&r.sources[0].kind==='calendar'?'#23632c':r.id==='__add__'||r.sources?.length?'#006d91':'#666666';
        const glyph=r=>r.id==='__add__'?'mdi:plus':r.sources?.length>1?'mdi:calendar-multiple':({calendar:'mdi:calendar',file:'mdi:file-document-outline',url:'mdi:link-variant'})[r.sources?.[0]?.kind]||'mdi:tag-outline';
        const icon=(r,small=false)=>{const i=doc.createElement('ha-icon');i.setAttribute('icon',glyph(r));i.setAttribute('aria-hidden','true');i.style.cssText=`--mdc-icon-size:${small?18:24}px;color:${color(r)};flex:none`;return i;};
        const badge=(text,r)=>{const b=doc.createElement('span');b.textContent=text;b.style.cssText=`font-size:.85em;line-height:1.35;padding:3px 8px;border-radius:12px;background:color-mix(in srgb,${color(r)} 13%,var(--card-background-color,#fff));color:var(--primary-text-color,#202124);overflow-wrap:anywhere;max-width:100%;box-sizing:border-box`;return b;};
        const originLabels=r=>r.sources?.length?r.sources.map(x=>x.label):[t('Keine Quelle nachweisbar','No known source')];
        const description=form.shadowRoot.querySelector('.description,ha-markdown,[slot=description],#description');
        const priorDescription=description?.style.display;
        if(description)description.style.display='none';
        const head=doc.createElement('div');head.dataset.ailAssignmentSummary='1';head.style.cssText='display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:12px 0 24px;min-width:0';
        const name=doc.createElement('strong');name.textContent=(step.description_placeholders?.waste_name||'')+':';head.append(name);
        for(const r of rows){const chip=doc.createElement('span');chip.style.cssText=`display:inline-flex;align-items:center;gap:6px;max-width:100%;min-width:0;padding:5px 9px;border-radius:10px;background:color-mix(in srgb,${color(r)} 12%,var(--card-background-color,#fff))`;const txt=doc.createElement('span');txt.textContent=r.title;txt.style.cssText='min-width:0;overflow-wrap:anywhere';chip.title=originLabels(r).join(' · ');chip.append(icon(r,true),txt);head.append(chip);}
        haForm.before(head);assignmentHeader=head;
        replaceField('assignment_entry',wrap=>{
          wrap.dataset.ailAssignmentPicker='1';wrap.style.minWidth='0';
          const button=doc.createElement('button');button.type='button';button.style.cssText='display:flex;align-items:center;text-align:left;gap:12px;width:100%;min-height:56px;padding:12px;border:0;border-bottom:1px solid var(--secondary-text-color,#777);border-radius:5px 5px 0 0;background:var(--secondary-background-color,#f2f2f2);color:var(--primary-text-color,#202124);font:inherit;cursor:pointer';button.setAttribute('aria-expanded','false');
          const text=doc.createElement('span');text.style.cssText='display:grid;gap:4px;flex:1;min-width:0;overflow-wrap:anywhere';const label=doc.createElement('small');label.textContent=t('Zuordnung: *','Assignment: *');label.style.color='var(--secondary-text-color,#666)';const value=doc.createElement('span');text.append(label,value);const arrow=doc.createElement('span');arrow.textContent='⌄';button.append(text,arrow);
          const list=doc.createElement('div');list.dataset.ailAssignmentChoices='1';list.hidden=true;list.style.cssText='box-sizing:border-box;padding:6px;border:1px solid var(--divider-color,#ddd);border-radius:8px;box-shadow:0 4px 12px #0002;background:var(--card-background-color,#fff);max-height:45dvh;overflow:auto';
          const items=[];function toggle(open,focus=false){list.hidden=!open;button.setAttribute('aria-expanded',String(open));if(focus)(open?items[0]:button)?.focus();}
          for(const r of options){const op=doc.createElement('button');op.type='button';op.dataset.assignmentId=r.id;op.style.cssText='display:flex;gap:12px;align-items:center;width:100%;min-height:48px;box-sizing:border-box;padding:10px;border:0;border-radius:6px;background:none;color:var(--primary-text-color,#202124);font:inherit;text-align:left;cursor:pointer';const tile=doc.createElement('span');tile.style.cssText=`display:grid;place-items:center;flex:none;width:38px;height:38px;border-radius:8px;background:color-mix(in srgb,${color(r)} 12%,var(--card-background-color,#fff))`;tile.append(icon(r));const content=doc.createElement('span');content.style.cssText='display:grid;gap:5px;flex:1;min-width:0;overflow-wrap:anywhere';const title=doc.createElement('span');title.textContent=r.title;content.append(title);if(r.id!=='__add__'){const sources=doc.createElement('span');sources.style.cssText='display:flex;flex-wrap:wrap;gap:4px';for(const origin of r.sources?.length?r.sources:[{label:originLabels(r)[0]}])sources.append(badge(origin.label,{sources:origin.kind?[origin]:[]}));content.append(sources);}else{title.style.fontWeight='600';title.style.color='var(--primary-color,#039bc1)';op.style.marginBottom='6px';}op.append(tile,content);op.addEventListener('click',()=>{setField('assignment_entry',r.id);toggle(false,true);});items.push(op);list.append(op);}
          button.addEventListener('click',()=>toggle(list.hidden));wrap.addEventListener('keydown',e=>{if(e.key==='Escape'&&!list.hidden){e.preventDefault();e.stopPropagation();toggle(false,true);}else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(list.hidden){toggle(true,true);return;}const i=items.indexOf(e.target);items[(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length]?.focus();}});wrap.addEventListener('focusout',e=>{if(e.relatedTarget&&!wrap.contains(e.relatedTarget))toggle(false);});wrap.append(button,list);
          return (v,show)=>{wrap.hidden=!show;wrap.style.display=show?'':'none';value.textContent=(byId.get(v)||add).title;for(const op of items){const selected=op.dataset.assignmentId===v;op.setAttribute('aria-pressed',String(selected));op.style.background=selected?'color-mix(in srgb,var(--primary-color,#039bc1) 10%,var(--card-background-color,#fff))':'none';}};
        });
        // Restore the native description if the HA step is re-rendered or enhancement is removed.
        head.restoreDescription=()=>{if(description)description.style.display=priorDescription;};
      }
    }

    const monthName=m=>new Intl.DateTimeFormat(language,{month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(2000,m-1,1)));
    const fill=(el,items,value)=>{const wanted=String(value);if(el.dataset.options!==JSON.stringify(items)){el.replaceChildren();for(const [v,label] of items){const opt=doc.createElement('option');opt.value=String(v);opt.textContent=label;el.append(opt);}el.dataset.options=JSON.stringify(items);}el.value=wanted;};
    if(step.step_id==='auto_update'){const checkbox=field('enabled'),interval=field('season_interval');if(checkbox){checkbox.style.setProperty('margin-block-start',`${-FORM_GAP*0.6}px`,'important');checkbox.style.setProperty('margin-block-end','0px','important');checkbox.style.paddingBlock='0';}if(interval)interval.style.setProperty('margin-block-start','16px','important');}if(step.step_id==='auto_update')for(const [name,title] of [['season_start',english?'Start':'Beginn'],['season_end',english?'End':'Ende']])replaceField(name,wrap=>{
      const heading=doc.createElement('div');heading.textContent=title+':';heading.style.marginBottom='4px';const row=doc.createElement('div');row.style.cssText='display:grid;grid-template-columns:1fr 2fr;gap:8px';const day=doc.createElement('select'),month=doc.createElement('select');day.dataset.ailSeason=name+'-day';month.dataset.ailSeason=name+'-month';day.setAttribute('aria-label',title+(english?' day':' Tag'));month.setAttribute('aria-label',title+(english?' month':' Monat'));day.style.cssText=month.style.cssText=selectStyle;row.append(day,month);wrap.append(heading,row);
      const days=m=>new Date(Date.UTC(2000,m,0)).getUTCDate(),pad=n=>String(n).padStart(2,'0');
      const save=()=>{const m=Number(month.value),d=Math.min(Number(day.value)||1,days(m));setField(name,pad(m)+'-'+pad(d));};day.addEventListener('change',save);month.addEventListener('change',save);
      return (v,show)=>{wrap.hidden=!show;wrap.style.display=show?'':'none';const [m,d]=String(v||'01-01').split('-').map(Number);fill(month,Array.from({length:12},(_,i)=>[i+1,monthName(i+1)]),m);fill(day,Array.from({length:days(m)},(_,i)=>[i+1,String(i+1)]),d);};
    });
    if(step.step_id==='dashboard_compact')replaceField('sort_direction',wrap=>{const title=doc.createElement('label');title.textContent=english?'Sort direction:':'Sortierreihenfolge:';const select=doc.createElement('select');select.dataset.ailSortDirection='1';select.style.cssText=selectStyle;title.append(select);wrap.append(title);select.addEventListener('change',()=>setField('sort_direction',select.value));return (v,show,all)=>{wrap.hidden=!show;const options=all.sort==='date'?(english?[['asc','Earliest first'],['desc','Latest first']]:[['asc','Frühester Termin zuerst'],['desc','Spätester Termin zuerst']]):all.sort==='alpha'?[['asc','A – Z'],['desc','Z – A']]:(english?[['asc','Fewest first'],['desc','Most first']]:[['asc','Wenigste zuerst'],['desc','Meiste zuerst']]);fill(select,options,v||'asc');};});
    // Native select groups and disabled separators cannot be submitted as a waste type.
    if(Array.isArray(multiSchema))for(const spec of multiSchema){
      const opts=spec.selector?.select?.options;if(!Array.isArray(opts)||spec.selector.select.multiple||!opts.some(x=>wasteGroups[x.value]))continue;
      replaceField(spec.name,wrap=>{const native=field(spec.name),label=doc.createElement('label'),select=doc.createElement('select');
        label.textContent=native?.label||native?.schema?.label||spec.name;select.style.cssText=selectStyle;select.dataset.ailWaste=spec.name;select.setAttribute('aria-label',label.textContent);
        const normalized=opts.map(x=>typeof x==='string'?{value:x,label:x}:x);const add=(parent,x)=>{const o=doc.createElement('option');o.value=x.value;o.textContent=x.label;parent.append(o);return o;};
        const separator=()=>{const line=add(select,{value:'',label:'───────────────'});line.disabled=true;line.setAttribute('aria-hidden','true');};
        const placeholder=add(select,{value:'',label:english?'Please select':'Bitte auswählen'});placeholder.disabled=true;placeholder.hidden=true;
        if(step.step_id==='mapping')separator();let group=null,last='';
        for(const x of normalized){const g=wasteGroups[x.value];if(!g){add(select,x);if(step.step_id==='mapping')separator();group=null;last='';continue;}if(g!==last){group=doc.createElement('optgroup');group.label=g;select.append(group);last=g;}add(group,x);}
        label.append(select);wrap.append(label);select.addEventListener('change',()=>setField(spec.name,select.value));
        return (value,show)=>{wrap.style.display=show?'':'none';select.value=value??'';};
      });
    }
    // Replace native chip selectors only when the serialized HA schema is available.
    for(const spec of multis){const n=field(spec.name),options=spec.selector.select.options||[];if(!n||!options.length)continue;
      const opts=options.map(x=>typeof x==='string'?{value:x,label:x}:x);const wrap=doc.createElement('div');wrap.style.cssText='grid-column:1/-1;margin:0;'+(step.step_id==='dashboard_view'&&spec.name==='card_types'?'margin-bottom:16px;':'');const title=doc.createElement('div');title.style.fontWeight='600';title.textContent=n.label||n.schema?.label||({backups:english?'Backups':'Datensicherungen',types:english?'Waste types:':'Abfallarten:',channels:english?'Notification types:':'Benachrichtigungsarten:',warning_channels:english?'Notification types:':'Benachrichtigungsarten:',mobile_targets:english?'Mobile devices:':'Mobile Geräte:',warning_mobile_targets:english?'Mobile devices:':'Mobile Geräte:',script_targets:english?'Scripts:':'Scripts:',warning_script_targets:english?'Scripts:':'Scripts:',fields:english?'Settings:':'Einstellungen:',card_types:english?'Apply format to:':'Format anwenden auf:',order:english?'Custom order:':'Individuelle Reihenfolge:'}[spec.name]||spec.name);const chips=doc.createElement('div');chips.style.cssText='display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center';wrap.append(title,chips);n.after(wrap);const old=n.style.display;n.style.display='none';let prev='';
      const draw=(v,show)=>{wrap.style.display=show?'':'none';let selected=Array.isArray(v)?v:[];if(spec.name==='active_source')selected=selected.filter(id=>opts.some(x=>x.value===id));if(selected.includes('all'))selected=['all'];const key=JSON.stringify(selected);if(key===prev)return;prev=key;chips.replaceChildren();if((step.step_id==='dashboard_view'&&spec.name==='card_types')||(step.step_id==='backup_delete'&&spec.name==='backups')){chips.style.cssText='display:grid;gap:8px;margin-top:8px';for(const x of opts){const l=doc.createElement('label');l.style.cssText='display:flex;align-items:center;gap:12px;min-height:44px;padding:8px;border:1px solid '+(selected.includes(x.value)?'var(--primary-color)':'var(--divider-color)')+';border-radius:8px;cursor:pointer';const c=doc.createElement('input');c.type='checkbox';c.checked=selected.includes(x.value);c.style.accentColor='var(--primary-color)';c.addEventListener('change',()=>setField(spec.name,c.checked?[...selected,x.value]:selected.filter(i=>i!==x.value)));if(spec.name==='backups')l.style.overflowWrap='anywhere';l.append(c,doc.createTextNode(x.label));chips.append(l);}if(spec.name==='backups')return;const all=doc.createElement('button');all.type='button';all.textContent=selected.length===opts.length?(english?'Clear selection':'Auswahl aufheben'):(english?'Select all':'Alle auswählen');all.addEventListener('click',()=>setField(spec.name,selected.length===opts.length?[]:opts.map(x=>x.value)));chips.append(all);return;}for(const id of selected){const chip=doc.createElement('button');chip.type='button';chip.textContent=(opts.find(x=>x.value===id)?.label||id)+' ×';chip.setAttribute('aria-label',(english?'Remove ':'Entfernen: ')+id);chip.style.cssText='border:0;border-radius:20px;padding:8px 12px;background:var(--secondary-background-color,#ddd);color:var(--primary-text-color);font:inherit;cursor:pointer';chip.addEventListener('click',()=>setField(spec.name,selected.filter(x=>x!==id)));chips.append(chip);}
      if(!selected.includes('all')&&opts.some(x=>x.value!=='all'&&!selected.includes(x.value))){
        const add=doc.createElement('button');add.type='button';add.dataset.ailAdd='1';add.textContent=english?'+ Add':'+ Hinzufügen';add.setAttribute('aria-expanded','false');add.style.cssText='max-width:100%;border:0;border-radius:20px;padding:8px 12px;background:var(--secondary-background-color,#e4f6fb);color:var(--primary-color,#009bc2);font:inherit;cursor:pointer';
        const choices=doc.createElement('div');choices.hidden=true;choices.dataset.ailChoices='1';choices.style.cssText='flex-basis:100%;border:1px solid var(--divider-color,#aaa);border-radius:8px;padding:4px';choices.setAttribute('role','group');
        let lastGroup='';for(const x of opts.filter(x=>!selected.includes(x.value))){const g=wasteGroups[x.value];if(g&&g!==lastGroup){const h=doc.createElement('div');h.textContent=g;h.style.cssText='font-weight:600;padding:8px;color:var(--secondary-text-color);border-top:1px solid var(--divider-color)';choices.append(h);lastGroup=g;}const op=doc.createElement('button');op.type='button';op.dataset.value=x.value;op.textContent=x.label;op.style.cssText='display:block;width:100%;text-align:left;background:none;border:0;border-radius:4px;padding:8px;color:var(--primary-text-color);font:inherit;cursor:pointer';op.addEventListener('click',()=>setField(spec.name,x.value==='all'?['all']:[...selected,x.value]));choices.append(op);}
        add.addEventListener('click',()=>{choices.hidden=!choices.hidden;add.setAttribute('aria-expanded',String(!choices.hidden));});chips.append(add,choices);
      }};replacements.push({n,old,wrap,draw,name:spec.name});}
    let statusHelp;
    if(step.step_id==='type_detail'&&field('control_missed')){
      statusHelp=doc.createElement('div');statusHelp.dataset.ailStatusHelp='1';statusHelp.style.cssText='grid-column:1/-1;margin:8px 0 0';
      const title=doc.createElement('strong');title.textContent=english?'Change collection status:':'Abholstatus ändern:';
      const text=doc.createElement('div');text.style.cssText='margin-top:4px;color:var(--secondary-text-color);font-size:14px';text.textContent=english?'Choose the actions for the dashboard cards. The status is recorded in the collection history.':'Wähle die Aktionen für die Dashboard-Karten. Der Status wird in der Abholhistorie berücksichtigt.';
      statusHelp.append(title,text);field('control_missed').before(statusHelp);
    }
    let backupInfo,backupDetails={};
    if(step.step_id==='backup_restore'&&field('confirm')){
      try{backupDetails=JSON.parse(step.description_placeholders?.backup_details||'{}');}catch{}
      backupInfo=doc.createElement('div');backupInfo.dataset.ailBackupInfo='1';backupInfo.style.cssText='grid-column:1/-1;display:grid;gap:4px;font-size:14px;color:var(--secondary-text-color);overflow-wrap:anywhere';backupInfo.setAttribute('aria-live','polite');field('confirm').before(backupInfo);
    }
    let imageButton;const imageField=field('change_image');if(step.step_id==='type_detail'&&imageField){
      imageButton=actionButton(doc,english?'Change bin image':'Tonnenbild ändern','image');imageButton.style.cssText+='width:100%;grid-column:1/-1';(field('name')||imageField).after(imageButton);visible('change_image',false);
      imageButton.addEventListener('click',async e=>{e.preventDefault();e.stopPropagation();if(state.inFlight)return;const transport=dialog._params?.flowConfig||form.flowConfig;
        if(typeof transport?.handleFlowStep!=='function'){setField('change_image',true);queueMicrotask(()=>state.custom?.querySelector('[data-ail-action="primary"]')?.click());return;}
        state.inFlight=true;imageButton.disabled=true;
        try{const result=await transport.handleFlowStep(dialog.hass,step.flow_id,{ail_navigation:'image',draft:values()});dialog.dispatchEvent(new CustomEvent('flow-update',{detail:{step:result},bubbles:true,composed:true}));}
        catch{imageButton.textContent=english?'Try again: change image':'Erneut versuchen: Tonnenbild ändern';}finally{state.inFlight=false;imageButton.disabled=false;}
      });
    }

    let colorPreview;const colorField=field('color');if(step.step_id==='type_detail'&&colorField){const wrap=doc.createElement('div');wrap.style.cssText='display:flex;align-items:center;gap:8px;grid-column:1/-1';colorPreview=doc.createElement('input');colorPreview.type='color';colorPreview.setAttribute('aria-label',english?'Waste bin colour':'Tonnenfarbe');colorPreview.style.cssText='position:absolute;inset:0;width:44px;height:48px;opacity:0;cursor:pointer;';const icon=doc.createElement('span');icon.style.cssText='width:44px;height:48px;flex:none;position:relative';icon.innerHTML=step.description_placeholders?.shape==='container'?'<svg viewBox="0 0 48 56" width="44" height="48"><path fill="#30353a" d="M7 43h8v7H7zm26 0h8v7h-8z"/><path class="color" stroke="#444" d="M3 19h42l-4 25H7zM2 14h44v8H2z"/><path fill="none" stroke="#444" stroke-width="2" d="M9 14V9h30v5M13 25v15m7-15v15m8-15v15m7-15v15"/></svg>':'<svg viewBox="0 0 48 56" width="44" height="48"><path fill="#30353a" d="M10 49h7v5h-7zm21 0h7v5h-7z"/><path class="color" stroke="#444" d="M8 13h32l-4 36H12zM5 8h38v7H5z"/><path fill="none" stroke="#444" stroke-width="2" d="M18 8V5h12v3M17 21v20m7-20v20m7-20v20"/></svg>';const actual=doc.createElement('img');actual.alt='';actual.style.cssText='position:absolute;inset:0;width:44px;height:48px;object-fit:contain;pointer-events:none';icon.append(actual);icon.prepend(colorPreview);colorField.before(wrap);wrap.append(icon,colorField);colorField.style.flex='1';colorPreview.addEventListener('input',()=>setField('color',colorPreview.value));colorPreview.draw=(c,v)=>{if(/^#[0-9a-f]{6}$/i.test(c||'')){colorPreview.value=c;icon.querySelector('.color').setAttribute('fill',c);}const url=step.description_placeholders?.current_image;actual.hidden=!url||url.startsWith('__');const key=url+'|'+c;if(!actual.hidden&&actual.dataset.ailPreviewKey!==key){actual.dataset.ailPreviewKey=key;if(globalThis.ailApplyBinColor)globalThis.ailApplyBinColor(actual,{image:url,color:c});else if(/^\/abfuhrinfolokal_static\/(?:bin_|container_)?(?:gray|yellow|blue|brown|red|taupe|teal|green|olive|purple|restmuell|gelbe_tonne|papiertonne|biotonne)\.svg$/.test(url))actual.hidden=true;else actual.src=url;}icon.querySelector('svg').style.visibility=actual.hidden?'visible':'hidden';};colorPreview.cleanup=()=>{wrap.before(colorField);wrap.remove();colorField.style.flex='';};if(!globalThis.ailApplyBinColor){try{const url=new URL('cards.js',import.meta.url);url.search=new URL(import.meta.url).search;cardModule=cardModule||import(url.href).catch(()=>null);cardModule.then(()=>{if(wrap.isConnected){delete actual.dataset.ailPreviewKey;colorPreview.draw(values().color,values());}});}catch{}}}
    const spacing=[];
    function adjustGap(node,pixels){if(!node)return;const old=node.style.getPropertyValue('margin-block-start'),priority=node.style.getPropertyPriority('margin-block-start');spacing.push([node,old,priority]);node.style.setProperty('margin-block-start',`${pixels}px`,'important');}
    for(const name of COMPACT_BEFORE[step.step_id]||[]){const node=enhanced.find(x=>x.name===name)?.wrap||field(name);adjustGap(node,-FORM_GAP*0.6);}
    if(['reminder_new','reminder_detail'].includes(step.step_id)){adjustGap(field('lead'),12);adjustGap(field('name'),24);}
    if(step.step_id==='warning')adjustGap(field('warning_repeat'),12);if(step.step_id==='manual_detail')adjustGap(field('date'),24);if(step.step_id==='cards_reset')adjustGap(field('confirm'),0);
    let groupPanel,groupCleanup=()=>{},syncGroupSelection=()=>{};
    if(SWITCH_STEPS.has(step.step_id)&&field('groups')){
      const native=field('groups'),oldDisplay=native.style.display;let groups=[],sources={};try{groups=JSON.parse(values().groups||'[]');sources=JSON.parse(step.description_placeholders?.group_sources||'{}');}catch{}
      if(!Array.isArray(groups))groups=[];
      groupPanel=doc.createElement('section');groupPanel.style.cssText='display:grid;grid-template-columns:minmax(0,1fr);gap:12px;min-width:0';native.after(groupPanel);native.style.display='none';
      const tr=(d,e)=>english?e:d;let seq=0;const write=()=>setField('groups',JSON.stringify(groups));
      const central=step.description_placeholders?.central_areas==='1'&&step.step_id==='source_active';
      let counts={},urlSources=[],occurrences={},manualCounts={};try{counts=JSON.parse(step.description_placeholders?.group_counts||'{}');urlSources=JSON.parse(step.description_placeholders?.group_url_sources||'[]');occurrences=JSON.parse(step.description_placeholders?.group_occurrences||'{}');manualCounts=JSON.parse(step.description_placeholders?.group_manual_counts||'{}');}catch{}
      if(central){const assigned=new Set(groups.flatMap(g=>g.sources||[]));for(const id of values().active_source||[]){if(!assigned.has(id)){groups.push({id:'group_'+Date.now()+'_'+(++seq),name:sources[id]||id,sources:[id],active:id});assigned.add(id);}}}
      const commit=()=>{if(JSON.stringify(groups)!==values().groups)write();};
      const draw=()=>{groupPanel.replaceChildren();const heading=doc.createElement('strong');heading.textContent=central?tr('Abfuhrbereiche','Collection areas'):tr('Datenquellenbereiche','Source areas');groupPanel.append(heading);for(const g of groups){const box=doc.createElement('div');box.style.cssText='display:grid;gap:12px;min-width:0;padding:16px;border:1px solid var(--divider-color,#aaa);border-radius:8px';const name=doc.createElement('input');name.type='text';name.value=g.name||'';name.placeholder=tr('Bezeichnung des Bereichs','Area name');name.setAttribute('aria-label',name.placeholder);name.style.cssText='width:100%;min-width:0;box-sizing:border-box;font:inherit;padding:8px';if(central){const title=doc.createElement('label');title.textContent=tr('Name des Abfuhrbereichs','Collection area name');box.append(title);}name.addEventListener('input',()=>{g.name=name.value;commit();});box.append(name);const label=doc.createElement('strong');label.style.marginTop='8px';label.textContent=central?((g.sources||[]).length===1?tr('Zugehörige Datenquelle','Assigned source'):tr('Zugehörige Datenquellen','Assigned sources')):tr('Zulässige Datenquellen','Permitted sources');box.append(label);const exhausted=doc.createElement('details');const expiredTitle=doc.createElement('summary');expiredTitle.textContent=tr('Hinterlegte Quellen ohne zukünftige Termine','Assigned sources without future dates');exhausted.append(expiredTitle);for(const [id,title] of Object.entries(sources)){const selected=(g.sources||[]).includes(id);if(central&&Number(counts[id]||0)<=0&&!selected)continue;const row=doc.createElement('label'),cb=doc.createElement('input');row.style.cssText='display:flex;align-items:center;gap:8px;min-width:0;overflow-wrap:anywhere;min-height:44px';cb.type='checkbox';cb.checked=selected;cb.disabled=groups.some(h=>h!==g&&(h.sources||[]).includes(id));if(central&&cb.disabled)row.title=tr('Bereits einem anderen Abfuhrbereich zugeordnet.','Already assigned to another collection area.');cb.addEventListener('change',()=>{g.sources=cb.checked?[...new Set([...(g.sources||[]),id])]:(g.sources||[]).filter(x=>x!==id);if(!g.sources.includes(g.active))g.active=g.sources[0]||'';commit();draw();});const content=doc.createElement('span');content.textContent=title;if(central){const small=doc.createElement('small');small.style.cssText='display:block;color:var(--secondary-text-color);';const count=Number(counts[id]||0);small.textContent=count===0?tr('Keine zukünftigen Termine – Zuordnung bleibt erhalten','No future dates – assignment retained'):count===1?tr('1 verbleibende Abholung','1 remaining collection'):tr(`${count} verbleibende Abholungen`,`${count} remaining collections`);content.append(small);}row.append(cb,content);if(central&&Number(counts[id]||0)<=0)exhausted.append(row);else box.append(row);}if(exhausted.childElementCount>1)box.append(exhausted);if(central){const n=(g.sources||[]).length,stat=doc.createElement('small');stat.textContent=n===1?tr('1 Datenquelle zugeordnet','1 source assigned'):tr(`${n} Datenquellen zugeordnet`,`${n} sources assigned`);box.append(stat);}if(!central){const active=doc.createElement('select');active.style.cssText='width:100%;min-width:0;box-sizing:border-box;font:inherit;padding:8px';active.setAttribute('aria-label',tr('Aktive Datenquelle','Active source'));for(const id of g.sources||[]){const op=doc.createElement('option');op.value=id;op.textContent=sources[id]||tr('Nicht verfügbare Datenquelle','Unavailable source');active.append(op);}active.value=g.active||'';active.addEventListener('change',()=>{g.active=active.value;const selected=values().active_source;if(Array.isArray(selected)&&selected.some(id=>g.sources.includes(id))){setField('active_source',selected.map(id=>g.sources.includes(id)?g.active:id).filter((id,i,a)=>a.indexOf(id)===i));}write();});const al=doc.createElement('label');al.textContent=tr('Aktive Datenquelle','Active source');al.append(active);box.append(al);}else{const hint=doc.createElement('small');const strong=doc.createElement('strong');strong.textContent=tr('zentralen Abfuhrkalender','central waste collection calendar');hint.append(doc.createTextNode(tr('Alle zugehörigen Termine werden im ','All assigned dates are included in the ')),strong,doc.createTextNode(tr(' berücksichtigt.','.')));box.append(hint);const section=(label,help,checked,disabled,fn)=>{const wrap=doc.createElement('div');wrap.style.cssText='display:grid;gap:6px;border-top:1px solid var(--divider-color);padding-top:16px;margin-top:8px';const row=doc.createElement('label'),cb=doc.createElement('input');row.style.cssText='display:flex;align-items:center;gap:8px;min-height:44px';cb.type='checkbox';cb.checked=checked;cb.disabled=disabled;cb.addEventListener('change',()=>{fn(cb.checked);commit();});row.append(cb,doc.createTextNode(label));const small=doc.createElement('small');small.textContent=help;wrap.append(row,small);box.append(wrap);};section(tr('Zugeordnete eigene Abholtermine berücksichtigen','Include assigned additional collections'),tr('Zum Beispiel selbst erstellte Sperrmülltermine.','For example, manually created bulky waste collections.'),g.include_manual!==false,false,v=>g.include_manual=v);const hasUrl=(g.sources||[]).some(id=>urlSources.includes(id));section(tr('Automatische URL-Kalenderaktualisierung aktivieren','Enable automatic URL calendar updates'),hasUrl?tr('Unter der URL-Kalenderaktualisierung stellst du Prüfintervall und automatische Übernahme ein.','Set the check interval and automatic import in URL calendar updates.'):tr('Keine Kalender-URL zugeordnet.','No calendar URL assigned.'),hasUrl&&(g.url_auto??step.description_placeholders.group_url_default==='1'),!hasUrl,v=>g.url_auto=v);}if(central){const supply=doc.createElement('div');supply.style.cssText='display:grid;gap:6px;border-top:1px solid var(--divider-color);padding-top:16px;margin-top:8px';const title=doc.createElement('strong');title.textContent=tr('Terminversorgung','Collection schedule coverage');const n=new Set((g.sources||[]).flatMap(id=>occurrences[id]||[])).size;const info=doc.createElement('small');info.textContent=n===1?tr('1 gültiger regulärer Abholtermin','1 valid regular collection'):tr(`${n} gültige reguläre Abholtermine`,`${n} valid regular collections`);const manual=Number(manualCounts[g.id]||0);const extra=doc.createElement('small');extra.textContent=manual===1?tr('1 zugeordneter eigener Abholtermin','1 assigned additional collection'):tr(`${manual} zugeordnete eigene Abholtermine`,`${manual} assigned additional collections`);supply.append(title,info);if(g.include_manual!==false&&manual)supply.append(extra);box.append(supply);}const remove=actionButton(doc,tr('Abfuhrbereich entfernen','Remove collection area'),'remove_area');remove.style.marginTop='8px';remove.addEventListener('click',()=>{groups=groups.filter(h=>h!==g);commit();draw();});box.append(remove);groupPanel.append(box);}const add=actionButton(doc,groups.length?tr('Weiteren Bereich hinzufügen','Add another area'):tr('Bereich hinzufügen','Add area'),'add_area');add.addEventListener('click',()=>{groups.push({id:'group_'+Date.now()+'_'+(++seq),name:'',sources:[],active:''});commit();draw();});groupPanel.append(add);};draw();let previousSelection=JSON.stringify(values().active_source);syncGroupSelection=()=>{if(central)return;const selected=values().active_source,key=JSON.stringify(selected);if(key===previousSelection)return;previousSelection=key;if(!Array.isArray(selected))return;let changed=false;for(const g of groups){const members=selected.filter(id=>g.sources.includes(id));if(members.length===1&&g.active!==members[0]){g.active=members[0];changed=true;}}if(changed){write();draw();}};groupPanel.dataset.central=central?'1':'0';groupCleanup=()=>{groupPanel.remove();native.style.display=oldDisplay;};
    }
    if(step.step_id==='backup_restore'&&state.restoreSelection?.step!==step)state.restoreSelection={step,value:values().backup_kind};
    sync=()=>{const v=values();if(step.step_id==='backup_restore'&&v.backup_kind!==state.restoreSelection.value){state.restoreSelection.value=v.backup_kind;if(v.confirm){setField('confirm',false);v.confirm=false;}}if(backupInfo){const detail=backupDetails[v.backup_kind];const text=detail?[(english?'Created: ':'Erstellt am: ')+detail.date,(english?'Backup type: ':'Sicherungsart: ')+detail.type,(english?'Reason: ':'Grund: ')+detail.reason].join('\n'):(english?'No backup selected.':'Keine Datensicherung ausgewählt.');if(backupInfo.textContent!==text){backupInfo.style.whiteSpace='pre-line';backupInfo.textContent=text;}}const warning=step.step_id==='warning',auto=step.step_id==='auto_update'||SWITCH_STEPS.has(step.step_id),prefix=warning?'warning_':'',on=!warning||v.warning_enabled!==false,cs=v[prefix+'channels']||[];
      if(step.step_id==='types_reset'){
        const allowed=multis.find(s=>s.name==='types')?.selector.select.options;
        const valid=Array.isArray(v.types)&&v.types.some(k=>!allowed||allowed.some(o=>(o.value??o)===k));
        if(!valid){
          v.types=[];
          if(v.fields?.length){v.fields=[];setField('fields',[]);}
        }
      }
      const show=name=>{if(step.step_id==='types_reset'&&name==='fields')return !!v.types.length;if(warning&&name==='warning_inherit')return true;if(warning&&v.warning_inherit===true)return false;if(step.step_id==='dashboard_view'&&state.appearance&&['size','position_small','position_standard','position_large','image_position'].includes(name))return false;if(step.step_id==='dashboard_compact'&&name==='sort_direction')return v.sort!=='custom';if(step.step_id==='dashboard_compact'&&name==='order')return v.sort==='custom';if(step.step_id==='rules_group'&&name==='assignment_action'&&v.assignment_entry==='__add__')return false;if(warning&&name==='warning_weekday'&&v.warning_repeat!=='weekly')return false;if(warning&&name==='warning_monthday'&&v.warning_repeat!=='monthly')return false;if(step.step_id==='auto_update'&&['season_start','season_end','season_interval'].includes(name)&&!v.seasonal)return false;if(step.step_id==='manual_detail'&&name==='area_id'&&!v.assign_area)return false;if(groupPanel?.dataset.central==='1'&&['active_source','enabled'].includes(name))return false;if(step.step_id==='manual_detail'&&['lead','time','reminder_text'].includes(name)&&!v.reminder_enabled)return false;if(warning&&name!=='warning_enabled'&&!on)return false;if(SWITCH_STEPS.has(step.step_id)&&name==='groups'&&groupPanel)return false;if(auto&&groupPanel?.dataset.central!=='1'&&!['enabled','active_source'].includes(name)&&!v.enabled&&!(step.step_id==='auto_update'&&step.description_placeholders?.area_url_enabled==='1'))return false;if(step.step_id==='status_icons'&&name==='warning_limit'&&!v.show_warning)return false;if(name.endsWith('mobile_targets'))return cs.includes('mobile');if(name.endsWith('script_targets'))return cs.includes('script');return true;};
      if(groupPanel){syncGroupSelection();groupPanel.hidden=groupPanel.dataset.central!=='1'&&!v.enabled;groupPanel.style.display=groupPanel.hidden?'none':'grid';}const deletionField=({source_delete:'source_id',favorite_delete:'favorites',image_delete:'image',reminder_delete:'reminder',rule_remove:'rule'})[step.step_id];if(deletionField){const b=state.custom?.querySelector('[data-ail-action=primary]');if(b){const value=v[deletionField];b.disabled=Array.isArray(value)?!value.length:!value||value==='__none__';}}for(const n of fields()){const name=n.name||n.schema?.name;if(name)visible(name,show(name));}for(const r of replacements){r.n.style.display='none';
        if(step.step_id==='types_reset'&&r.name==='fields'){
          if(!show(r.name)){r.wrap.remove();r.draw([],false);continue;}
          if(!r.wrap.isConnected)r.n.after(r.wrap);
          r.wrap.style.marginTop='16px';
        }
        r.draw(v[r.name],show(r.name));}for(const r of enhanced){r.n.style.display='none';r.draw(v[r.name],show(r.name),v);}
      if(warning){const unit=v.warning_unit||'count',amount=v.warning_amount??4;const amountField=field('warning_amount');if(amountField)amountField.label=unit==='count'?(english?'Remaining collections:':'Anzahl verbleibender Abholungen:'):(english?'Warning before last collection:':'Warnung vor letztem Abfuhrtermin:');const text=v.warning_inherit===true?'':!on?'':unit==='count'?(english?(Number(amount)===1?'Warn when at most 1 collection remains.':`Warn when ${amount} or fewer collections remain.`):(Number(amount)===1?'Warnung, sobald höchstens 1 Abholung aussteht.':`Warnung, sobald ${amount} oder weniger Abholungen ausstehen.`)):(english?`Warning ${amount} ${Number(amount)===1?unit.replace(/s$/,''):unit} before the last collection.`:`Warnung ${amount} ${unit==='days'?(Number(amount)===1?'Tag':'Tage'):unit==='weeks'?(Number(amount)===1?'Woche':'Wochen'):(Number(amount)===1?'Monat':'Monate')} vor dem letzten Abfuhrtermin.`);if(summary.textContent!==text)summary.textContent=text;summary.style.display=text?'':'none';}
      syncConfirmation(state,step.step_id,v,CONFIRMATIONS[step.step_id]?.[english?1:0]);if(step.step_id==='history_view'){const b=state.custom?.querySelector('[data-ail-action=primary]');if(b){b.hidden=!v.close_occurrence;b.textContent=english?'Next':'Weiter';}}if(step.step_id==='type_detail'){for(const k of ['mode','control_confirm','control_missed','control_undo']){const n=field(k);if(n){n.style.marginBlockStart='0px';n.style.marginBlockEnd='0';n.style.paddingBlock='0';const root=n.shadowRoot?.querySelector('ha-selector-select')?.shadowRoot||n.shadowRoot;if(root&&!root.querySelector('[data-ail-compact]')){const st=doc.createElement('style');st.dataset.ailCompact='1';st.textContent='ha-radio,ha-formfield,ha-checkbox,ha-md-radio {margin-block:0!important;padding-block:0!important;min-height:44px} .radio-group,.options,.mdc-form-field{gap:4px!important}ha-formfield,ha-md-radio{--mdc-touch-target-size:44px;--mdc-radio-state-layer-size:44px}';root.append(st);}}}for(const k of ['control_confirm','control_missed']){const n=field(k);if(n){n.style.opacity=v.control_undo?'0.45':'';n.style.pointerEvents=v.control_undo?'none':'';n.disabled=!!v.control_undo;if(v.control_undo&&v[k])setField(k,false);}}}if(step.step_id==='manual_detail'&&v.reminder_enabled){const n=Number(v.lead??1);const msg=english?`Reminder ${n} day(s) before at ${(v.time||'18:00').slice(0,5)}.`:`Erinnerung ${n===0?'am Abholtag':n===1?'einen Tag vor der Abholung':n+' Tage vor der Abholung'} um ${(v.time||'18:00').slice(0,5)} Uhr.`;if(summary.textContent!==msg)summary.textContent=msg;}if(step.step_id==='manual_detail'&&!v.reminder_enabled&&summary.textContent)summary.textContent='';if(step.step_id==='auto_update'&&field('interval')){const fmt=x=>{const [m,d]=String(x||'01-01').split('-').map(Number);return english?`${monthName(m)} ${d}`:`${d}. ${monthName(m)}`;};const txt=v.enabled?(v.seasonal?(english?`Automatic check annually from ${fmt(v.season_start)} to ${fmt(v.season_end)}.`:`Die automatische Prüfung erfolgt jährlich vom ${fmt(v.season_start)} bis zum ${fmt(v.season_end)}.`):(english?`Regular check every ${v.interval||24} hours.`:`Reguläre Prüfung alle ${v.interval||24} Stunden.`)):'';if(summary.textContent!==txt)summary.textContent=txt;}if(step.step_id==='auto_update'&&field('end_days')){const fieldEnd=field('end_days');if(fieldEnd){const inp=fieldEnd.shadowRoot?.querySelector('ha-selector-number');if(inp&&inp.selector?.number)inp.selector={number:{...inp.selector.number,mode:'box'}};}const day=Number(v.end_days??7),year=Number(step.description_placeholders?.deadline_year);const valid=Number.isInteger(day)&&day>=1&&day<=31&&Number.isInteger(year)&&year>0;const date=valid?`${String(day).padStart(2,'0')}.01.${year}`:'';const text=v.enabled&&valid?(english?`Automatic checks end by ${date}.`:`Automatische Prüfung endet spätestens am ${date}.`):'';summary.hidden=!text;if(summary.textContent!==text)summary.textContent=text;summary.style.display=text?'':'none';}if(colorPreview)colorPreview.draw(v.color,v);if(imageButton)visible('change_image',false);if(!field('end_days'))summary.hidden=!summary.textContent;
    };
    cleanupExtra=()=>{for(const [n,v,p] of spacing){if(v)n.style.setProperty('margin-block-start',v,p);else n.style.removeProperty('margin-block-start');}groupCleanup();assignmentHeader?.restoreDescription?.();assignmentHeader?.remove();statusHelp?.remove();backupInfo?.remove();summary.remove();for(const r of enhanced)r.wrap.remove();for(const r of replacements){r.wrap.remove();r.n.style.display=r.old;}for(const [n,display] of hidden)n.style.display=display;for(const r of replacements)r.n.style.display=r.old;colorPreview?.cleanup();imageButton?.remove();};
  }else{
    const label=doc.createElement('div');label.textContent=english?'Live preview' :'Live-Vorschau';label.style.cssText='font-weight:600;margin:0 0 8px;';box.append(label);
    let card,last='';const render=()=>{if(!box.isConnected||!customElements.get('abfuhrinfolokal-minimal'))return;if(!card){card=doc.createElement('abfuhrinfolokal-minimal');box.append(card);}
      const v=values(),key=JSON.stringify(v);if(key===last)return;last=key;const day=v.pulse_when==='tomorrow'?1:0;const row={type:'gelbe_tonne',name:english?'Recycling packaging':'Gelbe Tonne',date:sampleDate(day),days:day,text:day?(english?'Tomorrow':'Morgen'):(english?'Today':'Heute'),color:'#FFD700'};
      let format={};try{format=JSON.parse(step.description_placeholders?.card_format||'{}');}catch{}card.setConfig({...format,...v,use_global:false,show_actions:false});card.hass={locale:{language:english?'en':'de'},states:{'sensor.ail_preview':{state:String(day),attributes:{abfuhrinfolokal:true,next:[row],rows:[row],upcoming:[row]}}}};};
    sync=()=>{const v=values();for(const n of fields())if(String(n.name||n.schema?.name||'').startsWith('pulse_'))n.style.display=v.pulse?'':'none';box.style.display=v.pulse?'':'none';render();};
    const pulseField=field('pulse'),oldGap=pulseField?.style.getPropertyValue('margin-block-start')||'',oldPriority=pulseField?.style.getPropertyPriority('margin-block-start')||'';pulseField?.style.setProperty('margin-block-start',`${-FORM_GAP*0.6}px`,'important');(pulseField||haForm).after(box);if(!customElements.get('abfuhrinfolokal-minimal')){const url=new URL('./cards.js',import.meta.url);url.search=new URL(import.meta.url).search;cardModule ||= import(url.href);cardModule.then(sync).catch(()=>{});}
    cleanupExtra=()=>{if(oldGap)pulseField?.style.setProperty('margin-block-start',oldGap,oldPriority);else pulseField?.style.removeProperty('margin-block-start');for(const n of fields())if(String(n.name||n.schema?.name||'').startsWith('pulse_'))n.style.display='';};
  }
  let pagePending=false;
  const changed=()=>queueMicrotask(()=>{
    sync();if(step.step_id!=='history_view'||pagePending||state.inFlight)return;
    const v=values();if(!v.page||String(v.page)===step.description_placeholders?.page)return;
    const transport=dialog._params?.flowConfig||form.flowConfig;if(typeof transport?.handleFlowStep!=='function')return;
    pagePending=true;state.inFlight=true;const pageField=field('page'),wasDisabled=pageField?.disabled;
    if(pageField)pageField.disabled=true;
    box.querySelector('[data-ail-page-error]')?.remove();
    Promise.resolve().then(()=>transport.handleFlowStep(dialog.hass,step.flow_id,{page:String(v.page)})).then(result=>{
      if(dialog.isConnected&&state.step===step)dialog.dispatchEvent(new CustomEvent('flow-update',{detail:{step:result},bubbles:true,composed:true}));
    }).catch(()=>{setField('page',step.description_placeholders?.page);const error=doc.createElement('div');error.dataset.ailPageError='1';error.setAttribute('role','alert');error.style.color='var(--error-color,#c62828)';error.textContent=english?'Could not load the selected page. Please select it again.':'Die ausgewählte Seite konnte nicht geladen werden. Bitte wähle sie erneut aus.';box.append(error);}).finally(()=>{if(pageField)pageField.disabled=wasDisabled;state.inFlight=false;pagePending=false;});
  });haForm.addEventListener('value-changed',changed);state.extras={form:haForm,step,box,fields:fields(),sync,addressPayload,beforeSubmit,cleanup:()=>{haForm.removeEventListener('value-changed',changed);cleanupExtra();box.remove();}};sync();
}


// BEGIN CONTEXT HELP (local, bilingual, no network requests)
const helpText = {
  "data_sources": [
    "Hier kannst Du Quellen umbenennen oder einzeln löschen.",
    "Rename or delete individual sources here."
  ],
  "source_delete": [
    "Wähle eine importierte Kalenderdatei oder einen URL-Kalender. Lokale Home-Assistant-Kalender sind geschützt.",
    "Choose an imported file or URL calendar. Local Home Assistant calendars are protected."
  ],
  "source_delete_confirm": [
    "Prüfe den Namen. Mit der Checkbox und „Löschen“ bestätigst Du die Löschung. Die zentrale Liste wird neu aufgebaut. Gemeinsam genutzte Termine bleiben erhalten.",
    "Check the name, tick the box and select Delete. The central list is rebuilt and shared dates are retained."
  ],
  "source_delete_empty": [
    "Es gibt keine importierten Kalenderdateien oder URL-Kalender zum Löschen.",
    "There are no imported calendar files or URL calendars to delete."
  ],
  "backups": [
    "Erstelle eine lokale Sicherung, stelle Daten wieder her oder lösche manuelle Sicherungen.",
    "Create a local backup, restore data or delete manual backups."
  ],
  "backup_delete": [
    "Wähle eine oder mehrere manuelle Sicherungen aus. Automatische Sicherungen bleiben erhalten.",
    "Select one or more manual backups. Automatic backups are preserved."
  ],
  "backup_delete_confirm": [
    "Prüfe die Liste und aktiviere die Checkbox. Mit Löschen entfernst Du die ausgewählten Dateien endgültig.",
    "Review the list and tick the box. Delete permanently removes the selected files."
  ],
  "cards_reset": ["Setzt die zentralen Karteneinstellungen zurück und verwirft individuelle Überschreibungen.","Resets central card settings and discards individual overrides."],
  "source_manage": ["Wähle die Datenquelle aus, deren Namen du ändern möchtest.","Choose the source whose name you want to change."],
  "source_rename": ["Gib einen individuellen Namen ein oder leere das Feld. Termine und Zuordnungen bleiben unverändert.","Enter a custom name or clear the field. Dates and assignments are unchanged."],
  "source": [
    "Wähle die Herkunft Deiner Abfuhrtermine: HA-Kalender, ICS-Datei oder Internetadresse.",
    "Choose where your collections come from: an HA calendar, ICS file or internet address."
  ],
  "location": [
    "Wähle die gewünschte Datenquelle. Im nächsten Schritt prüfst Du die Kalendertermine.",
    "Choose the source. Review its collection dates in the next step."
  ],
  "no_calendar": [
    "Es steht kein geeigneter lokaler Kalender zur Auswahl. Lege in Home Assistant einen Kalender an oder nutze eine andere Quelle.",
    "No suitable local calendar is available. Create one in Home Assistant or use another source."
  ],
  "import_error": [
    "Der Import konnte nicht abgeschlossen werden. Prüfe Quelle, Dateiformat und Erreichbarkeit, bevor Du es erneut versuchst.",
    "The import could not finish. Check the source, file format and availability before retrying."
  ],
  "member": [
    "Wähle den Kalender aus der gefundenen Datei oder Adresse, dessen Termine Du übernehmen möchtest.",
    "Choose the calendar from the discovered file or address whose dates you want to import."
  ],
  "mapping": [
    "Ordne die Bezeichnungen aus dem Kalender Deinen Abfallarten zu. Kontrolliere unbekannte Bezeichnungen vor dem Import.",
    "Match calendar descriptions to your waste types. Review unknown descriptions before importing."
  ],
  "preview": [
    "Kontrolliere die erkannten Termine und Zuordnungen. Wähle einen Bereich, um die Termine direkt zu berücksichtigen. Mit „Keine Zuordnung“ bleibt die Quelle in der zentralen Quellenliste.",
    "Review the recognised dates and mappings. Choose an area to include dates immediately. No assignment keeps the source in the central source list."
  ],
  "location_file": [
    "Gib einen lokalen ICS-Dateipfad an, wähle ihn über das Ordnersymbol oder lade eine Datei hoch. Die optionale Löschung betrifft nur eine geeignete lokale Datei nach erfolgreichem Import. Du kannst jederzeit weitere Kalenderdateien importieren, unabhängig davon, ob noch Abholtermine aus bisherigen Importen ausstehen. Bestehende Abholtermine bleiben erhalten und neue Termine werden ergänzt. Dies gilt auch jahresübergreifend. Ordne die neue Quelle bei Bedarf dem gleichen Abfuhrbereich zu, damit ihre Termine gemeinsam angezeigt werden.",
    "Enter a local ICS path, choose it with the folder icon, or upload a file. Optional deletion applies only to a suitable local file after successful import. You can import additional calendar files at any time, even if collection dates from earlier imports are still pending. Existing dates are retained and new dates are added, including across calendar years. If needed, assign the new source to the same collection area to view their dates together."
  ],
  "location_calendar": [
    "Wähle einen vorhandenen Home-Assistant-Kalender mit Abfuhrterminen. Die ursprünglichen Termine bleiben im Kalender. Ist der Kalender vorübergehend nicht erreichbar, folgen höchstens drei Wiederholungen nach 30, 60 und 120 Sekunden. Danach erfolgt ein erneuter Abruf erst bei einer relevanten Änderung oder zur stündlichen Sicherheitsprüfung. Prüfe bei einer Warnung die Kalenderentität in Home Assistant. Du kannst jederzeit weitere Abholtermine in Deinem eingebundenen lokalen Kalender ergänzen, auch für kommende Jahre. AbfuhrInfoLokal berücksichtigt diese automatisch. Eine manuelle Umstellung zum Jahreswechsel ist nicht erforderlich.",
    "Choose an existing Home Assistant calendar containing collection dates. Original events stay in that calendar. If the calendar becomes unavailable, up to three retries follow after 30, 60 and 120 seconds. After that, the next read takes place on a relevant change or during the hourly safety check. If a warning appears, check the calendar entity in Home Assistant. You can add more collection dates to your connected local calendar at any time, including dates for future years. AbfuhrInfoLokal processes them automatically. No manual year-end change is necessary."
  ],
  "location_url": [
    "Wähle einen Favoriten oder gib eine Kalenderadresse ein und prüfe sie. Die freiwillige URL-Freigabe ist unabhängig vom Import. Ist ein geeigneter lokaler Zielkalender vorhanden, kannst Du auch dorthin importieren. Du kannst jederzeit weitere URL-Kalender importieren, unabhängig davon, ob noch Abholtermine aus bisherigen Importen ausstehen. Bestehende Abholtermine bleiben erhalten und neue Termine werden ergänzt. Dies gilt auch jahresübergreifend. Ordne die neue Quelle bei Bedarf dem gleichen Abfuhrbereich zu, damit ihre Termine gemeinsam angezeigt werden.",
    "Choose a favourite or enter a calendar URL and check it. Voluntary URL sharing is independent of importing. If a suitable local target calendar exists, you can import into it too. You can import additional URL calendars at any time, even if collection dates from earlier imports are still pending. Existing dates are retained and new dates are added, including across calendar years. If needed, assign the new source to the same collection area to view their dates together."
  ],
  "favorite_import_name": [
    "Gib dem Favoriten einen Namen, unter dem Du die Kalenderadresse später wiederfindest.",
    "Give the favourite a name so you can find the calendar address again."
  ],
  "init": [
    "Hier findest Du die Einstellungen und Funktionen von AbfuhrInfoLokal.",
    "Find the settings and functions of AbfuhrInfoLokal here."
  ],
  "types": [
    "Wähle die Abfallart, deren Name, Bild oder Abholverhalten Du bearbeiten möchtest.",
    "Choose the waste type whose name, image or collection behaviour you want to edit."
  ],
  "type_detail": [
    "Passe die Abfallart an: Name, Bild, Farbe, Abfuhrzeit und Bestätigungsmethode. Die Statusaktionen bestimmen, welche Bedienmöglichkeiten auf Karten verfügbar sind.",
    "Adjust the waste type: name, image, colour, collection time and confirmation method. Status actions determine the controls available on cards."
  ],
  "rules": [
    "Lege fest, welcher Suchbegriff aus welchem Kalenderfeld zu einer Abfallart gehört. Exakter Vergleich verlangt eine genaue Übereinstimmung.",
    "Define which search term from which calendar field belongs to a waste type. Exact matching requires an exact match."
  ],
  "times": [
    "Lege die Standard-Abfuhrzeit und die Bestätigungsmethode fest. Individuelle Einstellungen einer Abfallart können davon abweichen.",
    "Set the default collection time and confirmation method. Individual waste type settings may differ."
  ],
  "reminders": [
    "Überwache verbleibende Termine und verwalte Erinnerungen vor Abholungen.",
    "Monitor remaining dates and manage reminders before collections."
  ],
  "history": [
    "Sichere oder stelle Integrationsdaten wieder her, verwalte die Historie oder setze Einstellungen zurück.",
    "Back up or restore integration data, manage history or reset settings."
  ],
  "about": [
    "Hier findest Du Version, Revision, Umgebung und Supportinformationen.",
    "Find version, revision, release stage and support information here."
  ],
  "waste_menu": [
    "Verwalte Abfallarten und die Zuordnungen von Kalenderbezeichnungen.",
    "Manage waste types and mappings from calendar descriptions."
  ],
  "images": [
    "Wähle, lade oder verwalte Bilder für Deine Abfallarten.",
    "Choose, upload or manage images for your waste types."
  ],
  "image_detail": [
    "Wähle das gewünschte Tonnenbild. Es wird der ausgewählten Abfallart zugeordnet.",
    "Choose the bin image to assign to the selected waste type."
  ],
  "dashboard": [
    "Passe die zentrale Darstellung der Karten und ihrer Statussymbole an.",
    "Adjust the shared appearance of cards and status symbols."
  ],
  "image_upload": [
    "Gib dem eigenen Bild einen Namen und lade eine geeignete Bilddatei hoch. Beachte die angezeigten Formate und Größenlimits.",
    "Name your custom image and upload a suitable image file. Observe the displayed formats and size limits."
  ],
  "image_confirm": [
    "Kontrolliere die Bildvorschau, bevor Du das Bild speicherst.",
    "Review the image preview before saving it."
  ],
  "rule_remove": [
    "Wähle die Zuordnung aus, die Du entfernen möchtest.",
    "Choose the mapping you want to remove."
  ],
  "rule_confirm": [
    "Bestätige die Löschung der ausgewählten Zuordnung. Prüfe anschließend bei Bedarf die Kalenderzuordnung.",
    "Confirm deletion of the selected mapping. Review calendar mappings afterwards if needed."
  ],
  "mapping_reset": [
    "Setze gespeicherte Zuordnungen zurück. Die Kalenderdaten bleiben erhalten.",
    "Reset stored mappings. Calendar data is retained."
  ],
  "empty_list": [
    "Für diese Aktion gibt es derzeit keine passenden Einträge. Kehre zum vorherigen Menü zurück.",
    "There are currently no matching items for this action. Return to the previous menu."
  ],
  "warning": [
    "Wähle, ob und wie aktive Datenquellen überwacht werden. Die Warnschwelle bestimmt, wann eine Warnung fällig ist. Wiederholung, Uhrzeit und Benachrichtigungsziele bestimmen die Zustellung.",
    "Choose whether and how active sources are monitored. The threshold determines when a warning is due. Repetition, time and targets determine delivery."
  ],
  "warning_target": [
    "Wähle das Ziel für die ausgewählte Benachrichtigungsart.",
    "Choose the target for the selected notification method."
  ],
  "reminder_edit": [
    "Wähle die vorhandene Erinnerung aus, die Du ansehen oder ändern möchtest.",
    "Choose the existing reminder to view or change."
  ],
  "reminder_detail": [
    "Lege Name, Abfallarten, Vorlaufzeit und Uhrzeit fest. Wähle die Benachrichtigungsarten und Ziele. Du kannst bestätigte Abholungen von weiteren Erinnerungen ausnehmen.",
    "Set the name, waste types, lead time and time of day. Choose notification methods and targets. You can exclude confirmed collections from further reminders."
  ],
  "reminder_target": [
    "Wähle das Benachrichtigungsziel für diese Erinnerung.",
    "Choose the notification target for this reminder."
  ],
  "reminder_delete": [
    "Wähle die Erinnerungen aus, die Du nicht mehr benötigst.",
    "Select reminders you no longer need."
  ],
  "reminder_delete_confirm": [
    "Bestätige die Löschung der ausgewählten Erinnerungen. Diese werden anschließend nicht mehr ausgelöst.",
    "Confirm deletion of the selected reminders. They will no longer be triggered."
  ],
  "history_settings": [
    "Sieh vergangene Abholungen an, konfiguriere die Aufbewahrung oder lege Ersatztermine fest.",
    "Review past collections, configure retention or set replacement dates."
  ],
  "backup_create": [
    "Prüfe Speicherort und letzte Sicherungen. Bestätige die Erstellung per Checkbox. Eine neue manuelle Tagessicherung ersetzt die bisherige desselben Tages.",
    "Review the location and previous backups. Confirm creation using the checkbox. A new manual daily backup replaces the existing one for that day."
  ],
  "backup_done": [
    "Die lokale Sicherung wurde erstellt. Kehre zur Datenverwaltung zurück.",
    "The local backup has been created. Return to data management."
  ],
  "backup_restore": [
    "Wähle die gewünschte Sicherung und kontrolliere Datum und Art. Eine Wiederherstellung verändert den aktuellen Stand. Dieser wird vorher separat gesichert.",
    "Choose a backup and review its date and type. Restoring changes the current state, which is backed up separately first."
  ],
  "calendar_delete": [
    "Lösche importierte Termine. Einstellungen und Originaldateien bleiben erhalten.",
    "Delete imported dates. Settings and original files are retained."
  ],
  "calendar_readonly": [
    "Der ausgewählte HA-Kalender ist schreibgeschützt. Originaltermine werden nicht gelöscht.",
    "The selected HA calendar is read-only. Original events are not deleted."
  ],
  "history_delete": [
    "Lösche vergangene Historieneinträge. Aktuelle Abholstatus bleiben erhalten, damit keine doppelten Meldungen entstehen.",
    "Delete past history entries. Current collection statuses are retained to avoid duplicate notifications."
  ],
  "dashboard_minimal": [
    "Lege Bilder, Aktionen und Datum für die Minimalansicht fest. Pulsieren hebt heutige oder morgige Abholungen hervor; Geschwindigkeit, Intensität und Farbe sind einstellbar.",
    "Set images, actions and dates for the minimal card. Pulsing highlights today's or tomorrow's collections; adjust speed, intensity and colour."
  ],
  "dashboard_compact": [
    "„Nächste Abholung hervorheben“ ist standardmäßig und nach dem Kartenreset aus. Bei Bedarf kannst Du die früheste sichtbare Abholung hervorheben. Wähle Bilder, Datum und Sortierung. Entscheide, ob Abfallarten ohne bekannten Termin angezeigt werden.",
    "Highlight next collection is off by default and after a card reset. Enable it to highlight the earliest visible collection. Choose images, dates and sort order. Decide whether to display waste types with unknown dates."
  ],
  "dashboard_preview": [
    "Wähle den Vorschauzeitraum, Datum, verbleibende Tage und Monatsgruppierung. Bilder und Aktionen sind optional.",
    "Choose the preview period, date, remaining days and month grouping. Images and actions are optional."
  ],
  "rules_menu": [
    "Wähle eine Abfallart aus, um ihre Kalenderzuordnungen zu bearbeiten.",
    "Choose a waste type to edit its calendar mappings."
  ],
  "source_menu": [
    "Importiere Kalender und verwalte Datenquellen, Favoriten und die automatische Aktualisierung.",
    "Import calendars and manage sources, favourites and automatic updates."
  ],
  "source_active": [
    "Fasse die Kalender desselben Abfuhrbereichs zu einem zentralen Abfuhrkalender zusammen. Die Terminliste ist unabhängig von der Reihenfolge; die interne Quellenverwaltung erfolgt automatisch.",
    "Combine calendars in the same collection area into a central waste collection calendar. Dates are independent of selection order; source management is automatic."
  ],
  "reminder_new": [
    "Erstelle eine Erinnerung für ausgewählte Abfallarten oder Bereiche. Lege Vorlauf, Uhrzeit und Benachrichtigungsziele fest.",
    "Create a reminder for selected waste types or areas. Set lead time, time of day and notification targets."
  ],
  "reminder_target_new": [
    "Wähle das Benachrichtigungsziel für die neue Erinnerung.",
    "Choose the notification target for the new reminder."
  ],
  "image_assign": [
    "Wähle die Abfallart, der Du ein Bild zuordnen möchtest.",
    "Choose the waste type to assign an image to."
  ],
  "image_delete": [
    "Wähle ein nicht zugeordnetes eigenes Bild zum Löschen aus.",
    "Choose an unassigned custom image to delete."
  ],
  "image_delete_confirm": [
    "Prüfe das angezeigte Bild und bestätige erst dann die endgültige Löschung. Zuvor wird eine Sicherung erstellt.",
    "Review the displayed image before confirming permanent deletion. A backup is created first."
  ],
  "history_config": [
    "Lege fest, ob abgeschlossene Abholungen gespeichert werden und wie lange. Aktuelle Statusinformationen bleiben unabhängig davon erhalten.",
    "Choose whether completed collections are stored and for how long. Current status information is retained independently."
  ],
  "history_filter": [
    "Filtere die Abholhistorie nach Abfallart und Status.",
    "Filter collection history by waste type and status."
  ],
  "history_view": [
    "Hier siehst Du die gefilterten Historieneinträge. Bei mehreren Seiten wähle die gewünschte Seite; ausgefallene Abholungen können abgeschlossen werden.",
    "Review filtered history entries. Select a page if there are several; missed collections can be closed."
  ],
  "replacement_select": [
    "Wähle die ausgefallene Abholung, für die Du einen Ersatztermin festlegen möchtest.",
    "Choose the missed collection for which you want to set a replacement date."
  ],
  "replacement_detail": [
    "Lege einen Ersatztermin ab heute fest. Der ursprüngliche Abfuhrtermin bleibt erhalten.",
    "Set a replacement date from today onwards. The original collection date is retained."
  ],
  "missed_close": [
    "Wähle die ausgefallene Abholung aus, die ohne Bestätigung abgeschlossen werden soll.",
    "Choose the missed collection to close without confirmation."
  ],
  "missed_close_confirm": [
    "Bestätige, dass die ausgefallene Abholung ohne Bestätigung als abgeschlossen gespeichert wird.",
    "Confirm that the missed collection is to be recorded as closed without confirmation."
  ],
  "dashboard_view": [
    "Wähle die Kartentypen, Darstellungsgröße und Position der Tonnenbilder je Größe. Die Vorschau zeigt die gewählte Darstellung.",
    "Choose card types, display size and bin image position for each size. The preview shows the selected appearance."
  ],
  "favorites": [
    "Speichere häufig verwendete Kalenderadressen und verwalte bestehende Favoriten.",
    "Save frequently used calendar addresses and manage existing favourites."
  ],
  "favorite_add": [
    "Vergib einen Namen und prüfe die Kalenderadresse. Optional kannst Du eine öffentliche URL freiwillig zur Analyse freigeben.",
    "Enter a name and check the calendar URL. Optionally share a public URL for voluntary analysis."
  ],
  "favorite_detail": [
    "Bearbeite Name und Kalenderadresse des Favoriten. Prüfe eine geänderte Adresse erneut.",
    "Edit the favourite name and URL. Recheck a changed address."
  ],
  "favorite_edit": [
    "Wähle den Favoriten, den Du bearbeiten möchtest.",
    "Choose the favourite to edit."
  ],
  "favorite_delete": [
    "Wähle nicht mehr benötigte Favoriten aus.",
    "Select favourites you no longer need."
  ],
  "favorite_delete_confirm": [
    "Bestätige die Löschung der ausgewählten Favoriten. Bereits importierte Kalenderdaten bleiben erhalten.",
    "Confirm deletion of the selected favourites. Previously imported calendar data is retained."
  ],
  "auto_update": [
    "Lege fest, ob URL-Kalender regelmäßig geprüft und neue Kalender automatisch importiert werden. Wähle Prüfintervalle und bei Bedarf einen kürzeren Zeitraum zum Jahreswechsel. Benachrichtigungen sind separat einstellbar. Neue Kalender und Abholtermine können ganzjährig erkannt und bei aktivierter automatischer Übernahme importiert werden, sobald sie eindeutig erkannt und zugeordnet sind. Noch ausstehende Abholtermine bleiben erhalten. Die häufigere Prüfung zum Jahreswechsel dient lediglich dazu, neu bereitgestellte Kalender schneller zu erkennen.",
    "Choose whether URL calendars are checked regularly and new calendars imported automatically. Set intervals and optionally a shorter interval around the year change. Configure notifications separately. New calendars and collection dates can be detected throughout the year and imported when automatic import is enabled and they can be reliably identified and mapped. Pending collection dates are retained. More frequent checks around the year change only help detect newly provided calendars sooner."
  ],
  "types_reset": [
    "Wähle Abfallarten und die zurückzusetzenden Einstellungen. Termine, Historie, Entitäts-IDs und eigene Bilder bleiben erhalten.",
    "Choose waste types and settings to reset. Dates, history, entity IDs and custom images are retained."
  ],
  "types_reset_confirm": [
    "Kontrolliere die ausgewählten Abfallarten und Einstellungen. Vor dem bestätigten Zurücksetzen wird eine Sicherung erstellt.",
    "Review the selected waste types and settings. A backup is created before the confirmed reset."
  ],
  "reminder_delete_empty": [
    "Es sind keine Erinnerungen vorhanden, die Du löschen kannst.",
    "There are no reminders to delete."
  ],
  "reminder_edit_empty": [
    "Es sind keine Erinnerungen vorhanden, die Du bearbeiten kannst. Lege zunächst eine neue Erinnerung an.",
    "There are no reminders to edit. Create a reminder first."
  ],
  "source_switch": [
    "Lege fest, ob bei erschöpfter aktiver Quelle auf eine freigegebene Ersatzquelle im selben Bereich gewechselt wird. Wähle bei Bedarf Benachrichtigungsziele.",
    "Choose whether an exhausted active source is replaced by an authorised alternative in the same area. Configure notification targets if needed."
  ],
  "status_icons": [
    "„Uhrsymbol anzeigen“ ist standardmäßig aus. Es zeigt die Uhr bei zukünftigen Abholungen auf allen Karten. Beim Öffnen der Details bleibt nur der gewählte Eintrag bis zum Rand markiert. Wähle Warnsymbol und Schwelle je Abfallart. Die Terminversorgung wird aus dem gesamten Abfuhrbereich berechnet. A zeigt eine verfügbare automatische Fortführung, X eine fehlende Automatik. Tippe auf die Tonne für die aktuell zutreffenden Informationen.",
    "Show clock icon is off by default. Enable it for future collections on all cards. While details are open, only the selected entry is highlighted to its edges. Choose the warning symbol and threshold per waste type. Coverage is calculated for the entire collection area. A indicates available automatic continuation, X indicates unavailable continuation. Tap the bin for current details."
  ],
  "full_reset": [
    "Diese Aktion setzt sämtliche Integrationsdaten und individuellen Einstellungen zurück. Externe Kalender bleiben unverändert. Eine Sicherung wird vorher erstellt; das Bestätigungswort ist erforderlich.",
    "This resets all integration data and custom settings. External calendars remain unchanged. A backup is created first; the confirmation word is required."
  ],
  "image_catalog": [
    "Sieh die verfügbaren Bilder nach Typ, Farbe und Name an.",
    "Browse available images by type, colour and name."
  ],
  "image_library_upload": [
    "Gib dem neuen Bild einen Namen und lade eine geeignete Datei hoch. Beachte die angezeigten Formate und Größenlimits.",
    "Name the new image and upload a suitable file. Observe the displayed formats and size limits."
  ],
  "rules_group": [
    "Wähle eine bestehende Zuordnung und die gewünschte Aktion oder füge eine neue Zuordnung hinzu.",
    "Choose an existing mapping and an action, or add a new mapping."
  ],
  "rules_unmapped": [
    "Ordne eine noch unbekannte Kalenderbezeichnung einer eigenen Abfallart zu.",
    "Map an unknown calendar description to your own waste type."
  ],
  "assignment_delete": [
    "Bestätige die Löschung der ausgewählten Zuordnung.",
    "Confirm deletion of the selected mapping."
  ],
  "manual_menu": [
    "Lege zusätzliche Abholtermine an oder verwalte vorhandene Termine.",
    "Add extra collection dates or manage existing ones."
  ],
  "manual_manage": [
    "Wähle einen zusätzlichen Abholtermin und die gewünschte Aktion.",
    "Choose an additional collection date and the desired action."
  ],
  "manual_delete": [
    "Bestätige die Löschung des ausgewählten zusätzlichen Abholtermins.",
    "Confirm deletion of the selected additional collection date."
  ],
  "manual_detail": [
    "Wähle Abfallart, Datum und Uhrzeit. Ordne den Termin bei Bedarf einem Abfuhrbereich zu und ergänze Notiz oder Erinnerung.",
    "Choose waste type, date and time. Assign the date to a collection area if desired and add a note or reminder."
  ],
  "rules_add": [
    "Lege Suchbegriff, Kalenderfeld und passende Abfallart für eine neue Zuordnung fest.",
    "Set the search term, calendar field and matching waste type for a new mapping."
  ],
  "analysis_revoke": [
    "Widerrufe freiwillige URL-Analysefreigaben. Ausstehende Übermittlungen werden abgebrochen; bereits übermittelte URLs bleiben beim Empfänger gespeichert.",
    "Revoke voluntary URL analysis permissions. Pending submissions are cancelled; previously submitted URLs remain with the recipient."
  ],
  "source_preview": [
    "Wähle den zentralen Abfuhrkalender, einen Bereich oder eine Quelle und den Zeitraum zur Kontrolle.",
    "Choose the central waste collection calendar, an area or source and a period to review collection dates."
  ],
  "warning_area": [
    "Wähle globale Einstellungen oder einen einzelnen Abfuhrbereich für die Überwachung.",
    "Choose global settings or an individual collection area for monitoring."
  ],
  "local_file_popup": [
    "Öffne einen Ordner oder gehe mit dem oberen Symbol eine Ebene zurück. Wähle eine ICS-Datei und übernimm sie. Abbrechen lässt den bisherigen Pfad unverändert.",
    "Open a folder or go up one level using the top icon. Select and accept an ICS file. Cancelling leaves the previous path unchanged."
  ],
  "local_calendar_popup": [
    "Wähle einen beschreibbaren Zielkalender und die gewünschten gefundenen Kalender. Nur fehlende Termine werden hinzugefügt; vorhandene bleiben unverändert.",
    "Choose a writable target and the discovered calendars to import. Only missing events are added; existing events are unchanged."
  ],
  "source_calendar": [
    "Wähle einen vorhandenen Home-Assistant-Kalender mit Abfuhrterminen. Die ursprünglichen Termine bleiben im Kalender. Ist der Kalender vorübergehend nicht erreichbar, folgen höchstens drei Wiederholungen nach 30, 60 und 120 Sekunden. Danach erfolgt ein erneuter Abruf erst bei einer relevanten Änderung oder zur stündlichen Sicherheitsprüfung. Prüfe bei einer Warnung die Kalenderentität in Home Assistant.",
    "Choose an existing Home Assistant calendar containing collection dates. Original events stay in that calendar. If the calendar becomes unavailable, up to three retries follow after 30, 60 and 120 seconds. After that, the next read takes place on a relevant change or during the hourly safety check. If a warning appears, check the calendar entity in Home Assistant."
  ],
  "source_file": [
    "Gib einen lokalen ICS-Dateipfad an, wähle ihn über das Ordnersymbol oder lade eine Datei hoch. Die optionale Löschung betrifft nur eine geeignete lokale Datei nach erfolgreichem Import.",
    "Enter a local ICS path, choose it with the folder icon, or upload a file. Optional deletion applies only to a suitable local file after successful import."
  ],
  "source_url": [
    "Wähle einen Favoriten oder gib eine Kalenderadresse ein und prüfe sie. Die freiwillige URL-Freigabe ist unabhängig vom Import. Ist ein geeigneter lokaler Zielkalender vorhanden, kannst Du auch dorthin importieren.",
    "Choose a favourite or enter a calendar URL and check it. Voluntary URL sharing is independent of importing. If a suitable local target calendar exists, you can import into it too."
  ],
  "reminder_add": [
    "Erstelle eine Erinnerung für ausgewählte Abfallarten oder Bereiche. Lege Vorlauf, Uhrzeit und Benachrichtigungsziele fest.",
    "Create a reminder for selected waste types or areas. Set lead time, time of day and notification targets."
  ],
  "manual_add": [
    "Wähle Abfallart, Datum und Uhrzeit. Ordne den Termin bei Bedarf einem Abfuhrbereich zu und ergänze Notiz oder Erinnerung.",
    "Choose waste type, date and time. Assign the date to a collection area if desired and add a note or reminder."
  ]
};
const helpTitles = {
  "data_sources": [
    "Datenquellen verwalten",
    "Manage data sources"
  ],
  "source_delete": [
    "Datenquelle löschen",
    "Delete data source"
  ],
  "source_delete_confirm": [
    "Datenquelle löschen",
    "Delete data source"
  ],
  "source_delete_empty": [
    "Datenquelle löschen",
    "Delete data source"
  ],
  "backups": [
    "Datensicherung",
    "Backup"
  ],
  "backup_delete": [
    "Datensicherung löschen",
    "Delete backup"
  ],
  "backup_delete_confirm": [
    "Löschen bestätigen",
    "Confirm deletion"
  ],
  "cards_reset": ["Karteneinstellungen zurücksetzen","Reset card settings"],
  "source_manage": ["Datenquelle auswählen","Select data source"],
  "source_rename": ["Datenquelle umbenennen","Rename data source"],
  "source": [
    "Kalender und Datenquellen",
    "Calendar and data sources"
  ],
  "location": [
    "Datenquelle auswählen",
    "Select source"
  ],
  "no_calendar": [
    "Kein lokaler Kalender vorhanden",
    "No local calendar"
  ],
  "import_error": [
    "Import nicht möglich",
    "Import failed"
  ],
  "member": [
    "Kalender auswählen",
    "Select calendar"
  ],
  "mapping": [
    "Abfallarten zuordnen",
    "Map waste types"
  ],
  "preview": [
    "Importvorschau",
    "Import preview"
  ],
  "location_file": [
    "Lokale Kalenderdatei importieren",
    "Import local calendar file"
  ],
  "location_calendar": [
    "Lokalen Kalender auswählen",
    "Configure local calendar"
  ],
  "location_url": [
    "URL-Kalender importieren",
    "Import URL calendar"
  ],
  "favorite_import_name": [
    "Neuen Favoriten hinzufügen",
    "Add new favourite"
  ],
  "init": [
    "AbfuhrInfoLokal - Konfiguration",
    "AbfuhrInfoLokal - Configuration"
  ],
  "types": [
    "Abfallarten",
    "Waste types"
  ],
  "type_detail": [
    "Abfallart bearbeiten",
    "Edit waste type"
  ],
  "rules": [
    "Zuordnung bearbeiten",
    "Edit assignment"
  ],
  "times": [
    "Abfuhrzeit",
    "Collection time"
  ],
  "reminders": [
    "Kalenderüberwachung und Erinnerungen",
    "Calendar monitoring and reminders"
  ],
  "history": [
    "Datenverwaltung",
    "Data management"
  ],
  "about": [
    "Über",
    "About"
  ],
  "waste_menu": [
    "Abfallarten",
    "Waste types"
  ],
  "images": [
    "Bilderkatalog",
    "Image catalog"
  ],
  "image_detail": [
    "Bild auswählen",
    "Select image"
  ],
  "dashboard": [
    "Karten – Einstellungen",
    "Cards – settings"
  ],
  "image_upload": [
    "Eigenes Bild hochladen",
    "Upload your own image"
  ],
  "image_confirm": [
    "Bildvorschau",
    "Image preview"
  ],
  "rule_remove": [
    "Zuordnung löschen",
    "Delete assignment"
  ],
  "rule_confirm": [
    "Zuordnung löschen",
    "Delete assignment"
  ],
  "mapping_reset": [
    "Zuordnungen zurücksetzen",
    "Reset mappings"
  ],
  "empty_list": [
    "Keine Einträge vorhanden",
    "No entries available"
  ],
  "warning": [
    "Kalenderüberwachung",
    "Calendar monitoring"
  ],
  "warning_target": [
    "Benachrichtigungsziel",
    "Notification target"
  ],
  "reminder_edit": [
    "Erinnerungen anzeigen und bearbeiten",
    "View and edit reminders"
  ],
  "reminder_detail": [
    "Erinnerung bearbeiten",
    "Edit reminder"
  ],
  "reminder_target": [
    "Benachrichtigungsziel",
    "Notification target"
  ],
  "reminder_delete": [
    "Erinnerungen löschen",
    "Delete reminders"
  ],
  "reminder_delete_confirm": [
    "Erinnerung löschen",
    "Delete reminder"
  ],
  "history_settings": [
    "Abholhistorie",
    "Collection history"
  ],
  "backup_create": [
    "Datensicherung erstellen",
    "Create backup"
  ],
  "backup_done": [
    "Datensicherung erstellt",
    "Backup created"
  ],
  "backup_restore": [
    "Datensicherung wiederherstellen",
    "Restore backup"
  ],
  "calendar_delete": [
    "Kalenderdaten löschen",
    "Delete calendar data"
  ],
  "calendar_readonly": [
    "Lokaler Kalender",
    "Local calendar"
  ],
  "history_delete": [
    "Abholhistorie löschen",
    "Delete collection history"
  ],
  "dashboard_minimal": [
    "Minimalansicht",
    "Minimal view"
  ],
  "dashboard_compact": [
    "Kompaktübersicht",
    "Compact overview"
  ],
  "dashboard_preview": [
    "Abfuhrvorschau",
    "Collection preview"
  ],
  "rules_menu": [
    "Abfallarten zuordnen",
    "Assign waste types"
  ],
  "source_menu": [
    "Kalender und Datenquellen",
    "Calendar and data sources"
  ],
  "source_active": [
    "Abfuhrbereiche verwalten",
    "Manage collection areas"
  ],
  "reminder_new": [
    "Neue Erinnerung hinzufügen",
    "Add new reminder"
  ],
  "reminder_target_new": [
    "Benachrichtigungsziel",
    "Notification target"
  ],
  "image_assign": [
    "Bild einer Abfallart zuordnen",
    "Assign an image to a waste type"
  ],
  "image_delete": [
    "Eigene Bilder löschen",
    "Delete custom images"
  ],
  "image_delete_confirm": [
    "Bild löschen",
    "Delete image"
  ],
  "history_config": [
    "Abholhistorie – Einstellungen",
    "Collection history – settings"
  ],
  "history_filter": [
    "Abholhistorie filtern",
    "Filter collection history"
  ],
  "history_view": [
    "Abholhistorie",
    "Collection history"
  ],
  "replacement_select": [
    "Ausgefallene Abholung auswählen",
    "Select missed collection"
  ],
  "replacement_detail": [
    "Ersatztermin festlegen",
    "Set replacement date"
  ],
  "missed_close": [
    "Ausgefallene Abholung abschließen",
    "Close missed collection"
  ],
  "missed_close_confirm": [
    "Abholung abschließen",
    "Close collection"
  ],
  "dashboard_view": [
    "Zentrale Karteneinstellungen",
    "Central card settings"
  ],
  "favorites": [
    "Favoriten verwalten",
    "Manage favourites"
  ],
  "favorite_add": [
    "Neuen Favoriten hinzufügen",
    "Add new favourite"
  ],
  "favorite_detail": [
    "Favoriten bearbeiten",
    "Edit favourite"
  ],
  "favorite_edit": [
    "Favoriten bearbeiten",
    "Edit favourite"
  ],
  "favorite_delete": [
    "Favoriten löschen",
    "Delete favourites"
  ],
  "favorite_delete_confirm": [
    "Favoriten löschen",
    "Delete favourites"
  ],
  "auto_update": [
    "Automatische URL-Kalenderaktualisierung",
    "Automatic URL calendar update"
  ],
  "types_reset": [
    "Abfallarten zurücksetzen",
    "Reset waste types"
  ],
  "types_reset_confirm": [
    "Abfallarten zurücksetzen",
    "Reset waste types"
  ],
  "reminder_delete_empty": [
    "Erinnerungen löschen",
    "Delete reminders"
  ],
  "reminder_edit_empty": [
    "Erinnerungen anzeigen und bearbeiten",
    "View and edit reminders"
  ],
  "source_switch": [
    "Automatischer Datenquellenwechsel",
    "Automatic source switch"
  ],
  "status_icons": [
    "Statussymbole",
    "Status icons"
  ],
  "full_reset": [
    "AbfuhrInfoLokal vollständig zurücksetzen",
    "Reset AbfuhrInfoLokal completely"
  ],
  "image_catalog": [
    "Bilderkatalog",
    "Image catalog"
  ],
  "image_library_upload": [
    "Eigenes Bild hochladen",
    "Upload your own image"
  ],
  "rules_group": [
    "Zuordnungen bearbeiten",
    "Edit assignments"
  ],
  "rules_unmapped": [
    "Nicht zugeordnete Abfallarten",
    "Unassigned waste types"
  ],
  "assignment_delete": [
    "Zuordnung löschen",
    "Delete assignment"
  ],
  "manual_menu": [
    "Zusätzliche Abholtermine",
    "Additional collections"
  ],
  "manual_manage": [
    "Zusätzliche Abholtermine verwalten",
    "Manage additional collections"
  ],
  "manual_delete": [
    "Abholtermin löschen",
    "Delete collection"
  ],
  "manual_detail": [
    "Zusätzlicher Abholtermin",
    "Additional collection"
  ],
  "rules_add": [
    "Zuordnung hinzufügen",
    "Add assignment"
  ],
  "analysis_revoke": [
    "URL-Analyse-Freigaben widerrufen",
    "Revoke URL analysis consent"
  ],
  "source_preview": [
    "Abfuhrtermine anzeigen",
    "View collection dates"
  ],
  "warning_area": [
    "Datenquellenbereich auswählen",
    "Select data source area"
  ],
  "local_file_popup": [
    "Lokale Kalenderdatei auswählen",
    "Select local calendar file"
  ],
  "local_calendar_popup": [
    "In lokalen Kalender importieren",
    "Import into local calendar"
  ]
};
const helpMenus = {
  "init": {
    "source_menu": [
      "Kalender und Datenquellen",
      "Calendar and data sources"
    ],
    "waste_menu": [
      "Abfallarten",
      "Waste types"
    ],
    "manual_menu": [
      "Zusätzliche Abholtermine",
      "Additional collections"
    ],
    "times": [
      "Abfuhrzeit",
      "Collection time"
    ],
    "reminders": [
      "Kalenderüberwachung und Erinnerungen",
      "Calendar monitoring and reminders"
    ],
    "dashboard": [
      "Karten – Einstellungen",
      "Cards – settings"
    ],
    "images": [
      "Bilderkatalog",
      "Image catalog"
    ],
    "history": [
      "Datenverwaltung",
      "Data management"
    ],
    "about": [
      "Über",
      "About"
    ]
  },
  "reminders": {
    "warning": [
      "Kalenderüberwachung",
      "Calendar monitoring"
    ],
    "reminder_edit": [
      "Erinnerungen anzeigen und bearbeiten",
      "View and edit reminders"
    ],
    "reminder_add": [
      "Neue Erinnerung hinzufügen",
      "Add new reminder"
    ],
    "reminder_delete": [
      "Erinnerungen löschen",
      "Delete reminders"
    ]
  },
  "history": {
    "backups": [
      "Datensicherung",
      "Backup"
    ],
    "history_settings": [
      "Abholhistorie",
      "Collection history"
    ],
    "types_reset": [
      "Abfallarten zurücksetzen",
      "Reset waste types"
    ],
    "full_reset": [
      "AbfuhrInfoLokal vollständig zurücksetzen",
      "Reset AbfuhrInfoLokal completely"
    ],
    "cards_reset": [
      "Karteneinstellungen zurücksetzen",
      "Reset card settings"
    ]
  },
  "waste_menu": {
    "types": [
      "Abfallart bearbeiten",
      "Edit waste types"
    ],
    "rules_menu": [
      "Abfallarten zuordnen",
      "Assign waste types"
    ]
  },
  "images": {
    "image_assign": [
      "Bild einer Abfallart zuordnen",
      "Assign an image to a waste type"
    ],
    "image_library_upload": [
      "Eigenes Bild hinzufügen",
      "Add own image"
    ],
    "image_delete": [
      "Eigene Bilder löschen",
      "Delete custom images"
    ],
    "image_catalog": [
      "Bilderkatalog ansehen",
      "Browse image catalog"
    ]
  },
  "dashboard": {
    "dashboard_view": [
      "Zentrale Karteneinstellungen",
      "Central card settings"
    ],
    "status_icons": [
      "Statussymbole",
      "Status icons"
    ],
    "dashboard_minimal": [
      "Minimalansicht",
      "Minimal view"
    ],
    "dashboard_compact": [
      "Kompaktübersicht",
      "Compact overview"
    ],
    "dashboard_preview": [
      "Abfuhrvorschau",
      "Collection preview"
    ]
  },
  "history_settings": {
    "history_filter": [
      "Abholhistorie anzeigen",
      "View collection history"
    ],
    "history_config": [
      "Aufbewahrung konfigurieren",
      "Configure retention"
    ],
    "replacement_select": [
      "Ersatztermin festlegen",
      "Set replacement date"
    ],
    "history_delete": [
      "Abholhistorie löschen",
      "Delete collection history"
    ]
  },
  "source_menu": {
    "source_calendar": [
      "Lokalen Kalender auswählen",
      "Configure local calendar"
    ],
    "source_file": [
      "Lokale Kalenderdatei importieren",
      "Import local calendar file"
    ],
    "source_url": [
      "URL-Kalender importieren",
      "Import URL calendar"
    ],
    "source_active": [
      "Abfuhrbereiche verwalten",
      "Manage collection areas"
    ],
    "source_preview": [
      "Abfuhrtermine anzeigen",
      "View collection dates"
    ],
    "favorites": [
      "Favoriten verwalten",
      "Manage favourites"
    ],
    "analysis_revoke": [
      "URL-Analyse-Freigaben widerrufen",
      "Revoke URL analysis consent"
    ],
    "auto_update": [
      "Automatische URL-Kalenderaktualisierung",
      "Automatic URL calendar update"
    ],
    "data_sources": [
      "Datenquellen verwalten",
      "Manage data sources"
    ]
  },
  "favorites": {
    "favorite_add": [
      "Neuen Favoriten hinzufügen",
      "Add new favourite"
    ],
    "favorite_edit": [
      "Favoriten bearbeiten",
      "Edit favourite"
    ],
    "favorite_delete": [
      "Favoriten löschen",
      "Delete favourites"
    ]
  },
  "manual_menu": {
    "manual_add": [
      "Abholtermin hinzufügen",
      "Add collection"
    ],
    "manual_manage": [
      "Zusätzliche Abholtermine verwalten",
      "Manage additional collections"
    ]
  },
  "backups": {
    "backup_create": [
      "Datensicherung erstellen",
      "Create backup"
    ],
    "backup_restore": [
      "Datensicherung wiederherstellen",
      "Restore backup"
    ],
    "backup_delete": [
      "Datensicherung löschen",
      "Delete backup"
    ]
  },
  "data_sources": {
    "source_manage": [
      "Datenquellen umbenennen",
      "Rename data sources"
    ],
    "source_delete": [
      "Datenquelle löschen",
      "Delete data source"
    ]
  }
};
export const HELP_URL = 'https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal';
export function helpPages(step, english=false) {
  const i=english?1:0, id=step?.step_id;
  if(!helpText[id])return [];
  const visible=(step.menu_options||[]).filter(k=>Object.hasOwn(helpText,k));
  if(id==='preview' && !step.data_schema?.some?.(f=>f.name==='import_area')){
    const text=english?'Review the dates and waste types. Confirm to import the calendar.':'Prüfe die Termine und Abfallarten. Bestätige anschließend den Import.';
    return [{title:helpTitles[id][i],items:[['',text]]}];
  }
  if(!visible.length)return [{title:helpTitles[id]?.[i]||'',items:[['',helpText[id][i]]]}];
  const groups=id==='source_menu' ? [
    [['Kalender importieren','Import calendars'],['source_calendar','source_file','source_url']],
    [['Automatische Aktualisierung','Automatic updates'],['auto_update','analysis_revoke']],
    [['Datenquellen und Abfuhrbereiche','Data sources and collection areas'],['data_sources','source_active','source_preview','favorites']]
  ] : Array.from({length:Math.ceil(visible.length/3)},(_,n)=>[[helpTitles[id]?.[0],helpTitles[id]?.[1]],visible.slice(n*3,n*3+3)]);
  return groups.map(([title,keys])=>({title:title[i],items:keys.filter(k=>visible.includes(k)&&helpText[k]).map(k=>[helpMenus[id]?.[k]?.[i]||helpTitles[k]?.[i]||'',helpText[k][i]])})).filter(p=>p.items.length);
}
export function contextHelpPopup(parent, step, english=false, trigger) {
  const pages=helpPages(step,english);if(!pages.length)return ()=>{};
  const doc=parent.ownerDocument, modal=doc.createElement('dialog'),tr=(d,e)=>english?e:d;
  if(typeof modal.showModal!=='function')return ()=>{};
  let page=0,closed=false;const old=parent.inert;
  modal.dataset.ailHelpPopup='1';modal.setAttribute('aria-label',helpTitles[step.step_id]?.[english?1:0]||tr('Hilfe','Help'));
  const theme=doc.defaultView.getComputedStyle(parent);
  for(const name of ['--primary-color','--primary-text-color','--secondary-text-color','--card-background-color','--divider-color','--text-primary-color']){const value=theme.getPropertyValue(name);if(value)modal.style.setProperty(name,value);}
  modal.style.cssText+=';box-sizing:border-box;width:min(620px,calc(100vw - 32px));max-width:calc(100vw - 32px);max-height:calc(100dvh - 32px);border:0;border-radius:20px;padding:24px;color:var(--primary-text-color,#202124);background:var(--card-background-color,#fff);font:inherit;box-shadow:0 12px 35px #0005;';
  const style=doc.createElement('style');style.textContent='dialog[data-ail-help-popup]::backdrop{background:#0006} dialog[data-ail-help-popup] button:disabled{opacity:.35;cursor:default}';modal.append(style);
  const header=doc.createElement('header');header.style.cssText='display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid var(--divider-color,#ddd);padding-bottom:12px';
  const title=doc.createElement('strong');title.textContent=helpTitles[step.step_id]?.[english?1:0]||tr('Hilfe','Help');title.style.cssText='font-size:20px;flex:1;min-width:120px';header.append(title);
  const nav=doc.createElement('div');nav.style.cssText='display:flex;align-items:center;gap:4px;margin-inline-start:auto';
  const arrow=(text,label)=>{const b=doc.createElement('button');b.type='button';b.textContent=text;b.setAttribute('aria-label',label);b.style.cssText='font:inherit;font-size:26px;min-width:44px;min-height:44px;border:0;background:none;color:var(--primary-text-color);cursor:pointer';return b;};
  const prev=arrow('‹',tr('Vorherige Seite','Previous page')),next=arrow('›',tr('Nächste Seite','Next page')),counter=doc.createElement('span');counter.setAttribute('aria-live','polite');nav.append(prev,counter,next);if(pages.length>1)header.append(nav);
  const content=doc.createElement('section');content.style.cssText='overflow:auto;line-height:1.55;min-height:120px;max-height:min(50dvh,460px);padding:12px 0';if(pages.length>1)content.style.height='min(48dvh,330px)';
  const footer=doc.createElement('footer');footer.style.cssText='display:flex;justify-content:flex-end;margin-top:12px';const closeButton=actionButton(doc,tr('Schließen','Close'),'help-close');footer.append(closeButton);modal.append(header,content,footer);
  function draw(){content.replaceChildren();if(pages.length>1){const h=doc.createElement('h3');h.textContent=pages[page].title;h.style.cssText='font-size:17px;margin:0 0 12px;color:var(--primary-color,#039bc1)';content.append(h);}for(const [heading,body] of pages[page].items){if(heading){const h=doc.createElement('strong');h.textContent=heading;content.append(h);}const p=doc.createElement('p');p.textContent=body;p.style.margin='4px 0 14px';content.append(p);}counter.textContent=`${page+1} / ${pages.length}`;prev.disabled=page===0;next.disabled=page===pages.length-1;content.scrollTop=0;}
  function close(){if(closed)return;closed=true;observer.disconnect();if(modal.open)modal.close();modal.remove();parent.inert=old;if(parent.isConnected)trigger?.focus?.({preventScroll:true});}
  prev.addEventListener('click',()=>{if(page>0){page--;draw();}});next.addEventListener('click',()=>{if(page<pages.length-1){page++;draw();}});closeButton.addEventListener('click',close);modal.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();close();});modal.addEventListener('close',close);
  const observer=new MutationObserver(()=>{if(!parent.isConnected)close();});doc.body.append(modal);try{modal.showModal();parent.inert=true;}catch{modal.remove();return ()=>{};}observer.observe(doc.body,{childList:true,subtree:true});draw();closeButton.focus({preventScroll:true});return close;
}
function decorateHelp(dialog,state,host,step){
  const native=host.querySelector('a.help[slot="headerActionItems"],a.help');
  if(state.helpAnchor===native&&state.helpStep===step&&state.helpButton?.isConnected)return;
  state.helpCleanup?.();state.helpStep=step;state.helpAnchor=native;
  const english=String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en'),doc=dialog.ownerDocument;
  const main=step.type==='menu'&&step.step_id==='init';if(!main&&!helpPages(step,english).length)return;
  const oldDisplay=native?.style.display;const button=doc.createElement(main?'a':'button');button.slot='headerActionItems';button.dataset.ailContextHelp='1';button.setAttribute('aria-label',english?'Help':'Hilfe');button.title=english?'Help':'Hilfe';button.style.cssText='display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;border:0;background:none;color:var(--secondary-text-color,#666);cursor:pointer;text-decoration:none;';
  const icon=doc.createElement('ha-icon');icon.setAttribute('icon','mdi:help-circle-outline');icon.icon='mdi:help-circle-outline';button.append(icon);
  let close=()=>{};if(main){button.href=HELP_URL;button.target='_blank';button.rel='noopener noreferrer';}else{button.type='button';button.addEventListener('click',()=>{close();close=contextHelpPopup(dialog,step,english,button);});}
  if(native)native.style.display='none';host.append(button);state.helpButton=button;
  state.helpCleanup=()=>{close();button.remove();if(native)native.style.display=oldDisplay;state.helpButton=undefined;state.helpAnchor=undefined;state.helpStep=undefined;state.helpCleanup=undefined;};
}
function popupHelp(parent,header,id,english){const b=parent.ownerDocument.createElement('button');b.type='button';b.textContent='?';b.setAttribute('aria-label',english?'Help':'Hilfe');b.style.cssText='margin-inline-start:auto;font:inherit;font-weight:bold;font-size:22px;border:0;background:none;color:var(--secondary-text-color);min-width:44px;min-height:44px;cursor:pointer';header.append(b);let close=()=>{};b.addEventListener('click',()=>{close();close=contextHelpPopup(parent,{step_id:id},english,b);});return ()=>close();}
// END CONTEXT HELP

function restoreNative(state) {
  state.helpCleanup?.();
  state.restoreSelection=undefined;state.radioCleanup?.();state.radioCleanup=undefined;
  state.extras?.cleanup();state.extras=undefined;
  clearTimeout(state.appearanceTimer);state.appearanceTimer=undefined;state.appearanceRetries=0;
  state.appearance?.cleanup();state.appearance=undefined;state.appearanceDraft=undefined;state.appearanceFailed=false;
  state.buttonCleanup?.();state.buttonCleanup=undefined;
  state.statusCleanup?.(); state.statusCleanup=undefined; state.status=undefined;
  for(const style of state.overflowStyles || []) style.remove(); state.overflowStyles=[];
  state.custom?.remove();
  if (state.native) state.native.style.display = state.nativeDisplay;
  state.custom=state.native=state.step=undefined;
}
function decorateMenuSections(root,state) {
  const menuRoot = root.querySelector('step-flow-menu')?.shadowRoot;
  const items = Array.from(menuRoot?.querySelectorAll('ha-list-item,mwc-list-item,ha-md-list-item,ha-button,button,ha-menu-item,md-menu-item,ha-card,ha-md-button,ha-text-button') || []);
  if(state.step?.step_id==='dashboard'&&items.length>=5&&!menuRoot.querySelector('[data-ail-section]')){const english=String(root.host?.hass?.locale?.language||'de').startsWith('en');const section=menuRoot.ownerDocument.createElement('div');section.dataset.ailSection='1';section.textContent=english?'Card types':'Kartentypen';section.style.cssText='border-top:1px solid var(--divider-color);padding:12px 16px 4px;color:var(--secondary-text-color);font-weight:600';items[1].before(section);const line=menuRoot.ownerDocument.createElement('div');line.dataset.ailSection='1';line.style.cssText='border-top:1px solid var(--divider-color);margin:8px 0';items[4].before(line);}
}
function syncNativeButtons(dialog,state,form,nativePrimary){
  const b=state.custom?.querySelector('[data-ail-action=primary]');if(!b)return;
  if(state.inFlight||dialog._loading||dialog._formStepLoading||form?._loading||nativePrimary?.loading){b.disabled=true;return;}
  if(GATED_STEPS.has(state.step?.step_id)||DIRTY_STEPS.has(state.step?.step_id)){if(state.extras)state.extras.sync();else{b.disabled=true;b.style.background='#aaa';}return;}
  if(state.extras?.addressPayload||state.appearance||['favorite_delete','image_delete','reminder_delete','rule_remove','source_delete','full_reset'].includes(state.step?.step_id))return;
  b.disabled=!!(nativePrimary?.disabled||nativePrimary?.hasAttribute('disabled')||nativePrimary?.getAttribute('aria-disabled')==='true');
  b.style.background=b.disabled?'#808080':'var(--primary-color,#039bc1)';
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
  if(state.step===step && state.custom?.isConnected && state.native===native) {decorateHelp(dialog,state,host,step);decorateMenuSections(root,state);decorateStatus(dialog,state,root,step);decorateOverflow(dialog,state);decorateAppearance(dialog,state,root,step);decorateExtras(dialog,state,root,step);syncNativeButtons(dialog,state,form,nativePrimary);return;}
  restoreNative(state); state.step=step;decorateHelp(dialog,state,host,step);
  const doc=dialog.ownerDocument;
  const footer=doc.createElement('div');footer.slot='footer';footer.dataset.ailFooter='1';
  footer.style.cssText='display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:center;gap:8px;padding:12px 20px;box-sizing:border-box;width:100%;';
  const buttonStyles=doc.createElement('style');buttonStyles.textContent='[data-ail-action]:disabled{background:#808080!important;color:white!important;cursor:default!important;opacity:.65} [data-ail-action=primary]:not(:disabled){background:var(--primary-color,#039bc1)} @keyframes ail-confirm-pulse{0%,100%{box-shadow:0 0 0 0 #d32f2f55}50%{box-shadow:0 0 0 5px #d32f2f22}} @media(prefers-reduced-motion:reduce){[data-ail-action=primary]{animation:none!important}}';footer.append(buttonStyles);const error=doc.createElement('span');error.setAttribute('role','alert');error.style.cssText='color:var(--error-color,#c62828);flex:1 0 100%;text-align:right;';error.hidden=true;footer.append(error);
  const busy=()=>state.inFlight || dialog._loading || dialog._formStepLoading || form?._loading || nativePrimary?.loading;
  const add=(token,kind,handler)=>{const button=actionButton(doc,t[token],kind);button.addEventListener('click',()=>{if(!busy())handler();});footer.append(button);};
  const navigate=async command=>{
    state.inFlight=true;error.hidden=true;
    for(const button of footer.querySelectorAll('button'))button.disabled=true;
    try {
      const draft=form?.shadowRoot?.querySelector('ha-form')?.data || form?._stepData || {};
      const payload=command==='address'&&state.extras?.addressPayload?state.extras.addressPayload():command==='appearance'?(state.appearance?.draft()||{...form?._stepData,...draft}):navigationPayload(step,command,state.appearance?.draft()||draft);const result=await flowConfig.handleFlowStep(dialog.hass,step.flow_id,payload);
      if(dialog.isConnected && dialog._step===step)dialog.dispatchEvent(new CustomEvent('flow-update',{detail:{step:result},bubbles:true,composed:true}));
    } catch {error.textContent=t.error;error.hidden=false;}
    finally{state.inFlight=false;for(const button of footer.querySelectorAll('button'))button.disabled=false;state.appearance?.sync();state.extras?.sync();}
  };
  if(policy.cancel)add('cancel','cancel',()=>policy.back?navigate('cancel'):dialog.closeDialog());
  if(policy.close)add('close','close',()=>dialog.closeDialog());
  if(policy.back)add('back','back',()=>navigate('back'));
  if(policy.primary)add(policy.primary,'primary',()=>{if(DIRTY_STEPS.has(step.step_id)&&JSON.stringify({...form?._stepData,...form?.shadowRoot?.querySelector('ha-form')?.data})===state.initialSettings?.value)return;if(GATED_STEPS.has(step.step_id)&&!confirmationReady(step.step_id,{...form?._stepData,...form?.shadowRoot?.querySelector('ha-form')?.data},CONFIRMATIONS[step.step_id]?.[String(dialog.hass?.locale?.language||dialog.hass?.language||'de').startsWith('en')?1:0]))return;if(state.extras?.addressPayload){navigate('address');return;}if(step.step_id==='dashboard_view'&&state.appearance&&typeof flowConfig?.handleFlowStep==='function'){navigate('appearance');return;}state.extras?.beforeSubmit?.();queueMicrotask(()=>nativePrimary?nativePrimary.click():form.submit());});
  state.native=native;state.nativeDisplay=native?.style.display || '';
  if(native)native.style.display='none';
  if(step?.step_id==='cards_reset')footer.style.marginTop='40px';state.custom=footer;host.append(footer);const syncButtons=()=>queueMicrotask(()=>syncNativeButtons(dialog,state,form,nativePrimary));const buttonObserver=new MutationObserver(syncButtons);if(nativePrimary)buttonObserver.observe(nativePrimary,{attributes:true,attributeFilter:['disabled','aria-disabled','loading']});form?.addEventListener('value-changed',syncButtons);state.buttonCleanup=()=>{buttonObserver.disconnect();form?.removeEventListener('value-changed',syncButtons);};decorateMenuSections(root,state);decorateStatus(dialog,state,root,step);decorateOverflow(dialog,state);decorateAppearance(dialog,state,root,step);decorateExtras(dialog,state,root,step);syncButtons();
}
export function watchFlowDialog(dialog) {
  if(dialog.localName !== 'dialog-data-entry-flow' || states.has(dialog) || !dialog.shadowRoot)return;
  const state={scheduled:false,inFlight:false};states.set(dialog,state);
  const lifecycle=new AbortController();let nestedRoot;
  const schedule=()=>{if(state.scheduled)return;state.scheduled=true;requestAnimationFrame(()=>{state.scheduled=false;if(dialog.isConnected && !lifecycle.signal.aborted){observeStep();decorate(dialog,state);}});};
  const nested=new MutationObserver(schedule);const fieldObserver=new MutationObserver(schedule);let fieldRoot;
  const observeStep=()=>{const root=dialog.shadowRoot?.querySelector('step-flow-form,step-flow-menu')?.shadowRoot;if(root!==nestedRoot){nested.disconnect();nestedRoot=root;if(root)nested.observe(root,{childList:true,subtree:true});}const nextField=root?.querySelector('ha-form')?.shadowRoot;if(nextField!==fieldRoot){fieldObserver.disconnect();fieldRoot=nextField;if(fieldRoot)fieldObserver.observe(fieldRoot,{childList:true,subtree:true});}};
  const observer=new MutationObserver(schedule);observer.observe(dialog.shadowRoot,{childList:true,subtree:true});
  dialog.addEventListener('flow-update',schedule,{signal:lifecycle.signal});
  dialog.addEventListener('keydown',event=>{
    if(event.key!=='Escape' || event.repeat || !state.custom?.isConnected || event.composedPath().some(node=>node?.matches?.('[aria-expanded="true"],ha-select[open],mwc-select[open],[role="listbox"],ha-combo-box[opened]')))return;
    const action=state.custom.querySelector('[data-ail-action="cancel"]') || state.custom.querySelector('[data-ail-action="close"]') || state.custom.querySelector('[data-ail-action="back"]');
    if(action){event.preventDefault();event.stopImmediatePropagation();if(!state.inFlight && !action.disabled)action.click();}
  },{capture:true,signal:lifecycle.signal});
  dialog.addEventListener('dialog-closed',()=>{observer.disconnect();nested.disconnect();fieldObserver.disconnect();lifecycle.abort();restoreNative(state);states.delete(dialog);},{once:true,signal:lifecycle.signal});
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
if(typeof window !== 'undefined'){window.__ailFlowCleanup?.();window.__ailFlowCleanup=installFlowDiscovery(window);}
