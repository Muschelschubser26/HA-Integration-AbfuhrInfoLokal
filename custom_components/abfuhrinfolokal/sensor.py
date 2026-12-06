from homeassistant.components.sensor import SensorEntity
from .entity import Base,dynamic
from .const import REVISION
from .i18n import language
from .settings import dashboard_defaults, controls, card_controls, status_settings
from .voice import voice_attributes
class Overview(Base,SensorEntity):
    _unrecorded_attributes=frozenset({'rows','upcoming','next','history','unknown_titles'})
    def __init__(self,rt): super().__init__(rt,'naechste_abholung','Nächste Abholung' if language(rt.hass)=='de' else 'Next collection'); self._attr_icon='mdi:trash-can-outline'
    @property
    def native_value(self):
        n=self.rt.data['next']; return n[0]['days'] if n else None
    @property
    def extra_state_attributes(self):
        d=self.rt.data; n=d['next']; opts=self.rt.options; cfg=opts.get('auto_update',{}); counts={k:sum(1 for e in d['upcoming'] if e['type']==k and e['days']>=0) for k in {r['type'] for r in d['rows']}}; return {'abfuhrinfolokal':True,'version':REVISION,'dashboard':{'days':self.rt.options.get('preview_days',30),'show_actions':self.rt.options.get('show_actions',False),**{mode:dashboard_defaults(self.rt.options,mode) for mode in ('minimal','compact','preview')}},'rows':d['rows'],'upcoming':d['upcoming'],'next':n,'controls':{k:controls(opts,k) for k in counts},'card_controls':card_controls(opts),'remaining_counts':counts,'status_icons':status_settings(opts),'auto_mode':(2 if cfg.get('auto_import') else 1) if cfg.get('enabled') else 0,'unknown_titles':d['unknown'],'last_date':d['last'],'history':sorted(self.rt.history.values(),key=lambda x:x['date'],reverse=True)[:100] if self.rt.options.get('history_enabled',True) else [],'text':n[0]['text'] if n else ('Kein Termin bekannt' if language(self.rt.hass)=='de' else 'No known collection'),**voice_attributes(d['upcoming'],language(self.rt.hass))}
class TypeSensor(Base,SensorEntity):
    def __init__(self,rt,k): self.k=k; super().__init__(rt,k,rt.row(k)['name']); self._attr_icon='mdi:trash-can-outline'
    @property
    def native_value(self):
        row=self.rt.row(self.k); return row['days'] if row else None
    @property
    def extra_state_attributes(self):
        row=self.rt.row(self.k) or {};return {**row,**voice_attributes([row],language(self.rt.hass))}
class DaySensor(Base,SensorEntity):
    def __init__(self,rt,offset):
        self.offset=offset;de=language(rt.hass)=='de';super().__init__(rt,'abholung_heute' if offset==0 else 'abholung_morgen',('Abholung heute' if offset==0 else 'Abholung morgen') if de else ('Collection today' if offset==0 else 'Collection tomorrow'));self._attr_icon='mdi:calendar-clock'
    @property
    def native_value(self):
        attrs=self.extra_state_attributes;return (attrs['abfallart'] or ('Keine Abholung' if language(self.rt.hass)=='de' else 'No collection'))[:255]
    @property
    def extra_state_attributes(self):return voice_attributes(self.rt.data['upcoming'],language(self.rt.hass),self.offset)
async def async_setup_entry(hass,entry,async_add_entities):
    rt=entry.runtime_data; async_add_entities([Overview(rt),DaySensor(rt,0),DaySensor(rt,1)]); dynamic(rt,async_add_entities,lambda k:[TypeSensor(rt,k)])
