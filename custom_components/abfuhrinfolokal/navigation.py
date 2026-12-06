"""Per-flow navigation, adapted from VerbrauchsMonitor R0256.

Only integration-owned draft data is restored. HA owns validation and commits.
"""
from copy import deepcopy
from functools import wraps
import voluptuous as vol

COMMAND = 'ail_navigation'
BACK = 'ail_back'
DRAFT_FIELDS = ('opts', 'events', 'members', 'selected', 'pending_image', 'selected_rule', 'pending_warning', 'pending_reminder', 'selected_reminder','previous_active','ignored_past','pending_calendar','pending_download','preview_day','selected_image_delete','history_filter','selected_missed','checked_url','valid_members','favorite_import','favorite_name','favorite_key','favorite_delete_keys','pending_reset')
SCHEMA_FIELDS = ('_type_schema', '_rule_schema', '_reminder_schema','_auto_schema')


class NavigationSchema(vol.Schema):
    """Keep the visible native schema; allow an independent navigation request."""
    def __init__(self, schema):
        super().__init__(schema.schema)
        self.normal_schema = schema

    def __call__(self, data):
        if isinstance(data, dict) and COMMAND in data:
            if data[COMMAND] not in ('back', 'cancel','check','continue') or set(data) - {COMMAND, 'draft','verified'} or not isinstance(data.get('draft', {}), dict):
                raise vol.Invalid('Invalid navigation command')
            if data[COMMAND]=='continue':
                if not isinstance(data.get('verified',False),bool):raise vol.Invalid('Invalid verification status')
                return {COMMAND:'continue','draft':self.normal_schema(data.get('draft',{})),'verified':data.get('verified',False)}
            return {COMMAND: data[COMMAND], 'draft': data.get('draft', {})}
        return self.normal_schema(data)


def _snapshot(flow):
    state = {k: deepcopy(getattr(flow, k)) for k in DRAFT_FIELDS if hasattr(flow, k)}
    state.update({k: getattr(flow, k) for k in SCHEMA_FIELDS if hasattr(flow, k)})
    return state


def _restore(flow, state):
    for key in DRAFT_FIELDS + SCHEMA_FIELDS:
        if hasattr(flow, key):
            delattr(flow, key)
        if key in state:
            setattr(flow, key, deepcopy(state[key]) if key in DRAFT_FIELDS else state[key])


def _fields(step):
    schema = step.get('data_schema')
    return tuple(str(getattr(k, 'schema', k)) for k in schema.schema) if schema is not None and isinstance(schema.schema, dict) else ()


def _draft(frame, values):
    # Never carry forward destructive confirmations or import approval.
    return deepcopy({k: v for k, v in values.items() if k in _fields(frame['step']) and k not in {'confirm', 'ignore_existing', 'remove', 'reset_mappings', 'clear_reminders', 'file'}})


def _render(flow, frame):
    step = dict(frame['step'])
    back = len(flow._ail_frames) > 1
    step['description_placeholders'] = {**(step.get('description_placeholders') or {}), COMMAND: 'back' if back else 'root'}
    if step['type'] == 'menu':
        routes = [x for x in step['menu_options'] if x != BACK] + ([BACK] if back else [])
        step['menu_options'] = [x for x in routes if x != BACK]
        step['data_schema'] = vol.Schema({vol.Required('next_step_id'): vol.In(routes)})
    elif back or step['step_id'] in ('location_url','favorite_add','favorite_detail'):
        schema = step.get('data_schema') or vol.Schema({})
        if frame.get('draft'):
            schema = flow.add_suggested_values_to_schema(schema, frame['draft'])
        step['data_schema'] = NavigationSchema(schema)
    elif frame.get('draft'):
        step['data_schema'] = flow.add_suggested_values_to_schema(step['data_schema'], frame['draft'])
    return step


def _back(flow, values=None):
    frames = flow._ail_frames
    if len(frames) > 1:
        current = frames.pop()
        if values is not None:
            current['draft'] = _draft(current, values)
        flow._ail_redo.insert(0, current)
    _restore(flow, frames[-1]['state'])
    return _render(flow, frames[-1])


def _cancel(flow):
    frames = flow._ail_frames
    parent = next((i for i in range(len(frames)-2, -1, -1) if frames[i]['step']['type'] == 'menu'), 0)
    del frames[parent+1:]
    flow._ail_redo.clear()
    frames[-1]['draft'] = {}
    _restore(flow, frames[-1]['state'])
    return _render(flow, frames[-1])


def _wrap(method):
    @wraps(method)
    async def dispatch(self, user_input=None):
        if not getattr(self, 'flow_id', None) or getattr(self, '_ail_dispatching', False):
            return await method(self, user_input)
        if not hasattr(self, '_ail_frames'):
            self._ail_frames, self._ail_redo = [], []
        frames = self._ail_frames
        if frames and isinstance(user_input, dict):
            if user_input.get(COMMAND) == 'back':
                return _back(self, user_input.get('draft', {}))
            if user_input.get(COMMAND) == 'cancel' or (method.__name__ == 'async_step_preview' and user_input.get('confirm') is False):
                return _cancel(self)
            if user_input.get(COMMAND)=='check':
                if frames[-1]['step']['step_id'] not in ('location_url','favorite_add','favorite_detail'):raise vol.Invalid('Invalid check step')
                user_input={**_draft(frames[-1],user_input.get('draft',{})),'ail_check':True}
            if user_input.get(COMMAND)=='continue':
                if frames[-1]['step']['step_id'] not in ('location_url','favorite_add','favorite_detail'):raise vol.Invalid('Invalid address step')
                user_input={**_draft(frames[-1],user_input.get('draft',{})),'ail_cache_ok':user_input.get('verified') is True}
            draft = _draft(frames[-1], user_input)
            if draft != frames[-1].get('draft', {}):
                self._ail_redo.clear()
            frames[-1]['draft'] = draft
        if self._ail_redo and self._ail_redo[0]['via'] != method.__name__:
            self._ail_redo.clear()
        self._ail_dispatching = True
        try:
            result = await method(self, user_input)
        finally:
            self._ail_dispatching = False
        if result.get('type') not in ('menu', 'form'):
            frames.clear(); self._ail_redo.clear()
            return result
        # Consecutive mapping batches share a step id but not their title fields.
        key = (result['step_id'], _fields(result) if result['step_id'] == 'mapping' else ())
        frame = {'step': result, 'state': _snapshot(self), 'key': key, 'draft': {}, 'via': method.__name__}
        ancestor = next((i for i in range(len(frames)-1, -1, -1) if frames[i]['key'] == key), None)
        if ancestor is not None:
            if ancestor == len(frames)-1:
                frame['draft'] = frames[ancestor]['draft']
            else:
                self._ail_redo.clear()
            frames[ancestor:] = [frame]
        else:
            if self._ail_redo and self._ail_redo[0]['key'] == key:
                frame['draft'] = self._ail_redo.pop(0)['draft']
            else:
                self._ail_redo.clear()
            frames.append(frame)
        return _render(self, frame)
    return dispatch


async def _menu_back(self, user_input=None):
    return _back(self)


def install_navigation(cls):
    """Decorate only this integration's own config/options steps."""
    for name in dir(cls):
        if name.startswith('async_step_'):
            method = getattr(cls, name)
            if callable(method) and method.__module__.endswith('config_flow'):
                setattr(cls, name, _wrap(method))
    cls.async_step_ail_back = _menu_back
    return cls
