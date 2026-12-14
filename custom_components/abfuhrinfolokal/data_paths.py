"""One HACS-persistent runtime directory; migrate all prior layouts safely.

V1 (internal data/) predates V2 (external abfuhrinfolokal_data/).
V3 returns to data/. Committed V2 is authoritative over any obsolete V1
bytes. Obsolete/conflicting bytes are retained only in migration_archive,
never promoted as current mutable state. HA Store is managed by HA.
"""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256, file_digest
import json
import os
import re
from threading import RLock
from .const import DOMAIN
from .local_storage import atomic_write
from .backup_guard import coordinated

_LOCK = RLock()
_DATA_DIR = 'data'
_MARKER = '.ail-layout-v3'
_MARKER_BYTES = b'AbfuhrInfoLokal data layout 3\n'
_V2_MARKER = '.ail-layout-v2'
_V2_BYTES = b'AbfuhrInfoLokal data layout 2\n'
_V1_MARKER = '.ail-layout-v1'
_V1_BYTES = b'AbfuhrInfoLokal data layout 1\n'
_RECOVERY = '.ail-recovery-required'
_RECOVERY_BYTES = b'Committed runtime directory or migration marker missing; inspect independent backups.\n'
_PLAN = '.ail-layout-v3-commit.json'
_ARCHIVE = 'migration_archive'
_RESERVED = {_MARKER, _V2_MARKER, _V1_MARKER, _RECOVERY, _PLAN, _ARCHIVE}
# Historical implementations owned these subtrees and markers. Do not remove
# unrelated user files just because they are located in an old root.
_OWNED = {'calendars', 'images', 'backups', 'logs', _V1_MARKER, _V2_MARKER, _RECOVERY}


def data_path(hass, *parts):
    return hass.config.path('custom_components', DOMAIN, _DATA_DIR, *parts)


def _roots(hass):
    return (Path(hass.config.path(DOMAIN)),
            Path(hass.config.path(DOMAIN + '_data')),
            Path(data_path(hass)))


def _check_path(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Unsafe runtime data path')


@coordinated
def ensure_data_folder(hass, *parts):
    folder = Path(data_path(hass, *parts))
    _check_path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _completed(path, expected=_MARKER_BYTES):
    _check_path(path)
    if not path.exists():
        return False
    if not path.is_file() or path.read_bytes() != expected:
        raise ValueError('Unsupported runtime directory migration marker; data retained')
    return True


def _files(root, *, metadata=False, owned_only=False):
    _check_path(root)
    if not root.exists():
        return {}
    if not root.is_dir():
        raise ValueError('Invalid runtime data directory')
    result = {}
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if owned_only and rel.parts[0] not in _OWNED:
            continue
        _check_path(p)
        if rel.parts[0] == _ARCHIVE or (not metadata and rel.parts[0] in _RESERVED):
            continue
        if p.is_dir():
            continue
        if not p.is_file():
            raise ValueError('Unsupported runtime file; data retained')
        result[rel] = p
    return result


def _digest(path):
    _check_path(path)
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def _archive_path(target, label, rel, digest):
    return target / _ARCHIVE / label / digest / rel


def _copy(source, dest, *, replace=False):
    _check_path(source)
    _check_path(dest)
    raw = source.read_bytes()
    stamp = source.stat()
    if dest.exists() and not dest.is_file():
        raise ValueError('Runtime directory migration conflict; data retained')
    if not dest.exists() or dest.read_bytes() != raw:
        if dest.exists() and not replace:
            raise ValueError('Runtime directory migration conflict; data retained')
        atomic_write(dest, raw)
        os.utime(dest, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    if dest.read_bytes() != raw or source.read_bytes() != raw:
        raise OSError('Runtime directory copy verification failed')
    return sha256(raw).hexdigest()


def _archive(source, target, label, rel):
    digest = _digest(source)
    path = _archive_path(target, label, rel, digest)
    if _copy(source, path) != digest:
        raise OSError('Runtime file changed during archiving')
    return digest


def _archived_candidates(target, rel):
    archive = target / _ARCHIVE
    if not archive.is_dir():
        return []
    return sorted(archive.glob(f'*/*/{rel.as_posix()}'))


def _remove_empty(root, names):
    if not root.exists():
        return
    dirs = {root / part for part in _OWNED if (root / part).is_dir() and not (root / part).is_symlink()}
    for name in names:
        dirs.update(p for p in (root / name).parents if p != root and root in p.parents)
    for p in sorted(dirs, key=lambda p: len(p.parts), reverse=True):
        if p.is_dir() and not p.is_symlink():
            try: p.rmdir()
            except OSError: pass
    try: root.rmdir()
    except OSError: pass


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)


def _sync_tree(root):
    # Persist newly-created directory entries, not just file contents, before
    # deleting the previous copies. Called only during migration, in executor.
    for p in sorted(root.rglob('*'), key=lambda p: len(p.parts), reverse=True):
        _check_path(p)
        if p.is_dir():
            _sync_directory(p)
    for p in (root, root.parent, root.parent.parent):
        _sync_directory(p)


def _cleanup(target, roots, plan):
    # Preflight the complete receipt before any deletion.
    if set(plan['cleanup']) != set(roots):
        raise ValueError('Invalid migration receipt')
    for items in plan['cleanup'].values():
        if not isinstance(items, dict):
            raise ValueError('Invalid migration receipt')
        for name, digest in items.items():
            rel = Path(name)
            if not rel.parts or rel.is_absolute() or '..' in rel.parts or not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
                raise ValueError('Invalid migration receipt')
    # Only remove files recorded in the verified commit, never new or changed
    # files. Archived data remains available inside the sole runtime directory.
    for label, root in roots.items():
        for name, digest in plan['cleanup'].get(label, {}).items():
            rel = Path(name)
            if rel.is_absolute() or '..' in rel.parts or not re.fullmatch(r'[0-9a-f]{64}', digest):
                raise ValueError('Invalid migration receipt')
            source = root / rel
            _check_path(source)
            if not source.exists():
                continue
            if not source.is_file() or _digest(source) != digest:
                continue
            live = target / rel
            archived = _archive_path(target, label, rel, digest)
            if not any(p.is_file() and not p.is_symlink() and _digest(p)==digest for p in (live, archived)):
                # A later edit to a live file is never overwritten. Preserve
                # the remaining legacy bytes in the archive before removal.
                _archive(source, target, label, rel)
            if _digest(source) == digest:
                source.unlink()
        _remove_empty(root, plan['cleanup'][label])


@coordinated
def migrate_data_directory(hass):
    """Return recovery flag; missing markers alone never cause notification.

    Keep commit receipt *inside* data/. Never create old external folders.
    Before a new commit, stage obsolete bytes, copy current data, verify and
    write receipt. Only then clean up external originals. Re-entry is safe
    after interruption in either phase. No automatic stale mutable restore.
    """
    with _LOCK:
        old, v2, target = _roots(hass)
        roots = {'legacy': old, 'v2': v2}
        for root in (old, v2, target):
            _check_path(root)
            if root.exists() and not root.is_dir():
                raise ValueError('Invalid runtime data directory')
        committed = _completed(target / _MARKER)
        receipt = target / _PLAN
        _check_path(receipt)
        if receipt.exists():
            plan = json.loads(receipt.read_text())
            if not isinstance(plan, dict) or plan.get('layout') != 3 or not isinstance(plan.get('cleanup'), dict) or type(plan.get('recovery')) is not bool:
                raise ValueError('Invalid migration receipt; data retained')
            if not committed:
                atomic_write(target / _MARKER, _MARKER_BYTES)
            if any(root.exists() for root in roots.values()):
                _sync_tree(target)
                _cleanup(target, roots, plan)
            return plan['recovery']
        if committed:
            # Missing receipt alone is not a reason to block a working entry.
            # Without it, leave unexpected old paths untouched.
            return _completed(target / _RECOVERY, _RECOVERY_BYTES)
        v2_committed = _completed(v2 / _V2_MARKER, _V2_BYTES)
        v2_receipt = _completed(old / _V2_MARKER, _V2_BYTES)
        v1_committed = _completed(target / _V1_MARKER, _V1_BYTES)
        v1_receipt = _completed(old / _V1_MARKER, _V1_BYTES)
        legacy, external, internal = _files(old, owned_only=True), _files(v2, owned_only=True), _files(target)
        recovery = False
        if v2_committed or v2_receipt:
            # V2 may have missing marker or whole directory. Preserve observed
            # current V2 files, but never activate stale V1 or legacy backups.
            authoritative = external
            recovery = not v2_committed or _completed(v2 / _RECOVERY, _RECOVERY_BYTES)
            replace_internal = True
        elif v1_committed:
            authoritative = internal
            replace_internal = False
        elif v1_receipt:
            authoritative = {}
            recovery = True
            replace_internal = True
        elif external and not legacy and not internal:
            # Sole observed historical copy with missing receipt: keep its bytes
            # instead of losing usable backups solely because of metadata.
            authoritative = external
            replace_internal = False
            recovery = True
        elif legacy:
            # Uncommitted V1 copies must agree with legacy. Otherwise don't
            # guess which mutable bytes are newest: leave originals untouched.
            if any(rel not in legacy or _digest(p) != _digest(legacy[rel]) for rel,p in internal.items()):
                raise ValueError('Runtime directory migration conflict; data retained')
            if any(rel not in legacy or _digest(p) != _digest(legacy[rel]) for rel,p in external.items()):
                raise ValueError('Ambiguous historical runtime directories; data retained')
            authoritative = legacy
            replace_internal = False
        elif external:
            # Unmarked V2 without any historical receipt is not proven current.
            authoritative = internal
            replace_internal = False
            recovery = True
        else:
            # Fresh install or lost marker: keep current bytes and audit actual
            # references. No external receipt can survive total data/ loss.
            authoritative = internal
            replace_internal = False
        # Preflight every external file and preserve all non-authoritative
        # originals, including metadata markers, before changing live files.
        plan = {'layout':3, 'recovery':recovery, 'cleanup':{}}
        for label, root in roots.items():
            plan['cleanup'][label] = {}
            for rel, source in _files(root, metadata=True, owned_only=True).items():
                digest = _digest(source)
                active = authoritative.get(rel)
                if active is None or _digest(active) != digest:
                    _archive(source, target, label, rel)
                plan['cleanup'][label][rel.as_posix()] = digest
        if replace_internal:
            # Archive old V1 conflicts before replacing/removing any of them.
            for rel, source in internal.items():
                active = authoritative.get(rel)
                if active is None or _digest(active) != _digest(source):
                    _archive(source, target, 'v1', rel)
            for rel, source in internal.items():
                if rel not in authoritative:
                    source.unlink()
        for rel, source in authoritative.items():
            if source != target / rel:
                _copy(source, target / rel, replace=replace_internal)
        # Verify the complete authoritative source before committing.
        for rel, source in authoritative.items():
            if _digest(target / rel) != _digest(source):
                raise OSError('Runtime directory verification failed')
        # Recover old V1 marker only as history; do not write new V1/V2 receipts.
        for name in (_V1_MARKER, _V2_MARKER):
            path = target / name
            if path.exists():
                _archive(path, target, 'v1', Path(name))
                path.unlink()
        if recovery:
            atomic_write(target / _RECOVERY, _RECOVERY_BYTES)
        atomic_write(receipt, json.dumps(plan, sort_keys=True).encode())
        atomic_write(target / _MARKER, _MARKER_BYTES)
        _sync_tree(target)
        _cleanup(target, roots, plan)
        return recovery


def relocate_calendar(hass, value):
    """Translate managed calendar paths from either old layout, never URLs."""
    if not isinstance(value, str) or not value:
        return value
    path = Path(value)
    if not path.is_absolute():
        path = Path(hass.config.path(value))
    for root in _roots(hass)[:2]:
        try:
            relative = path.relative_to(root / 'calendars')
        except ValueError:
            continue
        if relative.parts and '..' not in relative.parts:
            return data_path(hass, 'calendars', *relative.parts)
    return value


def relocate_options(hass, options):
    """Preserve source identifiers and all unknown configuration fields."""
    from .sources import source_kind
    result = deepcopy(options)
    if result.get('source') == 'file':
        result['location'] = relocate_calendar(hass, result.get('location'))
    for key, source in result.get('sources', {}).items():
        if source_kind(key, source) == 'file':
            source['location'] = relocate_calendar(hass, source.get('location'))
    return result


@coordinated
def recover_referenced_blobs(hass, options):
    """Only recover immutable content explicitly referenced by live options.

    SHA256 is the identity, not mtime or old mutable metadata. Do not copy
    backups, unreferenced files, or arbitrary legacy calendar names. Never
    replace even a corrupt destination; retain it for manual diagnosis.
    """
    from .engine import LIMIT
    from .images import validate_svg, MAX_BYTES
    from .sources import source_kind
    old, v2, new = _roots(hass)
    wanted = set()
    named = set()
    urls = set(options.get('image_library', {})) | {x.get('image', '') for x in options.get('types', {}).values()}
    for url in urls:
        if isinstance(url, str) and re.fullmatch(r'/abfuhrinfolokal_images/[0-9a-f]{64}\.(?:png|webp|gif|jpe?g|svg)', url):
            wanted.add(Path('images') / url.rsplit('/', 1)[1])
    for key, source in [(options.get('source'), options), *options.get('sources', {}).items()]:
        if source_kind(key, source) != 'file':
            continue
        loc = relocate_calendar(hass, source.get('location'))
        if isinstance(loc, str):
            path = Path(loc)
            if path.is_relative_to(new / 'calendars') and '..' not in path.relative_to(new).parts:
                if path.parent == new / 'calendars' and re.fullmatch(r'[0-9a-f]{64}\.(?:ics|zip)', path.name):
                    wanted.add(Path('calendars') / path.name)
                else:
                    named.add(path.relative_to(new))
    for rel in sorted(wanted):
        dest = new / rel
        _check_path(dest)
        if dest.exists():
            continue
        for candidate in (v2 / rel, old / rel, *_archived_candidates(new, rel)):
            try:
                _check_path(candidate)
                limit = MAX_BYTES if rel.parts[0] == 'images' else LIMIT
                if not candidate.is_file() or candidate.stat().st_size > limit:
                    continue
                raw = candidate.read_bytes()
                if sha256(raw).hexdigest() != dest.stem:
                    continue
                if dest.suffix == '.svg':
                    validate_svg(raw)
            except (OSError, ValueError):
                continue
            atomic_write(dest, raw)
            break

    # Missing/corrupt referenced immutable assets are the evidence, not the marker.
    missing = []
    for rel in sorted(wanted):
        dest = new / rel
        try:
            _check_path(dest)
            limit = MAX_BYTES if rel.parts[0] == 'images' else LIMIT
            valid = dest.is_file() and dest.stat().st_size <= limit and sha256(dest.read_bytes()).hexdigest() == dest.stem
        except (OSError, ValueError):
            valid = False
        if not valid:
            missing.append(rel.as_posix())
    for rel in sorted(named):
        try:
            dest = new / rel
            _check_path(dest)
            valid = dest.is_file()
        except (OSError, ValueError):
            valid = False
        if not valid:
            missing.append(rel.as_posix())
    return tuple(sorted(missing))
