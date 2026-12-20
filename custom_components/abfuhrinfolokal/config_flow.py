"""UI-only setup with preview and explicit approval of imported snapshots."""
import logging
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.util import dt as dt_util
from .const import DOMAIN, REVISION
from .data_paths import data_path, relocate_options, relocate_calendar
from .confirmations import CONFIRMATIONS, confirmed, presentation
from .migrations import upgrade, entry_options, backup_payload
from .source import load, error_detail, download
from .local_storage import deletion_candidates, delete_manual_backups, Backup, manual_backup_path, write_manual_backup, manual_backups, backup_timestamp, backup_date, read_upload, persist_calendar, clear_managed_files
from .engine import CATALOG, classify, norm, ordered_waste_names, waste_group, remaining_counts
from .i18n import language, tr
from .navigation import install_navigation
from .settings import PULSE_CHOICES, dashboard_defaults, reminders, new_reminder, normalized_types, image_url, warning_settings, channels, reset_types, controls, card_controls, status_settings, PREVIEW_PERIODS, ALL_AREAS, WARNING_FIELDS, notification_areas, warning_profile
from .images import save_image,remove_image,standard_images,catalog_metadata
from .sources import calendar_display_name, migrate, project, commit_source, future, combine, importable, KINDS, active_id, active_ids, select_active, find_source, source_kind, source_labels, shared_mappings
from .calendar_discovery import same_calendar
from .url_analysis import CONSENT, EVENTS, set_consent, recognition
from .schedule_rules import POSITIONS,SIZES,INTERVALS,auto_settings,warning_schedule,manual_values,integer,clock
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.helpers.storage import Store
from copy import deepcopy
_LOGGER=logging.getLogger(__name__)

class ImportSteps:
    def async_show_form(self, **kwargs):
        # Pass presentation metadata separately from native validated selector values.
        import json
        step=kwargs.get('step_id'); lang=language(self.hass)
        if step in CONFIRMATIONS:
            kwargs['description_placeholders']={**kwargs.get('description_placeholders',{}),**presentation(step,lang)}
        if step in ('mapping','types','image_assign','rules_add','rules_unmapped','rules','manual_detail','history_filter','reminder_new','reminder_detail','types_reset','dashboard_compact'):
            names=ordered_waste_names(self.opts,lang)
            kwargs['description_placeholders']={**kwargs.get('description_placeholders',{}),'waste_groups':json.dumps({k:waste_group(k,v,lang) for k,v in names.items()},ensure_ascii=False)}
        return super().async_show_form(**kwargs)

    def _source_labels(self):
        return source_labels(self.opts,language(self.hass),lambda loc:calendar_display_name(self.hass,loc))

    def _schema(self):
        calendars=[]
        for item in er.async_get(self.hass).entities.values():
            if item.domain=='calendar' and item.platform=='local_calendar' and not item.disabled_by:
                state=self.hass.states.get(item.entity_id)
                calendars.append({'value':item.entity_id,'label':state.name if state else item.name or item.original_name or item.entity_id})
        return calendars

    async def async_step_source(self,user_input=None):
        if user_input is not None:
            self.opts=dict(self.opts,source=user_input['source']); self.opts.pop('member',None)
            return await self.async_step_location()
        return self.async_show_form(step_id='source',data_schema=vol.Schema({vol.Required('source',default=self.opts.get('source','calendar')):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':tr(self.hass,k)} for k in ('calendar','file','url')],mode='list'))}))

    async def async_step_location(self,user_input=None):
        if self.opts['source']=='url':return await self.async_step_location_url(user_input)
        errors={}; calendars=self._schema() if self.opts['source']=='calendar' else []
        if self.opts['source']=='calendar' and not calendars:
            return self.async_show_form(step_id='no_calendar',data_schema=vol.Schema({}),last_step=False)
        if user_input is not None:
            self.pending_source_name=user_input.get('source_display_name','').strip()[:100]
            self.opts.pop('member',None)
            self.pending_calendar=None; self.pending_download=None;self.local_receipt=None;self.local_folder=None
            if self.opts['source']=='file' and user_input.get('file'):
                try:self.pending_calendar=await self.hass.async_add_executor_job(self._receive_calendar,user_input['file'])
                except Exception as exc:return self._import_error(exc)
                self.opts['location']=''
            else:
                self.opts['location']=relocate_calendar(self.hass,user_input.get('location','')) if self.opts['source']=='file' else user_input.get('location','')
                if self.opts['source']=='file' and self.opts['location']:
                    from pathlib import Path
                    from .local_file import read_local,referenced
                    path=self.opts['location'];root=self.hass.config.path()
                    # Only offer a destructive one-time import for existing entries;
                    # HA owns the initial entry creation and its persistence.
                    delete=user_input.get('delete_local') is True
                    if delete and not isinstance(self,AbfuhrOptions):return self._import_error(ValueError('Deletion requires an existing entry'))
                    if Path(path).suffix.lower()=='.ics':
                        try:raw,receipt=await self.hass.async_add_executor_job(read_local,root,path)
                        except (OSError,ValueError) as exc:
                            if delete:return self._import_error(exc)
                        else:
                            self.local_folder=str(Path(receipt['path']).parent)
                            if delete:
                                old=dict(self.config_entry.data)|dict(self.config_entry.options)
                                if await self.hass.async_add_executor_job(referenced,root,receipt['path'],[old]):
                                    return self._import_error(ValueError('Calendar file is still used by a source'))
                                self.pending_calendar=raw;self.local_receipt=receipt
                    elif delete:return self._import_error(ValueError('Choose an ICS file'))
            if not self.opts['location'] and self.pending_calendar is None:return self._import_error(ValueError('Invalid source'))
            return await self._read()
        default='' 
        if self.opts['source']=='calendar':
            field=selector.SelectSelector(selector.SelectSelectorConfig(options=calendars,mode='dropdown'))
            default=self.opts.get('location') if self.opts.get('location') in {c['value'] for c in calendars} else calendars[0]['value']
        else: field=str
        if self.opts['source']=='file':
            schema={vol.Optional('location',default=default):str,vol.Optional('source_display_name',default=getattr(self,'pending_source_name','')):str}
            if isinstance(self,AbfuhrOptions):schema[vol.Optional('delete_local',default=False)]=bool
            schema[vol.Optional('file')]=selector.FileSelector(selector.FileSelectorConfig(accept='.ics,.zip'))
            return self.async_show_form(step_id='location_file',data_schema=vol.Schema(schema),errors=errors,description_placeholders={'file_picker_start':self.opts.get('last_ics_folder','')})
        return self.async_show_form(step_id='location_calendar',data_schema=vol.Schema({vol.Required('location',default=default):field,vol.Optional('source_display_name',default=getattr(self,'pending_source_name','')):str}),errors=errors)
    async def async_step_location_calendar(self,user_input=None):return await self.async_step_location(user_input)

    def _favorites(self):return self.opts.get('url_favorites',{})

    async def _check_address(self,url):
        """Explicit check only; cache verified bytes for this flow and exact URL."""
        url=url.strip() if isinstance(url,str) else ''; self.checked_url=None; self.pending_download=None; self.valid_members=[];self.address_details=None
        from .calendar_discovery import discover
        diagnostics=[];self.discovered=await discover(self.hass,url,download=download,diagnostics=diagnostics);self.address_unreachable=not diagnostics
        if not self.discovered:return 0
        first=self.discovered[0];raw=first['raw'];self.valid_members=[c['member'] for c in self.discovered if c['url']==first['url']]
        self.checked_url=url;self.pending_download=raw
        # Comparison is read-only. A valid calendar may have no additional occurrences.
        try:
            today=dt_util.now().date();existing=[];options=deepcopy(self.opts)
            sources=options.get('sources',{})
            for candidate in self.discovered:
                key=find_source(options,'url',candidate['url'],candidate.get('member'))
                src=sources.get(key,{})
                options={**self.opts,'mappings':deepcopy(src.get('mappings',{}))}
                existing=src.get('snapshot',[])
                rows=future(candidate['events'],today)
                unmapped=any(norm(e['title']) not in options.get('mappings',{}) and len(classify(e,options.get('mappings',{}),options.get('rules',[])))!=1 for e in rows)
                _,counts=combine(future(existing,today),importable(rows,options),options,True)
                candidate['details']={**counts,'unmapped':unmapped}
            self.address_details=self.discovered[0].get('details')
        except Exception:
            # Keep validation success; do not report an unverified count as zero.
            self.address_details=None
        return len(self.discovered)

    def _calendar_label(self,c):
        from urllib.parse import urlsplit,parse_qsl
        years=' / '.join(map(str,c['years'])) or ('Kalender' if language(self.hass)=='de' else 'Calendar')
        member=c.get('member') or urlsplit(c['url']).path.rsplit('/',1)[-1] or 'ICS'
        locations=sorted({e.get('location','') for e in c['events'] if e.get('location')});location=(' – '+locations[0][:80]) if len(locations)==1 else ''
        area=' / '.join(v[:64] for k,v in parse_qsl(urlsplit(c['url']).query) if any(x in k.lower() for x in ('gebiet','district','zone','region','ort','area','bezirk','struktur')) and v)
        return years+' – '+member+location+(' – '+area if area else '')

    def _favorite_schema(self,step,values,errors=None,status=None):
        import json
        schema={}
        if step=='location_url':
            schema[vol.Required('favorite',default=values.get('favorite','__none__'))]=self._select_favorites()
        else:schema[vol.Required('name',default=values.get('name',''))]=selector.TextSelector()
        schema[vol.Required('location',default=values.get('location',''))]=selector.TextSelector()
        default_choice='0'
        if status and len(getattr(self,'discovered',[]))>1:
            fav=self._favorites().get(values.get('favorite') or getattr(self,'favorite_key',None),{})
            default_choice=next((str(i) for i,c in enumerate(self.discovered) if c['url']==fav.get('url') and c['member']==fav.get('member')),'0')
            default_choice=str(values.get('calendar_choice',default_choice))
            schema[vol.Optional('calendar_choice',default=default_choice)]=self._select({str(i):self._calendar_label(c)+f' ({i+1})' for i,c in enumerate(self.discovered)})
        if step=='location_url':schema[vol.Optional('source_display_name',default=values.get('source_display_name',''))]=str
        if step=='location_url':schema[vol.Optional('save_favorite',default=bool(values.get('favorite') in self._favorites() or values.get('save_favorite',False)))]=bool
        schema[vol.Optional('share_url',default=values.get('share_url',False))]=bool
        from .url_analysis import consent_text
        label,hint=consent_text(language(self.hass))
        from .local_calendar_import import issue_preview
        verified_url=values.get('location') if getattr(self,'checked_url',None)==values.get('location') else None
        local_import=issue_preview(self.hass,self.discovered,self._calendar_label,verified_url,getattr(self,'flow_id',None)) if status else {}
        self.analysis_token=local_import.get('token') if status else None
        return self.async_show_form(step_id=step,data_schema=vol.Schema(schema),errors=errors or {},description_placeholders={'local_calendar_import':json.dumps(local_import,ensure_ascii=False),'analysis_label':label,'analysis_hint':hint,'favorite_urls':json.dumps({k:v.get('discovery_url') or v['url'] for k,v in self._favorites().items()}),'approved_urls':json.dumps(list(self.opts.get(CONSENT,{}))),'address_count':str(status) if status is not None else '', 'address_unreachable':'1' if status==0 and getattr(self,'address_unreachable',False) else '', 'address_details':json.dumps(getattr(self,'address_details',None)) if status else '', 'calendar_choices':json.dumps([{ 'id':str(i),'label':self._calendar_label(c)+(f' ({i+1})' if len(self.discovered)>1 else ''),'details':c.get('details')} for i,c in enumerate(getattr(self,'discovered',[]))]) if status else '[]','calendar_selected':default_choice})

    def _select_favorites(self):
        choices={'__none__':tr(self.hass,'choose_favorite'),**{k:v['name'] for k,v in self._favorites().items()}}
        return selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in choices.items()],mode='dropdown'))

    async def async_step_location_url(self,user_input=None):
        if user_input is None:return self._favorite_schema('location_url',{})
        values=dict(user_input); url=values.get('location','');url=url.strip() if isinstance(url,str) else ''
        values['location']=url
        favorite=self._favorites().get(values.get('favorite'))
        if favorite and url in (favorite.get('url'),favorite.get('discovery_url')):values['save_favorite']=True
        if values.pop('ail_check',False):
            count=await self._check_address(url)
            return self._favorite_schema('location_url',values,status=count)
        if not url:return self._favorite_schema('location_url',values,{'location':'invalid_address'})
        verified=values.pop('ail_cache_ok',False)
        if getattr(self,'checked_url',None)!=url or getattr(self,'pending_download',None) is None or not (verified or 'calendar_choice' in values):
            if not await self._check_address(url):return self._favorite_schema('location_url',values,{'location':'invalid_address'},0)
            if len(self.discovered)>1:return self._favorite_schema('location_url',values,status=len(self.discovered))
        chosen=self._chosen_calendar(values)
        if chosen is None:return self._favorite_schema('location_url',values,status=len(self.discovered))
        self.pending_source_name=values.get('source_display_name','').strip()[:100]
        self.analysis_draft=(url,values.get('share_url',False),recognition(url,self.discovered,chosen))
        self.opts['location']=chosen['url'];self.opts.pop('discovery_url',None);
        if url!=chosen['url'] and not same_calendar(url,chosen['url']):self.opts['discovery_url']=url
        self.opts.pop('member',None);self.pending_calendar=None;self.pending_download=chosen['raw']
        if chosen['member']:self.opts['member']=chosen['member']
        self.favorite_import=values.get('favorite','') if values.get('save_favorite') else None
        if self.favorite_import=='__none__':self.favorite_import=''
        self.favorite_name=None
        if self.favorite_import=='' or (self.favorite_import is not None and self.favorite_import not in self._favorites()):
            self.favorite_import='';return await self.async_step_favorite_import_name()
        return await self._read()

    def _chosen_calendar(self,values):
        candidates=getattr(self,'discovered',[])
        if not candidates:return None
        choice=values.get('calendar_choice')
        if choice is None and len(candidates)>1:return None
        try:
            if choice is not None and (not isinstance(choice,str) or not choice.isdigit()):return None
            return candidates[int(choice or '0')]
        except (ValueError,TypeError,IndexError):return None

    async def async_step_favorite_import_name(self,user_input=None):
        if user_input is not None:
            name=user_input['name'].strip()
            if 0<len(name)<=100 and not any(v['name'].casefold()==name.casefold() for v in self._favorites().values()):
                self.favorite_name=name;return await self._read()
            errors={'name':'invalid_favorite_name'}
        else:errors={}
        return self.async_show_form(step_id='favorite_import_name',data_schema=vol.Schema({vol.Required('name'):str}),errors=errors)

    def _commit_import_favorite(self):
        key=getattr(self,'favorite_import',None)
        if key is None or self.opts.get('source')!='url':return
        from uuid import uuid4
        favorites=self.opts.setdefault('url_favorites',{})
        name=getattr(self,'favorite_name',None) if not key else favorites.get(key,{}).get('name')
        if name:favorites[key or uuid4().hex]={'name':name,'url':self.opts['location'],**({'discovery_url':self.opts['discovery_url']} if self.opts.get('discovery_url') else {}),**({'member':self.opts['member']} if self.opts.get('member') else {})}

    async def async_step_location_file(self,user_input=None):return await self.async_step_location(user_input)
    def _receive_calendar(self,file_id):
        with process_uploaded_file(self.hass,file_id) as path:return read_upload(path)

    async def async_step_no_calendar(self,user_input=None):
        return await self.async_step_source()

    async def _read(self):
        try:
            if getattr(self,'pending_calendar',None) is not None:
                from .source import parse_raw
                self.events,members=await parse_raw(self.hass,self.pending_calendar,self.opts)
            elif self.opts['source']=='url':
                from .source import parse_raw
                if getattr(self,'pending_download',None) is None:self.pending_download=await download(self.hass,self.opts['location'])
                self.events,members=await parse_raw(self.hass,self.pending_download,self.opts)
            else:self.events,members=await load(self.hass,self.opts)
        except Exception as exc:
            return self._import_error(exc)
        if members:
            self.members=members
            return await self.async_step_member()
        key=find_source(self.opts,self.opts['source'],self.opts.get('location',''),self.opts.get('member'))
        if key:self.opts['mappings'].update(self.opts['sources'][key].get('mappings',{}))
        today=dt_util.now().date(); self.ignored_past=len(self.events)-len(future(self.events,today));self.events=future(self.events,today)
        return await self.async_step_mapping()

    def _import_error(self,exc):
        detail=error_detail(exc,language(self.hass))
        if self.opts.get('source')=='url' and isinstance(exc,ValueError) and str(exc)=='Invalid VCALENDAR':
            detail+=(' – Möglicherweise wurde der Kalender noch nicht veröffentlicht.' if language(self.hass)=='de' else ' – The calendar may not have been published yet.')
        # User-correctable import errors are reported in the dialog only.
        return self.async_show_form(step_id='import_error',data_schema=vol.Schema({}),description_placeholders={'detail':detail},last_step=False)

    async def async_step_import_error(self,user_input=None):
        return await self.async_step_location()

    async def async_step_member(self,user_input=None):
        if user_input is not None:
            self.opts['member']=user_input['member']; return await self._read()
        return self.async_show_form(step_id='member',data_schema=vol.Schema({vol.Required('member'):vol.In(self.members)}))

    async def async_step_mapping(self,user_input=None):
        mappings={**shared_mappings(self.opts),**self.opts.get('mappings',{})}; self.opts['mappings']=mappings; rules=self.opts.get('rules',[])
        key=find_source(self.opts,self.opts['source'],self.opts.get('location',''),self.opts.get('member'))
        for k,v in self.opts.get('sources',{}).get(key,{}).get('mappings',{}).items():mappings.setdefault(k,v)
        unique={norm(e['title']):e for e in self.events}; pending=[(k,e) for k,e in sorted(unique.items()) if k not in mappings]
        if not pending: return await self.async_step_preview()
        # Bounded form, one batch of titles at a time; user sees real names only here.
        pending=pending[:20]; lang=language(self.hass); idx=0 if lang=='de' else 1
        choices=[{'value':'__ignore__','label':tr(self.hass,'ignore')},{'value':'__new__','label':tr(self.hass,'new_type')}]+[{'value':k,'label':v} for k,v in ordered_waste_names(self.opts,lang).items()]
        if user_input is not None:
            for k,e in pending:
                v=user_input[e['title']]
                if v=='__new__':
                    import hashlib
                    v='custom_'+hashlib.sha256(k.encode()).hexdigest()[:10]
                    self.opts.setdefault('types',{})[v]={'name':e['title'][:100],'default_name':e['title'][:100],'color':'#78909c'}
                mappings[k]=None if v=='__ignore__' else v
                self.opts.setdefault('title_mappings',shared_mappings(self.opts))[k]=mappings[k]
                for src in self.opts.get('sources',{}).values():
                    if k in src.get('mappings',{}):src['mappings'][k]=mappings[k]
            self.opts['mappings']=mappings
            return await self.async_step_mapping()
        schema={}
        import re
        def cycle(key):
            m=re.search(r'(\d+)(?:woechentlich|weekly|weeks?)',key)
            return m.group(1) if m else None
        rest_cycles={cycle(k) for k,e in unique.items() if classify(e,mappings,rules)==['restmuell'] and cycle(k)}
        rest_cycles.update(cycle(k) for k,v in mappings.items() if v=='restmuell' and cycle(k))
        for k,e in pending:
            c=classify(e,mappings,rules); default=c[0] if len(c)==1 else None
            # If multiple residual-waste cycles coexist, require a deliberate choice.
            if default=='restmuell' and cycle(k) and len(rest_cycles)>1:default=None
            # Native forms display dynamic field keys as labels. Keep title readable.
            schema[vol.Required(e['title'],default=default) if default is not None else vol.Required(e['title'])]=selector.SelectSelector(selector.SelectSelectorConfig(options=choices,mode='dropdown'))
        return self.async_show_form(step_id='mapping',data_schema=vol.Schema(schema))

    async def async_step_preview(self,user_input=None):
        today=dt_util.now().date(); candidates=future(self.events,today); current=importable(candidates,self.opts)
        if getattr(self,'pending_calendar',None) is not None:
            from hashlib import sha256
            from pathlib import Path
            loc=str(Path(data_path(self.hass,'calendars'))/(sha256(self.pending_calendar).hexdigest()+('.zip' if self.pending_calendar.startswith(b'PK') else '.ics')))
            key=find_source(self.opts,'file',loc,self.opts.get('member'))
        else:key=find_source(self.opts,self.opts['source'],self.opts.get('location',''),self.opts.get('member'))
        self.opts['snapshot']=deepcopy(self.opts.get('sources',{}).get(key,{}).get('snapshot',[]))
        old=self.opts.get('snapshot',[]); historic=[e for e in old if e['date']<today.isoformat()]; existing=[e for e in future(old,today) if self.opts.get('mappings',{}).get(norm(e['title']),'__unmapped__') is not None]
        _,counts=combine(existing,current,self.opts,True)
        choices={}
        if isinstance(self,AbfuhrOptions) and key is None and current:
            previous=getattr(self,'previous_active',active_id(self.opts))
            selected=active_ids(self.opts) if 'active_source_ids' in self.opts else [previous]
            groups=self._central_groups(selected)
            choices={'area:'+g['id']:g['name'] for g in groups}
        area=(user_input or {}).get('import_area','none')
        if area!='none' and (not isinstance(area,str) or area not in choices):
            result=await self.async_step_preview()
            result['errors']={'base':'invalid_input'}
            return result
        if user_input is not None:
            if not confirmed('preview',language(self.hass),user_input):return await self.async_step_preview()
            if getattr(self,'preview_day',today)!=today:return await self.async_step_preview()
            if isinstance(self,AbfuhrOptions):
                rt=self.config_entry.runtime_data
                async with rt.lock:await self._backup('before_import',rt.options)
            original=deepcopy(self.opts)
            managed_path=None
            if getattr(self,'pending_calendar',None) is not None:
                self.opts['location']=await self.hass.async_add_executor_job(persist_calendar,data_path(self.hass,'calendars'),self.pending_calendar)
                managed_path=self.opts['location']
            if self.opts['source']!='calendar':
                from .engine import dedup
                merged,_=combine(existing,current,self.opts,user_input.get('ignore_existing',True))
                self.opts['snapshot']=dedup(historic+merged)
            else:self.opts['snapshot']=[]
            if self.opts['source']=='file' and getattr(self,'local_folder',None):self.opts['last_ics_folder']=self.local_folder
            self._commit_import_favorite()
            if self.opts['source']=='url' and getattr(self,'analysis_draft',None):
                from .local_calendar_import import analysis_attempted, claim_analysis
                address,enabled,result=self.analysis_draft
                token=getattr(self,'analysis_token',None)
                if not (enabled and token and analysis_attempted(self.hass,token,address)):
                    if enabled and token:claim_analysis(self.hass,token,address)
                    set_consent(self.opts,address,enabled,result)
                self.analysis_draft=None
            from .sources import source_id
            key=source_id(self.opts,self.opts['source'],self.opts['location'],self.opts.get('member'))
            name=getattr(self,'pending_source_name','')
            if name:
                self.opts.setdefault('source_display_names',{})[key]=name
            self.opts=commit_source(self.opts,self.opts['source'],getattr(self,'previous_active',None))
            if area!='none':
                from .source_switch import update_switch,validate_groups
                group=next(g for g in groups if 'area:'+g['id']==area)
                group['sources'].append(key)
                validate_groups(groups,self.opts['sources'])
                update_switch(self.opts,{'groups':groups})
                # Keep the existing area representative and the primary source.
                selected=[k for k in selected if k in self.opts['sources']]
                if not any(k in selected for k in group['sources']):
                    selected.append(group['active'])
                self.opts=select_active(self.opts,selected)
            if isinstance(self,AbfuhrOptions):
                receipt=getattr(self,'local_receipt',None)
                self.local_receipt=None # consume consent exactly once, never on a later retry
                result=await self._save_and_return('source_menu',commit_projection=False)
                if result.get('errors'):
                    self.opts=original
                    return result
                if original['source']=='calendar':
                    # Bridge the time until HA reloads the newly added live calendar.
                    # Never persist a snapshot for a live HA source.
                    if not hasattr(self,'_imported_live'):
                        self._imported_live={}
                    self._imported_live[key]=current
                if receipt and result.get('type')=='menu' and not result.get('errors'):
                    # Only after successful option commit and a durable recovery copy.
                    await self._complete_local_cleanup(receipt,managed_path,counts['new'])
                return result
            return self._finish_import()
        self.preview_day=today
        dates=sorted(e['date'] for e in current); types={}
        for e in current:
            for k in classify(e,self.opts.get('mappings',{}),self.opts.get('rules',[])):types[k]=types.get(k,0)+1
        idx=0 if language(self.hass)=='de' else 1
        names=[(self.opts.get('types',{}).get(k,{}).get('name') or (CATALOG[k][idx] if k in CATALOG else k),v) for k,v in types.items()]
        summary='  \n'.join(f'{name}: {v}' for name,v in sorted(names,key=lambda x:x[0].casefold())) or '–'
        def display_date(value):
            from datetime import date
            day=date.fromisoformat(value)
            return day.strftime('%d.%m.%Y' if idx==0 else '%Y-%m-%d')
        schema={}
        if choices:
            options={'none':'Keine Zuordnung' if idx==0 else 'No assignment',**choices}
            schema[vol.Optional('import_area',default='none')]=self._select(options)
        schema.update({vol.Required('confirm',default=False):bool})
        schema[vol.Optional('ignore_existing',default=True)]=bool
        return self.async_show_form(step_id='preview',data_schema=vol.Schema(schema),description_placeholders={'count':str(len(dates)),'first':display_date(dates[0]) if dates else '–','last':display_date(dates[-1]) if dates else '–','types':summary,'new':str(counts['new']),'existing':str(counts['existing']),'changed':str(counts['changed']),'past':str(getattr(self,'ignored_past',0)+len(self.events)-len(candidates))})

@install_navigation
class AbfuhrConfigFlow(ImportSteps,config_entries.ConfigFlow,domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        await self.async_set_unique_id(DOMAIN); self._abort_if_unique_id_configured()
        self.opts={'cutoff':'12:00','mode':'either','warning_amount':4,'warning_unit':'count','warning_repeat':'daily','warning_enabled':True,'history_months':24,'reminders':[]}
        return await self.async_step_source()
    def _finish_import(self):
        return self.async_create_entry(title='AbfuhrInfoLokal',data=upgrade('options',self.opts))
    @staticmethod
    def async_get_options_flow(config_entry):
        return AbfuhrOptions()

@install_navigation
class AbfuhrOptions(ImportSteps,config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        self.opts=relocate_options(self.hass,migrate(entry_options(dict(self.config_entry.data),dict(self.config_entry.options))))
        return self.async_show_menu(step_id='init',menu_options=['source_menu','waste_menu','manual_menu','times','reminders','dashboard','images','history','about'])
    def _finish_import(self):
        if self.opts.get('source') in KINDS and self.opts.get('location'):self.opts=commit_source(self.opts,self.opts['source'],active_id(self.opts))
        return self.async_create_entry(title='',data=self.opts)
    async def _complete_local_cleanup(self,receipt,managed_path,new_count):
        from .local_file import delete_verified
        try:
            if not new_count or not managed_path:raise ValueError('No new collections')
            manager=getattr(self.hass,'config_entries',None)
            if manager is None or dict(self.config_entry.options)!=self.opts:raise ValueError('Import not committed')
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('after_import',self.opts)
            backup=self._backup_file('after_import');expected=deepcopy(self.opts)
            def checkpoint():
                saved=backup.load()
                return bool(saved and saved.get('options')==expected)
            entries=getattr(manager,'async_entries',None)
            all_options=[dict(e.data)|dict(e.options) for e in entries(DOMAIN)] if callable(entries) else [expected]
            await self.hass.async_add_executor_job(delete_verified,self.hass.config.path(),receipt,managed_path,all_options,checkpoint)
        except (OSError,ValueError,TypeError,RuntimeError,AttributeError):
            # Never undo a successful import; retain the source on uncertainty.
            return False
        return True

    async def _save_and_return(self,parent,*,commit_projection=True):
        """Commit settings before returning to the owning menu, keeping drafts coherent."""
        manager=getattr(self.hass,'config_entries',None)
        if manager is None:return self._finish_import() if commit_projection else self.async_create_entry(title='',data=self.opts)
        if commit_projection and self.opts.get('source') in KINDS and self.opts.get('location'):
            self.opts=commit_source(self.opts,self.opts['source'],active_id(self.opts))
        try:
            manager.async_update_entry(self.config_entry,options=deepcopy(self.opts))
        except Exception as exc:
            _LOGGER.warning('Could not save options (%s)',type(exc).__name__)
            frames=getattr(self,'_ail_frames',[])
            if not frames:raise
            return {**frames[-1]['step'],'errors':{'base':'save_failed'}}
        for frame in getattr(self,'_ail_frames',[]):
            frame['state']['opts']=deepcopy(self.opts)
        return await getattr(self,'async_step_'+parent)()
    async def async_step_source_menu(self,user_input=None):
        return self.async_show_menu(step_id='source_menu',menu_options=['source_calendar','source_file','source_url','auto_update']+(['analysis_revoke'] if self.opts.get(CONSENT) else [])+['data_sources','source_active','source_preview','favorites'])
    async def async_step_data_sources(self,user_input=None):
        self.delete_source_key=None
        return self.async_show_menu(step_id='data_sources',menu_options=['source_manage','source_delete'])

    async def async_step_source_delete(self,user_input=None):
        from .source_delete import deletable
        self.delete_source_key=None
        labels={key:label for key,label in self._source_labels().items() if deletable(self.opts,key)}
        if not labels:
            if user_input is not None:return await self.async_step_data_sources()
            return self.async_show_form(step_id='source_delete_empty',data_schema=vol.Schema({}))
        if user_input is not None:
            key=user_input.get('source_id')
            if isinstance(key,str) and key in labels:
                self.delete_source_key=key
                self.delete_entry_snapshot=deepcopy(dict(self.config_entry.options))
                return await self.async_step_source_delete_confirm()
        return self.async_show_form(step_id='source_delete',data_schema=vol.Schema({
            vol.Required('source_id'):self._select(labels)}),errors={'base':'invalid_input'} if user_input is not None else {})

    async def async_step_source_delete_empty(self,user_input=None):
        return await self.async_step_data_sources()

    async def async_step_source_delete_confirm(self,user_input=None):
        from .source_delete import deletable,commit
        key=getattr(self,'delete_source_key',None)
        if not deletable(self.opts,key):
            return await self.async_step_source_delete()
        if confirmed('source_delete_confirm',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            try:
                async with rt.lock:
                    current=relocate_options(self.hass,migrate(entry_options(dict(self.config_entry.data),dict(self.config_entry.options))))
                    if (dict(self.config_entry.options)!=self.delete_entry_snapshot or
                        not deletable(current,key) or current!=self.opts or getattr(rt,'closed',False)):
                        self.opts=current
                        result=await self.async_step_source_delete()
                        result['errors']={'base':'source_changed'}
                        return result
                    await commit(self,rt,current,key,dt_util.now())
            except Exception as exc:
                _LOGGER.warning('Source deletion failed (%s)',type(exc).__name__)
                result=await self.async_step_source_delete()
                result['errors']={'base':'save_failed'}
                return result
            getattr(self,'_imported_live',{}).pop(key,None)
            for frame in getattr(self,'_ail_frames',[]):
                frame['state']['opts']=deepcopy(self.opts)
            return await self.async_step_data_sources()
        return self.async_show_form(step_id='source_delete_confirm',
            data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),
            description_placeholders={'source_name':self._source_labels()[key]})

    async def async_step_source_manage(self,user_input=None):
        labels=self._source_labels()
        if user_input is not None and user_input.get('source_id') in labels:
            self.selected_source_name_id=user_input['source_id']
            return await self.async_step_source_rename()
        if not labels:return await self.async_step_empty_list()
        return self.async_show_form(step_id='source_manage',data_schema=vol.Schema({vol.Required('source_id'):self._select(labels)}),errors={'base':'invalid_input'} if user_input is not None else {})
    async def async_step_source_rename(self,user_input=None):
        key=getattr(self,'selected_source_name_id',None)
        if key not in self._source_labels():return await self.async_step_source_manage()
        if user_input is not None:
            name=user_input.get('source_display_name','').strip()
            if len(name)<=100:
                rt=getattr(self.config_entry,'runtime_data',None)
                manager=getattr(self.hass,'config_entries',None)
                def apply_name():
                    names=self.opts.setdefault('source_display_names',{})
                    if name:names[key]=name
                    else:names.pop(key,None)
                if manager is not None and rt is not None:
                    async with rt.lock:
                        # Merge only the name into the latest persisted data; a calendar
                        # may have refreshed while the rename dialog was open.
                        self.opts=relocate_options(self.hass,migrate(entry_options(dict(self.config_entry.data),dict(self.config_entry.options))))
                        if key not in self._source_labels():return await self.async_step_source_manage()
                        apply_name()
                        return await self._save_and_return('data_sources',commit_projection=False)
                apply_name()
                return await self._save_and_return('data_sources',commit_projection=False)
        return self.async_show_form(step_id='source_rename',data_schema=vol.Schema({vol.Optional('source_display_name',default=self.opts.get('source_display_names',{}).get(key,'')):str}),description_placeholders={'source_name':self._source_labels()[key]},errors={'base':'invalid_input'} if user_input is not None else {})
    async def async_step_analysis_revoke(self,user_input=None):
        if confirmed('analysis_revoke',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            self.opts[CONSENT]={};self.opts[EVENTS]={};return await self._save_and_return('source_menu')
        return self.async_show_form(step_id='analysis_revoke',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    def _switch_fields(self, draft=None):
        """Both entry points use the same schema and stored switch configuration."""
        import json
        from .source_switch import switch_settings
        cfg={**switch_settings(self.opts),**(draft or {})}
        groups=cfg.get('groups',[])
        return {vol.Required('enabled',default=cfg['enabled']):bool,
                vol.Optional('groups',default=groups if isinstance(groups,str) else json.dumps(groups,ensure_ascii=False)):selector.TextSelector(),
                **self._channel_schema(cfg)}

    def _apply_switch(self, target, draft):
        """Validate once, update a private draft only; never commit partial settings."""
        from .source_switch import validate_groups, switch_settings, update_switch
        old=switch_settings(target)
        fields={k:v for k,v in draft.items() if k in ('enabled','groups','channels','mobile_targets','script_targets')}
        cfg={**old,**fields}
        groups=validate_groups(cfg.get('groups',[]),migrate(target)['sources'])
        if cfg['enabled'] and cfg.get('channels') and not self._valid_channels(cfg):
            return 'invalid_targets'
        if 'groups' in fields:fields['groups']=groups
        update_switch(target,fields)
        return None

    def _central_groups(self, selected):
        """Use the same explicit and legacy areas in management and import."""
        groups=deepcopy(self.opts.get('source_switch',{}).get('groups',[]))
        assigned={k for group in groups for k in group['sources']}
        labels=self._source_labels()
        for key in selected:
            if key in labels and key not in assigned:
                gid='legacy_'+key
                while any(g['id']==gid for g in groups):
                    gid+='_'
                groups.append({'id':gid,'name':labels[key][:100],'sources':[key],'active':key})
        return groups

    def _switch_form(self, step, draft=None, error=None):
        import json
        from .source_switch import switch_settings
        cfg=switch_settings(self.opts)
        rt=getattr(getattr(self,'config_entry',None),'runtime_data',None)
        models=getattr(rt,'source_models',{})
        labels=self._source_labels()
        counts={k:sum(1 for r in v.get('upcoming',[]) if r.get('days',-1)>=0 and not r.get('manual_id')) for k,v in models.items()}
        # A missing runtime model is not evidence that an imported snapshot is empty.
        for k,src in migrate(self.opts)['sources'].items():
            if k not in counts:
                counts[k]=len({(e['date'],e['title']) for e in getattr(self,'_imported_live',{}).get(k,src.get('snapshot',[])) if e['date']>=dt_util.now().date().isoformat()})
        occurrences={k:sorted({r['id'] for r in v.get('upcoming',[]) if r.get('days',-1)>=0 and not r.get('manual_id') and not r.get('unmapped') and r.get('id')}) for k,v in models.items()}
        for k,src in migrate(self.opts)['sources'].items():
            if k not in occurrences:
                target=project(migrate(self.opts),k)
                occurrences[k]=sorted({f'{types[0]}:{e["date"]}' for e in getattr(self,'_imported_live',{}).get(k,src.get('snapshot',[])) if e['date']>=dt_util.now().date().isoformat() for types in [classify(e,target.get('mappings',{}),target.get('rules',[]))] if len(types)==1})
        manual_counts={g['id']:sum(1 for v in self.opts.get('manual_collections',{}).values() if v.get('area_id')==g['id'] and v.get('date','')>=dt_util.now().date().isoformat()) for g in cfg.get('groups',[])}
        placeholders={'group_sources':json.dumps(labels,ensure_ascii=False),'group_counts':json.dumps(counts),'group_occurrences':json.dumps(occurrences),'group_manual_counts':json.dumps(manual_counts)}
        if step=='source_active':
            current=self._central_groups(active_ids(self.opts))
            raw=(draft or {}).get('groups',current)
            fields={vol.Optional('groups',default=raw if isinstance(raw,str) else json.dumps(raw,ensure_ascii=False)):selector.TextSelector(),**self._channel_schema({**cfg,**(draft or {})})}
            placeholders.update(central_areas='1',group_url_sources=json.dumps([k for k,v in migrate(self.opts)['sources'].items() if source_kind(k,v)=='url']),group_url_default='1' if self.opts.get('auto_update',{}).get('enabled') else '0')
        else:fields=self._switch_fields(draft)
        return self.async_show_form(step_id=step,data_schema=vol.Schema(fields),errors={'base':error} if error else {},description_placeholders=placeholders)

    async def _save_switch_form(self, step, user_input):
        """Apply both forms atomically; the active-list form also edits the selection."""
        try:
            target=deepcopy(self.opts)
            central=step=='source_active' and 'active_source' not in user_input
            if central:user_input={**user_input,'enabled':True}
            error=self._apply_switch(target,user_input)
            if error:return self._switch_form(step,user_input,error)
            current=active_ids(self.opts)
            if central:
                groups=target['source_switch'].get('groups',[])
                kept={g['id'] for g in groups}
                if any(v.get('area_id') and v['area_id'] not in kept for v in target.get('manual_collections',{}).values()):return self._switch_form(step,user_input,'area_has_manual')
                selected=[g['active'] for g in groups]
                # Preserve the old primary if it is still a member of its area.
                primary=active_id(self.opts)
                if primary in selected:selected=[primary]+[k for k in selected if k!=primary]
                if not selected:return self._switch_form(step,user_input,'invalid_input')
                # Explicit area URL settings do not rewrite unrelated global defaults.
            elif step=='source_active':
                raw=user_input.get('active_source',[])
                selected=[raw] if isinstance(raw,str) else raw
            else:
                selected=list(current)
            groups=target['source_switch'].get('groups',[])
            # In the standalone form, a changed active member of an already active
            # area changes its selection. In the combined form, the chips are the
            # authoritative selection; the shared editor keeps them synchronized.
            if step=='source_switch' and 'groups' in user_input:
                for g in groups:
                    matches=[k for k in selected if k in g['sources']]
                    if len(matches)>1:raise ValueError('Multiple active sources in area')
                    if matches:selected=[g['active'] if k==matches[0] else k for k in selected]
            if step=='source_active' or selected!=current or ('active_source_ids' in target and selected):
                target=select_active(target,selected)
            for key in selected:
                item=project(target,key)
                if item['source']=='calendar' and key not in current and not central:
                    try:await load(self.hass,item)
                    except Exception:return self._switch_form(step,user_input,'source_unavailable')
            if central and target.get('source_switch',{}).get('groups')!=self.opts.get('source_switch',{}).get('groups'):
                rt=self.config_entry.runtime_data
                try:
                    async with rt.lock:await self._backup('before_source_switch')
                except Exception:return self._switch_form(step,user_input,'save_failed')
            self.opts=target
            return await self._save_and_return('source_menu')
        except (ValueError,TypeError):return self._switch_form(step,user_input,'invalid_input')

    async def async_step_source_switch(self,user_input=None):
        return self._switch_form('source_switch') if user_input is None else await self._save_switch_form('source_switch',user_input)
    async def _choose_source(self,kind):
        self.previous_active=active_id(self.opts) if self.opts.get('location') else None;self.pending_calendar=None;self.pending_download=None;self.checked_url=None;self.favorite_import=None;self.analysis_draft=None;self.analysis_token=None;self.local_receipt=None;self.local_folder=None;self.pending_source_name=''
        self.opts=project(migrate(self.opts),kind)
        self.opts.update(location='',member=None,snapshot=[],mappings={});self.opts.pop('discovery_url',None)
        # Never inherit assignments from a different calendar. Existing target mappings load after validation.
        return await self.async_step_location()
    async def async_step_source_calendar(self,user_input=None):return await self._choose_source('calendar')
    async def async_step_source_file(self,user_input=None):return await self._choose_source('file')
    async def async_step_source_url(self,user_input=None):return await self._choose_source('url')
    async def async_step_favorites(self,user_input=None):
        return self.async_show_menu(step_id='favorites',menu_options=['favorite_add','favorite_edit','favorite_delete'])
    async def async_step_favorite_add(self,user_input=None):
        self.favorite_key=None
        return await self._favorite_detail('favorite_add',user_input)
    async def async_step_favorite_edit(self,user_input=None):
        if not self._favorites():return await self.async_step_empty_list()
        if user_input is not None:
            self.favorite_key=user_input['favorite'];return await self.async_step_favorite_detail()
        return self.async_show_form(step_id='favorite_edit',data_schema=vol.Schema({vol.Required('favorite'):self._select({k:v['name'] for k,v in self._favorites().items()})}))
    async def async_step_favorite_detail(self,user_input=None):return await self._favorite_detail('favorite_detail',user_input)
    async def _favorite_detail(self,step,user_input):
        key=self.favorite_key; old=self._favorites().get(key,{})
        if user_input is None:return self._favorite_schema(step,{'name':old.get('name',''),'location':old.get('discovery_url') or old.get('url','')})
        values=dict(user_input);url=values.get('location','');url=url.strip() if isinstance(url,str) else '';name=values.get('name','').strip();values.update(location=url,name=name)
        from urllib.parse import urlsplit
        checking=values.pop('ail_check',False)
        if not name or not url:return self._favorite_schema(step,{**values,'share_url':False})
        try:
            u=urlsplit(url)
            if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or any(ch.isspace() for ch in url):raise ValueError()
            _=u.port
        except (ValueError,TypeError):return self._favorite_schema(step,{**values,'share_url':False},{'location':'invalid_address'})
        if not 0<len(name)<=100 or any(k!=key and v['name'].casefold()==name.casefold() for k,v in self._favorites().items()):return self._favorite_schema(step,values,{'name':'invalid_favorite_name'})
        if checking:return self._favorite_schema(step,values,status=await self._check_address(url))
        verified=values.pop('ail_cache_ok',False)
        if getattr(self,'checked_url',None)!=url or getattr(self,'pending_download',None) is None or not (verified or 'calendar_choice' in values):
            if not await self._check_address(url):return self._favorite_schema(step,values,{'location':'invalid_address'},0)
            if len(self.discovered)>1:return self._favorite_schema(step,values,status=len(self.discovered))
        chosen=self._chosen_calendar(values)
        if chosen is None:return self._favorite_schema(step,values,status=len(self.discovered))
        from uuid import uuid4
        self.opts.setdefault('url_favorites',{})[key or uuid4().hex]={'name':name,'url':chosen['url'],**({'discovery_url':url} if url!=chosen['url'] and not same_calendar(url,chosen['url']) else {}),**({'member':chosen['member']} if chosen['member'] else {})}
        set_consent(self.opts,url,values.get('share_url',False),recognition(url,self.discovered,chosen))
        self.pending_download=None;self.checked_url=None
        return await self._save_and_return('favorites')
    async def async_step_favorite_delete(self,user_input=None):
        if not self._favorites():return await self.async_step_empty_list()
        if user_input is not None:
            self.favorite_delete_keys=[k for k in user_input.get('favorites',[]) if k in self._favorites()]
            if self.favorite_delete_keys:return await self.async_step_favorite_delete_confirm()
        return self.async_show_form(step_id='favorite_delete',data_schema=vol.Schema({vol.Required('favorites',default=[]):self._select({k:v['name'] for k,v in self._favorites().items()},True)}))
    async def async_step_favorite_delete_confirm(self,user_input=None):
        if confirmed('favorite_delete_confirm',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            for k in self.favorite_delete_keys:self.opts.get('url_favorites',{}).pop(k,None)
            return await self._save_and_return('favorites')
        return self.async_show_form(step_id='favorite_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_source_preview(self,user_input=None):
        """Read-only preview; never change the selected source or stored calendar."""
        import json
        from .engine import model
        choices=self._source_labels()
        favorites=self._favorites()
        choices['__manual__']='Zusätzliche Abholtermine' if language(self.hass)=='de' else 'Additional collections'
        for key,fav in favorites.items():
            if find_source(self.opts,'url',fav['url'],fav.get('member')) is None:
                choices['favorite:'+key]=fav['name']+(' (nicht importiert)' if language(self.hass)=='de' else ' (not imported)')
        runtime=getattr(getattr(self,'config_entry',None),'runtime_data',None);groups=getattr(runtime,'source_models',{});lang=language(self.hass)
        if groups:
            choices={'__active__':('Zentraler Abfuhrkalender' if lang=='de' else 'Central waste collection calendar'),**{k:v['label'] for k,v in groups.items() if v.get('is_group')},**choices}
        values=user_input or {}; selected=values.get('preview_source','__active__' if groups else ''); days=values.get('preview_period','7')
        schema=vol.Schema({vol.Required('preview_source',default=selected):self._select({'':('Bitte auswählen' if language(self.hass)=='de' else 'Please select'),**choices}),vol.Required('preview_period',default=days):self._select({str(n):str(n)+(' Tage' if language(self.hass)=='de' else ' days') for n in (7,14,30,60,90)})})
        rows=[]; errors={}; lang=language(self.hass)
        if selected in choices and days in ('7','14','30','60','90'):
            try:
                group=({'available':runtime.active_available,'upcoming':runtime.data['upcoming']} if selected=='__active__' and runtime else groups.get(selected))
                target=self.opts
                if group and group.get('available'):
                    data={'upcoming':group['upcoming']}
                else:
                    if selected=='__active__' or selected.startswith('area:'):
                        if group and not group.get('available'):raise ValueError('Selected collection area unavailable')
                        events=[]
                    elif selected.startswith('favorite:'):
                        fav=favorites[selected.split(':',1)[1]]; target={**self.opts,'source':'url','location':fav['url'],'member':fav.get('member'),'mappings':{}}
                        events,_=await load(self.hass,target)
                    elif selected=='__manual__':
                        from .schedule_rules import manual_events
                        target={**self.opts,'mappings':{}};events=manual_events(target)
                    else:
                        target=project(self.opts,selected)
                        if target['source']=='calendar':events,_=await load(self.hass,target)
                        else:events=target.get('snapshot',[])
                    data,_=model(events,dt_util.now(),target,{},lang,allow_assume=True)
                from .auto_update import url_update_mode
                # The same card renderer applies the requested display period; pass the full pending schedule and verified supply counts.
                pending=data['upcoming'];counts=remaining_counts(pending)
                mode=url_update_mode(migrate(self.opts),selected)
                if selected.startswith('favorite:'):
                    # A preview of this explicitly selected URL is scoped to the favourite itself.
                    from .source import validate_url
                    try:
                        validate_url(target['location']);cfg=self.opts.get('auto_update',{});mode=(2 if cfg.get('auto_import') else 1) if cfg.get('enabled') else 0
                    except (ValueError,TypeError):pass
                # Live source models carry the verified switch status. A direct preview
                # without runtime evidence must not imply a verified replacement.
                unverified=not (group and group.get('available')) and self.opts.get('source_switch',{}).get('enabled',False) and selected!='__manual__'
                rows=[{**x,'remaining_count':x.get('remaining_count',counts.get(x['type'],0)),'source_supply':x.get('source_supply',([{'id':selected,'name':groups.get(selected,{}).get('short_name',choices[selected]),'count':counts.get(x['type'],0)}] if counts.get(x['type'],0)>0 and not x.get('manual_id') else [])),'url_update_mode':x.get('url_update_mode',mode),**({'source_switch_status':'unavailable','source_switch_ready':False} if unverified else {})} for x in pending if x.get('date') and isinstance(x.get('days'),int)]
                rows.sort(key=lambda x:(x['date'],x['name']))
            except Exception:errors={'base':'source_unavailable'}
        return self.async_show_form(step_id='source_preview',data_schema=schema,errors=errors,description_placeholders={'preview_rows':json.dumps(rows,ensure_ascii=False),'preview_status_icons':json.dumps(status_settings(self.opts)),'preview_dashboard':json.dumps(dashboard_defaults(self.opts,'preview')),'preview_selected':selected,'preview_source_label':groups.get(selected,{}).get('short_name',choices.get(selected,'')),'preview_period':days,'preview_ready': '1' if selected in choices and days in ('7','14','30','60','90') and not errors else '0','preview_message':('Keine Abholtermine im Zeitraum.' if lang=='de' else 'No collections in this period.') if selected and not rows and not errors else ''})

    async def async_step_source_active(self,user_input=None):
        if not self._source_labels():return await self.async_step_empty_list()
        return self._switch_form('source_active') if user_input is None else await self._save_switch_form('source_active',user_input)
    async def async_step_waste_menu(self,user_input=None):
        return self.async_show_menu(step_id='waste_menu',menu_options=['types','rules_menu'])
    def _select(self,choices,multiple=False):
        return selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in choices.items()],mode='dropdown',multiple=multiple))
    def _names(self):
        return ordered_waste_names(self.opts,language(self.hass))
    async def async_step_images(self,user_input=None):
        return self.async_show_menu(step_id='images',menu_options=['image_assign','image_library_upload','image_delete','image_catalog'])
    async def async_step_image_assign(self,user_input=None):
        if user_input is not None:
            self.selected=user_input['type']; self.type_image_draft=None; return await self.async_step_image_detail()
        return self.async_show_form(step_id='image_assign',data_schema=vol.Schema({vol.Required('type'):self._select(self._names())}))
    def _images(self):
        names=self._names(); choices={'__default__':tr(self.hass,'standard_image')}
        choices.update({url:label for url,(label,_) in standard_images(language(self.hass)).items()})
        # Canonical special artwork; legacy filenames stay on disk for existing assignments.
        from .engine import SPECIAL_TYPES
        for k in names:
            if k not in CATALOG or k in ('restmuell','gelbe_tonne','papiertonne','biotonne','combined_weekly','schadstoffe'):continue
            asset=SPECIAL_TYPES[k][3] if k in SPECIAL_TYPES else k
            path=f'/abfuhrinfolokal_static/{asset}.svg'
            if path not in choices:choices[path]=names[k]
        choices.update({p:label for p,label in self.opts.get('image_library',{}).items() if image_url(p)})
        for kind,item in self.opts.get('types',{}).items():
            path=item.get('image','')
            if image_url(path) and (path.startswith('/abfuhrinfolokal_images/') or path.startswith('/local/')):choices.setdefault(path,names.get(kind,kind))
        current=self.opts.get('types',{}).get(getattr(self,'selected',''),{}).get('image','')
        if image_url(current) and current not in [f'/abfuhrinfolokal_static/{k}.svg' for k in ('restmuell','gelbe_tonne','papiertonne','biotonne')]:choices.setdefault(current,tr(self.hass,'current_image'))
        choices['__upload__']=tr(self.hass,'upload_image'); return choices
    def _catalog_placeholders(self, choices):
        import json
        return {'image_choices':json.dumps({k:v for k,v in choices.items() if image_url(k)}),
                'image_meta':json.dumps(catalog_metadata(language(self.hass)))}
    async def async_step_image_catalog(self,user_input=None):
        if user_input is not None:return await self.async_step_images()
        choices={k:v for k,v in self._images().items() if image_url(k)}
        return self.async_show_form(step_id='image_catalog',data_schema=vol.Schema({vol.Optional('image',default=next(iter(choices))):self._select(choices)}),description_placeholders=self._catalog_placeholders(choices))
    async def async_step_image_library_upload(self,user_input=None):
        errors={}
        if user_input is not None:
            try:
                url=await self.hass.async_add_executor_job(self._receive_image,user_input['file'])
                self.opts.setdefault('image_library',{})[url]=user_input['name'].strip()[:100] or tr(self.hass,'custom_image')
                return await self._save_and_return('images')
            except Exception:errors={'base':'invalid_image'}
        return self.async_show_form(step_id='image_library_upload',data_schema=vol.Schema({vol.Required('name'):vol.All(str,vol.Length(min=1,max=100)),vol.Required('file'):selector.FileSelector(selector.FileSelectorConfig(accept='.png,.jpg,.jpeg,.webp,.gif,.svg'))}),errors=errors)
    async def async_step_image_detail(self,user_input=None):
        choices=self._images(); current=(getattr(self,'type_image_draft',None) or {}).get('image',self.opts.get('types',{}).get(self.selected,{}).get('image',''))
        if user_input is not None:
            if user_input['image']=='__upload__':return await self.async_step_image_upload()
            if user_input['image'] not in choices:return await self.async_step_image_detail()
            self.pending_image='' if user_input['image']=='__default__' else user_input['image'];return await self.async_step_image_confirm({})
        import json
        gallery='' 
        standard=standard_images(language(self.hass))
        # Prefer the correct waste type's standard bin, even for custom names.
        base_color=CATALOG.get(self.selected,('', '', '#60656a'))[2]
        default=next((url for url,(_,color) in standard.items() if '/bin_' in url and color==base_color),'__default__') if self.selected in ('restmuell','gelbe_tonne','papiertonne','biotonne') else f'/abfuhrinfolokal_static/{self.selected}.svg' if self.selected in CATALOG else '/abfuhrinfolokal_static/bin_gray.svg'
        return self.async_show_form(step_id='image_detail',data_schema=vol.Schema({vol.Required('image',default=current if current in choices else next((url for url,(_,color) in standard.items() if '/bin_' in url and color==CATALOG.get(current.rsplit('/',1)[-1].removesuffix('.svg'),('', '', ''))[2]),default)):self._select(choices)}),description_placeholders={'gallery':gallery,**self._catalog_placeholders(choices),'waste_name':(getattr(self,'type_image_draft',None) or {}).get('name') or self._names()[self.selected],'current_image':current or f'/abfuhrinfolokal_static/{self.selected if self.selected in CATALOG else "restmuell"}.svg','default_image':f'/abfuhrinfolokal_static/{self.selected if self.selected in CATALOG else "restmuell"}.svg'})
    def _receive_image(self,file_id):
        with process_uploaded_file(self.hass,file_id) as path:
            return save_image(path,data_path(self.hass,'images'))
    async def async_step_image_upload(self,user_input=None):
        errors={}
        if user_input is not None:
            try:
                self.pending_image=await self.hass.async_add_executor_job(self._receive_image,user_input['file'])
                self.opts.setdefault('image_library',{})[self.pending_image]=user_input['name'].strip()[:100] or tr(self.hass,'custom_image')
                return await self.async_step_image_confirm({})
            except Exception:errors={'base':'invalid_image'}
        return self.async_show_form(step_id='image_upload',data_schema=vol.Schema({vol.Required('name'):vol.All(str,vol.Length(min=1,max=100)),vol.Required('file'):selector.FileSelector(selector.FileSelectorConfig(accept='.png,.jpg,.jpeg,.webp,.gif,.svg'))}),errors=errors)
    async def async_step_image_confirm(self,user_input=None):
        k=self.selected; base=CATALOG.get(k,(k,k,'#78909c',[])); idx=0 if language(self.hass)=='de' else 1
        if user_input is not None:
            draft=getattr(self,'type_image_draft',None)
            if draft is not None:
                draft=dict(draft,image=self.pending_image or '__default__')
                palette=standard_images(language(self.hass))
                if self.pending_image in palette:draft['color']=palette[self.pending_image][1]
                self.type_image_draft=draft
                return await self.async_step_type_detail()
            v=dict(self.opts.get('types',{}).get(k,{}));v.setdefault('color',base[2]);v['image']=self.pending_image
            standard=standard_images(language(self.hass))
            if self.pending_image in standard:v['color']=standard[self.pending_image][1]
            elif self.pending_image.startswith('/abfuhrinfolokal_static/'):
                image_type=self.pending_image.rsplit('/',1)[-1].removesuffix('.svg')
                if image_type in CATALOG:v['color']=CATALOG[image_type][2]
            self.opts.setdefault('types',{})[k]=v;return await self._save_and_return('images')
        preview=self.pending_image or f'/abfuhrinfolokal_static/{k if k in CATALOG else "restmuell"}.svg'
        return self.async_show_form(step_id='image_confirm',data_schema=vol.Schema({}),description_placeholders={'image':preview})
    def _deletable_images(self):
        used={v.get('image') for v in self.opts.get('types',{}).values()}
        return {k:v for k,v in self.opts.get('image_library',{}).items() if k not in used and image_url(k) and k.startswith('/abfuhrinfolokal_images/')}
    async def async_step_image_delete(self,user_input=None):
        choices=self._deletable_images()
        if not choices:return await self.async_step_empty_list()
        if user_input is not None and user_input.get('image'):
            self.selected_image_delete=user_input['image'];return await self.async_step_image_delete_confirm()
        return self.async_show_form(step_id='image_delete',data_schema=vol.Schema({vol.Required('image',default=[]):self._select(choices,True)}))
    async def async_step_image_delete_confirm(self,user_input=None):
        choices=self._deletable_images();urls=self.selected_image_delete if isinstance(self.selected_image_delete,list) else [self.selected_image_delete]
        if not urls or any(url not in choices for url in urls):return await self.async_step_empty_list()
        url=urls[0]
        if confirmed('image_delete_confirm',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('before_delete')
            for url in urls:
                await self.hass.async_add_executor_job(remove_image,url,data_path(self.hass,'images'))
                self.opts['image_library'].pop(url,None)
            return self._finish_import()
        return self.async_show_form(step_id='image_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'name':', '.join(choices[x] for x in urls),'image':url})
    async def async_step_dashboard(self,user_input=None):
        return self.async_show_menu(step_id='dashboard',menu_options=['dashboard_view','status_icons','dashboard_minimal','dashboard_compact','dashboard_preview'])
    async def async_step_status_icons(self,user_input=None):
        if user_input is not None:
            self.opts['status_icons']={k:v for k,v in user_input.items() if k in ('show_warning','warning_limit','show_clock')};return await self._save_and_return('dashboard')
        o=status_settings(self.opts)
        return self.async_show_form(step_id='status_icons',data_schema=vol.Schema({
            vol.Required('show_clock',default=o['show_clock']):bool,
            vol.Required('show_warning',default=o['show_warning']):bool,
            vol.Required('warning_limit',default=o['warning_limit']):self._number(1,365),
        }))
    async def async_step_dashboard_view(self,user_input=None):
        import json
        modes=('minimal','compact','preview');de=language(self.hass)=='de'
        labels=dict(zip(POSITIONS,('Vor dem Text','Nach dem Text – Links','Nach dem Text – Mitte','Nach dem Text – Rechts') if de else ('Before text','After text – Left','After text – Centre','After text – Right')))
        default=dashboard_defaults(self.opts,'minimal');errors={}
        if user_input is not None:
            targets=user_input.get('card_types',[]);size=user_input.get('size');legacy={'left':'left','right':'after_middle'}.get(user_input.get('image_position'),user_input.get('image_position'))
            positions={k:user_input.get('position_'+k,legacy) for k in SIZES}
            if not targets:errors={'base':'select_card'}
            elif not isinstance(targets,list) or any(m not in modes for m in targets) or size not in SIZES or any(v is not None and v not in POSITIONS for v in positions.values()):errors={'base':'invalid_input'}
            else:
                for mode in targets:
                    old=dashboard_defaults(self.opts,mode);updated={**old['image_positions'],**{k:v for k,v in positions.items() if v is not None}}
                    item=self.opts.setdefault('dashboard_defaults',{}).setdefault(mode,{});item['size']=size
                    if any(v is not None for v in positions.values()):item.update(image_positions=updated,image_position=updated[size])
                return await self._save_and_return('dashboard')
        schema={vol.Required('card_types',default=[]):self._select({m:tr(self.hass,'card_'+m) for m in modes},True),vol.Required('size',default=default['size']):self._select({k:tr(self.hass,'size_'+k) for k in SIZES}),**{vol.Required('position_'+k,default=default['image_positions'][k]):self._select(labels) for k in SIZES}}
        return self.async_show_form(step_id='dashboard_view',data_schema=vol.Schema(schema),errors=errors,description_placeholders={'card_settings':json.dumps({m:dashboard_defaults(self.opts,m) for m in modes})})
    async def _dashboard(self,mode,user_input):
        if user_input is not None:
            if mode=='compact' and (user_input.get('sort','date') not in ('date','alpha','remaining','custom') or user_input.get('sort_direction','asc') not in ('asc','desc')):
                form=await self._dashboard(mode,None);form['errors']={'base':'invalid_input'};return form
            self.opts.setdefault('dashboard_defaults',{}).setdefault(mode,{}).update(user_input);return await self._save_and_return('dashboard')
        values=dashboard_defaults(self.opts,mode);schema={}
        for k,v in values.items():
            if k in ('order','size','image_position','image_positions','show_date','show_weekday') or k=='show_actions' and not card_controls(self.opts):continue
            if k=='days':schema[vol.Required(k,default=str(v))]=self._select({x:tr(self.hass,'period_'+period) for x,(_,period) in PREVIEW_PERIODS.items()})
            elif k=='date_format':schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,'format_'+x) for x in ('none','weekday','date','both')})
            elif k in PULSE_CHOICES:schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,k+'_'+x) for x in PULSE_CHOICES[k]})
            elif k=='sort':schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,x) for x in ('date','alpha','remaining','custom')})
            elif k=='sort_direction':schema[vol.Required(k,default=v)]=self._select({'asc':'Aufsteigend' if language(self.hass)=='de' else 'Ascending','desc':'Absteigend' if language(self.hass)=='de' else 'Descending'})
            else:schema[vol.Required(k,default=v)]=bool
        if mode=='compact':schema[vol.Optional('order',default=self.opts.get('dashboard_defaults',{}).get(mode,{}).get('order',list(self._names())) )]=self._select(self._names(),True)
        return self.async_show_form(step_id=f'dashboard_{mode}',data_schema=vol.Schema(schema),description_placeholders={'card_format':__import__('json').dumps({'size':values['size'],'image_position':values['image_position']})})
    async def async_step_dashboard_minimal(self,user_input=None):return await self._dashboard('minimal',user_input)
    async def async_step_dashboard_compact(self,user_input=None):return await self._dashboard('compact',user_input)
    async def async_step_dashboard_preview(self,user_input=None):return await self._dashboard('preview',user_input)
    async def async_step_types(self,user_input=None):
        if user_input is not None:
            self.selected=user_input['type']; self.type_image_draft=None; return await self.async_step_type_detail()
        names=self._names()
        return self.async_show_form(step_id='types',data_schema=vol.Schema({vol.Required('type'):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in names.items()]))}))
    async def async_step_type_detail(self,user_input=None):
        k=self.selected; v=self.opts.get('types',{}).get(k,{}); idx=0 if language(self.hass)=='de' else 1; base=CATALOG.get(k,(k,k,'#78909c',[]))
        if user_input is not None:
            user_input=dict(user_input)
            if user_input.pop('change_image',False):
                self.type_image_draft={**(getattr(self,'type_image_draft',None) or {}),**user_input}
                return await self.async_step_image_detail()
            user_input={**(getattr(self,'type_image_draft',None) or {}),**user_input}
            import re
            if not isinstance(user_input.get('color'),str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',user_input['color']):
                self.type_image_draft=dict(user_input)
                form=await self.async_step_type_detail();form['errors']={'color':'invalid_color'};return form
            try:
                if not isinstance(user_input.get('name'),str) or not user_input['name'].strip() or len(user_input['name'])>100 or user_input.get('mode') not in ('either','time','confirmation'):raise ValueError()
                clock(user_input.get('cutoff'))
            except (ValueError,TypeError):
                self.type_image_draft=dict(user_input);form=await self.async_step_type_detail();form['errors']={'base':'invalid_input'};return form
            self.opts.setdefault('types',{})[k]=dict(v,name=user_input['name'],color=user_input['color'],controls=['undo'] if user_input.get('control_undo') else [a for a in ('confirm','missed') if user_input.get('control_'+a)])
            if k not in CATALOG:self.opts['types'][k].setdefault('default_name',v.get('name',k))
            if 'image' in user_input:
                chosen=user_input['image']; available=self._images()
                if chosen in available and chosen!='__upload__':
                    new_image='' if chosen=='__default__' else chosen
                    self.opts['types'][k]['image']=new_image
                    # Native-selector fallback: apply the palette when only the image changed.
                    standard=standard_images(language(self.hass))
                    if new_image!=v.get('image','') and new_image in standard and user_input['color']==v.get('color',base[2]):
                        self.opts['types'][k]['color']=standard[new_image][1]
            self.opts.setdefault('cutoffs',{})[k]=user_input['cutoff']; self.opts.setdefault('modes',{})[k]=user_input['mode']
            self.type_image_draft=None
            return await self._save_and_return('waste_menu')
        self._type_schema=vol.Schema({vol.Required('name',default=v.get('name',v.get('default_name',base[idx]))):str,vol.Required('color',default=v.get('color',base[2])):selector.TextSelector(),vol.Required('cutoff',default=self.opts.get('cutoffs',{}).get(k,self.opts.get('cutoff','12:00'))):selector.TimeSelector(),vol.Required('mode',default=self.opts.get('modes',{}).get(k,self.opts.get('mode','either'))):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':m,'label':tr(self.hass,m)} for m in ('either','time','confirmation')])),**{vol.Optional('control_'+a,default=a in controls(self.opts,k)):bool for a in ('missed','confirm','undo')}})
        # The catalogue is a separate flow step, never an embedded image selector.
        draft=getattr(self,'type_image_draft',None) or {}
        current=draft.get('image',v.get('image',''))
        if current=='__default__':current=''
        fields=list(self._type_schema.schema.items());self._type_schema=vol.Schema(dict([fields[0],(vol.Optional('change_image',default=False),bool),*fields[1:]]))
        if draft:
            self._type_schema=self.add_suggested_values_to_schema(self._type_schema,{key:val for key,val in draft.items() if key not in ('image','change_image')})
        default=f'/abfuhrinfolokal_static/{k if k in CATALOG else "restmuell"}.svg'
        return self.async_show_form(step_id='type_detail',data_schema=self._type_schema,description_placeholders={'shape':'container' if 'container_' in current else 'bin','current_image':current or default,'default_image':default,'waste_name':self._names()[k]})
    def _assignment_events(self):
        events=list(self.opts.get('snapshot',[]))
        for source in self.opts.get('sources',{}).values():events.extend(source.get('snapshot',[]))
        rt=getattr(self.config_entry,'runtime_data',None)
        events.extend(getattr(rt,'events',[]))
        for cached in getattr(rt,'calendar_cache',{}).values():events.extend(cached)
        return {norm(e['title']):e for e in events if e.get('title')}
    def _assignment_maps(self):
        return [self.opts.setdefault('title_mappings',shared_mappings(self.opts)),self.opts.get('mappings',{}),*(source.get('mappings',{}) for source in self.opts.get('sources',{}).values())]
    def _assignment_entries(self,kind):
        events=self._assignment_events();entries={}
        for mapping in self._assignment_maps():
            for k,v in mapping.items():
                if v==kind:entries['m:'+k]=events.get(k,{}).get('title',k)
        for i,r in enumerate(self.opts.get('rules',[])):
            if r.get('type')==kind:entries['r:'+str(i)]=r['pattern']
        return entries
    def _assignment_source_rows(self,entries):
        """Show actual source provenance without narrowing global assignments."""
        from .engine import match
        rt=getattr(self.config_entry,'runtime_data',None)
        cache=getattr(rt,'calendar_cache',{}) or {}
        primary=active_id(self.opts)
        labels=self._source_labels()
        sources=self.opts.get('sources',{})
        events={}
        for sid in labels:
            src=sources[sid]
            rows=list(src.get('snapshot',[]))
            if source_kind(sid,src)=='calendar':rows.extend(cache.get(src.get('location'),[]))
            if sid==primary:
                rows.extend(self.opts.get('snapshot',[]))
                if active_id(getattr(rt,'options',{}) or {})==sid:
                    rows.extend(getattr(rt,'events',[]) or [])
            events[sid]=rows
        result=[]
        for key,title in entries.items():
            rule=self.opts.get('rules',[])[int(key[2:])] if key.startswith('r:') else None
            def matches(e):
                if rule is not None:return match(rule['pattern'],e.get(rule.get('field','title'),'') or '',rule.get('exact',False))
                return norm(e.get('title',''))==key[2:]
            origins=[{'kind':source_kind(sid,sources[sid]),'label':labels[sid]} for sid,rows in events.items() if any(matches(e) for e in rows)]
            result.append({'id':key,'title':title,'kind':'rule' if rule is not None else 'title','sources':origins})
        return result
    async def async_step_rules_menu(self,user_input=None):
        import json
        names=self._names();de=language(self.hass)=='de'
        choices={**names,'__unmapped__':'Nicht zugeordnete Abfallarten' if de else 'Unassigned waste types','__reset__':'Zuordnungen zurücksetzen' if de else 'Reset assignments'}
        if user_input is not None:
            kind=user_input['assignment_type']
            if kind=='__unmapped__':return await self.async_step_rules_unmapped()
            if kind=='__reset__':return await self.async_step_mapping_reset()
            if kind in names:self.assignment_type=kind;return await self.async_step_rules_group()
        rows=[{'id':k,'name':v,'image':image_url(self.opts.get('types',{}).get(k,{}).get('image')) or f'/abfuhrinfolokal_static/{k if k in CATALOG else "restmuell"}.svg','terms':list(dict.fromkeys(self._assignment_entries(k).values()))} for k,v in names.items()]
        return self.async_show_form(step_id='rules_menu',data_schema=vol.Schema({vol.Required('assignment_type'):self._select(choices)}),description_placeholders={'assignment_rows':json.dumps(rows,ensure_ascii=False)})
    async def async_step_rules_group(self,user_input=None):
        kind=self.assignment_type;entries=self._assignment_entries(kind);de=language(self.hass)=='de'
        if not entries:
            self.assignment_entry='__add__';return await self.async_step_rules()
        import json
        rows=self._assignment_source_rows(entries)
        def caption(row):
            sources=' / '.join(s['label'] for s in row['sources'])
            return row['title']+' — '+(sources or ('Keine Quelle nachweisbar' if de else 'No known source'))
        choices={'__add__':'Zuordnung hinzufügen' if de else 'Add assignment',**{row['id']:caption(row) for row in rows}}
        if user_input is not None:
            self.assignment_entry=user_input['assignment_entry']
            if self.assignment_entry=='__add__':return await self.async_step_rules()
            if self.assignment_entry in entries:
                if user_input.get('assignment_action')=='delete':return await self.async_step_assignment_delete()
                return await self.async_step_rules()
        return self.async_show_form(step_id='rules_group',data_schema=vol.Schema({vol.Required('assignment_entry',default='__add__'):self._select(choices),vol.Required('assignment_action',default='edit'):self._select({'edit':'Bearbeiten' if de else 'Edit','delete':'Löschen' if de else 'Delete'})}),description_placeholders={'waste_name':self._names()[kind],'terms':', '.join(entries.values()) or ('Keine eigenen Zuordnungen' if de else 'No custom assignments'),'assignment_sources':json.dumps(rows,ensure_ascii=False)})
    async def async_step_rules_add(self,user_input=None):
        return await self.async_step_rules(user_input)
    async def async_step_rules(self,user_input=None):
        entry=getattr(self,'assignment_entry','__add__');kind=getattr(self,'assignment_type',None);old={}
        if entry.startswith('r:'):
            old=self.opts.get('rules',[])[int(entry[2:])]
        elif entry.startswith('m:'):
            old={'pattern':self._assignment_entries(kind).get(entry,entry[2:]),'exact':True,'field':'title','type':kind}
        def default(k,value):return vol.Required(k,default=old.get(k,value)) if k in old or value is not None else vol.Required(k)
        fields={default('pattern',None):selector.TextSelector(),default('exact',False):bool,default('field','title'):self._select({k:tr(self.hass,k) for k in ('title','description','categories','location')})}
        if kind is None:fields[default('type',kind)]=self._select(self._names())
        schema=vol.Schema(fields)
        step='rules_add' if entry=='__add__' and kind is not None else 'rules'
        import json
        placeholders={'assignment_header':json.dumps({'name':self._names().get(kind,''),'image':image_url(self.opts.get('types',{}).get(kind,{}).get('image')) or f'/abfuhrinfolokal_static/{kind if kind in CATALOG else "restmuell"}.svg'}) if kind else ''}
        errors={}
        if user_input is not None:
            user_input=dict(user_input)
            if kind is not None:user_input['type']=kind
            if not isinstance(user_input.get('pattern'),str) or not norm(user_input['pattern']).strip('*?') or len(user_input['pattern'])>256 or user_input.get('field') not in ('title','description','categories','location') or type(user_input.get('exact')) is not bool or user_input.get('type') not in self._names():errors={'pattern':'invalid_pattern'}
            else:
                rules=self.opts.setdefault('rules',[])
                if entry.startswith('m:'):
                    oldkey=entry[2:];newkey=norm(user_input['pattern']);maps=[m for m in self._assignment_maps() if m.get(oldkey)==kind]
                    if user_input['exact'] and user_input['field']=='title':
                        if any(newkey in m and newkey!=oldkey and m[newkey]!=user_input['type'] for m in maps):return self.async_show_form(step_id=step,data_schema=schema,errors={'pattern':'invalid_pattern'},description_placeholders=placeholders)
                        for m in maps:m.pop(oldkey,None);m[newkey]=user_input['type']
                    else:
                        for m in maps:m.pop(oldkey,None)
                        if user_input not in rules:rules.append(dict(user_input))
                elif entry.startswith('r:'):rules[int(entry[2:])]=dict(user_input)
                elif user_input not in rules:rules.append(dict(user_input))
                self.assignment_entry='__add__'
                return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id=step,data_schema=schema,errors=errors,description_placeholders=placeholders)
    async def async_step_assignment_delete(self,user_input=None):
        entry=self.assignment_entry;kind=self.assignment_type
        if confirmed('assignment_delete',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            if entry.startswith('r:'):self.opts['rules'].pop(int(entry[2:]))
            elif entry.startswith('m:'):
                for mapping in self._assignment_maps():
                    if mapping.get(entry[2:])==kind:mapping.pop(entry[2:],None)
            self.assignment_entry='__add__';return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='assignment_delete',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_rules_unmapped(self,user_input=None):
        events=self._assignment_events();maps=self._assignment_maps();rules=self.opts.get('rules',[])
        pending={k:e for k,e in events.items() if (len({m[k] for m in maps if k in m})>1 and k not in self.opts.get('title_mappings',{})) or (not any(k in m for m in maps) and len(classify(e,{},rules))!=1)}
        if not pending:return await self.async_step_empty_list()
        if user_input is not None:
            k=user_input['calendar_name'];kind=user_input['type']
            for m in maps:
                if k in m:m[k]=kind
            self.opts.setdefault('title_mappings',{})[k]=kind
            self.opts.setdefault('rules',[]).append({'pattern':pending[k]['title'],'exact':True,'field':'title','type':kind})
            return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='rules_unmapped',data_schema=vol.Schema({vol.Required('calendar_name'):self._select({k:e['title'] for k,e in pending.items()}),vol.Required('type'):self._select(self._names())}))
    async def async_step_rule_remove(self,user_input=None):
        rules=self.opts.get('rules',[])
        if not rules:return await self.async_step_empty_list()
        if user_input is not None and user_input.get('rule') in {str(i) for i in range(len(rules))}:
            self.selected_rule=int(user_input['rule']);return await self.async_step_rule_confirm()
        return self.async_show_form(step_id='rule_remove',data_schema=vol.Schema({vol.Required('rule',default='__none__'):self._select({'__none__':('Bitte auswählen' if language(self.hass)=='de' else 'Please select'),**{str(i):f'{r["pattern"]} → {self._names().get(r["type"],r["type"])}' for i,r in enumerate(rules)}})}))
    async def async_step_rule_confirm(self,user_input=None):
        if confirmed('rule_confirm',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            self.opts['rules'].pop(self.selected_rule);return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='rule_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_mapping_reset(self,user_input=None):
        if confirmed('mapping_reset',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_reset')
            self.opts['mappings']={};self.opts['title_mappings']={}
            for source in self.opts.get('sources',{}).values():source['mappings']={}
            return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='mapping_reset',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_empty_list(self,user_input=None):
        if user_input is not None:return await self.async_step_init()
        return self.async_show_form(step_id='empty_list',data_schema=vol.Schema({}))
    async def async_step_times(self,user_input=None):
        if user_input is not None: self.opts.update(user_input); return await self._save_and_return('init')
        return self.async_show_form(step_id='times',data_schema=vol.Schema({vol.Required('cutoff',default=self.opts.get('cutoff','12:00')):selector.TimeSelector(),vol.Required('mode',default=self.opts.get('mode','either')):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':m,'label':tr(self.hass,m)} for m in ('either','time','confirmation')]))}))
    async def async_step_manual_menu(self,user_input=None):
        return self.async_show_menu(step_id='manual_menu',menu_options=['manual_add','manual_manage'])
    async def async_step_manual_add(self,user_input=None):
        from uuid import uuid4
        self.manual_selected=uuid4().hex;self.manual_draft={};return await self.async_step_manual_detail(user_input)
    async def async_step_manual_manage(self,user_input=None):
        entries=self.opts.get('manual_collections',{});names=self._names()
        if not entries:return await self.async_step_empty_list()
        if user_input is not None:
            if user_input.get('manual_id') not in entries:return await self.async_step_manual_manage()
            self.manual_selected=user_input['manual_id'];self.manual_draft=deepcopy(entries[self.manual_selected])
            if user_input.get('action')=='delete':return await self.async_step_manual_delete()
            return await self.async_step_manual_detail()
        return self.async_show_form(step_id='manual_manage',data_schema=vol.Schema({vol.Required('manual_id'):self._select({k:f'{v["date"]} – {names.get(v["type"],v["type"])}' for k,v in sorted(entries.items(),key=lambda x:x[1]['date'])}),vol.Required('action',default='edit'):self._select({'edit':'Bearbeiten' if language(self.hass)=='de' else 'Edit','delete':'Löschen' if language(self.hass)=='de' else 'Delete'})}))
    async def async_step_manual_delete(self,user_input=None):
        if confirmed('manual_delete',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            self.opts.get('manual_collections',{}).pop(self.manual_selected,None);return await self._save_and_return('manual_menu')
        return self.async_show_form(step_id='manual_delete',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_manual_detail(self,user_input=None):
        names=self._names();today=dt_util.now().date();v=getattr(self,'manual_draft',{});errors={}
        if user_input is not None:
            try:
                entry=manual_values(user_input,names,today)
                if user_input.get('assign_area'):
                    area=user_input.get('area_id')
                    if area not in {g['id'] for g in notification_areas(self.opts)}:raise ValueError('Invalid area')
                    entry['area_id']=area
                if any(x['type']==entry['type'] and x['date']==entry['date'] and x.get('area_id')==entry.get('area_id') for k,x in self.opts.get('manual_collections',{}).items() if k!=self.manual_selected):raise ValueError('Duplicate collection')
                self.opts.setdefault('manual_collections',{})[self.manual_selected]=entry
                return await self._save_and_return('manual_menu')
            except (ValueError,TypeError):errors={'base':'invalid_input'}
        date_selector=selector.DateSelector() if hasattr(selector,'DateSelector') else selector.TextSelector()
        areas={g['id']:g['name'] for g in notification_areas(self.opts)}
        area_fields={vol.Required('assign_area',default=bool(v.get('area_id')) or (not v and len(areas)==1)):bool,vol.Optional('area_id',default=v.get('area_id',next(iter(areas)))):self._select(areas)} if areas else {}
        return self.async_show_form(step_id='manual_detail',data_schema=vol.Schema({vol.Required('type',default=v.get('type','sperrmuell')):self._select(names),vol.Required('date',default=v.get('date',today.isoformat())):date_selector,vol.Required('cutoff',default=v.get('cutoff','12:00:00')):selector.TimeSelector(),vol.Optional('note',default=v.get('note','')):selector.TextSelector(),**area_fields,vol.Required('reminder_enabled',default=v.get('reminder_enabled',False)):bool,vol.Required('lead',default=v.get('lead',1)):self._number(0,365),vol.Required('time',default=v.get('time','18:00:00')):selector.TimeSelector(),vol.Optional('reminder_text',default=v.get('reminder_text','')):selector.TextSelector()}),errors=errors)
    async def async_step_reminders(self,user_input=None):
        return self.async_show_menu(step_id='reminders',menu_options=['warning','reminder_add','reminder_edit','reminder_delete'])
    def _number(self,minimum,maximum):
        if hasattr(selector,'NumberSelector'):
            return selector.NumberSelector(selector.NumberSelectorConfig(min=minimum,max=maximum,step=1,mode='box'))
        return vol.All(vol.Coerce(int),vol.Range(min=minimum,max=maximum))
    def _channels(self,warning=False):
        return {k:tr(self.hass,k) for k in (('persistent','mobile','script','event'))}
    def _notification_area_choices(self):
        de=language(self.hass)=='de'
        return {ALL_AREAS:'Alle Datenquellen' if de else 'All data sources',
                **{'area:'+g['id']:g['name'] for g in notification_areas(self.opts)}}
    async def async_step_warning_area(self,user_input=None):
        choices=self._notification_area_choices()
        if user_input is not None and user_input.get('area') in choices:
            self.selected_warning_area=user_input['area']
            return self._warning_form(warning_profile(self.opts,self.selected_warning_area))
        return self.async_show_form(step_id='warning_area',data_schema=vol.Schema({vol.Required('area',default=ALL_AREAS):self._select(choices)}),errors={'base':'invalid_input'} if user_input is not None else {})
    async def _commit_warning(self,values):
        area=getattr(self,'selected_warning_area',ALL_AREAS)
        if area==ALL_AREAS:self.opts.update({k:v for k,v in values.items() if k in WARNING_FIELDS})
        elif area in self._notification_area_choices():
            profiles=deepcopy(self.opts.get('area_warnings',{}))
            if not isinstance(profiles,dict):return self._warning_form(warning_profile(self.opts,area),{'base':'invalid_input'})
            if values.get('warning_inherit'):profiles.pop(area,None)
            else:profiles[area]={k:deepcopy(v) for k,v in values.items() if k in WARNING_FIELDS}
            self.opts['area_warnings']=profiles
        else:return await self.async_step_warning_area()
        self.selected_warning_area=ALL_AREAS
        return await self._save_and_return('reminders')
    async def async_step_warning(self,user_input=None):
        if user_input is not None:
            area=getattr(self,'selected_warning_area',ALL_AREAS)
            if area!=ALL_AREAS and user_input.get('warning_inherit') is True:return await self._commit_warning(user_input)
            try:
                if user_input.get('warning_repeat','daily') not in ('once','daily','weekly','monthly') or user_input.get('warning_unit','count') not in ('days','weeks','months','count'):raise ValueError()
                user_input={**user_input,'warning_amount':integer(user_input.get('warning_amount',4),1,365),**warning_schedule(user_input)}
            except (ValueError,TypeError):return self._warning_form(warning_profile(self.opts,area),{'base':'invalid_input'})
            if 'warning_channels' in user_input:
                if not self._valid_channels(user_input,'warning_'):return self._warning_form(user_input,{'base':'invalid_targets'})
                user_input={**user_input,'warning_channel':channels(user_input['warning_channels'])[0] if user_input['warning_channels'] else 'persistent'}
            self.pending_warning=dict(user_input)
            if 'warning_channels' not in user_input and user_input.get('warning_channel')=='mobile':return await self.async_step_warning_target()
            return await self._commit_warning(user_input)
        self.selected_warning_area=ALL_AREAS
        if len(self._notification_area_choices())>1:return await self.async_step_warning_area()
        return self._warning_form(self.opts)
    def _warning_form(self,o,errors=None):
        amount,unit,repeat=warning_settings(o)
        area=getattr(self,'selected_warning_area',ALL_AREAS)
        area_fields={vol.Optional('warning_inherit',default=area not in self.opts.get('area_warnings',{})):bool} if area!=ALL_AREAS else {}
        de=language(self.hass)=='de'
        label=self._notification_area_choices().get(area,'')
        scope=('Alle Abfuhrbereiche werden unabhängig voneinander überwacht.' if de else 'All collection areas are monitored independently.') if area==ALL_AREAS else (f'Alle zugehörigen Abfuhrtermine des Abfuhrbereichs {label} werden gemeinsam überwacht.' if de else f'All assigned collections in the collection area {label} are monitored together.')
        return self.async_show_form(step_id='warning',description_placeholders={'monitoring_scope':scope},data_schema=vol.Schema({**area_fields,vol.Required('warning_enabled',default=o.get('warning_enabled',True)):bool,vol.Required('warning_unit',default=unit):self._select({k:tr(self.hass,k) for k in ('days','weeks','months','count')}),vol.Required('warning_amount',default=amount):vol.All(vol.Coerce(int),vol.Range(min=1,max=365)),vol.Required('warning_scope',default=o.get('warning_scope','all')):self._select({k:tr(self.hass,k) for k in ('all','per_type','both')}),**self._channel_schema(o,'warning_'),vol.Required('warning_repeat',default=repeat):self._select({k:tr(self.hass,k) for k in ('once','daily','weekly','monthly')}),vol.Required('warning_time',default=o.get('warning_time','09:00:00')):selector.TimeSelector(),vol.Required('warning_weekday',default=str(o.get('warning_weekday',0))):self._select(dict(zip(map(str,range(7)),('Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag') if language(self.hass)=='de' else ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')))),vol.Required('warning_monthday',default=o.get('warning_monthday',1)):self._number(1,31)}),errors=errors or {})
    def _targets(self,channel):
        if channel=='script':return {s.entity_id:s.name for s in self.hass.states.async_all('script')}
        return {'all':tr(self.hass,'all_devices'),**{f'notify.{k}':k.removeprefix('mobile_app_').replace('_',' ') for k in self.hass.services.async_services().get('notify',{}) if k.startswith('mobile_app_')}}
    def _channel_schema(self,o,prefix=''):
        channel=channels(o.get(prefix+'channels',o.get(prefix+'channel','persistent')))
        legacy=o.get(prefix+'target','');mobile=o.get(prefix+'mobile_targets',[legacy] if isinstance(legacy,str) and legacy.startswith('notify.') else []);scripts=o.get(prefix+'script_targets',[legacy] if isinstance(legacy,str) and legacy.startswith('script.') else [])
        return {vol.Required(prefix+'channels',default=channel):self._select(self._channels(),True),vol.Optional(prefix+'mobile_targets',default=mobile):self._select({**self._targets('mobile'),**{x:x for x in mobile if x not in self._targets('mobile')}},True),vol.Optional(prefix+'script_targets',default=scripts):self._select({**self._targets('script'),**{x:x for x in scripts if x not in self._targets('script')}},True)}
    def _valid_channels(self,values,prefix=''):
        if prefix and not values.get('warning_enabled',True):return True
        c=channels(values.get(prefix+'channels',[]))
        return bool(c) and all(values.get(prefix+key) for ch,key in [('mobile','mobile_targets'),('script','script_targets')] if ch in c)
    async def async_step_auto_update(self,user_input=None):
        o=auto_settings(self.opts.get('auto_update',{}));de=language(self.hass)=='de';errors={}
        area_url_enabled=any(g.get('url_auto') and any(source_kind(k,self.opts.get('sources',{}).get(k,{}))=='url' for k in g['sources']) for g in notification_areas(self.opts))
        if user_input is not None:
            try:
                updated=auto_settings({**o,**user_input})
                if updated['enabled'] and not (self.opts.get('url_favorites') or any(source_kind(k,v)=='url' and v.get('location') for k,v in self.opts.get('sources',{}).items())):errors={'base':'no_favorites'}
                elif (updated['enabled'] or area_url_enabled) and (updated['notify_found'] or updated['notify_imported']) and not self._valid_channels(updated):errors={'base':'invalid_targets'}
                else:
                    self.opts['auto_update']=updated;return await self._save_and_return('source_menu')
            except (ValueError,TypeError):errors={'base':'invalid_input'}
        intervals=dict(zip(map(str,INTERVALS),('Jede Stunde','Alle 3 Stunden','Alle 6 Stunden','Alle 12 Stunden','Täglich','Alle 2 Tage','Wöchentlich') if de else ('Every hour','Every 3 hours','Every 6 hours','Every 12 hours','Daily','Every 2 days','Weekly')))
        self._auto_schema=vol.Schema({vol.Required('enabled',default=o['enabled']):bool,vol.Required('auto_import',default=o['auto_import']):bool,vol.Required('notify_found',default=o['notify_found']):bool,vol.Required('notify_imported',default=o['notify_imported']):bool,vol.Required('interval',default=str(o['interval'])):self._select(intervals),vol.Required('seasonal',default=o['seasonal']):bool,vol.Required('season_start',default=o['season_start']):selector.TextSelector(),vol.Required('season_end',default=o['season_end']):selector.TextSelector(),vol.Required('season_interval',default=str(o['season_interval'])):self._select(intervals),**self._channel_schema({**o,'channels':o.get('channels',['persistent'] if o.get('notify',True) else [])})})
        return self.async_show_form(step_id='auto_update',data_schema=self._auto_schema,errors=errors,description_placeholders={'area_url_enabled':'1' if area_url_enabled else '0'})
    async def async_step_warning_target(self,user_input=None):
        if user_input is not None:
            return await self._commit_warning({**self.pending_warning,'warning_target':user_input['target']})
        targets=self._targets('mobile')
        if not targets:return await self.async_step_empty_list()
        default=self.opts.get('warning_target'); key=vol.Required('target',default=default) if default in targets else vol.Required('target')
        return self.async_show_form(step_id='warning_target',data_schema=vol.Schema({key:self._select(targets)}))
    def _reminder_choices(self):
        names=self._names();names['all']=tr(self.hass,'all')
        return {r['id']:f'{r["name"] or tr(self.hass,"reminder")} · {", ".join(names.get(k,k) for k in r["types"])} · {r["lead"]} {tr(self.hass,"days")} · {r["time"][:5]} · {" / ".join(tr(self.hass,c) for c in channels(r.get("channels",r["channel"])))}' for r in reminders(self.opts)}
    async def async_step_reminder_edit(self,user_input=None):
        if not reminders(self.opts):return self.async_show_form(step_id='reminder_edit_empty',data_schema=vol.Schema({}))
        if user_input is not None:
            self.pending_reminder=next(r for r in reminders(self.opts) if r['id']==user_input['reminder']);return await self.async_step_reminder_detail()
        return self.async_show_form(step_id='reminder_edit',data_schema=vol.Schema({vol.Required('reminder'):self._select(self._reminder_choices())}))
    async def async_step_reminder_edit_empty(self,user_input=None):return await self.async_step_reminders()
    async def async_step_reminder_add(self,user_input=None):
        self.pending_reminder=new_reminder();return await self.async_step_reminder_new(user_input)
    async def async_step_reminder_new(self,user_input=None):
        return await self._reminder_form(user_input,'reminder_new')
    async def async_step_reminder_detail(self,user_input=None):
        return await self._reminder_form(user_input,'reminder_detail')
    async def _reminder_form(self,user_input,step):
        r=self.pending_reminder; names={'all':tr(self.hass,'all'),**self._names()}
        choices=self._notification_area_choices();de=language(self.hass)=='de'
        for area in r.get('area_ids',[]):
            if area not in choices:choices[area]='Nicht verfügbarer Bereich' if de else 'Unavailable area'
        if user_input is not None:
            try:
                user_input={**user_input,'lead':integer(user_input.get('lead'),0,365),'time':clock(user_input.get('time'))}
                selected=user_input.get('types',[])
                if not isinstance(user_input.get('name'),str) or not user_input['name'].strip() or len(user_input['name'])>100 or not isinstance(selected,list) or any(not isinstance(k,str) or k not in names for k in selected):raise ValueError()
            except (ValueError,TypeError):return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'base':'invalid_input'})
            if not selected:return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'types':'required_types'})
            if 'area_ids' in user_input:
                scope=user_input['area_ids']
                if not isinstance(scope,list) or not scope or any(not isinstance(k,str) or k not in choices for k in scope):return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'base':'invalid_input'})
                user_input['area_ids']=[ALL_AREAS] if ALL_AREAS in scope else list(dict.fromkeys(scope))
            self.pending_reminder=dict(r,**user_input);self.pending_reminder['types']=normalized_types(user_input['types']);self.pending_reminder.pop('type',None)
            if 'channels' in user_input:
                if not self._valid_channels(user_input):return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'base':'invalid_targets'})
                self.pending_reminder['channel']=channels(user_input['channels'])[0]
            if user_input.get('channel') in ('mobile','script'):return await self.async_step_reminder_target_new() if step=='reminder_new' else await self.async_step_reminder_target()
            return await self._save_reminder()
        area_fields={vol.Optional('area_ids',default=r.get('area_ids',[ALL_AREAS])):self._select(choices,True)} if len(choices)>1 else {}
        self._reminder_schema=vol.Schema({**area_fields,vol.Required('name',default=r['name'] or tr(self.hass,'reminder')):vol.All(str,vol.Length(min=1,max=100)),vol.Required('types',default=r['types']):self._select(names,True),vol.Required('lead',default=r['lead']):vol.All(vol.Coerce(int),vol.Range(min=0,max=365)),vol.Required('time',default=r['time']):selector.TimeSelector(),**self._channel_schema(r),vol.Required('enabled',default=r['enabled']):bool,vol.Required('suppress_confirmed',default=r['suppress_confirmed']):bool})
        return self.async_show_form(step_id=step,data_schema=self._reminder_schema)
    async def _save_reminder(self):
        r=self.pending_reminder;self.opts['reminders']=[x for x in reminders(self.opts) if x['id']!=r['id']]+[r]
        return await self._save_and_return('reminders')
    async def async_step_reminder_target_new(self,user_input=None):return await self._reminder_target(user_input,'reminder_target_new')
    async def async_step_reminder_target(self,user_input=None):return await self._reminder_target(user_input,'reminder_target')
    async def _reminder_target(self,user_input,step):
        if user_input is not None:self.pending_reminder['target']=user_input['target'];return await self._save_reminder()
        targets=self._targets(self.pending_reminder['channel'])
        if not targets:return await self.async_step_empty_list()
        default=self.pending_reminder.get('target');key=vol.Required('target',default=default) if default in targets else vol.Required('target')
        return self.async_show_form(step_id=step,data_schema=vol.Schema({key:self._select(targets)}))
    async def async_step_reminder_delete(self,user_input=None):
        if not reminders(self.opts):return self.async_show_form(step_id='reminder_delete_empty',data_schema=vol.Schema({}))
        if user_input is not None and user_input.get('reminder'):self.selected_reminder=user_input['reminder'];return await self.async_step_reminder_delete_confirm()
        return self.async_show_form(step_id='reminder_delete',data_schema=vol.Schema({vol.Required('reminder',default=[]):self._select(self._reminder_choices(),True)}))
    async def async_step_reminder_delete_empty(self,user_input=None):return await self.async_step_reminders()
    async def async_step_reminder_delete_confirm(self,user_input=None):
        if confirmed('reminder_delete_confirm',language(self.hass),user_input):
            async with self.config_entry.runtime_data.lock:await self._backup('before_delete')
            self.opts['reminders']=[r for r in reminders(self.opts) if r['id'] not in ([self.selected_reminder] if isinstance(self.selected_reminder,str) else self.selected_reminder)];return await self._save_and_return('reminders')
        return self.async_show_form(step_id='reminder_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_history(self,user_input=None):
        return self.async_show_menu(step_id='history',menu_options=['backups','history_settings','cards_reset','types_reset','full_reset'],description_placeholders={'status':''})
    async def async_step_history_settings(self,user_input=None):
        return self.async_show_menu(step_id='history_settings',menu_options=['history_filter','history_config','replacement_select','history_delete'],description_placeholders={'status':''})
    async def async_step_history_config(self,user_input=None):
        if user_input is not None:
            self.opts.update(history_enabled=user_input['history_enabled'],history_months=int(user_input['history_months']));return await self._save_and_return('history_settings')
        months=self.opts.get('history_months',24);choices={str(x):f'{x} {tr(self.hass,"months")}' for x in (6,12,24,36,60)};choices['0']=tr(self.hass,'unlimited');choices.setdefault(str(months),f'{months} {tr(self.hass,"months")}')
        return self.async_show_form(step_id='history_config',data_schema=vol.Schema({vol.Required('history_enabled',default=self.opts.get('history_enabled',True)):bool,vol.Required('history_months',default=str(months)):self._select(choices)}))
    def _history_rows(self):
        from .i18n import language
        rt=self.config_entry.runtime_data; names=self._names();lang=language(self.hass)
        def fmt(d):
            if not d:return '–'
            return f'{d[8:10]}.{d[5:7]}.{d[:4]}' if lang=='de' else d[:10]
        return [(key,record, f'{names.get(key.split("|",1)[-1].split(":",1)[0],key.split("|",1)[-1].split(":",1)[0])} · {fmt(record["date"])} · {tr(self.hass,record.get("status",""))}'+(f' · {tr(self.hass,"replacement")}: {fmt(record["replacement_date"])}' if record.get('replacement_date') else '')) for key,record in sorted((rt.history_records() if hasattr(rt,'history_records') else rt.history).items(),key=lambda x:(x[1]['date'],x[0]),reverse=True)]
    async def async_step_history_filter(self,user_input=None):
        if user_input is not None:
            self.history_filter=deepcopy(user_input);return await self.async_step_history_view()
        names={'all':tr(self.hass,'all'),**self._names()}
        for key,_,_ in self._history_rows():
            k=key.split('|',1)[-1].split(':',1)[0];names.setdefault(k,k)
        statuses={'all':tr(self.hass,'all_statuses'),**{k:tr(self.hass,k) for k in ('confirmed','assumed','missed','closed','pending_override')}}
        return self.async_show_form(step_id='history_filter',data_schema=vol.Schema({vol.Required('type',default='all'):self._select(names),vol.Required('status',default='all'):self._select(statuses)}))
    async def async_step_history_view(self,user_input=None):
        f=self.history_filter;rows=[(k,r,label) for k,r,label in self._history_rows() if (f['type']=='all' or k.split('|',1)[-1].startswith(f['type']+':')) and (f['status']=='all' or r['status']==f['status'])]
        pages=max(1,(len(rows)+24)//25); page=min(pages,max(1,int((user_input or {}).get('page',1))))
        visible=rows[(page-1)*25:page*25]
        missed=self._missed_choices() if any(r.get('status')=='missed' for _,r,_ in visible) else {}
        choices={k:label for k,_,label in visible if k in missed}
        selected=(user_input or {}).get('close_occurrence','')
        if selected and selected in choices:
            self.selected_missed=selected;return await self.async_step_missed_close_confirm()
        schema={vol.Required('page',default=str(page)):self._select({str(n):str(n) for n in range(1,pages+1)})} if pages>1 else {}
        if choices:schema[vol.Optional('close_occurrence',default='')]=self._select({'':('Bitte auswählen' if language(self.hass)=='de' else 'Please select'),**choices})
        return self.async_show_form(step_id='history_view',data_schema=vol.Schema(schema),description_placeholders={'rows':'  \n'.join(label for _,_,label in visible) or '–','count':str(len(rows)),'count_label':('Eintrag' if len(rows)==1 else 'Einträge') if language(self.hass)=='de' else ('entry' if len(rows)==1 else 'entries'),'page':str(page),'pages':str(pages),'has_close':'1' if choices else '0'})
    def _missed_choices(self):
        from .sources import missed_occurrences
        rt=self.config_entry.runtime_data
        ids=set(rt.missed_ids() if hasattr(rt,'missed_ids') else missed_occurrences(rt.events,rt.options,rt.history));return {k:label for k,_,label in self._history_rows() if k in ids}
    async def async_step_replacement_select(self,user_input=None):
        choices=self._missed_choices()
        if not choices:return await self.async_step_empty_list()
        if user_input is not None:self.selected_missed=user_input['occurrence'];return await self.async_step_replacement_detail()
        return self.async_show_form(step_id='replacement_select',data_schema=vol.Schema({vol.Required('occurrence'):self._select(choices)}))
    async def async_step_replacement_detail(self,user_input=None):
        errors={};today=dt_util.now().date();rt=self.config_entry.runtime_data
        if user_input is not None:
            from datetime import date
            try:chosen=date.fromisoformat(user_input['replacement_date'])
            except (TypeError,ValueError):chosen=None
            if chosen is not None and chosen>=today and await rt.set_missed(self.selected_missed,chosen.isoformat()):return self._finish_import()
            errors={'base':'invalid_replacement'}
        record=(rt.history_records() if hasattr(rt,'history_records') else rt.history).get(self.selected_missed,{});default=max(today.isoformat(),record.get('replacement_date',today.isoformat()))
        return self.async_show_form(step_id='replacement_detail',data_schema=vol.Schema({vol.Required('replacement_date',default=default):selector.DateSelector()}),errors=errors)
    async def async_step_missed_close(self,user_input=None):
        choices=self._missed_choices()
        if not choices:return await self.async_step_empty_list()
        if user_input is not None:self.selected_missed=user_input['occurrence'];return await self.async_step_missed_close_confirm()
        return self.async_show_form(step_id='missed_close',data_schema=vol.Schema({vol.Required('occurrence'):self._select(choices)}))
    async def async_step_missed_close_confirm(self,user_input=None):
        if confirmed('missed_close_confirm',language(self.hass),user_input):
            if await self.config_entry.runtime_data.set_missed(self.selected_missed):return self._finish_import()
            return await self.async_step_empty_list()
        return self.async_show_form(step_id='missed_close_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_backups(self,user_input=None):
        self.pending_deletion = None
        return self.async_show_menu(step_id='backups',menu_options=['backup_create','backup_restore','backup_delete'])

    async def async_step_backup_delete(self,user_input=None):
        self.pending_deletion = None
        de = language(self.hass) == 'de'
        folder, images, calendars = self._backup_paths()
        errors = {}
        try:
            records = await self.hass.async_add_executor_job(
                deletion_candidates, folder, self.config_entry.entry_id, images, calendars)
        except (ValueError, OSError):
            records = {}
            errors['base'] = 'save_failed'
        selected = (user_input or {}).get('backups', [])
        if user_input is not None:
            shown = getattr(self, 'shown_backups', {})
            if isinstance(selected,list) and selected and all(
                    isinstance(k,str) and k in records and shown.get(k)==records[k] for k in selected):
                self.pending_deletion = {k:records[k] for k in selected}
                return await self.async_step_backup_delete_confirm()
            errors['base'] = 'backup_selection_changed'
        self.shown_backups = records
        choices = {k:self._backup_label(k,v) for k,v in sorted(records.items(),key=lambda x:backup_timestamp(x[1]),reverse=True)}
        info = ('Wähle die manuellen Datensicherungen aus.' if de else 'Select manual backups.')
        if not choices:
            info = 'Keine manuellen Datensicherungen vorhanden.' if de else 'No manual backups available.'
        schema = {vol.Required('backups',default=[]):self._select(choices,True)} if choices else {}
        return self.async_show_form(step_id='backup_delete',data_schema=vol.Schema(schema),
            description_placeholders={'info':info},errors=errors)

    def _backup_label(self,key,record):
        return f"{backup_date(record,language(self.hass))} · {key.removeprefix('manual:')} · {record['size']} Bytes"

    async def async_step_backup_delete_confirm(self,user_input=None):
        selected = getattr(self,'pending_deletion',None)
        if not selected:
            return await self.async_step_backup_delete()
        if confirmed('backup_delete_confirm',language(self.hass),user_input):
            folder, images, calendars = self._backup_paths()
            self.pending_deletion = None
            try:
                async with self.config_entry.runtime_data.lock:
                    await self.hass.async_add_executor_job(delete_manual_backups,folder,
                        self.config_entry.entry_id,images,calendars,selected)
            except (ValueError,OSError) as exc:
                result = await self.async_step_backup_delete()
                result['errors'] = {'base':'backup_selection_changed' if isinstance(exc,ValueError) else 'save_failed'}
                return result
            return await self.async_step_backups()
        details = '\n'.join('- '+self._backup_label(k,v) for k,v in selected.items())
        return self.async_show_form(step_id='backup_delete_confirm',
            data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),
            description_placeholders={'selection':details})

    def _backup_store(self,kind):return Store(self.hass,1,f'{DOMAIN}.{self.config_entry.entry_id}.{kind}')
    def _backup_paths(self):
        return (data_path(self.hass,'backups'),data_path(self.hass,'images'),data_path(self.hass,'calendars'))
    def _backup_file(self,kind):
        from pathlib import Path
        folder,images,calendars=self._backup_paths()
        if kind.startswith('manual:'):
            name=kind.removeprefix('manual:')
            if Path(name).name!=name:raise ValueError('Invalid backup name')
            path=Path(folder)/name
        elif kind=='backup':path=manual_backup_path(folder,self.config_entry.entry_id,dt_util.now().date())
        else:path=Path(folder)/self.config_entry.entry_id/(kind+'.json')
        return Backup(path,images,calendars)
    async def _read_backup(self,kind):
        # Old per-entry manual backup and HA storage remain readable without moving/deleting files.
        if kind=='backup':
            folder,images,calendars=self._backup_paths()
            file=Backup(data_path(self.hass,'backups',self.config_entry.entry_id,'backup.json'),images,calendars)
        else:file=self._backup_file(kind)
        data=await self.hass.async_add_executor_job(file.load)
        if kind.startswith('manual:'):
            return data if data and data.get('backup_owner')==self.config_entry.entry_id else None
        if data is None:data=await self._backup_store(kind).async_load()
        return backup_payload(data) if data is not None else None
    async def _backup_records(self):
        folder,images,calendars=self._backup_paths()
        kinds=await self.hass.async_add_executor_job(manual_backups,folder,self.config_entry.entry_id,images,calendars)
        for kind in ('backup','before_full_reset','before_reset','before_restore','before_delete','before_auto_update','before_source_switch','before_import','after_import'):
            try:record=await self._read_backup(kind)
            except (ValueError,OSError,TypeError):continue
            if record:
                from pathlib import Path
                path=Path(data_path(self.hass,'backups',self.config_entry.entry_id,kind+'.json'))
                legacy=Path(self.hass.config.path('.storage',f'{DOMAIN}.{self.config_entry.entry_id}.{kind}'))
                def size():
                    for candidate in (path,legacy):
                        try:
                            if not candidate.is_symlink() and candidate.is_file():return candidate.stat().st_size
                        except OSError:pass
                    return None
                kinds[kind]={'date':record.get('date'),'size':await self.hass.async_add_executor_job(size)}
        return dict(sorted(kinds.items(),key=lambda item:backup_timestamp(item[1]),reverse=True))
    async def _backup(self,kind,options=None):
        rt=self.config_entry.runtime_data; now=dt_util.now(); payload={'options':deepcopy(self.opts if options is None else options),'history':deepcopy(rt.history),'sent':deepcopy(rt.sent),'warnings':deepcopy(rt.warnings),'auto_check':deepcopy(getattr(rt,'auto_check',{})),'source_states':deepcopy(getattr(rt,'source_states',{})),'manual_history':deepcopy(getattr(rt,'manual_history',{})),'manual_sent':deepcopy(getattr(rt,'manual_sent',{})),'history_observed':deepcopy(getattr(rt,'_extra_state',{}).get('history_observed',{})),'calendar_cache':deepcopy(getattr(rt,'calendar_cache',{})),'date':now.isoformat()}
        if kind=='backup':
            folder,images,calendars=self._backup_paths()
            await self.hass.async_add_executor_job(write_manual_backup,folder,self.config_entry.entry_id,now.date(),images,calendars,payload)
        else:await self.hass.async_add_executor_job(self._backup_file(kind).write,payload)
    async def async_step_backup_create(self,user_input=None):
        if confirmed('backup_create',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('backup')
            return await self.async_step_backup_done()
        file=await self.hass.async_add_executor_job(self._backup_file,'backup')
        records=await self._backup_records()
        kind=next((k for k in records if k=='backup' or k.startswith('manual:')),None)
        saved=records.get(kind,{})
        latest=next(iter(records),None);last=records.get(latest,{})
        lang=language(self.hass);empty='Noch keine Sicherung vorhanden' if lang=='de' else 'No backup yet'
        no_manual='Noch keine manuelle Sicherung vorhanden' if lang=='de' else 'No manual backup yet'
        def size(record):return str(record['size']) if record.get('size') is not None else '–'
        return self.async_show_form(step_id='backup_create',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'path':str(file.path),'date':backup_date(saved,lang) if kind else no_manual,'size':size(saved),'latest_date':backup_date(last,lang) if latest else empty,'latest_size':size(last),'latest_reason':tr(self.hass,'backup' if latest=='backup' or (latest or '').startswith('manual:') else latest) if latest else '–'})
    async def async_step_backup_done(self,user_input=None):
        if user_input is not None:return await self.async_step_backups()
        return self.async_show_form(step_id='backup_done',data_schema=vol.Schema({}))
    async def async_step_backup_restore(self,user_input=None):
        kinds=await self._backup_records()
        if not kinds:return await self.async_step_empty_list()
        selected=(user_input or {}).get('backup_kind',next(iter(kinds)))
        valid=selected in kinds and (user_input is None or 'backup_kind' in user_input)
        if selected not in kinds:selected=next(iter(kinds))
        if valid and confirmed('backup_restore',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:
                try:saved=await self._read_backup(selected)
                except (ValueError,OSError,TypeError):saved=None
                if not saved or saved.get('date')!=kinds[selected].get('date'):
                    return await self.async_step_backup_restore()
                await self._backup('before_restore');old=rt.history,rt.sent,rt.warnings,getattr(rt,'calendar_cache',{}),getattr(rt,'events',[]),getattr(rt,'auto_check',{}),getattr(rt,'source_states',{}),getattr(rt,'manual_history',{}),getattr(rt,'manual_sent',{}),rt.options
                old_extra=deepcopy(getattr(rt,'_extra_state',{}))
                try:
                    await self.hass.async_add_executor_job(self._backup_file(selected).restore_files,saved)
                    if hasattr(rt,'_extra_state'):rt._extra_state['history_observed']=deepcopy(saved.get('history_observed',{}))
                    rt.source_states=deepcopy(saved.get('source_states',{}));rt.manual_history=deepcopy(saved.get('manual_history',{}));rt.manual_sent=deepcopy(saved.get('manual_sent',{}));rt.history=deepcopy(saved['history']);rt.sent=deepcopy(saved['sent']);rt.warnings=deepcopy(saved.get('warnings',{}));rt.auto_check=deepcopy(saved.get('auto_check',{}));rt.calendar_cache=deepcopy(saved.get('calendar_cache',{}))
                    rt.options=relocate_options(self.hass,migrate(upgrade('options',saved['options'])));rt.events=rt.calendar_cache.get(rt.options['location'],[]) if rt.options.get('source')=='calendar' else rt.options.get('snapshot',[])
                    await rt.save()
                except Exception:rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.events,rt.auto_check,rt.source_states,rt.manual_history,rt.manual_sent,rt.options=old;rt._extra_state=old_extra;raise
            self.opts=relocate_options(self.hass,migrate(upgrade('options',saved['options'])));self.opts[CONSENT]=deepcopy((dict(self.config_entry.data)|dict(self.config_entry.options)).get(CONSENT,{}));self.opts[EVENTS]=deepcopy((dict(self.config_entry.data)|dict(self.config_entry.options)).get(EVENTS,{}));return self._finish_import()
        import json
        lang=language(self.hass);details={}
        for kind,record in kinds.items():
            manual=kind=='backup' or kind.startswith('manual:')
            details[kind]={'date':backup_date(record,lang),'type':('Manuelle Sicherung' if lang=='de' else 'Manual backup') if manual else ('Automatische Sicherung' if lang=='de' else 'Automatic backup'),'reason':tr(self.hass,'backup' if manual else kind)}
        return self.async_show_form(step_id='backup_restore',data_schema=vol.Schema({vol.Required('backup_kind',default=selected):self._select({kind:f'{detail["date"]} – {detail["reason"]}' for kind,detail in details.items()}),vol.Required('confirm',default=False):bool}),description_placeholders={'backup_details':json.dumps(details,ensure_ascii=False)})
    async def async_step_calendar_delete(self,user_input=None):
        if self.opts.get('source')=='calendar':return await self.async_step_calendar_readonly()
        if confirmed('calendar_delete',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('before_delete')
            self.opts['snapshot']=[];result=await self._save_and_return('history')
            if result.get('type')=='menu':result['description_placeholders']={'status':('Die importierten Kalenderdaten wurden gelöscht. Einstellungen und Originaldateien bleiben erhalten.' if language(self.hass)=='de' else 'Imported calendar data was deleted. Settings and original files remain unchanged.')}
            return result
        return self.async_show_form(step_id='calendar_delete',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_calendar_readonly(self,user_input=None):
        if user_input is not None:return await self.async_step_init()
        return self.async_show_form(step_id='calendar_readonly',data_schema=vol.Schema({}))
    async def async_step_history_delete(self,user_input=None):
        if confirmed('history_delete',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:
                await self._backup('before_delete');old=rt.history;old_states=deepcopy(getattr(rt,'source_states',{}));old_manual=deepcopy(getattr(rt,'manual_history',{}));old_extra=deepcopy(getattr(rt,'_extra_state',{}))
                def retain(history):return {k:v for k,v in history.items() if max(v['date'],v.get('replacement_date',v['date']))>=dt_util.now().date().isoformat() or v.get('status') in ('missed','pending_override')}
                rt.history=retain(old)
                for state in getattr(rt,'source_states',{}).values():state['history']=retain(state.get('history',{}))
                if hasattr(rt,'manual_history'):rt.manual_history=retain(rt.manual_history)
                if hasattr(rt,'_extra_state'):
                    observed=rt._extra_state.get('history_observed',{})
                    rt._extra_state['history_observed']={sid:{k:v for k,v in items.items() if v['date']>=dt_util.now().date().isoformat()} for sid,items in observed.items()}
                try:await rt.save()
                except Exception:rt.history=old;rt.source_states=old_states;rt.manual_history=old_manual;rt._extra_state=old_extra;raise
            result=await self._save_and_return('history_settings')
            if result.get('type')=='menu':result['description_placeholders']={'status':('Vergangene Historieneinträge wurden gelöscht. Aktuelle Abholstatus bleiben erhalten.' if language(self.hass)=='de' else 'Past history records were deleted. Current collection statuses remain unchanged.')}
            return result
        return self.async_show_form(step_id='history_delete',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_cards_reset(self,user_input=None):
        errors={}
        if confirmed('cards_reset',language(self.hass),user_input):
            from .card_reset import prepare,apply,rollback
            from .local_storage import atomic_write
            from uuid import uuid4
            import json
            old=deepcopy(self.opts);applied=[]
            try:
                # HA ConfigEntry.options is a read-only MappingProxyType, not a dict.
                entry_before=deepcopy(dict(self.config_entry.options))
                from homeassistant.components.lovelace.const import LOVELACE_DATA
                from homeassistant.components.lovelace.dashboard import ConfigNotFound
                rt=self.config_entry.runtime_data
                async with rt.lock:
                    plan=await prepare(self.hass.data[LOVELACE_DATA].dashboards,ConfigNotFound)
                    await self._backup('before_cards_reset')
                    # Dashboard snapshots are local-only and uniquely named. Retain the checkpoint even on failure.
                    checkpoint=data_path(self.hass,'backups',self.config_entry.entry_id,'cards-reset-'+uuid4().hex+'.json')
                    raw=json.dumps({'dashboards':[{'id':k,'config':o} for k,_,o,_ in plan]},ensure_ascii=False).encode()
                    await self.hass.async_add_executor_job(atomic_write,checkpoint,raw)
                    applied=await apply(plan)
                    if self.config_entry.options!=entry_before:raise RuntimeError('Integration options changed during card reset')
                    self.opts.update(dashboard_defaults={},preview_days=30,show_actions=False,status_icons={})
                    self.hass.config_entries.async_update_entry(self.config_entry,options=deepcopy(self.opts))
            except Exception as exc:
                self.opts=old
                try:await rollback(applied)
                except Exception:_LOGGER.error('Card reset rollback incomplete; local checkpoint retained')
                # A safely rolled-back reset is reported in the dialog only.
                errors={'base':'save_failed'}
            else:
                for frame in getattr(self,'_ail_frames',[]):frame['state']['opts']=deepcopy(self.opts)
                return await self.async_step_history()
        return self.async_show_form(step_id='cards_reset',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),errors=errors)

    async def async_step_types_reset(self,user_input=None):
        names=self._names();fields={k:tr(self.hass,'reset_'+k) for k in ('name','color','image','cutoff','mode')}
        if user_input is not None and user_input.get('types') and user_input.get('fields'):
            types=list(names) if 'all' in user_input['types'] else [k for k in user_input['types'] if k in names]
            selected_fields=list(fields) if 'all' in user_input['fields'] else [k for k in user_input['fields'] if k in fields]
            if types and selected_fields:
                self.pending_reset={'types':types,'fields':selected_fields}
                return await self.async_step_types_reset_confirm()
        self.pending_reset=None
        return self.async_show_form(step_id='types_reset',data_schema=vol.Schema({vol.Required('types',default=[]):self._select({'all':tr(self.hass,'all'),**names},True),vol.Required('fields',default=[]):self._select({'all':tr(self.hass,'all_settings'),**fields},True)}),errors={'base':'required_types'} if user_input is not None else {})
    async def async_step_types_reset_confirm(self,user_input=None):
        if not getattr(self,'pending_reset',None):return await self.async_step_types_reset()
        if confirmed('types_reset_confirm',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('before_reset')
            self.opts=reset_types(self.opts,self.pending_reset['types'],self.pending_reset['fields'])
            result=await self._save_and_return('history')
            if result.get('type')=='menu':result['description_placeholders']={'status':tr(self.hass,'reset_done')}
            return result
        return self.async_show_form(step_id='types_reset_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'types':', '.join(self._names()[k] for k in self.pending_reset['types']),'fields':', '.join(tr(self.hass,'reset_'+k) for k in self.pending_reset['fields'])})
    async def async_step_full_reset(self,user_input=None):
        if confirmed('full_reset',language(self.hass),user_input):
            rt=self.config_entry.runtime_data
            async with rt.lock:
                await self._backup('before_full_reset')
                fresh={'source':'file','location':'','sources':{},'snapshot':[],'mappings':{},'image_schema':2,'cutoff':'12:00','mode':'either','warning_amount':4,'warning_unit':'count','warning_repeat':'daily','warning_enabled':True,'history_months':24,'reminders':[]}
                fresh=upgrade('options',fresh)
                previous_extra=deepcopy(getattr(rt,'_extra_state',{}))
                previous=(rt.options,rt.events,rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.auto_check,getattr(rt,'source_states',{}),getattr(rt,'manual_history',{}),getattr(rt,'manual_sent',{}))
                try:
                    rt.options=fresh;rt.events=[];rt.history={};rt.sent={};rt.warnings={};rt.calendar_cache={};rt.auto_check={};rt.source_states={};rt.manual_history={};rt.manual_sent={};rt._extra_state={};await rt.save()
                    self.hass.config_entries.async_update_entry(self.config_entry,data={},options=fresh)
                except Exception:
                    rt.options,rt.events,rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.auto_check,rt.source_states,rt.manual_history,rt.manual_sent=previous
                    rt._extra_state=previous_extra
                    await rt.save();raise
            self.opts=fresh
            self.previous_active=None
            getattr(self,'_ail_frames',[]).clear();getattr(self,'_ail_redo',[]).clear()
            # The backup is complete; clear only owned uploads, leaving all backup files intact.
            try:await self.hass.async_add_executor_job(clear_managed_files,data_path(self.hass))
            except (OSError,ValueError) as exc:_LOGGER.warning('Reset cleanup failed (%s)',type(exc).__name__)
            return await self.async_step_source()
        return self.async_show_form(step_id='full_reset',data_schema=vol.Schema({vol.Required('confirm',default=''):str}))
    async def async_step_about(self,user_input=None):
        if user_input is not None: return await self.async_step_init()
        return self.async_show_form(step_id='about',data_schema=vol.Schema({}),description_placeholders={'version':REVISION.split('-')[0],'revision':REVISION.rsplit('-',1)[-1],'stage':REVISION.split('-')[1]})
