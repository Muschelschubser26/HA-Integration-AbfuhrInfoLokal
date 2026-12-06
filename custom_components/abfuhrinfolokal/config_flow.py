"""UI-only setup with preview and explicit approval of imported snapshots."""
import logging
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.util import dt as dt_util
from .const import DOMAIN, REVISION
from .source import load, error_detail, download
from .local_storage import Backup, read_upload, persist_calendar, clear_managed_files
from .engine import CATALOG, classify, norm
from .i18n import language, tr
from .navigation import install_navigation
from .settings import PULSE_CHOICES, dashboard_defaults, reminders, new_reminder, normalized_types, image_url, warning_settings, channels, reset_types, controls, card_controls, status_settings, PREVIEW_PERIODS
from .images import save_image,remove_image,standard_images
from .sources import migrate, project, commit_source, future, combine, importable, KINDS
from .auto_update import check_cycle, year_of_url
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.helpers.storage import Store
from copy import deepcopy
_LOGGER=logging.getLogger(__name__)

class ImportSteps:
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
            self.opts.pop('member',None)
            self.pending_calendar=None; self.pending_download=None
            if self.opts['source']=='file' and user_input.get('file'):
                try:self.pending_calendar=await self.hass.async_add_executor_job(self._receive_calendar,user_input['file'])
                except Exception as exc:return self._import_error(exc)
                self.opts['location']=''
            else:self.opts['location']=user_input.get('location','')
            if not self.opts['location'] and self.pending_calendar is None:return self._import_error(ValueError('Invalid source'))
            return await self._read()
        default='' 
        if self.opts['source']=='calendar':
            field=selector.SelectSelector(selector.SelectSelectorConfig(options=calendars,mode='dropdown'))
            default=self.opts.get('location') if self.opts.get('location') in {c['value'] for c in calendars} else calendars[0]['value']
        else: field=str
        if self.opts['source']=='file':
            return self.async_show_form(step_id='location_file',data_schema=vol.Schema({vol.Optional('location',default=default):str,vol.Optional('file'):selector.FileSelector(selector.FileSelectorConfig(accept='.ics,.zip'))}),errors=errors)
        return self.async_show_form(step_id='location_calendar',data_schema=vol.Schema({vol.Required('location',default=default):field}),errors=errors)
    async def async_step_location_calendar(self,user_input=None):return await self.async_step_location(user_input)

    def _favorites(self):return self.opts.get('url_favorites',{})

    async def _check_address(self,url):
        """Explicit check only; cache verified bytes for this flow and exact URL."""
        from .source import inspect_calendars
        url=url.strip(); self.checked_url=None; self.pending_download=None; self.valid_members=[];self.address_details=None
        try:
            raw=await download(self.hass,url)
            self.valid_members=await inspect_calendars(self.hass,raw)
            self.checked_url=url;self.pending_download=raw
        except Exception:
            return 0
        # Comparison is read-only. A valid calendar may have no additional occurrences.
        try:
            from .source import parse_raw
            today=dt_util.now().date();existing=[];options=deepcopy(self.opts)
            sources=options.get('sources',{})
            for k,src in sources.items():
                options['mappings']={**src.get('mappings',{}),**options.get('mappings',{})}
                existing.extend(src.get('snapshot',[]))
            rt=getattr(getattr(self,'config_entry',None),'runtime_data',None)
            if rt is not None:existing.extend(getattr(rt,'events',[]))
            candidates=[];unmapped=set()
            for member in self.valid_members:
                rows,_=await parse_raw(self.hass,raw,{'member':member});rows=future(rows,today)
                candidates.extend(rows)
                unmapped.update(e['title'] for e in rows if norm(e['title']) not in options.get('mappings',{}) and len(classify(e,options.get('mappings',{}),options.get('rules',[])))!=1)
            _,counts=combine(future(existing,today),importable(candidates,options),options,True)
            self.address_details={**counts,'unmapped':bool(unmapped)}
        except Exception:
            # Keep validation success; do not report an unverified count as zero.
            self.address_details=None
        return len(self.valid_members)

    def _favorite_schema(self,step,values,errors=None,status=None):
        import json
        schema={}
        if step=='location_url':
            schema[vol.Required('favorite',default=values.get('favorite','__none__'))]=self._select_favorites()
        else:schema[vol.Required('name',default=values.get('name',''))]=selector.TextSelector()
        schema[vol.Required('location',default=values.get('location',''))]=selector.TextSelector()
        if step=='location_url':schema[vol.Optional('save_favorite',default=values.get('save_favorite',False))]=bool
        return self.async_show_form(step_id=step,data_schema=vol.Schema(schema),errors=errors or {},description_placeholders={'favorite_urls':json.dumps({k:v['url'] for k,v in self._favorites().items()}),'address_count':str(status) if status is not None else '', 'address_details':json.dumps(getattr(self,'address_details',None)) if status else ''})

    def _select_favorites(self):
        choices={'__none__':tr(self.hass,'choose_favorite'),**{k:v['name'] for k,v in self._favorites().items()}}
        return selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in choices.items()],mode='dropdown'))

    async def async_step_location_url(self,user_input=None):
        if user_input is None:return self._favorite_schema('location_url',{})
        values=dict(user_input); url=values.get('location','').strip()
        values['location']=url
        if values.pop('ail_check',False):
            count=await self._check_address(url)
            return self._favorite_schema('location_url',values,status=count)
        if not url:return self._favorite_schema('location_url',values,{'location':'invalid_address'})
        if not values.pop('ail_cache_ok',False) or getattr(self,'checked_url',None)!=url or getattr(self,'pending_download',None) is None:
            if not await self._check_address(url):return self._favorite_schema('location_url',values,{'location':'invalid_address'},0)
        self.opts['location']=url;self.opts.pop('member',None);self.pending_calendar=None
        self.favorite_import=values.get('favorite','') if values.get('save_favorite') else None
        if self.favorite_import=='__none__':self.favorite_import=''
        self.favorite_name=None
        if self.favorite_import=='' or (self.favorite_import is not None and self.favorite_import not in self._favorites()):
            self.favorite_import='';return await self.async_step_favorite_import_name()
        return await self._read()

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
        if name:favorites[key or uuid4().hex]={'name':name,'url':self.opts['location']}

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
        today=dt_util.now().date(); self.ignored_past=len(self.events)-len(future(self.events,today));self.events=future(self.events,today)
        return await self.async_step_mapping()

    def _import_error(self,exc):
        detail=error_detail(exc,language(self.hass))
        if self.opts.get('source')=='url' and isinstance(exc,ValueError) and str(exc)=='Invalid VCALENDAR':
            detail+=(' – Möglicherweise wurde der Kalender noch nicht veröffentlicht.' if language(self.hass)=='de' else ' – The calendar may not have been published yet.')
        _LOGGER.warning('Calendar import failed: %s',detail)
        return self.async_show_form(step_id='import_error',data_schema=vol.Schema({}),description_placeholders={'detail':detail},last_step=False)

    async def async_step_import_error(self,user_input=None):
        return await self.async_step_location()

    async def async_step_member(self,user_input=None):
        if user_input is not None:
            self.opts['member']=user_input['member']; return await self._read()
        return self.async_show_form(step_id='member',data_schema=vol.Schema({vol.Required('member'):vol.In(self.members)}))

    async def async_step_mapping(self,user_input=None):
        mappings=self.opts.get('mappings',{}); rules=self.opts.get('rules',[])
        unique={norm(e['title']):e for e in self.events}; pending=[(k,e) for k,e in sorted(unique.items()) if k not in mappings]
        if not pending: return await self.async_step_preview()
        # Bounded form, one batch of titles at a time; user sees real names only here.
        pending=pending[:20]; lang=language(self.hass); idx=0 if lang=='de' else 1
        choices=[{'value':k,'label':self.opts.get('types',{}).get(k,{}).get('name') or v[idx]} for k,v in CATALOG.items()]+[{'value':k,'label':v.get('name',k)} for k,v in self.opts.get('types',{}).items() if k not in CATALOG]+[{'value':'__ignore__','label':tr(self.hass,'ignore')},{'value':'__new__','label':tr(self.hass,'new_type')}]
        if user_input is not None:
            for k,e in pending:
                v=user_input[e['title']]
                if v=='__new__':
                    import hashlib
                    v='custom_'+hashlib.sha256(k.encode()).hexdigest()[:10]
                    self.opts.setdefault('types',{})[v]={'name':e['title'][:100],'default_name':e['title'][:100],'color':'#78909c'}
                mappings[k]=None if v=='__ignore__' else v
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
        return self.async_show_form(step_id='mapping',data_schema=vol.Schema(schema),description_placeholders={'titles':'\n'.join(e['title'] for k,e in pending)})

    async def async_step_preview(self,user_input=None):
        today=dt_util.now().date(); candidates=future(self.events,today); current=importable(candidates,self.opts)
        old=self.opts.get('snapshot',[]); historic=[e for e in old if e['date']<today.isoformat()]; existing=[e for e in future(old,today) if self.opts.get('mappings',{}).get(norm(e['title']),'__unmapped__') is not None]
        _,counts=combine(existing,current,self.opts,True)
        if user_input is not None:
            if not user_input['confirm']:return await self.async_step_location()
            if getattr(self,'preview_day',today)!=today:return await self.async_step_preview()
            if isinstance(self,AbfuhrOptions):
                rt=self.config_entry.runtime_data
                async with rt.lock:await self._backup('before_import',rt.options)
            if getattr(self,'pending_calendar',None) is not None:
                self.opts['location']=await self.hass.async_add_executor_job(persist_calendar,self.hass.config.path(DOMAIN,'calendars'),self.pending_calendar)
            if self.opts['source']!='calendar':
                from .engine import dedup
                merged,_=combine(existing,current,self.opts,user_input.get('ignore_existing',True))
                self.opts['snapshot']=dedup(historic+merged)
            else:self.opts['snapshot']=[]
            self._commit_import_favorite()
            self.opts=commit_source(self.opts,self.opts['source'],getattr(self,'previous_active',None))
            if isinstance(self,AbfuhrOptions):return await self._save_and_return('source_menu')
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
        return self.async_show_form(step_id='preview',data_schema=vol.Schema({vol.Required('confirm',default=False):bool,vol.Optional('ignore_existing',default=True):bool}),description_placeholders={'count':str(len(dates)),'first':display_date(dates[0]) if dates else '–','last':display_date(dates[-1]) if dates else '–','types':summary,'new':str(counts['new']),'existing':str(counts['existing']),'changed':str(counts['changed']),'past':str(getattr(self,'ignored_past',0)+len(self.events)-len(candidates))})

@install_navigation
class AbfuhrConfigFlow(ImportSteps,config_entries.ConfigFlow,domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        await self.async_set_unique_id(DOMAIN); self._abort_if_unique_id_configured()
        self.opts={'cutoff':'12:00','mode':'either','warning_amount':4,'warning_unit':'count','warning_repeat':'daily','warning_enabled':True,'history_months':24,'reminders':[]}
        return await self.async_step_source()
    def _finish_import(self):
        return self.async_create_entry(title='AbfuhrInfoLokal',data=self.opts)
    @staticmethod
    def async_get_options_flow(config_entry):
        return AbfuhrOptions()

@install_navigation
class AbfuhrOptions(ImportSteps,config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        import copy
        self.opts=migrate(dict(self.config_entry.data)|dict(self.config_entry.options))
        return self.async_show_menu(step_id='init',menu_options=['source_menu','waste_menu','times','reminders','images','dashboard','history','about'])
    def _finish_import(self):
        if self.opts.get('source') in KINDS and self.opts.get('location'):self.opts=commit_source(self.opts,self.opts['source'],self.opts['source'])
        return self.async_create_entry(title='',data=self.opts)
    async def _save_and_return(self,parent):
        """Commit settings before returning to the owning menu, keeping drafts coherent."""
        manager=getattr(self.hass,'config_entries',None)
        if manager is None:return self._finish_import()
        if self.opts.get('source') in KINDS and self.opts.get('location'):
            self.opts=commit_source(self.opts,self.opts['source'],self.opts['source'])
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
        return self.async_show_menu(step_id='source_menu',menu_options=['source_calendar','source_file','source_url','source_active','favorites','source_switch'])
    async def async_step_source_switch(self,user_input=None):
        o=self.opts.get('source_switch',{})
        if user_input is not None:
            if user_input.get('enabled') and user_input.get('channels') and not self._valid_channels(user_input):return self.async_show_form(step_id='source_switch',data_schema=self._switch_schema,errors={'base':'invalid_targets'})
            self.opts['source_switch']=dict(user_input);return await self._save_and_return('source_menu')
        self._switch_schema=vol.Schema({vol.Required('enabled',default=o.get('enabled',True)):bool,**self._channel_schema(o)})
        return self.async_show_form(step_id='source_switch',data_schema=self._switch_schema)
    async def _choose_source(self,kind):
        self.previous_active=self.opts.get('source') if self.opts.get('location') else None;self.pending_calendar=None;self.pending_download=None;self.checked_url=None;self.favorite_import=None
        old_mappings=deepcopy(self.opts.get('mappings',{}))
        self.opts=project(migrate(self.opts),kind)
        # Reuse known title mappings as suggestions without overriding the target source.
        self.opts['mappings']={**old_mappings,**self.opts.get('mappings',{})}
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
        if user_input is None:return self._favorite_schema(step,{'name':old.get('name',''),'location':old.get('url','')})
        values=dict(user_input);url=values.get('location','').strip();name=values.get('name','').strip();values.update(location=url,name=name)
        if values.pop('ail_check',False):return self._favorite_schema(step,values,status=await self._check_address(url))
        if not 0<len(name)<=100 or any(k!=key and v['name'].casefold()==name.casefold() for k,v in self._favorites().items()):return self._favorite_schema(step,values,{'name':'invalid_favorite_name'})
        if not values.pop('ail_cache_ok',False) or getattr(self,'checked_url',None)!=url or getattr(self,'pending_download',None) is None:
            if not await self._check_address(url):return self._favorite_schema(step,values,{'location':'invalid_address'},0)
        from uuid import uuid4
        self.opts.setdefault('url_favorites',{})[key or uuid4().hex]={'name':name,'url':url}
        self.pending_download=None;self.checked_url=None
        return await self._save_and_return('favorites')
    async def async_step_favorite_delete(self,user_input=None):
        if not self._favorites():return await self.async_step_empty_list()
        if user_input is not None:
            self.favorite_delete_keys=[k for k in user_input['favorites'] if k in self._favorites()]
            return await self.async_step_favorite_delete_confirm()
        return self.async_show_form(step_id='favorite_delete',data_schema=vol.Schema({vol.Required('favorites'):self._select({k:v['name'] for k,v in self._favorites().items()},True)}))
    async def async_step_favorite_delete_confirm(self,user_input=None):
        if user_input and user_input.get('confirm'):
            for k in self.favorite_delete_keys:self.opts.get('url_favorites',{}).pop(k,None)
            return await self._save_and_return('favorites')
        return self.async_show_form(step_id='favorite_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_source_active(self,user_input=None):
        sources=self.opts.get('sources',{});choices={}
        from pathlib import Path
        from urllib.parse import urlsplit
        for k in KINDS:
            location=sources.get(k,{}).get('location')
            if not location:continue
            if k=='calendar':
                state=self.hass.states.get(location); label=state.name if state else location
            elif k=='file':
                label=Path(location).name
                if len(Path(location).stem)==64 and all(c in '0123456789abcdef' for c in Path(location).stem):label=tr(self.hass,'uploaded_calendar')
            else:label=urlsplit(location).hostname or tr(self.hass,k)
            choices[k]=f'{tr(self.hass,k)} – {label}'
        if not choices:return await self.async_step_empty_list()
        # Both dialogs edit the same source_switch.enabled value. Notification settings stay intact.
        switch_enabled=self.opts.get('source_switch',{}).get('enabled',True)
        schema=vol.Schema({vol.Required('active_source',default=self.opts.get('source')):self._select(choices),vol.Required('enabled',default=switch_enabled):bool})
        if user_input is not None:
            kind=user_input['active_source']
            if kind not in choices:raise ValueError('Unconfigured source')
            target=project(self.opts,kind)
            # A checkbox-only edit must not depend on availability of an already active calendar.
            if kind=='calendar' and kind!=self.opts.get('source'):
                try:await load(self.hass,target)
                except Exception:return self.async_show_form(step_id='source_active',data_schema=self.add_suggested_values_to_schema(schema,user_input),errors={'base':'source_unavailable'})
            target['source_switch']={**target.get('source_switch',{}),'enabled':user_input.get('enabled',switch_enabled)}
            self.opts=target;return await self._save_and_return('source_menu')
        return self.async_show_form(step_id='source_active',data_schema=schema)
    async def async_step_waste_menu(self,user_input=None):
        return self.async_show_menu(step_id='waste_menu',menu_options=['types','rules_menu'])
    def _select(self,choices,multiple=False):
        return selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in choices.items()],mode='dropdown',multiple=multiple))
    def _names(self):
        idx=0 if language(self.hass)=='de' else 1
        names={k:v[idx] for k,v in CATALOG.items()}; names.update({k:v.get('name') or CATALOG.get(k,(k,k))[idx] for k,v in self.opts.get('types',{}).items()}); return names
    async def async_step_images(self,user_input=None):
        return self.async_show_menu(step_id='images',menu_options=['image_assign','image_delete'])
    async def async_step_image_assign(self,user_input=None):
        if user_input is not None:
            self.selected=user_input['type']; return await self.async_step_image_detail()
        return self.async_show_form(step_id='image_assign',data_schema=vol.Schema({vol.Required('type'):self._select(self._names())}))
    def _images(self):
        names=self._names(); choices={'__default__':tr(self.hass,'standard_image')}
        choices.update({f'/abfuhrinfolokal_static/{k}.svg':names[k] for k in CATALOG if k not in ('restmuell','gelbe_tonne','papiertonne','biotonne')})
        choices.update({url:label for url,(label,_) in standard_images(language(self.hass)).items()})
        choices.update({p:label for p,label in self.opts.get('image_library',{}).items() if image_url(p)})
        current=self.opts.get('types',{}).get(self.selected,{}).get('image','')
        if image_url(current) and current not in [f'/abfuhrinfolokal_static/{k}.svg' for k in ('restmuell','gelbe_tonne','papiertonne','biotonne')]:choices.setdefault(current,tr(self.hass,'current_image'))
        choices['__upload__']=tr(self.hass,'upload_image'); return choices
    async def async_step_image_detail(self,user_input=None):
        choices=self._images(); current=self.opts.get('types',{}).get(self.selected,{}).get('image','')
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
        return self.async_show_form(step_id='image_detail',data_schema=vol.Schema({vol.Required('image',default=current if current in choices else next((url for url,(_,color) in standard.items() if '/bin_' in url and color==CATALOG.get(current.rsplit('/',1)[-1].removesuffix('.svg'),('', '', ''))[2]),default)):self._select(choices)}),description_placeholders={'gallery':gallery,'image_choices':json.dumps({k:v for k,v in choices.items() if image_url(k)}),'waste_name':self._names()[self.selected],'current_image':current or f'/abfuhrinfolokal_static/{self.selected if self.selected in CATALOG else "restmuell"}.svg'})
    def _receive_image(self,file_id):
        with process_uploaded_file(self.hass,file_id) as path:
            return save_image(path,self.hass.config.path(DOMAIN,'images'))
    async def async_step_image_upload(self,user_input=None):
        errors={}
        if user_input is not None:
            try:
                self.pending_image=await self.hass.async_add_executor_job(self._receive_image,user_input['file'])
                self.opts.setdefault('image_library',{})[self.pending_image]=user_input['name'].strip()[:100] or tr(self.hass,'custom_image')
                return await self.async_step_image_confirm({})
            except Exception:errors={'base':'invalid_image'}
        return self.async_show_form(step_id='image_upload',data_schema=vol.Schema({vol.Required('name'):vol.All(str,vol.Length(min=1,max=100)),vol.Required('file'):selector.FileSelector(selector.FileSelectorConfig(accept='.png,.jpg,.jpeg,.webp'))}),errors=errors)
    async def async_step_image_confirm(self,user_input=None):
        k=self.selected; base=CATALOG.get(k,(k,k,'#78909c',[])); idx=0 if language(self.hass)=='de' else 1
        if user_input is not None:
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
        if user_input is not None:
            self.selected_image_delete=user_input['image'];return await self.async_step_image_delete_confirm()
        return self.async_show_form(step_id='image_delete',data_schema=vol.Schema({vol.Required('image'):self._select(choices,True)}))
    async def async_step_image_delete_confirm(self,user_input=None):
        choices=self._deletable_images();urls=self.selected_image_delete if isinstance(self.selected_image_delete,list) else [self.selected_image_delete]
        if not urls or any(url not in choices for url in urls):return await self.async_step_empty_list()
        url=urls[0]
        if user_input is not None and user_input['confirm']:
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('before_delete')
            for url in urls:
                await self.hass.async_add_executor_job(remove_image,url,self.hass.config.path(DOMAIN,'images'))
                self.opts['image_library'].pop(url,None)
            return self._finish_import()
        return self.async_show_form(step_id='image_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'name':', '.join(choices[x] for x in urls),'image':url})
    async def async_step_dashboard(self,user_input=None):
        return self.async_show_menu(step_id='dashboard',menu_options=['dashboard_view','dashboard_minimal','dashboard_compact','dashboard_preview','status_icons'])
    async def async_step_status_icons(self,user_input=None):
        if user_input is not None:
            self.opts['status_icons']=dict(user_input);return await self._save_and_return('dashboard')
        o=status_settings(self.opts)
        return self.async_show_form(step_id='status_icons',data_schema=vol.Schema({vol.Required('show_warning',default=o['show_warning']):bool,vol.Required('warning_limit',default=o['warning_limit']):self._number(1,365),vol.Required('show_update',default=o['show_update']):bool}))
    async def async_step_dashboard_view(self,user_input=None):
        modes=('minimal','compact','preview')
        if user_input is not None:
            if user_input.get('card_types'):
                for mode in user_input['card_types']:
                    self.opts.setdefault('dashboard_defaults',{}).setdefault(mode,{})['size']=user_input['size']
                return await self._save_and_return('dashboard')
        return self.async_show_form(step_id='dashboard_view',data_schema=vol.Schema({vol.Required('card_types',default=['minimal']):self._select({m:tr(self.hass,'card_'+m) for m in modes},True),vol.Required('size',default=dashboard_defaults(self.opts,'minimal')['size']):self._select({k:tr(self.hass,'size_'+k) for k in ('small','standard','large')})}),errors={'base':'select_card'} if user_input is not None else {})
    async def _dashboard(self,mode,user_input):
        if user_input is not None:
            self.opts.setdefault('dashboard_defaults',{}).setdefault(mode,{}).update(user_input);return await self._save_and_return('dashboard')
        values=dashboard_defaults(self.opts,mode);schema={}
        for k,v in values.items():
            if k in ('order','size','show_date','show_weekday') or k=='show_actions' and not card_controls(self.opts):continue
            if k=='days':schema[vol.Required(k,default=str(v))]=self._select({x:tr(self.hass,'period_'+period) for x,(_,period) in PREVIEW_PERIODS.items()})
            elif k=='date_format':schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,'format_'+x) for x in ('none','weekday','date','both')})
            elif k in PULSE_CHOICES:schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,k+'_'+x) for x in PULSE_CHOICES[k]})
            elif k=='sort':schema[vol.Required(k,default=v)]=self._select({x:tr(self.hass,x) for x in ('date','alpha','custom')})
            else:schema[vol.Required(k,default=v)]=bool
        if mode=='compact':schema[vol.Optional('order',default=self.opts.get('dashboard_defaults',{}).get(mode,{}).get('order',list(self._names())) )]=self._select(self._names(),True)
        return self.async_show_form(step_id=f'dashboard_{mode}',data_schema=vol.Schema(schema))
    async def async_step_dashboard_minimal(self,user_input=None):return await self._dashboard('minimal',user_input)
    async def async_step_dashboard_compact(self,user_input=None):return await self._dashboard('compact',user_input)
    async def async_step_dashboard_preview(self,user_input=None):return await self._dashboard('preview',user_input)
    async def async_step_types(self,user_input=None):
        if user_input is not None:
            self.selected=user_input['type']; return await self.async_step_type_detail()
        idx=0 if language(self.hass)=='de' else 1
        names={k:v[idx] for k,v in CATALOG.items()}; names.update({k:v.get('name') or CATALOG.get(k,(k,k))[idx] for k,v in self.opts.get('types',{}).items()})
        return self.async_show_form(step_id='types',data_schema=vol.Schema({vol.Required('type'):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':k,'label':v} for k,v in names.items()]))}))
    async def async_step_type_detail(self,user_input=None):
        k=self.selected; v=self.opts.get('types',{}).get(k,{}); idx=0 if language(self.hass)=='de' else 1; base=CATALOG.get(k,(k,k,'#78909c',[]))
        if user_input is not None:
            import re
            if not re.fullmatch(r'#[0-9a-fA-F]{6}',user_input['color']): return self.async_show_form(step_id='type_detail',data_schema=self._type_schema,errors={'color':'invalid_color'})
            self.opts.setdefault('types',{})[k]=dict(v,name=user_input['name'],color=user_input['color'],controls=['undo'] if user_input.get('control_undo') else [a for a in ('confirm','missed') if user_input.get('control_'+a)])
            if k not in CATALOG:self.opts['types'][k].setdefault('default_name',v.get('name',k))
            self.opts.setdefault('cutoffs',{})[k]=user_input['cutoff']; self.opts.setdefault('modes',{})[k]=user_input['mode']
            return await self._save_and_return('waste_menu')
        self._type_schema=vol.Schema({vol.Required('name',default=v.get('name',v.get('default_name',base[idx]))):str,vol.Required('color',default=v.get('color',base[2])):selector.TextSelector(),vol.Required('cutoff',default=self.opts.get('cutoffs',{}).get(k,self.opts.get('cutoff','12:00'))):selector.TimeSelector(),vol.Required('mode',default=self.opts.get('modes',{}).get(k,self.opts.get('mode','either'))):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':m,'label':tr(self.hass,m)} for m in ('either','time','confirmation')])),**{vol.Optional('control_'+a,default=a in controls(self.opts,k)):bool for a in ('missed','confirm','undo')}})
        return self.async_show_form(step_id='type_detail',data_schema=self._type_schema,description_placeholders={'shape':'container' if '/container_' in v.get('image','') else 'bin'})
    async def async_step_rules_menu(self,user_input=None):
        return self.async_show_menu(step_id='rules_menu',menu_options=['rules','rule_remove','mapping_reset'])
    async def async_step_rules(self,user_input=None):
        schema=vol.Schema({vol.Required('pattern'):selector.TextSelector(),vol.Required('exact',default=False):bool,vol.Required('field',default='title'):self._select({k:tr(self.hass,k) for k in ('title','description','categories','location')}),vol.Required('type'):self._select(self._names())})
        errors={}
        if user_input is not None:
            if not norm(user_input['pattern']).strip('*?') or len(user_input['pattern'])>256:errors={'pattern':'invalid_pattern'}
            else:
                rules=self.opts.setdefault('rules',[])
                if user_input not in rules:rules.append(dict(user_input))
                return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='rules',data_schema=schema,errors=errors)
    async def async_step_rule_remove(self,user_input=None):
        rules=self.opts.get('rules',[])
        if not rules:return await self.async_step_empty_list()
        if user_input is not None:
            self.selected_rule=int(user_input['rule']);return await self.async_step_rule_confirm()
        return self.async_show_form(step_id='rule_remove',data_schema=vol.Schema({vol.Required('rule'):self._select({str(i):f'{r["pattern"]} → {self._names().get(r["type"],r["type"])}' for i,r in enumerate(rules)})}))
    async def async_step_rule_confirm(self,user_input=None):
        if user_input is not None and user_input['confirm']:
            self.opts['rules'].pop(self.selected_rule);return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='rule_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_mapping_reset(self,user_input=None):
        if user_input is not None and user_input['confirm']:
            self.opts['mappings']={};return await self._save_and_return('rules_menu')
        return self.async_show_form(step_id='mapping_reset',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_empty_list(self,user_input=None):
        if user_input is not None:return await self.async_step_init()
        return self.async_show_form(step_id='empty_list',data_schema=vol.Schema({}))
    async def async_step_times(self,user_input=None):
        if user_input is not None: self.opts.update(user_input); return await self._save_and_return('init')
        return self.async_show_form(step_id='times',data_schema=vol.Schema({vol.Required('cutoff',default=self.opts.get('cutoff','12:00')):selector.TimeSelector(),vol.Required('mode',default=self.opts.get('mode','either')):selector.SelectSelector(selector.SelectSelectorConfig(options=[{'value':m,'label':tr(self.hass,m)} for m in ('either','time','confirmation')]))}))
    async def async_step_reminders(self,user_input=None):
        return self.async_show_menu(step_id='reminders',menu_options=['warning','auto_update','reminder_edit','reminder_add','reminder_delete'])
    def _number(self,minimum,maximum):
        if hasattr(selector,'NumberSelector'):
            return selector.NumberSelector(selector.NumberSelectorConfig(min=minimum,max=maximum,step=1,mode='box'))
        return vol.All(vol.Coerce(int),vol.Range(min=minimum,max=maximum))
    def _channels(self,warning=False):
        return {k:tr(self.hass,k) for k in (('persistent','mobile','script','event'))}
    async def async_step_warning(self,user_input=None):
        if user_input is not None:
            self.pending_warning=dict(user_input)
            if user_input.get('warning_channel')=='mobile':return await self.async_step_warning_target()
            if 'warning_channels' in user_input:
                if not self._valid_channels(user_input,'warning_'):return self._warning_form(user_input,{'base':'invalid_targets'})
                user_input={**user_input,'warning_channel':channels(user_input['warning_channels'])[0] if user_input['warning_channels'] else 'persistent'}
            self.opts.update(user_input);return await self._save_and_return('reminders')
        return self._warning_form(self.opts)
    def _warning_form(self,o,errors=None):
        amount,unit,repeat=warning_settings(o)
        return self.async_show_form(step_id='warning',data_schema=vol.Schema({vol.Required('warning_enabled',default=o.get('warning_enabled',True)):bool,vol.Required('warning_unit',default=unit):self._select({k:tr(self.hass,k) for k in ('days','weeks','months','count')}),vol.Required('warning_amount',default=amount):vol.All(vol.Coerce(int),vol.Range(min=1,max=365)),vol.Required('warning_scope',default=o.get('warning_scope','all')):self._select({k:tr(self.hass,k) for k in ('all','per_type','both')}),**self._channel_schema(o,'warning_'),vol.Required('warning_repeat',default=repeat):self._select({k:tr(self.hass,k) for k in ('once','daily','weekly','monthly')})}),errors=errors or {})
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
        o=self.opts.get('auto_update',{})
        rt=getattr(self.config_entry,'runtime_data',None)
        years=[y for f in self.opts.get('url_favorites',{}).values() if (y:=year_of_url(f['url']))]
        cycle=check_cycle(dt_util.now().date(),getattr(rt,'data',{}).get('last'),getattr(rt,'auto_check',{}),years)
        placeholders={'deadline_year':str(cycle+1)}
        if user_input is not None:
            if user_input.get('enabled') and not self.opts.get('url_favorites'):return self.async_show_form(step_id='auto_update',data_schema=self._auto_schema,description_placeholders=placeholders,errors={'base':'no_favorites'})
            if user_input.get('enabled') and user_input.get('channels') and not self._valid_channels(user_input):return self.async_show_form(step_id='auto_update',data_schema=self._auto_schema,description_placeholders=placeholders,errors={'base':'invalid_targets'})
            self.opts['auto_update']={**user_input,'end_days':int(user_input['end_days'])};return await self._save_and_return('reminders')
        self._auto_schema=vol.Schema({vol.Required('enabled',default=o.get('enabled',False)):bool,vol.Required('time',default=o.get('time','08:00:00')):selector.TimeSelector(),vol.Required('end_days',default=o.get('end_days',7)):self._number(1,31),**self._channel_schema({**o,'channels':o.get('channels',['persistent'] if o.get('notify',True) else [])}),vol.Required('auto_import',default=o.get('auto_import',False)):bool})
        return self.async_show_form(step_id='auto_update',data_schema=self._auto_schema,description_placeholders=placeholders)
    async def async_step_warning_target(self,user_input=None):
        if user_input is not None:
            self.opts.update(self.pending_warning,warning_target=user_input['target']);return await self._save_and_return('reminders')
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
        if user_input is not None:
            if not user_input['types']:return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'types':'required_types'})
            self.pending_reminder=dict(r,**user_input);self.pending_reminder['types']=normalized_types(user_input['types']);self.pending_reminder.pop('type',None)
            if 'channels' in user_input:
                if not self._valid_channels(user_input):return self.async_show_form(step_id=step,data_schema=self._reminder_schema,errors={'base':'invalid_targets'})
                self.pending_reminder['channel']=channels(user_input['channels'])[0]
            if user_input.get('channel') in ('mobile','script'):return await self.async_step_reminder_target_new() if step=='reminder_new' else await self.async_step_reminder_target()
            return await self._save_reminder()
        self._reminder_schema=vol.Schema({vol.Required('name',default=r['name'] or tr(self.hass,'reminder')):vol.All(str,vol.Length(min=1,max=100)),vol.Required('types',default=r['types']):self._select(names,True),vol.Required('lead',default=r['lead']):vol.All(vol.Coerce(int),vol.Range(min=0,max=365)),vol.Required('time',default=r['time']):selector.TimeSelector(),**self._channel_schema(r),vol.Required('enabled',default=r['enabled']):bool,vol.Required('suppress_confirmed',default=r['suppress_confirmed']):bool})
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
        if user_input is not None:self.selected_reminder=user_input['reminder'];return await self.async_step_reminder_delete_confirm()
        return self.async_show_form(step_id='reminder_delete',data_schema=vol.Schema({vol.Required('reminder'):self._select(self._reminder_choices(),True)}))
    async def async_step_reminder_delete_empty(self,user_input=None):return await self.async_step_reminders()
    async def async_step_reminder_delete_confirm(self,user_input=None):
        if user_input is not None and user_input['confirm']:
            self.opts['reminders']=[r for r in reminders(self.opts) if r['id'] not in ([self.selected_reminder] if isinstance(self.selected_reminder,str) else self.selected_reminder)];return await self._save_and_return('reminders')
        return self.async_show_form(step_id='reminder_delete_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_history(self,user_input=None):
        return self.async_show_menu(step_id='history',menu_options=['backup_create','backup_restore','history_settings','history_delete','types_reset','full_reset'],description_placeholders={'status':''})
    async def async_step_history_settings(self,user_input=None):
        return self.async_show_menu(step_id='history_settings',menu_options=['history_filter','history_config','replacement_select','missed_close'])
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
        return [(key,record, f'{names.get(key.split(":",1)[0],key.split(":",1)[0])} · {fmt(record["date"])} · {tr(self.hass,record.get("status",""))}'+(f' · {tr(self.hass,"replacement")}: {fmt(record["replacement_date"])}' if record.get('replacement_date') else '')) for key,record in sorted(rt.history.items(),key=lambda x:(x[1]['date'],x[0]),reverse=True)]
    async def async_step_history_filter(self,user_input=None):
        if user_input is not None:
            self.history_filter=deepcopy(user_input);return await self.async_step_history_view()
        names={'all':tr(self.hass,'all'),**self._names()};statuses={'all':tr(self.hass,'all_statuses'),**{k:tr(self.hass,k) for k in ('confirmed','assumed','missed','closed','pending_override')}}
        return self.async_show_form(step_id='history_filter',data_schema=vol.Schema({vol.Required('type',default='all'):self._select(names),vol.Required('status',default='all'):self._select(statuses)}))
    async def async_step_history_view(self,user_input=None):
        f=self.history_filter;rows=[label for k,r,label in self._history_rows() if (f['type']=='all' or k.startswith(f['type']+':')) and (f['status']=='all' or r['status']==f['status'])]
        pages=max(1,(len(rows)+24)//25); page=min(pages,max(1,int((user_input or {}).get('page',1))))
        return self.async_show_form(step_id='history_view',data_schema=vol.Schema({vol.Required('page',default=str(page)):self._select({str(n):str(n) for n in range(1,pages+1)})}),description_placeholders={'rows':'  \n'.join(rows[(page-1)*25:page*25]) or '–','count':str(len(rows)),'page':str(page),'pages':str(pages)})
    def _missed_choices(self):
        from .sources import missed_occurrences
        rt=self.config_entry.runtime_data
        ids=set(missed_occurrences(rt.events,rt.options,rt.history));return {k:label for k,_,label in self._history_rows() if k in ids}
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
        record=rt.history.get(self.selected_missed,{});default=max(today.isoformat(),record.get('replacement_date',today.isoformat()))
        return self.async_show_form(step_id='replacement_detail',data_schema=vol.Schema({vol.Required('replacement_date',default=default):selector.DateSelector()}),errors=errors)
    async def async_step_missed_close(self,user_input=None):
        choices=self._missed_choices()
        if not choices:return await self.async_step_empty_list()
        if user_input is not None:self.selected_missed=user_input['occurrence'];return await self.async_step_missed_close_confirm()
        return self.async_show_form(step_id='missed_close',data_schema=vol.Schema({vol.Required('occurrence'):self._select(choices)}))
    async def async_step_missed_close_confirm(self,user_input=None):
        if user_input is not None and user_input['confirm']:
            if await self.config_entry.runtime_data.set_missed(self.selected_missed):return self._finish_import()
            return await self.async_step_empty_list()
        return self.async_show_form(step_id='missed_close_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    def _backup_store(self,kind):return Store(self.hass,1,f'{DOMAIN}.{self.config_entry.entry_id}.{kind}')
    def _backup_file(self,kind):
        return Backup(self.hass.config.path(DOMAIN,'backups',self.config_entry.entry_id,kind+'.json'),self.hass.config.path(DOMAIN,'images'),self.hass.config.path(DOMAIN,'calendars'))
    async def _read_backup(self,kind):
        file=self._backup_file(kind); data=await self.hass.async_add_executor_job(file.load)
        return data if data is not None else await self._backup_store(kind).async_load()
    async def _backup(self,kind,options=None):
        rt=self.config_entry.runtime_data; payload={'options':deepcopy(self.opts if options is None else options),'history':deepcopy(rt.history),'sent':deepcopy(rt.sent),'warnings':deepcopy(rt.warnings),'auto_check':deepcopy(getattr(rt,'auto_check',{})),'calendar_cache':deepcopy(getattr(rt,'calendar_cache',{})),'date':dt_util.now().isoformat()}
        await self.hass.async_add_executor_job(self._backup_file(kind).write,payload)
    async def async_step_backup_create(self,user_input=None):
        if user_input is not None and user_input['confirm']:
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('backup')
            return await self.async_step_backup_done()
        file=self._backup_file('backup')
        try:saved=await self._read_backup('backup')
        except (ValueError,OSError):saved=None
        size=await self.hass.async_add_executor_job(lambda:file.path.stat().st_size if file.path.exists() else 0)
        return self.async_show_form(step_id='backup_create',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'path':str(file.path),'date':saved.get('date','–') if saved else '–','size':str(size) if size else '–'})
    async def async_step_backup_done(self,user_input=None):
        if user_input is not None:return await self.async_step_history()
        return self.async_show_form(step_id='backup_done',data_schema=vol.Schema({}))
    async def async_step_backup_restore(self,user_input=None):
        kinds={}
        for kind in ('backup','before_full_reset','before_reset','before_restore','before_delete','before_auto_update','before_source_switch','before_import'):
            try:record=await self._read_backup(kind)
            except (ValueError,OSError):continue
            if record:kinds[kind]=record
        if not kinds:return await self.async_step_empty_list()
        selected=(user_input or {}).get('backup_kind',next(iter(kinds)))
        if selected not in kinds:selected=next(iter(kinds))
        saved=kinds[selected]
        if user_input is not None and user_input['confirm']:
            rt=self.config_entry.runtime_data
            async with rt.lock:
                await self._backup('before_restore');old=rt.history,rt.sent,rt.warnings,getattr(rt,'calendar_cache',{}),getattr(rt,'events',[]),getattr(rt,'auto_check',{})
                try:
                    await self.hass.async_add_executor_job(self._backup_file(selected).restore_files,saved)
                    rt.history=deepcopy(saved['history']);rt.sent=deepcopy(saved['sent']);rt.warnings=deepcopy(saved.get('warnings',{}));rt.auto_check=deepcopy(saved.get('auto_check',{}));rt.calendar_cache=deepcopy(saved.get('calendar_cache',{}))
                    if rt.options.get('source')=='calendar':rt.events=rt.calendar_cache.get(rt.options['location'],[])
                    await rt.save()
                except Exception:rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.events,rt.auto_check=old;raise
            self.opts=migrate(saved['options']);return self._finish_import()
        return self.async_show_form(step_id='backup_restore',data_schema=vol.Schema({vol.Optional('backup_kind',default=selected):self._select({kind:f'{tr(self.hass,kind)} – {record.get("date","–")}' for kind,record in kinds.items()}),vol.Required('confirm',default=False):bool}),description_placeholders={'date':saved.get('date','–')})
    async def async_step_calendar_delete(self,user_input=None):
        if self.opts.get('source')=='calendar':return await self.async_step_calendar_readonly()
        if user_input is not None and user_input['confirm']:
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
        if user_input is not None and user_input['confirm']:
            rt=self.config_entry.runtime_data
            async with rt.lock:
                await self._backup('before_delete');old=rt.history;rt.history={k:v for k,v in old.items() if v['date']>=dt_util.now().date().isoformat() or v.get('status') in ('missed','pending_override')}
                try:await rt.save()
                except Exception:rt.history=old;raise
            result=await self._save_and_return('history')
            if result.get('type')=='menu':result['description_placeholders']={'status':('Vergangene Historieneinträge wurden gelöscht. Aktuelle Abholstatus bleiben erhalten.' if language(self.hass)=='de' else 'Past history records were deleted. Current collection statuses remain unchanged.')}
            return result
        return self.async_show_form(step_id='history_delete',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_types_reset(self,user_input=None):
        names=self._names();fields={k:tr(self.hass,'reset_'+k) for k in ('name','color','image','cutoff','mode')}
        if user_input is not None and user_input.get('types') and user_input.get('fields'):
            self.pending_reset={'types':list(names) if 'all' in user_input['types'] else [k for k in user_input['types'] if k in names],'fields':list(fields) if 'all' in user_input['fields'] else [k for k in user_input['fields'] if k in fields]}
            return await self.async_step_types_reset_confirm()
        return self.async_show_form(step_id='types_reset',data_schema=vol.Schema({vol.Required('types',default=['all']):self._select({'all':tr(self.hass,'all'),**names},True),vol.Required('fields',default=['all']):self._select({'all':tr(self.hass,'all_settings'),**fields},True)}),errors={'base':'required_types'} if user_input is not None else {})
    async def async_step_types_reset_confirm(self,user_input=None):
        if user_input is not None and user_input.get('confirm'):
            rt=self.config_entry.runtime_data
            async with rt.lock:await self._backup('before_reset')
            self.opts=reset_types(self.opts,self.pending_reset['types'],self.pending_reset['fields'])
            result=await self._save_and_return('history')
            if result.get('type')=='menu':result['description_placeholders']={'status':tr(self.hass,'reset_done')}
            return result
        return self.async_show_form(step_id='types_reset_confirm',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}),description_placeholders={'types':', '.join(self._names()[k] for k in self.pending_reset['types']),'fields':', '.join(tr(self.hass,'reset_'+k) for k in self.pending_reset['fields'])})
    async def async_step_full_reset(self,user_input=None):
        if user_input is not None and user_input.get('confirm'):
            rt=self.config_entry.runtime_data
            async with rt.lock:
                await self._backup('before_full_reset')
                fresh={'source':'file','location':'','sources':{},'snapshot':[],'mappings':{},'image_schema':2,'cutoff':'12:00','mode':'either','warning_amount':4,'warning_unit':'count','warning_repeat':'daily','warning_enabled':True,'history_months':24,'reminders':[]}
                previous=(rt.options,rt.events,rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.auto_check)
                try:
                    rt.options=fresh;rt.events=[];rt.history={};rt.sent={};rt.warnings={};rt.calendar_cache={};rt.auto_check={};await rt.save()
                    self.hass.config_entries.async_update_entry(self.config_entry,data={},options=fresh)
                except Exception:
                    rt.options,rt.events,rt.history,rt.sent,rt.warnings,rt.calendar_cache,rt.auto_check=previous
                    await rt.save();raise
            self.opts=fresh
            self.previous_active=None
            getattr(self,'_ail_frames',[]).clear();getattr(self,'_ail_redo',[]).clear()
            # The backup is complete; clear only owned uploads, leaving all backup files intact.
            try:await self.hass.async_add_executor_job(clear_managed_files,self.hass.config.path(DOMAIN))
            except (OSError,ValueError) as exc:_LOGGER.warning('Reset cleanup failed (%s)',type(exc).__name__)
            return await self.async_step_source()
        return self.async_show_form(step_id='full_reset',data_schema=vol.Schema({vol.Required('confirm',default=False):bool}))
    async def async_step_about(self,user_input=None):
        if user_input is not None: return await self.async_step_init()
        return self.async_show_form(step_id='about',data_schema=vol.Schema({}),description_placeholders={'version':REVISION.split('-')[0],'revision':REVISION.rsplit('-',1)[-1],'stage':REVISION.split('-')[1]})
