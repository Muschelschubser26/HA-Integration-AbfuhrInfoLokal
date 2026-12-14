"""Admin-only, bounded ICS selection inside the HA configuration directory.

Original files are never removed during preview. A removal requires the exact
validated bytes, a verified managed copy and a durable recovery checkpoint.
"""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os
import stat
from .engine import LIMIT
from .backup_guard import coordinated
from .const import DOMAIN

MAX_ENTRIES = 2000
# Internal HA storage, integration code and hidden directories are not a file browser.
PROTECTED = {'custom_components', 'deps', 'tts', 'backups', '__pycache__', DOMAIN, DOMAIN+'_data'}


def _parts(root, value, *, file=False):
    root = Path(root).absolute()
    if not isinstance(value, str) or '\x00' in value or len(value) > 4096:
        raise ValueError('Invalid path')
    path = Path(value or '.')
    if path.is_absolute():
        path = path.relative_to(root)
    parts = path.parts
    if any(p in ('..', '.') or p.startswith('.') or p in PROTECTED for p in parts):
        raise ValueError('Path outside permitted calendar folders')
    if file and (not parts or Path(parts[-1]).suffix.lower() != '.ics'):
        raise ValueError('Choose an ICS file')
    return root, parts


@contextmanager
def _directory(root, parts):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.resolve(strict=True), flags)
    try:
        for name in parts:
            next_fd = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        yield fd
    finally:
        os.close(fd)


def browse(root, value=''):
    root, parts = _parts(root, value)
    entries = []
    with _directory(root, parts) as fd:
        with os.scandir(fd) as listing:
            for item in listing:
                if item.name.startswith('.') or item.name in PROTECTED:
                    continue
                if item.is_dir(follow_symlinks=False):
                    entries.append({'name': item.name, 'kind': 'folder'})
                elif item.name.lower().endswith('.ics') and item.is_file(follow_symlinks=False):
                    entries.append({'name': item.name, 'kind': 'file'})
                if len(entries) > MAX_ENTRIES:
                    raise ValueError('Too many entries')
    entries.sort(key=lambda e: (e['kind'] != 'folder', e['name'].casefold(), e['name']))
    return {'path': str(root.joinpath(*parts)), 'parent': str(root.joinpath(*parts[:-1])) if parts else None, 'entries': entries}


def _signature(st, raw):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, sha256(raw).hexdigest())


def _read_at(fd, name):
    f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(f, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > LIMIT:
            raise ValueError('Invalid ICS file')
        raw = stream.read(LIMIT+1)
        after = os.fstat(stream.fileno())
        if len(raw) > LIMIT or _signature(before, raw) != _signature(after, raw):
            raise ValueError('ICS file changed during read')
        return raw, _signature(after, raw)


def read_local(root, value):
    root, parts = _parts(root, value, file=True)
    with _directory(root, parts[:-1]) as fd:
        raw, sig = _read_at(fd, parts[-1])
    return raw, {'path': str(root.joinpath(*parts)), 'signature': sig}


def referenced(root, path, options):
    """Protect existing file sources (including inactive sources)."""
    target = Path(path).resolve()
    from .sources import source_kind
    for opts in options:
        candidates = [(opts.get('source',''),opts)] + list(opts.get('sources', {}).items())
        for key,source in candidates:
            if not isinstance(source, dict):
                continue
            if source_kind(key,source) != 'file':
                continue
            location = source.get('location')
            if not isinstance(location, str) or not location:
                continue
            p = Path(location)
            p = p if p.is_absolute() else Path(root)/p
            if p.resolve() == target:
                return True
    return False


@coordinated
def delete_verified(root, receipt, managed_path, options, checkpoint):
    """Delete only the same external file after verifying recovery material.

    Directory descriptors prevent a path from being redirected outside the
    permitted directory. External concurrent file replacement cannot be made
    transactional with HA, so check the identity again immediately before unlink.
    """
    root, parts = _parts(root, receipt['path'], file=True)
    if referenced(root, receipt['path'], options):
        raise ValueError('Calendar file still referenced')
    expected = tuple(receipt['signature'])
    managed = Path(managed_path)
    if managed.is_symlink() or sha256(managed.read_bytes()).hexdigest() != expected[-1]:
        raise ValueError('Managed import copy is missing or changed')
    if not checkpoint():
        raise ValueError('Import checkpoint unavailable')
    with _directory(root, parts[:-1]) as fd:
        raw, actual = _read_at(fd, parts[-1])
        if actual != expected:
            raise ValueError('Original file changed')
        st = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        if _signature(st, raw) != expected:
            raise ValueError('Original file replaced')
        os.unlink(parts[-1], dir_fd=fd)
        os.fsync(fd)


def register(hass):
    import voluptuous as vol
    from homeassistant.components import websocket_api

    @websocket_api.websocket_command({vol.Required('type'): DOMAIN+'/browse_ics', vol.Optional('path', default=''): str})
    @websocket_api.async_response
    async def handle(hass, connection, msg):
        if not connection.user.is_admin:
            connection.send_error(msg['id'], 'unauthorized', 'Administrator required')
            return
        try:
            result = await hass.async_add_executor_job(browse, hass.config.path(), msg['path'])
        except (OSError, ValueError):
            connection.send_error(msg['id'], 'unavailable', 'Calendar directory unavailable')
            return
        connection.send_result(msg['id'], result)
    websocket_api.async_register_command(hass, handle)
