from homeassistant.helpers.entity import Entity
from .const import DOMAIN
class Base(Entity):
    _attr_should_poll=False
    _attr_has_entity_name=True
    def __init__(self,rt,key,name):
        self.rt=rt; self._attr_unique_id=f'{rt.entry.entry_id}_{key}'; self._attr_name=name
        self._attr_suggested_object_id=f'{DOMAIN}_{key}'
        self._attr_device_info={'identifiers':{(DOMAIN,rt.entry.entry_id)},'name':'AbfuhrInfoLokal','manufacturer':'Muschelschubser26'}
    @property
    def available(self): return getattr(self.rt,"active_available",self.rt.available)
    async def async_added_to_hass(self): self.async_on_remove(self.rt.subscribe(self.async_write_ha_state))

def dynamic(rt, add, factory):
    known=set()
    def update():
        new=rt.known()-known
        if new:
            known.update(new); add([e for k in sorted(new) for e in factory(k)])
    update(); rt.entry.async_on_unload(rt.subscribe(update))
