from homeassistant.components.button import ButtonEntity
from .entity import Base,dynamic
from .i18n import tr
from .settings import controls
from .sources import active_ids
class PickupButton(Base,ButtonEntity):
    def __init__(self,rt,k,status,label,suffix):
        self.k=k; self.status=status; self._attr_entity_registry_enabled_default={'confirmed':'confirm','missed':'missed','undo':'undo'}[status] in controls(rt.options,k); super().__init__(rt,k+'_'+suffix,rt.row(k)['name']+' – '+tr(rt.hass,label)); self._attr_icon='mdi:check-circle-outline' if status=='confirmed' else 'mdi:alert-circle-outline' if status=='missed' else 'mdi:undo'
    @property
    def extra_state_attributes(self):
        return {'abfuhr_type':self.k,'abfuhr_action':self._attr_suggested_object_id.split(self.k+'_',1)[1]}
    async def async_press(self):
        if {'confirmed':'confirm','missed':'missed','undo':'undo'}[self.status] in controls(self.rt.options,self.k):await self.rt.mark(self.k,self.status)
class ScopedPickupButton(PickupButton):
    def __init__(self,rt,k,status,label,suffix,sid):
        super().__init__(rt,k,status,label,suffix)
        self.sid=sid;self.suffix=suffix
        self._attr_unique_id=f'{rt.entry.entry_id}_scope_{sid}|{k}_{suffix}'
        self._attr_suggested_object_id=f'abfuhrinfolokal_scope_{sid}_{k}_{suffix}'
        self._attr_name+=' – '+rt.source_models.get(sid,{}).get('label',sid)
    @property
    def available(self):
        group=self.rt.source_models.get(self.sid,{})
        return self.sid in active_ids(self.rt.options) and self.rt.source_models.get(group.get('area_id'),group).get('available',False)
    @property
    def extra_state_attributes(self):return {'abfuhr_type':self.k,'abfuhr_action':self.suffix,'abfuhr_source_id':self.sid}
    async def async_press(self):
        if self.available and {'confirmed':'confirm','missed':'missed','undo':'undo'}[self.status] in controls(self.rt.options,self.k):await self.rt.mark(self.k,self.status,self.sid)
class ConfirmToday(Base,ButtonEntity):
    def __init__(self,rt):
        from .i18n import language
        super().__init__(rt,'abholung_bestaetigen','Abholung bestätigen' if language(rt.hass)=='de' else 'Confirm collection');self._attr_icon='mdi:check-circle-outline'
    async def async_press(self):await self.rt.confirm_today()
async def async_setup_entry(hass,entry,async_add_entities):
    rt=entry.runtime_data
    # Keep registry identities, including disabled buttons, across configuration changes.
    from homeassistant.helpers import entity_registry as er
    registry=er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry,entry.entry_id):
        if item.domain!='button':continue
        for suffix,action in (('abholung_bestaetigen','confirm'),('abholung_ausgefallen','missed'),('status_zuruecksetzen','undo')):
            prefix=f'{entry.entry_id}_';end='_'+suffix
            if not item.unique_id.startswith(prefix) or not item.unique_id.endswith(end):continue
            key=item.unique_id[len(prefix):-len(end)].split('|',1)[-1];enabled=action in controls(rt.options,key)
            if not enabled and item.disabled_by is None:registry.async_update_entity(item.entity_id,disabled_by=er.RegistryEntryDisabler.INTEGRATION)
            elif enabled and item.disabled_by==er.RegistryEntryDisabler.INTEGRATION:registry.async_update_entity(item.entity_id,disabled_by=None)
    async_add_entities([ConfirmToday(rt)]); dynamic(rt,async_add_entities,lambda k:[PickupButton(rt,k,'confirmed','confirm','abholung_bestaetigen'),PickupButton(rt,k,'missed','missed','abholung_ausgefallen'),PickupButton(rt,k,'undo','undo','status_zuruecksetzen')])

    scoped=set()
    def update_scoped():
        ids=active_ids(rt.options)
        if len(ids)<2:return
        new={(sid,r['type']) for sid in ids for g in [rt.source_models.get(sid,{})] for r in rt.source_models.get(g.get('area_id'),g).get('rows',[]) if not r.get('unmapped')}-scoped
        if not new:return
        scoped.update(new)
        async_add_entities([ScopedPickupButton(rt,k,status,label,suffix,sid) for sid,k in sorted(new) for status,label,suffix in [('confirmed','confirm','abholung_bestaetigen'),('missed','missed','abholung_ausgefallen'),('undo','undo','status_zuruecksetzen')]])
    update_scoped();rt.entry.async_on_unload(rt.subscribe(update_scoped))
