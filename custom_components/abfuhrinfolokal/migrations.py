"""Versioned, cumulative migrations for integration-owned persistent data.

Schema numbers are independent of release revisions and HA's storage envelope.
Never remove a published step. All steps must be pure and retryable; a reader
must reject a newer schema before writing anything derived from it.
"""
from copy import deepcopy

SCHEMA_KEY = '_ail_schema'


def _legacy_to_v1(payload):
    # Historic formats already use these fields; preserve unknown fields too.
    # Existing source/image compatibility is intentionally retained separately.
    return payload


def _options_v1_to_v2(payload):
    # Retain every existing source, ID, setting and conflicting assignment.
    # Only unambiguous titles are promoted to the permanent global registry.
    from .sources import shared_mappings
    payload['title_mappings']=shared_mappings(payload)
    return payload


def _options_v2_to_v3(payload):
    icons=payload.get('status_icons')
    if isinstance(icons,dict):icons.pop('show_update',None)
    return payload


STEPS = {
    'options': {0: _legacy_to_v1, 1: _options_v1_to_v2, 2: _options_v2_to_v3},
    'runtime': {0: _legacy_to_v1},
    'backup': {0: _legacy_to_v1},
}


def current_version(kind):
    steps=STEPS[kind]
    if set(steps)!=set(range(len(steps))) or any(not callable(step) for step in steps.values()):
        raise ValueError(f'Incomplete {kind} migration chain; data retained')
    return len(steps)


def version(kind, payload):
    if not isinstance(payload, dict):
        raise ValueError(f'Invalid {kind} data')
    value = payload.get(SCHEMA_KEY, 0)
    if type(value) is not int or value < 0 or value > current_version(kind):
        raise ValueError(f'Unsupported {kind} schema; data retained')
    return value


def upgrade(kind, payload, target=None):
    """Apply every missing step, without mutating input or writing on failure."""
    start = version(kind, payload)
    target = current_version(kind) if target is None else target
    if type(target) is not int or not start <= target <= current_version(kind):
        raise ValueError(f'Invalid {kind} migration target')
    result = deepcopy(payload)
    for number in range(start, target):
        result = STEPS[kind][number](result)
        if not isinstance(result, dict):
            raise ValueError(f'Invalid {kind} migration result')
        result[SCHEMA_KEY] = number + 1
    return result


def entry_options(data, options):
    """HA options override initial data; never mask an unsupported version."""
    base = version('options', data)
    overlay = version('options', options)
    if SCHEMA_KEY not in options:
        # Unversioned partial options inherit the initial entry format.
        overlay = base
    if overlay < base:
        raise ValueError('Options schema older than entry data; data retained')
    # Merge same-schema layers first so defaults cannot mask initial settings.
    # A newer overlay supersedes a base migrated to the same format.
    merged = upgrade('options', data, overlay) | options
    if overlay:
        merged[SCHEMA_KEY] = overlay
    return upgrade('options', merged)


def backup_payload(payload):
    result = upgrade('backup', payload)
    if not all(isinstance(result.get(k), dict) for k in ('options', 'history', 'sent')):
        raise ValueError('Invalid backup')
    version('options', result['options'])
    return result


def checkpoint_required(data, options, saved):
    # A legacy data layer may be retained by HA indefinitely; the authoritative
    # options layer records successful migration. New installations have a marker
    # in data and no options/state yet, so do not create a needless checkpoint.
    effective = options if options else data
    return (version('options', effective) < current_version('options')
            or (saved is not None and version('runtime', saved) < current_version('runtime')))


def write_checkpoint(folder, data, options, saved):
    """Store original logical data before committing a schema transition.

    This is not a full HA backup. Existing images/calendar files remain in place.
    A content hash makes retries idempotent and preserves distinct old states.
    """
    import json
    from hashlib import sha256
    from pathlib import Path
    from .local_storage import atomic_write
    folder = Path(folder)
    if any(p.is_symlink() for p in (folder, folder.parent, folder.parent.parent)):
        raise ValueError('Unsafe migration checkpoint path')
    raw = json.dumps({'data': dict(data), 'options': dict(options), 'runtime': saved},
                     ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    path = folder / ('migration-' + sha256(raw).hexdigest() + '.json')
    if path.is_symlink():
        raise ValueError('Unsafe migration checkpoint')
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError('Invalid existing migration checkpoint')
    else:
        atomic_write(path, raw)
    return path
