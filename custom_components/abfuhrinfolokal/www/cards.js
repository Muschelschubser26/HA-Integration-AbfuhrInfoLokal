/* All three dashboard cards use one backend model, never calculate dates independently. */
const de={today:'Heute',tomorrow:'Morgen',minimal:'Minimalansicht',compact:'Kompaktübersicht',preview:'Abfuhrvorschau',next:'Nächste Abholung:',none:'Kein Termin bekannt',offline:'Datenquelle nicht verfügbar',setup:'AbfuhrInfoLokal einrichten',days:'Vorschau (Tage)',title:'Titel',entity:'Übersichtsentität',confirm:'Abholung bestätigen',missed:'Abholung ausgefallen',actions:'Schaltflächen anzeigen',show_images:'Tonnenbilder anzeigen',show_date:'Datum anzeigen',highlight:'Nächste Abholung hervorheben',show_unknown:'Abfallarten ohne bekannten Termin anzeigen',sort:'Sortierung',order:'Individuelle Reihenfolge (Abfallarten-IDs)',show_weekday:'Wochentag anzeigen',show_days:'Verbleibende Tage anzeigen',group_month:'Nach Monaten gruppieren',use_global:'Zentrale Karteneinstellungen verwenden',date_format:'Abfuhrdatum anzeigen',size:'Darstellungsgröße'};
const en={today:'Today',tomorrow:'Tomorrow',minimal:'Minimal view',compact:'Compact overview',preview:'Collection preview',next:'Next collection:',none:'No known collection',offline:'Data source unavailable',setup:'Set up AbfuhrInfoLokal',days:'Preview (days)',title:'Title',entity:'Overview entity',confirm:'Confirm collection',missed:'Missed collection',actions:'Show buttons',show_images:'Show bin images',show_date:'Show date',highlight:'Highlight next collection',show_unknown:'Show types without date',sort:'Sort order',order:'Custom order (waste type IDs)',show_weekday:'Show weekday',show_days:'Show remaining days',group_month:'Group by month',use_global:'Use central card settings',date_format:'Display collection date',size:'Display size'};
const css=`:host{display:block}ha-card{display:block;--bin-w:30px;--bin-h:36px;--clock:14px;--gap:10px;--py:7px;--px:10px;--min:34px;--font:14px;--sub:13px;--line:19px;padding:var(--px);box-sizing:border-box;font-size:var(--font);line-height:var(--line)}ha-card.small{--bin-w:25px;--bin-h:30px;--clock:12px;--gap:8px;--py:5px;--px:8px;--min:30px;--font:13px;--sub:12px;--line:17px}ha-card.large{--bin-w:44px;--bin-h:50px;--clock:19px;--gap:14px;--py:12px;--px:14px;--min:50px;--font:17px;--sub:15px;--line:23px}ha-card.minimal{padding:0;background:transparent;border:none;box-shadow:none}.minimal .tile{margin:0}.minimal.small{--bin-w:36px;--bin-h:36px;--gap:12px;--py:3px;--px:10px;--font:14px;--sub:12px;--line:16px}.minimal.small .tile{box-sizing:border-box;min-height:56px;border-radius:var(--ha-card-border-radius,12px);border-color:var(--ha-card-border-color,var(--divider-color,#d0d0d0));border-width:var(--ha-card-border-width,1px)}.minimal.small .name{font-weight:500;line-height:16px}.minimal.small .sub{line-height:16px}.image-wrap{position:relative;width:var(--bin-w);height:var(--bin-h);flex:none;display:flex;align-items:center;justify-content:center}.clock{position:absolute;bottom:16%;right:5%;width:var(--clock);height:var(--clock);border-radius:50%;background:var(--card-background-color,#fff);color:var(--primary-text-color);display:flex;align-items:center;justify-content:center}.clock svg{width:100%;height:100%;display:block}.head{font-size:var(--ha-font-size-l,18px);font-weight:600;margin:0 0 10px}.tile{display:flex;align-items:center;gap:var(--gap);border:1px solid var(--divider-color,#d0d0d0);border-radius:12px;padding:var(--py) var(--px);margin:6px 0;min-height:var(--min);background:var(--card-background-color)}.grouped{display:flex;align-items:center;gap:var(--gap);padding:3px 0}.tile:first-child{margin-top:0}.tile:last-child{margin-bottom:0}.icon{width:var(--bin-w);height:var(--bin-h);object-fit:contain;flex:none}.icon-md{width:var(--bin-w);height:var(--bin-w);flex:none}.main{min-width:0;flex:1}.name{font-weight:600;overflow-wrap:anywhere}.sub{color:var(--secondary-text-color);font-size:var(--sub);overflow-wrap:anywhere}.month{margin:12px 0 5px;font-weight:600}.actions{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}button{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:6px;cursor:pointer}button:focus-visible{outline:2px solid var(--primary-color)}.date{font-variant-numeric:tabular-nums}`;
const statusCss=`.source-caption{font-size:10px;line-height:12px;color:var(--secondary-text-color);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;max-width:100%}.image-right>.main .source-caption{width:calc(100% + var(--gap));max-width:calc(100% + var(--gap))}.image-wrap .status-mark{position:absolute;width:var(--clock);height:var(--clock);border-radius:50%;display:grid;place-items:center;color:white;font-size:10px;font-weight:bold;line-height:1;border:1px solid var(--card-background-color,#fff);box-sizing:border-box}.status-mark.warn{top:0;left:0;background:#d32f2f}.status-mark.update{top:0;right:0;background:#d32f2f}.status-mark.update.enabled{background:#429747}.minimal .tile.single{border:0;background:transparent;margin:0;padding:0;min-height:46px;box-sizing:border-box}.minimal .single .image-wrap{height:36px;width:36px}.minimal .single .icon{height:36px;width:36px}.minimal.small .single{min-height:44px}.minimal.small .single .main{line-height:14px}.minimal.small .single .name,.minimal.small .single .sub{line-height:14px}.minimal.large .single{min-height:52px}.minimal.large .single .icon,.minimal.large .single .image-wrap{width:44px;height:50px}.minimal .tile.day-group{border:0}.clock{right:0;bottom:0}`;
// The native sections row height is inherited; keep content-driven expansion and a single border.
const groupedCss=`:host{min-width:0}:host(abfuhrinfolokal-minimal){display:grid;grid-template-rows:minmax(min-content,1fr);align-self:stretch;justify-self:stretch;min-width:0;margin:0;padding:0;box-sizing:border-box}:host(abfuhrinfolokal-minimal[data-ail-grid]){height:100%}ha-card.minimal{margin:0;height:100%;background:var(--ha-card-background,var(--card-background-color));border:var(--ha-card-border-width,1px) solid var(--ha-card-border-color,var(--divider-color,#d0d0d0));border-radius:var(--ha-card-border-radius,12px);padding:4px 10px;box-sizing:border-box;min-height:var(--row-height,56px)}.minimal .day-group{border:0;padding:0;margin:0;background:transparent}.day-group{display:block}.minimal .day-head{display:flex;align-items:baseline;gap:4px 8px;flex-wrap:wrap}.day-label{font-weight:600;color:var(--primary-text-color);line-height:var(--line)}.day-group .grouped{border:0;margin:0;min-height:0;padding:2px 0}.minimal.small .day-group{min-height:46px;border:0;border-radius:0}.minimal.small .grouped{padding:0}.minimal.small .day-label{font-size:12px;line-height:14px}.minimal.small .image-wrap{height:30px}.minimal.small .icon{height:30px}`;
// Only adjacent rows with the same actual date share their time/date footer. Keep user ordering.
const collectionGroupCss=`.day-group.collection-group{border:1px solid var(--divider-color,#d0d0d0);border-radius:12px;padding:var(--py) var(--px);margin:6px 0;background:var(--card-background-color)}.collection-group:first-child{margin-top:0}.collection-group:last-child{margin-bottom:0}.day-group.collection-group>.tile.grouped{border:0;box-shadow:none;background:transparent;padding:2px 0;margin:0;min-height:0}.collection-group:has(>.ail-next-highlight){border-color:var(--primary-color,#039bc1);box-shadow:inset 0 0 0 1px var(--primary-color,#039bc1);background:color-mix(in srgb,var(--primary-color,#039bc1) 7%,var(--card-background-color,transparent))}.day-group>.day-footer,.minimal .day-group>.day-footer{display:block;min-height:0;margin:2px 0 0;padding:0;line-height:var(--line)}.day-footer .day-label{font-weight:400;color:var(--secondary-text-color);font-size:var(--sub);line-height:inherit}.minimal.small .day-footer,.minimal.small .day-footer .day-label,.minimal.small .day-footer .date{line-height:14px}.minimal .day-group .grouped .main,.collection-group .grouped .main{display:flex;flex-direction:column;justify-content:center;gap:0}.day-group .grouped .name,.day-group .grouped .source-caption{margin:0;padding:0}.minimal.small .day-group{min-height:0}`;
// Shared approved layout. R0040: all right-side images use a common column across the card.
const approvedLayoutCss=`
.tile.single-layout,.day-group .grouped{display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:auto;column-gap:var(--gap);row-gap:0;align-items:start;min-width:0}
.single-layout:has(>.image-slot):not(.image-right),.day-group .grouped:has(>.image-slot):not(.image-right){grid-template-columns:auto minmax(0,1fr);column-gap:12px}
.single-layout.image-right:has(>.image-slot),.day-group .grouped.image-right:has(>.image-slot){grid-template-columns:minmax(0,min(var(--ail-text-width,100%),calc(100% - var(--bin-w) - var(--gap) - 12px))) minmax(0,1fr)}
.minimal:not(.large) .single-layout.image-right:has(>.image-slot),.minimal:not(.large) .day-group .grouped.image-right:has(>.image-slot){grid-template-columns:minmax(0,min(var(--ail-text-width,100%),calc(100% - 36px - var(--gap) - 12px))) minmax(0,1fr)}
.single-layout>.main,.day-group .grouped>.main{grid-row:1;min-width:0;width:auto;max-width:100%;order:0;padding-top:var(--ail-name-top,0px);box-sizing:border-box}
.single-layout>.image-slot,.day-group .grouped>.image-slot{grid-row:1;grid-column:1;align-self:stretch;align-items:flex-start;padding-top:var(--ail-ink-top,0px)}
.single-layout:has(>.image-slot):not(.image-right)>.main,.day-group .grouped:has(>.image-slot):not(.image-right)>.main{grid-column:2}
.single-layout.image-right>.image-slot,.day-group .grouped.image-right>.image-slot{grid-column:2;min-width:0}
.single-layout.image-right>.main,.day-group .grouped.image-right>.main{grid-column:1}
/* Compact after-left keeps its existing vertical layout; horizontal positioning is shared below. */
.tile.single-layout.compact-after-left:has(>.image-slot),.day-group .grouped.compact-after-left:has(>.image-slot){column-gap:12px;grid-template-columns:minmax(0,min(var(--ail-text-width,100%),calc(100% - var(--bin-w) - 24px))) minmax(0,1fr)}
.compact-after-left.no-date:has(>.image-slot)>.main{display:flex;flex-direction:column}
.compact-after-left.no-date:has(>.image-slot)>.main>.sub{margin-top:var(--ail-unknown-gap,0px)}
.compact-after-left>.main .source-caption{width:100%;max-width:100%}
.day-group .grouped>.main{justify-content:flex-start}
.single-layout>.single-footer{grid-column:1/-1;grid-row:2;min-width:0;margin-top:4px;line-height:var(--line);order:2}
.compact-after-left.single-layout:has(>.image-slot)>.single-footer{margin-top:3px}
.compact-after-left.single-layout:has(>.image-slot)>.single-footer.source-only{margin-top:0}
.single-layout .date,.day-footer .date{white-space:nowrap;overflow-x:auto;min-width:0;max-width:100%;text-align:left}
.minimal.small .single-footer,.minimal.small .single-footer .date{line-height:14px}
.day-group .grouped>.main .source-caption{width:100%;max-width:100%}
/* One bin left of the three-line text block: existing 12px gap stays unchanged. */
.single-layout.inline-date>.image-slot{position:relative;align-self:start;justify-content:flex-start}
.single-layout.inline-date.measured-inline>.image-slot{width:var(--ail-image-width);height:var(--ail-image-height);padding:0}
.single-layout.inline-date.measured-inline>.image-slot>.image-wrap{position:absolute;left:0;top:var(--ail-image-y);transform-origin:top left;transform:scale(var(--ail-image-scale))}
.single-layout.inline-date>.single-footer.source-only{margin-top:0}

.day-group .grouped,.day-group.collection-group>.tile.grouped,.minimal.small .day-group .grouped{padding:0;margin:0;min-height:0}
.day-group .grouped+.grouped,.day-group.collection-group>.tile.grouped+.grouped,.minimal.small .day-group .grouped+.grouped{border:0;border-radius:0;margin-top:6px;padding-top:0}
.day-group>.day-footer,.minimal .day-group>.day-footer{margin:4px 0 0;padding:0;min-width:0}

/* R0037: one reserved image footprint and one common text column per collection. */
.ail-dated .day-footer{display:block;margin:0;padding:0;line-height:inherit;min-width:0}
.ail-dated .day-footer .day-label{font-weight:400;color:var(--secondary-text-color);font-size:var(--sub);line-height:inherit}
.minimal .ail-dated .grouped .image-wrap,.minimal .ail-dated .grouped .icon{width:36px;height:36px}
.minimal.large .ail-dated .grouped .image-wrap,.minimal.large .ail-dated .grouped .icon{width:44px;height:50px}
.ail-dated .grouped:has(>.image-slot):not(.image-right){grid-template-columns:var(--ail-image-width,var(--bin-w)) minmax(0,1fr)!important;column-gap:12px!important}
.ail-dated.single-layout.image-right:has(>.image-slot),.ail-dated .grouped.image-right:has(>.image-slot){column-gap:12px!important;grid-template-columns:minmax(0,min(var(--ail-group-text,100%),max(0px,calc(100% - var(--ail-image-width,var(--bin-w)) - 12px)))) minmax(0,1fr)!important}
.ail-dated.single-layout>.image-slot,.ail-dated .grouped>.image-slot{position:relative;align-self:start;min-width:0;height:var(--ail-image-height,var(--bin-h));padding:0;width:auto;container-type:normal;display:flex;align-items:flex-start}
.ail-dated.single-layout>.image-slot>.image-wrap,.ail-dated .grouped>.image-slot>.image-wrap{position:absolute;top:var(--ail-image-y,0px);left:0;transform-origin:top left;transform:scale(var(--ail-image-scale,1));margin:0}
.ail-dated.single-layout.after_middle>.image-slot>.image-wrap,.ail-dated .grouped.after_middle>.image-slot>.image-wrap{left:max(0px,calc((100% - var(--ail-image-width,var(--bin-w)))/2))}
.ail-dated.single-layout.after_right>.image-slot>.image-wrap,.ail-dated .grouped.after_right>.image-slot>.image-wrap{left:max(0px,calc(100% - var(--ail-image-width,var(--bin-w))))}
.ail-dated.single-layout>.main,.ail-dated .grouped>.main{padding-top:0}
.ail-dated .grouped>.main .source-caption,.ail-dated.single-layout>.main .source-caption{width:100%;max-width:100%}
/* R0040: the reserved outer left edge, not the visible badge or image ink,
   is the anchor for every row, including different collection groups. */
ha-card .ail-shared-right.image-right:has(>.image-slot):is(.single-layout,.grouped){column-gap:12px!important;grid-template-columns:minmax(0,var(--ail-column-text)) minmax(0,1fr)!important}
ha-card .ail-shared-right.image-right:has(>.image-slot):is(.single-layout,.grouped)>.image-slot>.image-wrap{left:var(--ail-column-offset,0px)!important}
ha-card .ail-shared-right.image-right>.main .source-caption{max-width:100%;width:100%}

`;
const node=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!=null)n.textContent=txt;return n};
const remainingText=(count,english)=>english?`${count} remaining collection${count===1?'':'s'}`:`${count} verbleibende Abholung${count===1?'':'en'}`;
const lang=h=>h?.locale?.language?.startsWith('en')?'en':'de';
const format=(s,l,opts)=>s?new Intl.DateTimeFormat(l,opts).format(new Date(s+'T12:00:00')):'';
const overview=h=>Object.values(h?.states||{}).find(x=>x.attributes?.abfuhrinfolokal===true);
const defaults=(h,mode)=>overview(h)?.attributes?.dashboard?.[mode]||{};
const fallback={minimal:{pulse:false,pulse_when:'today',pulse_speed:'normal',pulse_strength:'soft',pulse_color:'auto',show_images:true,show_actions:false,date_format:'both',size:'standard'},compact:{show_images:true,show_actions:false,highlight:true,show_unknown:true,sort:'date',sort_direction:'asc',date_format:'both',size:'standard'},preview:{show_actions:false,show_images:true,show_days:true,group_month:false,days:30,date_format:'both',size:'standard'}};
function normalize(mode,source={}){const o={...source};if(o.date_format==null){if(mode==='preview'&&o.show_weekday!=null)o.date_format=o.show_weekday?'both':'date';else if(o.show_date!=null)o.date_format=o.show_date?'both':'none';}return o;}
function hasControls(h){return overview(h)?.attributes?.card_controls===true;}
// Update badge is only meaningful alongside the low-collection warning.
function setTooltip(element,text){if(typeof matchMedia==='undefined'||matchMedia('(any-hover: hover) and (any-pointer: fine)').matches)element.title=text;}
function urlUpdateMode(row,a){const scoped=row.url_update_mode??a.source_models?.[row.source_id||a.active_source_id]?.url_update_mode;if(scoped!=null)return scoped;return a.url_update_mode??row.source_auto_mode??a.auto_mode??0;}
function urlUpdateText(mode,english){return english?(mode===-1?'Automatic URL calendar update enabled, but no suitable URL source configured':mode===2?'Automatic URL calendar check and import':mode===1?'Automatic URL calendar check':'Automatic URL calendar update disabled'):(mode===-1?'Automatische URL-Kalenderaktualisierung aktiviert, aber keine geeignete URL-Datenquelle eingerichtet':mode===2?'Automatische URL-Kalenderprüfung und Übernahme':mode===1?'Automatische URL-Kalenderprüfung':'Automatische URL-Kalenderaktualisierung deaktiviert');}
function addStatus(wrap,row,h){if(row.manual_id)return;const a=overview(h)?.attributes||{},s=a.status_icons||{},count=row.remaining_count??a.remaining_counts?.[row.type];if(s.show_warning===false||!Number.isInteger(count)||count>=(s.warning_limit??2))return;const warning=node('span','status-mark warn','!');const english=lang(h)==='en';setTooltip(warning,remainingText(count,english));wrap.append(warning);if(s.show_update===false)return;const mode=urlUpdateMode(row,a),enabled=mode===1||mode===2;const badge=node('span','status-mark update'+(enabled?' enabled':' disabled'),mode===-1?'X':'A');setTooltip(badge,urlUpdateText(mode,english));wrap.append(badge);}
function previewLimit(today,days){const offsets={30:1,60:2,90:3,180:6,365:12};const months=offsets[days];if(!months)return new Date(today.getFullYear(),today.getMonth(),today.getDate()+days);const first=new Date(today.getFullYear(),today.getMonth()+months,1);const last=new Date(first.getFullYear(),first.getMonth()+1,0).getDate();return new Date(first.getFullYear(),first.getMonth(),Math.min(today.getDate(),last));}
// Unknown dates remain last in either direction; ties use date/name/id consistently.
function collectionComparator(sort,direction,counts,order,lang){
  const sign=direction==='desc'?-1:1, alpha=(a,b)=>a.name.localeCompare(b.name,lang)||String(a.type).localeCompare(String(b.type)), date=(a,b)=>a.days==null?(b.days==null?0:1):b.days==null?-1:a.days-b.days;
  return (a,b)=>{
    if(sort==='custom'){const idx=r=>order.includes(r.type)?order.indexOf(r.type):Infinity;return (idx(a)-idx(b))||0;}
    if(sort==='alpha')return sign*alpha(a,b);
    if(sort==='remaining'){const x=(a.remaining_count??counts[a.type]),y=(b.remaining_count??counts[b.type]);const diff=Number.isInteger(x)?(Number.isInteger(y)?sign*(x-y):-1):Number.isInteger(y)?1:0;return diff||date(a,b)||alpha(a,b);}
    return (a.days==null||b.days==null?date(a,b):sign*date(a,b))||alpha(a,b);
  };
}
function sortDirectionOptions(sort,english){return sort==='date'?(english?[['asc','Earliest first'],['desc','Latest first']]:[['asc','Frühester Termin zuerst'],['desc','Spätester Termin zuerst']]):sort==='alpha'?[['asc','A – Z'],['desc','Z – A']]:(english?[['asc','Fewest first'],['desc','Most first']]:[['asc','Wenigste zuerst'],['desc','Meiste zuerst']]);}
function useGlobal(h,mode,config){return config.use_global!==false;}
function effective(h,mode,config){const base={image_position:'after_left',...fallback[mode],...normalize(mode,defaults(h,mode))};const global=useGlobal(h,mode,config);const result={...base,...(global?{}:normalize(mode,config)),use_global:global,title:config.title,entries:config.individual_selection!==false&&Array.isArray(config.entries)?config.entries:null,show_source:config.show_source===true,source_names:config.source_names||{},source_ids:Array.isArray(config.source_ids)?[...new Set(config.source_ids.filter(x=>typeof x==='string'))]:config.individual_selection!==false&&Array.isArray(config.entries)&&config.entries.some(e=>e.source_id)?[...new Set(config.entries.map(e=>e.source_id).filter(Boolean))]:['__active__']};const raw=(!global&&config.image_position!=null)?config.image_position:result.image_positions?.[result.size]||result.image_position;result.image_position=({'right':'after_middle','left':'left',after_left:'after_left',after_middle:'after_middle',after_right:'after_right'})[raw]||'after_left';if(!hasControls(h))result.show_actions=false;return result;}
// One shared definition for configuration, actual cards and live previews.
const pulseOptions={pulse_when:[['today','Heutiger Abholung','Today'],['tomorrow','Morgiger Abholung','Tomorrow'],['both','Heutiger und morgiger Abholung','Today and tomorrow']],pulse_speed:[['fast','Schnell (2 Sekunden)','Fast (2 seconds)'],['normal','Normal (3 Sekunden)','Normal (3 seconds)'],['slow','Langsam (4 Sekunden)','Slow (4 seconds)'],['very_slow','Sehr langsam (6 Sekunden)','Very slow (6 seconds)']],pulse_strength:[['soft','Dezent','Subtle'],['medium','Mittel','Medium'],['strong','Deutlich','Strong']],pulse_color:[['auto','Automatisch – Farbe der Abfallart','Automatic – waste type colour'],['red','Rot','Red'],['orange','Orange','Orange'],['yellow','Gelb','Yellow'],['blue','Blau','Blue'],['green','Grün','Green']]};
const pulseLabels={de:{pulse:'Pulsieren aktivieren',pulse_when:'Pulsieren bei:',pulse_speed:'Geschwindigkeit:',pulse_strength:'Intensität:',pulse_color:'Farbe:'},en:{pulse:'Enable pulsing',pulse_when:'Pulse on:',pulse_speed:'Speed:',pulse_strength:'Intensity:',pulse_color:'Colour:'}};
const pulseCss=`ha-card.ail-pulse{animation:ailPulse var(--ail-duration,3s) ease-in-out infinite}@keyframes ailPulse{0%,100%{box-shadow:inset 0 0 0 0 transparent}50%{box-shadow:inset 0 0 0 var(--ail-width,2px) color-mix(in srgb,var(--ail-color) var(--ail-opacity,27%),transparent)}}@media(prefers-reduced-motion:reduce){ha-card.ail-pulse{animation:none}}`;
// Only the native card editor's preview pane may simulate a collection.
function pulsePreviewContext(card){
  let pane=false;
  for(let n=card;n;n=n.parentElement||n.getRootNode?.().host){
    if(n.classList?.contains('element-preview'))pane=true;
    if(n.localName==='hui-dialog-edit-card')return pane;
  }
  return false;
}
function pulsePreviewRows(rows,opts,l){
  const day=opts.pulse_when==='tomorrow'?1:0,d=new Date();d.setDate(d.getDate()+day);
  const date=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  const t=l==='en'?en:de,source=rows.length?rows:[{type:'gelbe_tonne',name:l==='en'?'Yellow bin':'Gelbe Tonne',color:'#FFD700'}];
  return source.map(row=>({...row,days:day,date,text:day?t.tomorrow:t.today,source_active:false,can_confirm:false}));
}
function applyPulse(card,rows,opts){if(opts.pulse!==true||!rows.length)return;const when=opts.pulse_when||'today',day=rows[0].days;if(!(day===0&&when!=='tomorrow'||day===1&&(when==='tomorrow'||when==='both')))return;const colors={red:'#d32f2f',orange:'#f59e0b',yellow:'#FFD700',blue:'#2196f3',green:'#429747'};const color=colors[opts.pulse_color]||(rows.length===1&&/^#[0-9a-f]{6}$/i.test(rows[0].color)?rows[0].color:'var(--primary-color,#039bc1)');const [width,opacity]=({soft:[2,27],medium:[3,47],strong:[4,67]})[opts.pulse_strength]||[2,27];card.className+=' ail-pulse';card.style.setProperty('--ail-color',color);card.style.setProperty('--ail-width',width+'px');card.style.setProperty('--ail-opacity',opacity+'%');card.style.setProperty('--ail-duration',(({fast:2,normal:3,slow:4,very_slow:6})[opts.pulse_speed]||3)+'s');}
const svgNS='http://www.w3.org/2000/svg';
function clockText(row,l){const en=l==='en';const mode=({either:en?'Time or confirmation':'Zeit oder Bestätigung',time:en?'Time':'Uhrzeit',confirmation:en?'Confirmation only':'Nur Bestätigung'})[row.mode];return [row.cutoff?(en?'Collection time: ':'Abholzeit: ')+row.cutoff.slice(0,5)+(en?'':' Uhr'):en?'Upcoming collection':'Bevorstehende Abholung',mode].filter(Boolean).join(' · ');}
const infoCss=`.image-slot{display:flex;flex:none;justify-content:center;align-items:center}.image-wrap[role=button]{cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;padding:0;border:0;border-radius:4px;background:transparent;appearance:none;-webkit-appearance:none;overflow:visible}.image-wrap[role=button]>*{pointer-events:auto}.image-slot{touch-action:manipulation}.image-right>.main{order:0;flex:0 1 var(--ail-text-width,max-content);min-width:0;max-width:100%}.image-right>.image-slot{order:1;flex:1 0 calc(var(--bin-w) + 12px);min-width:calc(var(--bin-w) + 12px);position:relative;justify-content:flex-start;align-self:stretch;container-type:inline-size;--fraction:0.3333333333}.after_left>.image-slot{--fraction:0}.after_right>.image-slot{--fraction:0.6666666667}.image-right>.image-slot>.image-wrap{margin:0;position:relative;left:clamp(0px,calc(var(--fraction)*100cqw),calc(100cqw - var(--bin-w)))}.minimal:not(.large) .image-right>.image-slot{--bin-w:36px}.image-right>.main .actions{max-width:100%}.image-right .main{overflow-wrap:anywhere}.source-heading{font-weight:600;color:var(--secondary-text-color);font-size:var(--sub);margin:8px 0 4px;overflow-wrap:anywhere}.source-section+.source-section{margin-top:12px}.ail-info{position:fixed;inset:0;z-index:10000;display:grid;place-items:center;background:rgba(0,0,0,.24);padding:16px;box-sizing:border-box;margin:0;border:0;width:100%;height:100%;max-width:none;max-height:none;overflow:auto}.ail-info::backdrop{background:transparent}.ail-info-panel{box-sizing:border-box;width:min(100%,360px);padding:16px;border-radius:12px;background:var(--card-background-color,#fff);color:var(--primary-text-color,#222);box-shadow:0 4px 20px #0004;display:grid;gap:8px;line-height:1.4}.ail-info-panel .name{font-size:1.1em}`;
function clockIcon(){const clock=node('div','clock');if(document.createElementNS){const svg=document.createElementNS(svgNS,'svg');svg.setAttribute('viewBox','0 0 20 20');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.65');const circle=document.createElementNS(svgNS,'circle');circle.setAttribute('cx','10');circle.setAttribute('cy','10');circle.setAttribute('r','8.5');const hands=document.createElementNS(svgNS,'path');hands.setAttribute('d','M10 4.7V10l4 2.4');hands.setAttribute('stroke-linecap','round');hands.setAttribute('stroke-linejoin','round');svg.append(circle,hands);clock.append(svg);}else{const glyph=node('ha-icon');glyph.setAttribute('icon','mdi:clock-outline');clock.append(glyph);}return clock;}

const types=new Set(['restmuell','gelbe_tonne','papiertonne','biotonne','problemstoffsammlung','sperrmuell','glas','weihnachtsbaum','gartenabfall','elektroschrott']);
// Preserve custom image files. For standard bin/container shapes, use the configured colour.
const standardBinColors={gray:'#60656a',yellow:'#FFD700',blue:'#2876c8',brown:'#795035',red:'#bc4141',taupe:'#8b7668',teal:'#388d72',green:'#40894a',olive:'#76983e',purple:'#8265a4',restmuell:'#60656a',gelbe_tonne:'#FFD700',papiertonne:'#2876c8',biotonne:'#795035'};
function coloredBin(row){const color=row.color;if(!/^#[0-9a-f]{6}$/i.test(color||''))return null;const image=row.image||'';const m=image.match(/^\/abfuhrinfolokal_static\/(bin_|container_)?([a-z_]+)\.svg$/);const key=m?m[2]:!image?row.type:null;if(['problemstoffsammlung','sperrmuell','glas','weihnachtsbaum','gartenabfall','elektroschrott'].includes(key)&&!m?.[1])return null;if(!key||!standardBinColors[key]||standardBinColors[key].toLowerCase()===color.toLowerCase())return null;const container=m?.[1]==='container_';const svg=container?`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 56"><path fill="#30353a" d="M7 43h8v7H7zm26 0h8v7h-8z"/><path fill="${color}" stroke="#444" d="M3 19h42l-4 25H7zM2 14h44v8H2z"/><path fill="none" stroke="#444" stroke-width="2" d="M9 14V9h30v5M13 25v15m7-15v15m8-15v15m7-15v15"/></svg>`:`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 56"><path fill="#30353a" d="M10 49h7v5h-7zm21 0h7v5h-7z"/><path fill="${color}" stroke="#444" d="M8 13h32l-4 36H12zM5 8h38v7H5z"/><path fill="none" stroke="#444" stroke-width="2" d="M18 8V5h12v3M17 21v20m7-20v20m7-20v20"/></svg>`;return 'data:image/svg+xml,'+encodeURIComponent(svg);}

const colorCache=new Map();
function applyBinColor(img,row){
  if(img.dataset)delete img.dataset.ailColorKey;
  const recolor=coloredBin(row);if(recolor){img.src=recolor;return;}
  const image=row.image||'';const m=image.match(/^\/abfuhrinfolokal_static\/three_d_(bin|container)_([a-z]+)\.png$/);const c=row.color;
  if(!m||!/^#[0-9a-f]{6}$/i.test(c||'')||standardBinColors[m[2]]?.toLowerCase()===c.toLowerCase()){if(image)img.src=image;return;}
  const key=m[1]+c.toLowerCase();img.dataset.ailColorKey=key;if(colorCache.has(key)){img.src=colorCache.get(key);return;}img.src=image;
  if(typeof Image==='undefined')return;const reference=new Image();reference.onload=()=>{try{const canvas=document.createElement('canvas');canvas.width=reference.naturalWidth;canvas.height=reference.naturalHeight;const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.drawImage(reference,0,0);const data=ctx.getImageData(0,0,canvas.width,canvas.height),v=data.data;const rgb=[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));for(let i=0;i<v.length;i+=4){if(!v[i+3])continue;const lum=(v[i]*.2126+v[i+1]*.7152+v[i+2]*.0722);if(lum<32)continue;const factor=lum/100;for(let j=0;j<3;j++)v[i+j]=Math.min(255,Math.round(rgb[j]*Math.min(1.6,factor)+(lum>110?(lum-110)*.45:0)));}ctx.putImageData(data,0,0);const url=canvas.toDataURL();if(colorCache.size>=48)colorCache.delete(colorCache.keys().next().value);colorCache.set(key,url);if(img.dataset.ailColorKey===key)img.src=url;}catch{ /* Original image remains available. */ }};reference.src='/abfuhrinfolokal_static/three_d_'+m[1]+'_gray.png';
}
if(typeof globalThis!=='undefined')globalThis.ailApplyBinColor=applyBinColor;

// Visible image edges (including transparent PNG/SVG margins). The original
// image and size are preserved. Cached by asset and display size; unreadable
// or not-yet-loaded images use the CSS box until a successful load.
const imageInkCache=new Map();
function imageInkBounds(image,rect){
  if(!image?.complete||!image.naturalWidth||!rect.width||!rect.height)return {top:0,bottom:rect.height};
  const key=JSON.stringify([image.currentSrc||image.src,rect.width,rect.height]);
  if(imageInkCache.has(key))return imageInkCache.get(key);
  try{
    const canvas=document.createElement('canvas'),scale=Math.min(2,128/Math.max(rect.width,rect.height));
    canvas.width=Math.max(1,Math.ceil(rect.width*scale));canvas.height=Math.max(1,Math.ceil(rect.height*scale));
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    const w=canvas.width,h=canvas.height,fit=Math.min(w/image.naturalWidth,h/image.naturalHeight),iw=image.naturalWidth*fit,ih=image.naturalHeight*fit;
    ctx.drawImage(image,(w-iw)/2,(h-ih)/2,iw,ih);
    const data=ctx.getImageData(0,0,w,h).data;let first=h,last=-1;
    for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(data[(y*w+x)*4+3]>32){first=Math.min(first,y);last=y;break;}
    if(last<0)return {top:0,bottom:rect.height};
    const bounds={top:first*rect.height/h,bottom:(last+1)*rect.height/h};
    if(imageInkCache.size>=128)imageInkCache.delete(imageInkCache.keys().next().value);
    imageInkCache.set(key,bounds);return bounds;
  }catch{return {top:0,bottom:rect.height};}
}
function visibleImageBounds(wrap){
  const outer=wrap.getBoundingClientRect();let top=Infinity,bottom=-Infinity;
  for(const child of wrap.children){
    const r=child.getBoundingClientRect(),ink=child.tagName==='IMG'?imageInkBounds(child,r):{top:0,bottom:r.height};
    top=Math.min(top,r.top-outer.top+ink.top);bottom=Math.max(bottom,r.top-outer.top+ink.bottom);
  }
  return Number.isFinite(top)?{top,bottom}:{top:0,bottom:outer.height};
}

class WasteCard extends HTMLElement{
  constructor(){super();this.attachShadow({mode:'open'});this.mode='minimal';}
  // HA sets layout on the card; outside sections keep intrinsic height.
  set layout(value){this._layout=value;this.toggleAttribute('data-ail-grid',value==='grid');}
  get layout(){return this._layout;}
  setConfig(config){this.config={...config};this.render();}
  set hass(value){this._hass=value;this.render();}
  getCardSize(){return this.mode==='minimal'?1:4;}
  getGridOptions(){return {columns:12,rows:'auto',min_columns:6,...(this.mode==='minimal'?{min_rows:1}:{})};}
  static getStubConfig(){return {};}
  static getConfigElement(){const e=document.createElement('abfuhrinfolokal-card-editor');e.mode=this.cardMode||'minimal';return e;}
  static getConfigForm(language){const mode=this.cardMode||'minimal', t=(typeof language==='string'?language:document.documentElement?.lang||'de').startsWith('en')?en:de;const bool=name=>({name,selector:{boolean:{}}});const choices=(name,values)=>({name,selector:{select:{options:values.map(([value,label])=>({value,label}))}}});const schema=[{name:'title',selector:{text:{}}},bool('use_global'),bool('show_images'),choices('date_format',t===en?[['none','Do not show'],['weekday','Weekday'],['date','Date'],['both','Weekday and date']]:[['none','Nicht anzeigen'],['weekday','Wochentag'],['date','Datum'],['both','Wochentag und Datum']]),choices('image_position',t===en?[['left','Before text'],['after_left','After text – Left'],['after_middle','After text – Centre'],['after_right','After text – Right']]:[['left','Vor dem Text'],['after_left','Nach dem Text – Links'],['after_middle','Nach dem Text – Mitte'],['after_right','Nach dem Text – Rechts']]),choices('size',t===en?[['small','Small'],['standard','Standard'],['large','Large']]:[['small','Klein'],['standard','Standard'],['large','Groß']])];if(mode==='preview')schema.push(choices('days',t===en?[['7','1 week'],['14','2 weeks'],['21','3 weeks'],['30','1 month'],['60','2 months'],['90','3 months'],['180','6 months'],['365','12 months']]:[['7','1 Woche'],['14','2 Wochen'],['21','3 Wochen'],['30','1 Monat'],['60','2 Monate'],['90','3 Monate'],['180','6 Monate'],['365','12 Monate']]),bool('show_days'),bool('group_month'));schema.push(bool('show_actions'));if(mode==='minimal')schema.push(bool('pulse'),...Object.entries(pulseOptions).map(([key,values])=>choices(key,values.map(v=>[v[0],v[t===en?2:1]]))));if(mode==='compact')schema.push(bool('highlight'),bool('show_unknown'),{name:'sort',selector:{select:{options:[{value:'date',label:t===en?'Next collection':'Nächster Abfuhrtermin'},{value:'alpha',label:t===en?'Alphabetical':'Alphabetisch'},{value:'remaining',label:t===en?'Number of remaining collections':'Anzahl verbleibender Abholungen'},{value:'custom',label:t===en?'Custom order':'Individuelle Reihenfolge'}]}}});return {schema,computeLabel:s=>({title:t.title,days:t.days,show_actions:t.actions,image_position:t===en?'Image position':'Position des Tonnenbildes'}[s.name]||pulseLabels[t===en?'en':'de'][s.name]||t[s.name]||s.name)};}
  opt(key,fallback){return this.effective?.[key]??fallback;}
  action(row,suffix,label){const b=node('button','',label);b.type='button';b.addEventListener('click',()=>{const a=overview(this._hass)?.attributes||{},sid=row.source_id,primary=!sid||sid==='__manual__'||sid===a.active_source_id;const matches=Object.keys(this._hass.states).filter(x=>x.startsWith('button.')&&this._hass.states[x].attributes.abfuhr_type===row.type&&this._hass.states[x].attributes.abfuhr_action===suffix);const id=matches.find(x=>this._hass.states[x].attributes.abfuhr_source_id===sid&&sid)|| (primary?(matches.find(x=>!this._hass.states[x].attributes.abfuhr_source_id)||`button.abfuhrinfolokal_${row.type}_${suffix}`):null);if(id&&this._hass.states[id])this._hass.callService('button','press',{entity_id:id});});return b;}
  tile(row, generic=false, showDate=false, nextIcon=row.days>0,grouped=false){const l=lang(this._hass),t=l==='en'?en:de;const box=node('div',grouped?'tile':'tile single-layout');const position=this.opt('image_position','after_left');if(position!=='left')box.className+=' image-right '+position;const compactLeft=this.mode==='compact'&&position==='after_left';if(compactLeft)box.className+=' compact-after-left';if(compactLeft&&!row.date&&row.days==null)box.className+=' no-date';let icon;const recolor=coloredBin(row);if(recolor){icon=node('img','icon');icon.alt='';icon.src=recolor;}else if((/^\/local\/abfuhrinfolokal\/[A-Za-z0-9_/-]+\.(png|jpe?g|webp|svg)$/i.test(row.image||'')&&!row.image.includes('..'))||/^\/abfuhrinfolokal_images\/[0-9a-f]{64}\.(?:png|webp|gif|jpe?g|svg)$/.test(row.image||'')||/^\/abfuhrinfolokal_static\/(?:[a-z_]+\.svg|three_d_(?:bin|container)_(?:gray|yellow|blue|brown|red|taupe|teal|green|olive|purple)\.png)$/.test(row.image||'')){icon=node('img','icon');icon.alt='';applyBinColor(icon,row);icon.addEventListener('error',()=>{icon.src=`/abfuhrinfolokal_static/${types.has(row.type)?row.type:'restmuell'}.svg`;},{once:true});}else if(types.has(row.type)&&!row.image){icon=node('img','icon');icon.alt='';icon.src=`/abfuhrinfolokal_static/${row.type}.svg`; }else{icon=node('ha-icon','icon-md');icon.setAttribute('icon','mdi:trash-can');icon.style.color=/^#[0-9a-f]{6}$/i.test(row.color)?row.color:'var(--primary-color)';}if(this.opt('show_images',true)){const wrap=node('button','image-wrap');wrap.type='button';wrap.append(icon);if(nextIcon&&row.days>0){const clock=clockIcon();setTooltip(clock,clockText(row,l));wrap.append(clock);}addStatus(wrap,row,this._hass);wrap.setAttribute('role','button');wrap.setAttribute('tabindex','0');wrap.setAttribute('aria-label',row.name);wrap.addEventListener('click',e=>{e.stopPropagation();if(!this._pulsePreview)this.shortInfo(row,wrap);});wrap.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();if(!this._pulsePreview)this.shortInfo(row,wrap);}});const slot=node('div','image-slot');slot.append(wrap);if(icon.tagName==='IMG')icon.addEventListener('load',()=>this.queueLayoutMeasure());slot.addEventListener('click',e=>{if(e.target===slot){e.stopPropagation();if(!this._pulsePreview)this.shortInfo(row,wrap);}});box.append(slot);}const main=node('div','main');main.append(node('div','name',generic?t.next:row.name));const text=generic?`${row.text} (${row.name})`:row.text;if(!grouped&&(this.mode!=='preview'||this.opt('show_days',true)))main.append(node('div','sub',text));const df=this.opt('date_format','none');let footer=!grouped&&df!=='none'&&row.date?node('div','single-footer'):null;if(footer){const weekday=format(row.date,l,{weekday:'long'}),date=format(row.date,l,{day:'2-digit',month:'2-digit',year:'numeric'});const dateLine=node('div','sub date',df==='weekday'?weekday:df==='date'?date:`${weekday}, ${date}`);if(this.opt('show_images',true)){box.classList.add('inline-date');if(position!=='left')box.classList.add('ail-dated');main.append(dateLine);footer=null;}else footer.append(dateLine);}if(this.opt('show_source',false)){const a=overview(this._hass)?.attributes||{},sid=row.source_id||(row.manual_id?'__manual__':a.active_source_id),group=a.source_models?.[sid],custom=this.effective.source_names?.[sid],name=typeof custom==='string'&&custom.trim()?custom.trim():group?.short_name||group?.label;if(name){if(!footer&&box.classList.contains('inline-date'))footer=node('div','single-footer source-only');if(!footer&&!grouped&&compactLeft&&!row.date&&row.days==null&&this.opt('show_images',true))footer=node('div','single-footer source-only');(footer||main).append(node('div','source-caption',name));}}if(row.source_active!==false&&this.opt('show_actions',false)&&!generic&&row.days!=null&&row.days<=0){const actions=node('div','actions');const allowed=overview(this._hass)?.attributes?.controls?.[row.type]||[];if(row.days===0&&row.can_confirm!==false&&!['confirmed','assumed','closed'].includes(row.status)&&allowed.includes('confirm'))actions.append(this.action(row,'abholung_bestaetigen',t.confirm));if(allowed.includes('missed'))actions.append(this.action(row,'abholung_ausgefallen',t.missed));if(actions.childElementCount)main.append(actions);}box.append(main);if(footer)box.append(footer);return box;}
  shortInfo(row,wrap){this.infoCleanup?.();const l=lang(this._hass),a=overview(this._hass)?.attributes||{},en=l==='en';const overlay=node('dialog','ail-info'),panel=node('div','ail-info-panel');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label',row.name);panel.setAttribute('tabindex','-1');panel.append(node('div','name',row.name));if(row.date)panel.append(node('div','',`${row.text} · ${format(row.date,l,{weekday:'long',day:'2-digit',month:'2-digit',year:'numeric'})}`));else panel.append(node('div','',row.text));panel.append(node('div','',clockText(row,l)));if(row.manual_id&&row.note)panel.append(node('div','',row.note));const count=row.remaining_count??a.remaining_counts?.[row.type];if(!row.manual_id&&Number.isInteger(count))panel.append(node('div','',remainingText(count,en)));if(!row.manual_id)panel.append(node('div','',urlUpdateText(urlUpdateMode(row,a),en)));overlay.append(panel);const close=()=>{if(overlay.open)overlay.close?.();overlay.remove();document.removeEventListener('keydown',key,true);this.infoCleanup=null;if(wrap.isConnected)wrap.focus?.({preventScroll:true});};const key=e=>{if(e.key==='Escape'){e.stopPropagation();close();}};overlay.addEventListener('click',e=>{if(e.target===overlay)close();});document.addEventListener('keydown',key,true);overlay.addEventListener('cancel',e=>{e.preventDefault();close();});this.infoCleanup=close;this.shadowRoot.append(overlay);try{if(overlay.showModal)overlay.showModal();else overlay.setAttribute('open','');}catch{overlay.setAttribute('open','');}panel.focus?.({preventScroll:true});}
  disconnectedCallback(){this.infoCleanup?.();this.layoutObserver?.disconnect();this.layoutObserver=null;}
  connectedCallback(){if(pulsePreviewContext(this)||this._pulsePreview)this.render();else this.alignImages();}
  queueLayoutMeasure(){if(this.layoutMeasurePending)return;this.layoutMeasurePending=true;queueMicrotask(()=>{this.layoutMeasurePending=false;const card=this.shadowRoot?.querySelector('ha-card');if(card?.isConnected)this.measureImages(card);});}
  alignImages(){const card=this.shadowRoot?.querySelector?.('ha-card');if(!card||typeof ResizeObserver==='undefined')return;
    if(this.layoutCard!==card||!this.layoutObserver){this.layoutObserver?.disconnect();this.layoutCard=card;this.layoutMeasured=false;this.layoutObserver=new ResizeObserver(()=>this.measureImages(card));this.layoutObserver.observe(card);this.measureImages(card);if(document.fonts?.status==='loading')document.fonts.ready.then(()=>{if(this.layoutCard===card)this.queueLayoutMeasure();});}else if(card.isConnected&&!this.layoutMeasured){this.measureImages(card);}
  }
  measureImages(card){if(!card.isConnected)return;this.layoutMeasured=true;
    const mains=[...card.querySelectorAll('.single-layout>.main,.day-group .grouped>.main')];
    let sharedWidth=0;const unknown=[];
    // Canvas ink metrics align the painted glyphs, not just the line boxes.
    const ctx=(this.layoutMetricsContext ||= document.createElement('canvas').getContext('2d'));
    const ink=(element)=>{
      if(!ctx||!element)return {top:0,bottom:0};
      const st=getComputedStyle(element);ctx.font=`${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
      const m=ctx.measureText(element.textContent),line=parseFloat(st.lineHeight);
      if(!Number.isFinite(line)||!Number.isFinite(m.fontBoundingBoxAscent)||!Number.isFinite(m.fontBoundingBoxDescent))return {top:0,bottom:0};
      const baseline=(line-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent;
      return {top:Math.max(0,baseline-m.actualBoundingBoxAscent),bottom:Math.max(0,line-baseline-m.actualBoundingBoxDescent)};
    };
    for(const main of mains){
      const tile=main.parentElement,slot=tile.querySelector('.image-slot'),wrap=slot?.querySelector('.image-wrap');
      if(!wrap||tile.closest('.ail-dated'))continue;
      if(tile.classList.contains('inline-date')){
        const name=main.querySelector('.name'),date=main.querySelector('.date');
        // Measure the natural icon (including badges) before applying a proportional
        // scale. Only the single-left layout is affected. Grid gap remains 12px.
        tile.classList.remove('measured-inline');
        tile.style.setProperty('--ail-ink-top','0px');tile.style.setProperty('--ail-name-top','0px');
        const rect=wrap.getBoundingClientRect(),bounds=visibleImageBounds(wrap),painted=bounds.bottom-bounds.top;
        if(name&&date&&painted>0&&rect.width>0){
          const first=ink(name),last=ink(date);
          const top=first.top, bottom=date.getBoundingClientRect().bottom-main.getBoundingClientRect().top-last.bottom;
          const scale=Math.max(.1,(bottom-top)/painted),imageY=top-bounds.top*scale;
          tile.style.setProperty('--ail-name-top',Math.max(0,-imageY)+'px');
          tile.style.setProperty('--ail-image-y',Math.max(0,imageY)+'px');
          tile.style.setProperty('--ail-image-scale',String(scale));
          tile.style.setProperty('--ail-image-width',(rect.width*scale)+'px');
          tile.style.setProperty('--ail-image-height',(Math.max(0,imageY)+rect.height*scale)+'px');
          tile.classList.add('measured-inline');
        }
        continue;
      }
      const bounds=visibleImageBounds(wrap),offset=ink(main.querySelector('.name')).top-bounds.top;
      const imageTop=Math.max(0,offset),nameTop=Math.max(0,-offset);
      tile.style.setProperty('--ail-ink-top',imageTop+'px');
      tile.style.setProperty('--ail-name-top',nameTop+'px');
      if(tile.classList.contains('no-date'))unknown.push({tile,main,imageTop,nameTop,bounds});
      if(!tile.classList.contains('image-right'))continue;
      const caption=main.querySelector('.source-caption');
      // The date/footer is outside main and cannot affect the image position.
      if(caption){caption.style.width='max-content';caption.style.maxWidth='none';}
      const old=main.style.width;main.style.width='max-content';main.style.flex='0 0 max-content';main.style.maxWidth='none';
      const width=Math.ceil(main.getBoundingClientRect().width);
      main.style.width=old;main.style.flex='';main.style.maxWidth='';
      if(caption){caption.style.width='';caption.style.maxWidth='';}
      sharedWidth=Math.max(sharedWidth,width);
    }
    card.style.setProperty('--ail-text-width',sharedWidth+'px');
    // Text line boxes can contain more whitespace than a short symbol. Align
    // their visible lower edge; never overlap glyphs when a narrow card wraps.
    for(const {tile,main,imageTop,nameTop,bounds} of unknown){
      const name=main.querySelector('.name'),sub=main.querySelector('.sub');if(!sub)continue;
      const n=ink(name),t=ink(sub),nh=name.getBoundingClientRect().height,sh=sub.getBoundingClientRect().height;
      const desired=imageTop+bounds.bottom+t.bottom-sh-nameTop-nh;
      tile.style.setProperty('--ail-unknown-gap',Math.max(desired,1-n.bottom-t.top)+'px');
    }

    // Reserve the entire badge footprint even if any status icon is hidden.
    // The last row supplies the shared date; scale all pictures identically.
    for(const group of card.querySelectorAll('.ail-dated')){
      const items=group.matches('.single-layout')?[group]:[...group.querySelectorAll(':scope > .grouped')];
      const pictures=items.map(tile=>({tile,main:tile.querySelector('.main'),wrap:tile.querySelector('.image-wrap')})).filter(x=>x.wrap&&x.main);
      if(!pictures.length)continue;
      const tail=pictures.at(-1),last=tail.main.querySelector('.date')||tail.main.querySelector('.day-label')||tail.main.querySelector('.sub'),name=tail.main.querySelector('.name');
      let textWidth=0;
      for(const {main} of pictures)for(const element of main.querySelectorAll('.name,.sub,.source-caption')){
        const style=getComputedStyle(element);ctx.font=`${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
        textWidth=Math.max(textWidth,Math.ceil(ctx.measureText(element.textContent).width));
      }
      const baseW=tail.wrap.offsetWidth,baseH=tail.wrap.offsetHeight;
      if(!baseW||!baseH)continue;
      // Natural line metrics: wrapping must never inflate every image in a group.
      let painted=baseH;
      if(last&&last!==name){const nl=parseFloat(getComputedStyle(name).lineHeight),ll=parseFloat(getComputedStyle(last).lineHeight);const relative=tail.main.querySelector('.day-label')||tail.main.querySelector('.sub:not(.date)');
        if(Number.isFinite(nl)&&Number.isFinite(ll))painted=nl+ll+(relative&&relative!==last?parseFloat(getComputedStyle(relative).lineHeight):0)-ink(name).top-ink(last).bottom;}
      const available=group.getBoundingClientRect().width;
      const scale=Math.max(.1,Math.min(painted/baseH,available>0?Math.max(.1,(available-24)/baseW):Infinity));
      group.style.setProperty('--ail-group-text',textWidth+'px');group.style.setProperty('--ail-image-width',baseW*scale+'px');group.style.setProperty('--ail-image-scale',String(scale));
      for(const {tile,main,wrap} of pictures){const y=ink(main.querySelector('.name')).top;tile.style.setProperty('--ail-image-y',y+'px');tile.style.setProperty('--ail-image-height',(y+baseH*scale)+'px');}
    }
    this.alignRightColumn(card,ctx);
  }
  // One absolute (card-relative) anchor using the intersection of row content
  // areas and the widest reserved image footprint, irrespective of badges.
  // Constrain the text track on narrow cards instead of overflowing the edge.
  alignRightColumn(card,ctx){
    const rows=[];const gap=12;
    if(!ctx)return;
    for(const tile of card.querySelectorAll('.single-layout.image-right,.day-group .grouped.image-right')){
      const main=tile.querySelector(':scope > .main'),wrap=tile.querySelector(':scope > .image-slot > .image-wrap');
      if(!main||!wrap)continue;
      const r=tile.getBoundingClientRect(),style=getComputedStyle(tile),num=v=>parseFloat(v)||0;
      const start=r.left+num(style.borderLeftWidth)+num(style.paddingLeft),end=r.right-num(style.borderRightWidth)-num(style.paddingRight);
      const width=wrap.getBoundingClientRect().width;
      if(end<=start||width<=0)continue;
      let textWidth=0;
      for(const line of main.querySelectorAll('.name,.sub,.source-caption')){
        const st=getComputedStyle(line);ctx.font=`${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
        textWidth=Math.max(textWidth,ctx.measureText(line.textContent).width);
      }
      rows.push({tile,start,end,width,textWidth});
    }
    if(!rows.length)return;
    const maxStart=Math.max(...rows.map(r=>r.start));
    const maxWidth=Math.max(...rows.map(r=>r.width));
    const right=Math.min(...rows.map(r=>r.end))-maxWidth;
    const wanted=Math.max(...rows.map(r=>r.start+Math.ceil(r.textWidth)))+gap;
    const left=Math.max(maxStart,Math.min(wanted,right));
    const room=Math.max(0,right-left);
    const position=this.opt('image_position','after_left');
    const x=left+room*(position==='after_right'?1:position==='after_middle'?.5:0);
    for(const {tile,start} of rows){
      const text=Math.max(0,left-start-gap);
      tile.style.setProperty('--ail-column-text',text+'px');
      tile.style.setProperty('--ail-column-offset',Math.max(0,x-start-text-gap)+'px');
      tile.classList.add('ail-shared-right');
    }
  }
  // Render the same single-row layout everywhere. Only consecutive equal dates
  // share a footer; never reorder a custom selection just to group dates.
  renderSequence(card,rows){
    const l=lang(this._hass),t=l==='en'?en:de,tiles=[];let month='';
    for(let i=0;i<rows.length;){
      const first=rows[i];let end=i+1;
      if(first.date)while(end<rows.length&&rows[end].date===first.date)end++;
      const entries=rows.slice(i,end);i=end;
      if(this.mode==='preview'&&this.opt('group_month',false)&&first.date){const m=first.date.slice(0,7);if(m!==month){month=m;card.append(node('div','month',format(first.date,l,{month:'long',year:'numeric'})));}}
      if(entries.length===1){const item=this.tile(first,false,this.opt('show_date',true));if(this.mode==='minimal')item.className+=' single';card.append(item);tiles.push([first,item]);continue;}
      const group=node('div',(this.mode==='minimal'?'tile day-group':'day-group collection-group')+' ail-dated');
      for(const row of entries){const item=this.tile(row,false,false,row.days>0,true);item.className=this.mode==='minimal'?item.className.replace('tile','grouped'):item.className+' grouped';group.append(item);tiles.push([row,item]);}
      const footer=node('div','day-head day-footer');let visible=false;
      if(this.mode!=='preview'||this.opt('show_days',true)){footer.append(node('div','sub day-label',first.text||t.none));visible=true;}
      const df=this.opt('date_format','none');if(df!=='none'&&first.date){const weekday=format(first.date,l,{weekday:'long'}),date=format(first.date,l,{day:'2-digit',month:'2-digit',year:'numeric'});footer.append(node('div','sub date',df==='weekday'?weekday:df==='date'?date:`${weekday}, ${date}`));visible=true;}
      if(visible)group.lastElementChild.querySelector('.name').after(footer);card.append(group);
    }
    if(this.mode==='compact')this.highlightTiles(tiles);
  }
  render(){this.renderCard();this.alignImages();}
  // Render the same card and animation for the preview; never change config or HA data.
  renderPulsePreview(card,rows){const simulated=pulsePreviewRows(rows,this.effective,lang(this._hass));this.renderSequence(card,simulated);applyPulse(card,simulated,this.effective);card.dataset.ailPulsePreview='1';const hint=node('div','sub',lang(this._hass)==='en'?'Simulated collection – preview only':'Simulierte Abholung – nur Vorschau');hint.style.cssText='font-size:12px;padding:4px 8px;color:var(--secondary-text-color);';this.shadowRoot.append(hint);}

  renderCard(){if(!this.config||!this._hass)return;const l=lang(this._hass),t=l==='en'?en:de;const state=overview(this._hass);this.effective=effective(this._hass,this.mode,this.config);const simulate=this.mode==='minimal'&&this.effective.pulse===true&&pulsePreviewContext(this);this._pulsePreview=simulate;const signature=JSON.stringify([simulate,l,this.config.title,this.effective,state?.state,state?.attributes?.next,this.mode==='compact'?state?.attributes?.rows:null,this.mode==='preview'?state?.attributes?.upcoming:null,state?.attributes?.controls,state?.attributes?.remaining_counts,state?.attributes?.status_icons,state?.attributes?.auto_mode,state?.attributes?.url_update_mode,state?.attributes?.source_models,state?.attributes?.active_source_id,state?.attributes?.active_source_ids,state?.attributes?.active_available]);if(signature&&signature===this.signature)return;this.signature=signature;this.infoCleanup?.();const size=['small','standard','large'].includes(this.opt('size','standard'))?this.opt('size','standard'):'standard';const card=node('ha-card',(this.mode==='minimal'?'minimal ':'')+size);const style=node('style');style.textContent=css+groupedCss+pulseCss+statusCss+infoCss+'.tile.ail-next-highlight{border-color:var(--primary-color,#039bc1);box-shadow:inset 0 0 0 1px var(--primary-color,#039bc1);background:color-mix(in srgb,var(--primary-color,#039bc1) 7%,var(--card-background-color,transparent))}'+collectionGroupCss+approvedLayoutCss;this.shadowRoot.replaceChildren(style,card);if(this.config.title)card.append(node('div','head',this.config.title));if(!state){if(simulate)this.renderPulsePreview(card,[]);else card.append(node('div','sub',t.setup));return;}const a=state.attributes||{};this.defaults=defaults(this._hass,this.mode);
    const selected=this.effective.source_ids||['__active__'];const models=a.source_models||{};const resolve=k=>k==='__active__'?(a.active_source_ids||[a.active_source_id]):[models[k]?.alias_of||k];const permitted=new Set(selected.flatMap(resolve));const missing=()=>node('div','sub',Object.keys(models).some(k=>k!=='__manual__'&&!k.startsWith('favorite:')&&!models[k].alias_of)?(l==='en'?'No data source available':'Keine Datenquelle verfügbar'):(l==='en'?'No data source configured':'Keine Datenquelle eingerichtet'));
    if(Array.isArray(this.effective.entries)){
      const seen=new Set(),shown=[],selectedRows=[];let available=[...permitted].some(id=>models[id]?.available);
      for(const entry of this.effective.entries.flatMap(e=>resolve(e.source_id).map(source_id=>({...e,source_id})))){
        const sid=entry.source_id==='__active__'?a.active_source_id:(models[entry.source_id]?.alias_of||entry.source_id),group=models[sid];if(!sid||!entry.type||!permitted.has(sid))continue;
        if(!group?.available)continue;available=true;
        const count=this.mode==='minimal'?1:Math.min(100,Math.max(1,Number.parseInt(entry.count,10)||1));const all=entry.type==='__all__';
        const upcoming=group.upcoming||[],known=group.rows||[];let rows=[];
        if(all){
          if(this.mode==='minimal')rows=[...(group.next||[])];
          else if(this.mode==='compact'){
            const ordered=[...known].filter(r=>this.opt('show_unknown',true)||r.days!=null).sort(collectionComparator(this.opt('sort','date'),this.opt('sort_direction','asc'),group.remaining_counts||{},this.opt('order',[]),l));
            rows=ordered.flatMap(r=>r.days==null?[r]:upcoming.filter(x=>x.type===r.type).slice(0,count));
          }else{
            const ref=upcoming.find(r=>r.date&&Number.isInteger(r.days));const now=ref?new Date(ref.date+'T12:00:00'):new Date();if(ref)now.setDate(now.getDate()-ref.days);const limit=previewLimit(now,Number(this.opt('days',30))||30);const maxDays=Math.round((limit-new Date(now.getFullYear(),now.getMonth(),now.getDate()))/86400000);const counts=new Map();rows=upcoming.filter(r=>{const n=counts.get(r.type)||0;if(r.days>maxDays||n>=count)return false;counts.set(r.type,n+1);return true;});
          }
        }else{rows=upcoming.filter(r=>r.type===entry.type).slice(0,count);if(!rows.length&&this.mode==='compact'&&this.opt('show_unknown',true)){const unknown=known.find(r=>r.type===entry.type&&r.days==null);if(unknown)rows.push(unknown);}}
        const unique=[];for(const row of rows){const key=JSON.stringify([sid,row.type,row.date,row.manual_id||'']);if(seen.has(key))continue;seen.add(key);shown.push(row);unique.push({...row,source_id:sid});}
        selectedRows.push(...unique);
      }
      if(simulate){this.renderPulsePreview(card,selectedRows);return;}this.renderSequence(card,selectedRows);if(!selectedRows.length)card.append(!selected.length?node('div','sub',l==='en'?'No data source selected':'Keine Datenquelle ausgewählt'):available?node('div','sub',t.none):missing());if(this.mode==='minimal'){const when=this.opt('pulse_when','today');applyPulse(card,shown.filter(r=>r.days===0&&when!=='tomorrow'||r.days===1&&(when==='tomorrow'||when==='both')),this.effective);}return;
    }
    if(selected.length===1&&selected[0]==='__active__'){
      if(a.source_models&&!a.active_available&&!models[a.active_source_id]?.available&&!(a.upcoming||[]).length){if(simulate)this.renderPulsePreview(card,[]);else card.append(missing());return;}if(state.state==='unavailable'||a.active_available===false){if(simulate)this.renderPulsePreview(card,[]);else card.append(node('div','sub',t.offline));return;}
      this.renderRows(card,a,l,t);return;
    }
    const keys=[...permitted];
    if(!keys.length){if(simulate)this.renderPulsePreview(card,[]);else card.append(node('div','sub',l==='en'?'No data source selected':'Keine Datenquelle ausgewählt'));return;}
    const combined={next:[],rows:[],upcoming:[],remaining_counts:{}};
    for(const k of keys){const group=models[k];if(!group?.available)continue;for(const field of ['next','rows','upcoming'])combined[field].push(...(group[field]||[]).map(r=>({...r,source_id:k})));}
    combined.upcoming.sort((x,y)=>(x.days-y.days)||x.name.localeCompare(y.name,l));
    if(keys.some(k=>models[k]?.available))this.renderRows(card,combined,l,t);else if(simulate)this.renderPulsePreview(card,[]);else card.append(missing());

  }
  // Highlight the earliest visible pending date, without changing order or duplicating entries.
  highlightTiles(tiles){if(!this.opt('highlight',true))return;const dates=tiles.map(([r])=>r).filter(r=>r.date&&Number.isInteger(r.days)&&r.days>=0).map(r=>r.date).sort();if(dates.length)for(const [r,tile] of tiles)if(r.date===dates[0])tile.className+=' ail-next-highlight';}
  renderRows(card,a,l,t,pulse=true){const next=[...(a.next||[])].sort((a,b)=>(a.days-b.days)||a.name.localeCompare(b.name,l)),rows=a.rows||[],upcoming=a.upcoming||[];
    if(this.mode==='minimal'){if(this._pulsePreview){this.renderPulsePreview(card,next);return;}if(next.length){this.renderSequence(card,next);if(pulse)applyPulse(card,next,this.effective);}else card.append(node('div','sub',t.none));return;}
    if(this.mode==='compact'){const ordered=rows.filter(r=>this.opt('show_unknown',true)||r.days!=null);ordered.sort(collectionComparator(this.opt('sort','date'),this.opt('sort_direction','asc'),a.remaining_counts||{},this.opt('order',[]),l));this.renderSequence(card,ordered);if(!ordered.length)card.append(node('div','sub',t.none));}
    else{const days=Number(this.opt('days',30))||30;const ref=upcoming.find(r=>r.date&&Number.isInteger(r.days));const now=ref?new Date(ref.date+'T12:00:00'):new Date();if(ref)now.setDate(now.getDate()-ref.days);const limit=previewLimit(now,days);const today=new Date(now.getFullYear(),now.getMonth(),now.getDate());const maxDays=Math.round((limit-today)/86400000);const visible=upcoming.filter(r=>r.days<=maxDays);this.renderSequence(card,visible);if(!visible.length)card.append(node('div','tile',t.none));}}



}
/* A native HA form with effective settings. No technical entity selector. */
const editorCss=`:host{display:block;min-width:0;max-width:100%;width:100%;box-sizing:border-box}ha-form{display:block;min-width:0;max-width:100%;width:100%;box-sizing:border-box;--ha-form-grid-gap:0px;--ail-form-gap:0px}section{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin:8px 0;min-width:0;max-width:100%}.entry{display:grid;grid-template-columns:minmax(0,1fr);box-sizing:border-box;max-width:100%;gap:4px;padding:8px;border:1px solid var(--divider-color,#aaa);border-radius:8px;min-width:0}.entry-tools{display:flex;justify-content:flex-end;gap:4px;align-items:center;flex-wrap:wrap;min-width:0}.entry-tools button,.add-entry{font:inherit;color:var(--primary-color);background:var(--card-background-color);border:1px solid var(--divider-color,#aaa);border-radius:8px;min-height:44px;min-width:44px;cursor:pointer}.entry-tools button:disabled{opacity:.35;cursor:default}.add-entry{width:100%;font-weight:500}.editor-note{font-size:12px;color:var(--secondary-text-color);line-height:1.4}`;
// Native HA forms can contain nested shadow roots. Remove only excess gaps, never touch target heights.
const compactEditorCSS=`:host{--ha-form-grid-gap:0px;min-width:0!important;max-width:100%!important;box-sizing:border-box} :is(.form,.grid,.container,ha-form-grid,.form-grid,.form-content,form,.radio-group,.options){row-gap:0!important;gap:0!important;min-width:0!important;max-width:100%!important;grid-template-columns:minmax(0,1fr)!important}:host(ha-form)>div{row-gap:0!important}:host(ha-selector),:host(ha-selector-select),:host(ha-formfield),:host(ha-form-boolean),:host(ha-radio){margin-block:0!important;padding-block:0!important} :is(ha-selector,ha-form-boolean,ha-form-string,ha-form-select,ha-radio,ha-formfield,ha-md-radio){margin-block:0!important;padding-block:0!important}`;
class WasteEditor extends HTMLElement {
  constructor(){super();this.attachShadow({mode:'open'});this.mode='minimal';this._config={};}
  setConfig(config){this._config=JSON.parse(JSON.stringify(config));delete this._config.entity;this.updateForm();}
  set hass(h){this._hass=h;this.updateForm();}
  connectedCallback(){this.compactObserver=new MutationObserver(()=>this.compact());this.compactObserver.observe(this.shadowRoot,{childList:true,subtree:true});this.compact();}
  disconnectedCallback(){this.compactObserver?.disconnect();}
  compact(){const seen=new Set(),queue=[this.shadowRoot];while(queue.length&&seen.size<200){const root=queue.shift();if(!root||seen.has(root))continue;seen.add(root);if(root!==this.shadowRoot&&!root.querySelector('style[data-ail-editor-compact]')){const st=node('style');st.dataset.ailEditorCompact='1';st.textContent=compactEditorCSS;root.append(st);this.compactObserver?.observe(root,{childList:true,subtree:true});}for(const el of root.querySelectorAll('ha-form,ha-selector,ha-selector-select,ha-selector-text,ha-selector-number,ha-formfield,ha-form-boolean,ha-radio,ha-md-radio,ha-select,ha-textfield,ha-combo-box'))if(el.shadowRoot)queue.push(el.shadowRoot);}this.groupEntryTypes();this.groupCustomOrder();}
  // Group labels are presentation only: the existing form still owns the stable type ID.
  groupEntryTypes(){for(const f of this.entriesPanel?.querySelectorAll('ha-form')||[]){const meta=f._ailWasteGroup,root=f.shadowRoot;if(!meta||!root)continue;const native=[...root.querySelectorAll('ha-selector,ha-form-select,[data-name]')].find(n=>n.name==='type'||n.schema?.name==='type'||n.getAttribute('name')==='type'||n.dataset?.name==='type');if(!native)continue;let label=root.querySelector('[data-ail-grouped-entry]');if(!label){label=node('label');label.dataset.ailGroupedEntry='1';label.style.cssText='display:grid;gap:4px;grid-column:1/-1;color:var(--primary-text-color);font:inherit';label.textContent=f.computeLabel({name:'type'});const select=node('select');select.setAttribute('aria-label',label.textContent);select.style.cssText='width:100%;min-height:44px;font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color,#eee);border:1px solid var(--divider-color,#aaa);border-radius:8px;padding:8px;box-sizing:border-box';let group=null,last='';for(const [id,name,g] of meta){if(g&&g!==last){group=node('optgroup');group.label=g;select.append(group);}else if(!g)group=null;last=g||'';const o=node('option','',name);o.value=id;(group||select).append(o);}select.addEventListener('change',()=>f.dispatchEvent(new CustomEvent('value-changed',{detail:{value:{...f.data,type:select.value}}})));label.append(select);}if(label.previousElementSibling!==native)native.after(label);if(native.style.display!=='none')native.style.display='none';label.querySelector('select').value=f.data?.type??'';}}
  // Group only the available choices; the selected list retains its user-defined order.
  groupCustomOrder(){
    const f=this.form,root=f?.shadowRoot;if(!root)return;
    const native=[...root.querySelectorAll('ha-selector,ha-form-select,[data-name]')].find(n=>n.name==='order'||n.schema?.name==='order'||n.getAttribute('name')==='order'||n.dataset?.name==='order');
    let wrap=root.querySelector('[data-ail-grouped-order]');const meta=f._ailOrderGroups;
    if(!native||!meta){wrap?.remove();if(native)native.style.display='';return;}
    if(!wrap){wrap=node('div');wrap.dataset.ailGroupedOrder='1';wrap.style.cssText='grid-column:1/-1;min-width:0';native.after(wrap);}
    if(wrap.previousElementSibling!==native)native.after(wrap);native.style.display='none';
    const english=lang(this._hass)==='en',selected=Array.isArray(f.data?.order)?f.data.order:[],disabled=!!f.disabled;
    const signature=JSON.stringify([meta,selected,disabled,english]);if(wrap._ailSignature===signature)return;wrap._ailSignature=signature;
    const title=node('div','',f.computeLabel({name:'order'}));title.style.fontWeight='600';const chips=node('div');chips.style.cssText='display:flex;flex-wrap:wrap;gap:6px;margin:8px 0;align-items:center';wrap.replaceChildren(title,chips);
    const update=order=>{if(!f.disabled)f.dispatchEvent(new CustomEvent('value-changed',{detail:{value:{...f.data,order}}}));};
    const chip=(text,handler)=>{const b=node('button','',text);b.type='button';b.disabled=disabled;b.style.cssText='max-width:100%;border:0;border-radius:20px;padding:8px 12px;background:var(--secondary-background-color,#ddd);color:var(--primary-text-color);font:inherit;cursor:pointer';b.addEventListener('click',handler);return b;};
    for(const id of selected){const name=meta.find(x=>x[0]===id)?.[1]||(english?'Unavailable waste type':'Nicht verfügbare Abfallart');chips.append(chip(name+' ×',()=>update(selected.filter(x=>x!==id))));}
    const remaining=meta.filter(x=>!selected.includes(x[0]));if(!remaining.length||disabled)return;
    const list=node('div');list.hidden=true;list.style.cssText='border:1px solid var(--divider-color,#aaa);border-radius:8px;padding:4px';list.setAttribute('role','group');
    const add=chip(english?'+ Add':'+ Hinzufügen',()=>{list.hidden=!list.hidden;add.setAttribute('aria-expanded',String(!list.hidden));});add.setAttribute('aria-expanded','false');chips.append(add);wrap.append(list);
    let last;for(const [id,name,group] of remaining){if(group!==last){const header=node('div','',group);header.dataset.ailGroup='1';header.style.cssText='font-weight:600;padding:8px;color:var(--secondary-text-color);border-top:1px solid var(--divider-color)';list.append(header);last=group;}const b=node('button','',name);b.type='button';b.dataset.value=id;b.style.cssText='display:block;width:100%;text-align:left;background:none;border:0;border-radius:4px;padding:8px;color:var(--primary-text-color);font:inherit;cursor:pointer';b.addEventListener('click',()=>update([...selected,id]));list.append(b);}
  }
  update(patch){this._config=JSON.parse(JSON.stringify({...this._config,...patch}));this.updateForm();this.dispatchEvent(new CustomEvent('config-changed',{detail:{config:JSON.parse(JSON.stringify(this._config))},bubbles:true,composed:true}));}
  nativeForm(handler){const f=node('ha-form');f.addEventListener('value-changed',e=>{if(e.target!==f)return;e.stopPropagation();const v=e.detail?.value;if(v&&typeof v==='object'&&!Array.isArray(v))handler(v);});return f;}
  // Avoid assigning a new schema/data to focused selectors on ordinary HA state ticks.
  configure(f,schema,data,label){const signature=JSON.stringify([schema,data,schema.map(label)]);f.hass=this._hass;if(f._ailSignature===signature)return;f._ailSignature=signature;f._ailData=JSON.parse(JSON.stringify(data));f.hass=this._hass;f.computeLabel=label;if(JSON.stringify(f.schema)!==JSON.stringify(schema))f.schema=schema;f.data=JSON.parse(JSON.stringify(data));queueMicrotask(()=>this.compact());}
  updateForm(){
    if(!this._hass)return;const C=customElements.get('abfuhrinfolokal-'+this.mode);if(!C)return;
    const definition=C.getConfigForm(lang(this._hass)),v=effective(this._hass,this.mode,this._config),attrs=overview(this._hass)?.attributes||{},english=lang(this._hass)==='en',tr=(d,e)=>english?e:d;
    if(v.days!=null)v.days=String(v.days);
    if(!this.form){const st=node('style');st.textContent=editorCss;this.headerForm=this.nativeForm(values=>this.formChange(values,this.headerForm));this.entriesPanel=node('section');this.sourcePanel=node('section');this.form=this.nativeForm(values=>this.formChange(values,this.form));this.globalHint=node('div','editor-note');this.globalForm=this.nativeForm(values=>this.formChange(values,this.globalForm));this.importPanel=node('section');this.shadowRoot.append(st,this.headerForm,this.importPanel,this.entriesPanel,this.sourcePanel,this.globalHint,this.globalForm,this.form);}
    this.effective=v;
    const sourceOptions=[{value:'__active__',label:tr('Aktive Datenquellen','Active data sources')},...Object.entries(attrs.source_models||{}).filter(([id,g])=>!g.alias_of||g.is_group||v.source_ids.includes(id)).map(([value,g])=>({value,label:g.label})),...v.source_ids.filter(k=>k!=='__active__'&&!Object.hasOwn(attrs.source_models||{},k)).map(value=>({value,label:tr('Nicht verfügbare Datenquelle','Unavailable source')}))];
    const header=[definition.schema[0],{name:'source_ids',selector:{select:{multiple:true,options:sourceOptions}}}];
    this.configure(this.headerForm,header,{title:v.title,source_ids:v.source_ids},f=>f.name==='source_ids'?tr('Anzuzeigende Datenquellen','Data sources to display'):definition.computeLabel(f));
    const schema=definition.schema.filter(f=>f.name!=='title'&&f.name!=='use_global'&&(f.name!=='show_actions'||hasControls(this._hass))&&(!f.name.startsWith('pulse_')||v.pulse===true));
    if(this.mode==='compact'&&v.sort!=='custom')schema.push({name:'sort_direction',selector:{select:{options:sortDirectionOptions(v.sort,english).map(([value,label])=>({value,label}))}}});
    this.form._ailOrderGroups=null;
    if(this.mode==='compact'&&v.sort==='custom'){
      const rows=[...new Map((attrs.rows||[]).filter(r=>r.type).map(r=>[r.type,r])).values()].sort((a,b)=>(a.waste_group||a.name).localeCompare(b.waste_group||b.name,english?'en':'de')||a.name.localeCompare(b.name,english?'en':'de'));
      const options=rows.map(r=>({value:r.type,label:r.name}));this.form._ailOrderGroups=rows.map(r=>[r.type,r.name,r.waste_group||r.name]);
      for(const id of v.order||[])if(!options.some(x=>x.value===id))options.push({value:id,label:tr('Nicht verfügbare Abfallart','Unavailable waste type')});
      schema.push({name:'order',selector:{select:{multiple:true,options}}});
    }
    const label=f=>f.name==='sort_direction'?tr('Sortierreihenfolge','Sort direction'):f.name==='order'?tr('Individuelle Reihenfolge','Custom order'):definition.computeLabel(f);
    this.configure(this.globalForm,definition.schema.filter(f=>f.name==='use_global'),{use_global:v.use_global},definition.computeLabel);this.form.disabled=v.use_global;this.configure(this.form,schema,Object.fromEntries(schema.filter(f=>v[f.name]!==undefined).map(f=>[f.name,v[f.name]])),label);
    const hint=v.use_global?tr('Die zentralen Einstellungen werden verwendet. Deaktiviere die zentrale Steuerung, um die Darstellung individuell zu ändern.','Central settings are used. Disable central control to edit appearance individually.'):tr('Individuelle Darstellung aktiv. Aktiviere die zentralen Karteneinstellungen, um zentrale Änderungen zu übernehmen.','Individual appearance is active. Enable central card settings to apply central changes.');if(this.globalHint.textContent!==hint)this.globalHint.textContent=hint;
    this.renderEntries(attrs,english);
    this.renderImportActions(attrs,english);queueMicrotask(()=>this.groupCustomOrder());
  }
  formChange(values,form){if(form===this.form&&this.effective.use_global)return;const changed={...this._config};let dirty=false;const toggle=Object.hasOwn(values,'use_global')&&values.use_global!==this.effective.use_global;if(toggle){changed.use_global=values.use_global;dirty=true;if(!values.use_global){for(const f of this.form.schema)if(f.name!=='use_global'&&this.effective[f.name]!==undefined&&!Object.hasOwn(changed,f.name))changed[f.name]=this.effective[f.name];}}
    for(const field of form.schema){const k=field.name;const value=Object.hasOwn(values,k)?values[k]:undefined;if(k==='use_global'||value===undefined||JSON.stringify(value)===JSON.stringify(this.effective[k]))continue;if(toggle&&k!=='title'&&k!=='source_ids')continue;dirty=true;changed[k]=value;if(k!=='title'&&k!=='source_ids')changed.use_global=false;}
    if(dirty){
      if(form===this.headerForm&&Object.hasOwn(values,'source_ids')&&Array.isArray(changed.entries)){
        const selected=changed.source_ids||[],before=this.effective.source_ids||[];
        let entries=changed.entries.filter(e=>!e.source_id||selected.includes(e.source_id));
        if(selected.length===1){const sid=selected[0];entries=entries.map(e=>e.source_id?e:{...e,source_id:sid,type:e.type||'__all__'});}
        if(!entries.some(e=>e.source_id&&e.type)&&selected.length&&JSON.stringify(selected)!==JSON.stringify(before))entries=selected.map(source_id=>({source_id,type:'__all__',count:1}));
        changed.entries=entries;
      }
      this.update(changed);
    }
  }
  renderImportActions(attrs,english){const groups=attrs.source_models||{},tr=(d,e)=>english?e:d,selected=[...new Set([...(this.effective.source_ids||[]),...(this.effective.entries||[]).map(e=>e.source_id)])].filter(k=>k?.startsWith('favorite:')&&groups[k]&&!groups[k].available);const admin=this._hass.user?.is_admin===true,signature=JSON.stringify([english,admin,selected.map(k=>[k,groups[k].label])]);if(signature===this._importSignature)return;this._importSignature=signature;this.importPanel.replaceChildren();if(!selected.length)return;
    for(const id of selected){const box=node('div','entry'),b=node('button','add-entry',tr('Favorit importieren: ','Import favourite: ')+groups[id].short_name),note=node('div','editor-note',tr('Importiert einen eindeutig zugeordneten Kalender. Bei unbekannten Abfallarten bitte den Importassistenten verwenden.','Imports an unambiguously mapped calendar. Use the import wizard for unknown waste types.'));const confirm=node('input');confirm.type='checkbox';confirm.disabled=!admin;const label=node('label','editor-note',tr('Import bestätigen','Confirm import'));label.prepend(confirm);b.type='button';b.disabled=true;confirm.addEventListener('change',()=>{b.disabled=!admin||!confirm.checked;});b.addEventListener('click',async()=>{if(!admin||!confirm.checked)return;b.disabled=true;confirm.disabled=true;note.textContent=tr('Kalender wird importiert …','Importing calendar …');try{const result=await this._hass.connection.sendMessagePromise({type:'abfuhrinfolokal/import_favorite',favorite_id:id.slice(9),confirm:true});const status=result.status;note.textContent=({imported:tr('Import erfolgreich. Die Datenquelle wird aktualisiert.','Import successful. Updating the source.'),already_imported:tr('Bereits importiert.','Already imported.'),mapping_required:tr('Bitte Kalender im Importassistenten zuordnen.','Please map the calendar in the import wizard.'),conflict:tr('Konfiguration geändert. Bitte erneut versuchen.','Configuration changed. Please retry.')})[status]||tr('Import nicht möglich. Bitte Importassistenten verwenden.','Import unavailable. Please use the import wizard.');confirm.checked=false;confirm.disabled=['imported','already_imported'].includes(status);b.disabled=true;}catch{note.textContent=tr('Import nicht möglich. Bitte erneut versuchen.','Import unavailable. Please retry.');confirm.checked=false;confirm.disabled=false;b.disabled=true;}});box.append(label,b,note);this.importPanel.append(box);}
  }
  renderEntries(attrs,english){const tr=(d,e)=>english?e:d,groups=attrs.source_models||{},enabled=this._config.individual_selection!==false&&Array.isArray(this._config.entries),entries=(this._config.entries||[]).map(x=>({...x}));
    const meta=Object.entries(groups).map(([id,g])=>[id,g.label,g.short_name,g.alias_of,g.available,(g.rows||[]).map(r=>[r.type,r.name,r.waste_group])]);
    const signature=JSON.stringify([english,attrs.active_source_id,attrs.active_source_ids,meta,enabled,entries,this.effective.source_ids]);if(signature===this._entrySignature){this.renderSourceFields(groups,english);return;}this._entrySignature=signature;
    const bool=name=>({name,selector:{boolean:{}}}),text=name=>({name,selector:{text:{}}}),choice=(name,options)=>({name,selector:{select:{mode:'dropdown',options:options.map(([value,label])=>({value,label}))}}});
    const panel=this.entriesPanel;panel.replaceChildren();
    const toggle=this.nativeForm(v=>this.update({individual_selection:v.individual_selection,entries}));panel.append(toggle);this.configure(toggle,[bool('individual_selection')],{individual_selection:enabled},()=>tr('Individuelle Abfallartenauswahl','Individual waste type selection'));
    if(enabled){const save=()=>this.update({entries,individual_selection:true});const sourceOptions=[['',tr('Bitte auswählen','Please select')],...this.effective.source_ids.map(id=>[id,id==='__active__'?tr('Aktive Datenquellen','Active data sources'):groups[id]?.label||tr('Nicht verfügbare Datenquelle','Unavailable source')])];
      entries.forEach((entry,index)=>{const box=node('div','entry'),buttons=node('div','entry-tools');const button=(txt,title,disabled,fn)=>{const b=node('button','',txt);b.type='button';b.title=title;b.setAttribute('aria-label',title);b.disabled=disabled;b.addEventListener('click',fn);buttons.append(b);};
        button('↑',tr('Nach oben','Move up'),index===0,()=>{[entries[index-1],entries[index]]=[entries[index],entries[index-1]];save();});button('↓',tr('Nach unten','Move down'),index===entries.length-1,()=>{[entries[index+1],entries[index]]=[entries[index],entries[index+1]];save();});button('×',tr('Entfernen','Remove'),false,()=>{entries.splice(index,1);save();});box.append(buttons);
        const groupFor=sid=>sid==='__active__'?{available:(attrs.active_source_ids||[attrs.active_source_id]).some(id=>groups[id]?.available),rows:[...new Map((attrs.active_source_ids||[attrs.active_source_id]).flatMap(id=>groups[id]?.rows||[]).map(r=>[r.type,r])).values()]}:groups[sid];const g=groupFor(entry.source_id),types=[['',tr('Bitte auswählen','Please select')],['__all__',tr('Alle Abfallarten','All waste types')],...(g?.rows||[]).slice().sort((a,b)=>(a.waste_group||a.name).localeCompare(b.waste_group||b.name,english?'en':'de')||a.name.localeCompare(b.name,english?'en':'de')).map(r=>[r.type,r.name])];if(entry.type&&!types.some(x=>x[0]===entry.type))types.push([entry.type,tr('Nicht verfügbare Abfallart','Unavailable waste type')]);const sources=[...sourceOptions];if(entry.source_id&&!sources.some(x=>x[0]===entry.source_id))sources.push([entry.source_id,tr('Nicht verfügbare Datenquelle','Unavailable source')]);
        const f=this.nativeForm(v=>{const sid=v.source_id??entry.source_id??'';if(sid!==entry.source_id){entry.source_id=sid;const next=groupFor(sid);entry.type=entry.type==='__all__'||next?.rows?.some(r=>r.type===entry.type)?entry.type:'';}else entry.type=v.type??entry.type??'';if(this.mode==='minimal')entry.count=1;else if(v.count!==undefined)entry.count=Math.min(100,Math.max(1,Number.parseInt(v.count,10)||1));save();});box.append(f);if(g?.rows?.some(r=>r.waste_group))f._ailWasteGroup=types.map(([id,name])=>[id,name,g.rows.find(r=>r.type===id)?.waste_group]);this.configure(f,[choice('source_id',sources),choice('type',types),...(this.mode==='minimal'?[]:[{name:'count',selector:{number:{min:1,max:100,step:1,mode:'box'}}}])],{source_id:entry.source_id||'',type:entry.type||'',...(this.mode==='minimal'?{}:{count:entry.count??1})},x=>({source_id:tr('Datenquelle / Favorit','Data source / favourite'),type:tr('Abfallart','Waste type'),count:tr('Anzahl der Abholungen','Number of collections')}[x.name]));if(entry.source_id&&!this.effective.source_ids.some(id=>(id==='__active__'?attrs.active_source_id:groups[id]?.alias_of||id)===(entry.source_id==='__active__'?attrs.active_source_id:groups[entry.source_id]?.alias_of||entry.source_id)))box.append(node('div','editor-note',tr('Datenquelle oben nicht ausgewählt.','Data source not selected above.')));if(g&&!g.available)box.append(node('div','editor-note',tr('Bitte Datenquelle zuerst importieren.','Import the source first.')));panel.append(box);});
      const add=node('button','add-entry',tr('Weitere Abfallart hinzufügen','Add another waste type'));add.type='button';add.addEventListener('click',()=>{entries.push({source_id:this.effective.source_ids.length===1?this.effective.source_ids[0]:'',type:'',count:1});save();});panel.append(add);
    }
    this.renderSourceFields(groups,english);
  }
  renderSourceFields(groups,english){const tr=(d,e)=>english?e:d,bool=name=>({name,selector:{boolean:{}}}),text=name=>({name,selector:{text:{}}});
    const sourceFields=[bool('show_source')],sourceValues={show_source:this._config.show_source===true},labels={show_source:tr('Quellenangabe anzeigen','Show source')};const names={};
    if(sourceValues.show_source){for(const [id,g] of Object.entries(groups).filter(([,g])=>!g.alias_of)){const k='name_'+encodeURIComponent(id);names[k]=id;sourceFields.push(text(k));labels[k]=g.short_name||g.label;sourceValues[k]=this._config.source_names?.[id]??g.short_name??g.label;}}
    if(!this.sourceForm){this.sourceForm=this.nativeForm(v=>{const patch={source_names:{...this._config.source_names}};patch.show_source=v.show_source===true;for(const [k,id] of Object.entries(this.sourceNameKeys))if(v[k]!==undefined&&v[k]!==this.sourceForm._ailData?.[k])patch.source_names[id]=v[k];this.update(patch);});this.sourcePanel.append(this.sourceForm);}this.sourceNameKeys=names;this.configure(this.sourceForm,sourceFields,sourceValues,f=>labels[f.name]);
  }
}
if(!customElements.get('abfuhrinfolokal-card-editor'))customElements.define('abfuhrinfolokal-card-editor',WasteEditor);
for(const [mode,label] of [['minimal','Minimalansicht'],['compact','Kompaktübersicht'],['preview','Abfuhrvorschau']]){const type=`abfuhrinfolokal-${mode}`;if(!customElements.get(type)){customElements.define(type,class extends WasteCard{static cardMode=mode;constructor(){super();this.mode=mode;}});}window.customCards=window.customCards||[];if(!window.customCards.some(x=>x.type===type))window.customCards.push({type,name:`AbfuhrInfoLokal – ${label}`,description:`AbfuhrInfoLokal: ${label}`,preview:true});}
