from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.util import dt as dt_util
from .entity import Base,collection_sensors
from .i18n import tr
class Confirmed(Base,BinarySensorEntity):
    def __init__(self,rt,k): self.k=k; super().__init__(rt,k+'_abholung_bestaetigt',rt.row(k)['name']+' – '+tr(rt.hass,'confirmed'))
    @property
    def is_on(self):
        today=dt_util.now().date().isoformat()
        return any(k.split('|',1)[-1].startswith(self.k+':') and v.get('status')=='confirmed' and v.get('replacement_date',v['date'])==today for k,v in (self.rt.history_records(active_only=True) if hasattr(self.rt,'history_records') else self.rt.history).items())
    @property
    def extra_state_attributes(self):
        items=[v for k,v in (self.rt.history_records(active_only=True) if hasattr(self.rt,'history_records') else self.rt.history).items() if k.split('|',1)[-1].startswith(self.k+':') and v['status']=='confirmed']; return max(items,key=lambda x:x['date']) if items else {}
async def async_setup_entry(hass,entry,async_add_entities):
    rt=entry.runtime_data; collection_sensors(rt,async_add_entities,Confirmed,"binary_sensor")
