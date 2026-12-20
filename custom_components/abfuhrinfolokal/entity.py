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
    def _display_signature(self):
        # The overview includes the entire published model; it is notified only
        # on model/history/date changes. Small individual entities can skip
        # even those writes if their own state and attributes are unchanged.
        return (self.available,getattr(self,'native_value',None),getattr(self,'is_on',None),getattr(self,'extra_state_attributes',None))
    async def async_added_to_hass(self):
        if self._attr_unique_id.endswith('_naechste_abholung'):
            self.async_on_remove(self.rt.subscribe(self.async_write_ha_state));return
        from copy import deepcopy
        previous=deepcopy(self._display_signature())
        def changed():
            nonlocal previous
            current=self._display_signature()
            if current!=previous:
                previous=deepcopy(current);self.async_write_ha_state()
        self.async_on_remove(self.rt.subscribe(changed))

def dynamic(rt, add, factory):
    known=set()
    def update():
        new=rt.known()-known
        if new:
            known.update(new); add([e for k in sorted(new) for e in factory(k)])
    update(); rt.entry.async_on_unload(rt.subscribe(update))


def collection_sensors(rt, add, factory, domain):
    """Retain registry IDs but disable inactive pairs on the HA device page."""
    from homeassistant.helpers import entity_registry as er
    from homeassistant.util import dt as dt_util
    from .sources import active_ids
    from .logical import active_area

    registry = er.async_get(rt.hass)
    prefix = rt.entry.entry_id + '_'
    suffix = '_abholung_bestaetigt' if domain == 'binary_sensor' else ''
    general = {'naechste_abholung', 'abholung_heute', 'abholung_morgen'}
    loaded = set()
    previous=None

    def update():
        nonlocal previous
        visible = {r['type'] for r in rt.data['upcoming'] if r.get('date')}
        today = dt_util.now().date().isoformat()
        visible.update(key.split('|',1)[-1].split(':',1)[0]
                       for key, record in rt.history_records(active_only=True).items()
                       if record.get('status')=='confirmed'
                       and record.get('replacement_date',record.get('date'))==today)
        # Missing data from even one selected source is not proof of absence.
        complete = True
        for sid in active_ids(rt.options):
            area = active_area(rt.options,sid)
            model = rt.source_models.get('area:'+area['id'] if area else sid)
            if not model or not model.get('available'):
                complete = False
        signature=(frozenset(visible),complete,frozenset(rt.known()))
        if signature==previous:return
        previous=signature
        eligible = set(visible)
        integration = er.RegistryEntryDisabler.INTEGRATION
        for item in er.async_entries_for_config_entry(registry,rt.entry.entry_id):
            uid = item.unique_id
            if (item.platform != DOMAIN or item.domain != domain or
                    not uid.startswith(prefix) or not uid.endswith(suffix)):
                continue
            key = uid.removeprefix(prefix).removesuffix(suffix)
            if key in general:
                continue
            # Respect user, device and config-entry disablement. Retire only
            # the integration's own R0048 hidden flag, never user visibility.
            changes = {}
            if item.hidden_by == er.RegistryEntryHider.INTEGRATION:
                changes['hidden_by'] = None
            disabled = item.disabled_by
            if disabled in (None, integration):
                if key in visible:
                    disabled = None
                elif complete:
                    disabled = integration
                if disabled != item.disabled_by:
                    changes['disabled_by'] = disabled
            if changes:
                registry.async_update_entity(item.entity_id, **changes)
            if disabled is None:
                eligible.add(key)
            else:
                eligible.discard(key)
                loaded.discard(key)
        new = (rt.known() & eligible) - loaded
        if new:
            add([factory(rt,k) for k in sorted(new)])
            loaded.update(new)
    update()
    rt.entry.async_on_unload(rt.subscribe(update))
