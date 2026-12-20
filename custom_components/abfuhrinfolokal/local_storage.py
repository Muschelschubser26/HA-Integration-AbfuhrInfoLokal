"""Atomic integration-owned files. No writes under /config/www."""
from pathlib import Path
import base64, json, os, re
from tempfile import NamedTemporaryFile
from hashlib import sha256
from datetime import datetime
from threading import RLock
from .engine import LIMIT
from .backup_guard import coordinated
from .migrations import backup_payload, version

@coordinated
def atomic_write(path, data):
    p=Path(path)
    if any(part.is_symlink() for part in (p, *p.parents)):
        raise ValueError('Unsafe local storage path')
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with NamedTemporaryFile(dir=p.parent,delete=False) as f:
            tmp=f.name;f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
        fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if tmp is not None:Path(tmp).unlink(missing_ok=True)

def read_upload(path):
    with Path(path).open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('File exceeds size limit')
    return raw

@coordinated
def persist_calendar(folder,raw):
    name=sha256(raw).hexdigest()+('.zip' if raw.startswith(b'PK') else '.ics')
    path=Path(folder)/name
    if not path.exists():atomic_write(path,raw)
    return str(path)

@coordinated
def clear_managed_files(root):
    """Remove content-addressed, integration-owned uploads, never external paths."""
    root=Path(root)
    for directory,pattern in (('images',r'[0-9a-f]{64}\.(?:png|webp|gif|jpe?g|svg)'),('calendars',r'[0-9a-f]{64}\.(?:ics|zip)')):
        folder=root/directory
        if folder.is_symlink():raise ValueError('Unsafe local directory')
        if folder.exists():
            for path in folder.iterdir():
                if path.is_file() and not path.is_symlink() and re.fullmatch(pattern,path.name):path.unlink()

class Backup:
    def __init__(self, path, images, calendars):
        self.path=Path(path);self.images=Path(images);self.calendars=Path(calendars)
    @coordinated
    def write(self, payload):
        data=backup_payload(payload);files={}
        if self.path.is_symlink():raise ValueError('Unsafe backup path')
        if self.path.exists():
            # Never overwrite a backup from a newer schema (including nested options).
            previous=json.loads(self.path.read_text())
            version('backup',previous)
            if isinstance(previous.get('options'),dict):version('options',previous['options'])
        for directory,kind in ((self.images,'images'),(self.calendars,'calendars')):
            if directory.exists():
                for f in directory.iterdir():
                    if f.is_file() and not f.is_symlink() and re.fullmatch(r'[0-9a-f]{64}\.(png|webp|gif|jpe?g|svg|ics|zip)',f.name):
                        raw=f.read_bytes()
                        if len(raw)>LIMIT or sha256(raw).hexdigest()!=f.stem:raise ValueError('Invalid local file')
                        files[f'{kind}/{f.name}']=base64.b64encode(raw).decode('ascii')
        data['files']=files;atomic_write(self.path,json.dumps(data,ensure_ascii=False,separators=(',',':')).encode());return self.path.stat().st_size
    def load(self):
        if self.path.is_symlink():raise ValueError('Unsafe backup path')
        if not self.path.exists():return None
        data=json.loads(self.path.read_text())
        data=backup_payload(data)
        self.validate_files(data);return data
    def validate_files(self,data):
        files=[]
        if not isinstance(data.get('files',{}),dict):raise ValueError('Invalid backup files')
        for name,encoded in data.get('files',{}).items():
            if not re.fullmatch(r'(images/[0-9a-f]{64}\.(?:png|webp|gif|jpe?g|svg)|calendars/[0-9a-f]{64}\.(ics|zip))',name):raise ValueError('Invalid backup path')
            folder,file=name.split('/');raw=base64.b64decode(encoded,validate=True)
            if len(raw)>LIMIT or sha256(raw).hexdigest()!=Path(file).stem:raise ValueError('Invalid backup data')
            if folder=='images' and file.endswith('.svg'):
                from .images import validate_svg
                validate_svg(raw)
            files.append(((self.images if folder=='images' else self.calendars)/file,raw))
        return files
    @coordinated
    def restore_files(self,data):
        # Content addressed files are immutable. Never overwrite unrelated or legacy files.
        version('backup',data)
        if 'options' in data:version('options',data['options'])
        for path,raw in self.validate_files(data):
            if path.exists() and path.read_bytes()==raw:continue
            atomic_write(path,raw)


# Manual daily backups are separate from safety snapshots. The owner marker prevents
# a new config entry (or a second instance) overwriting another entry's backup.
_MANUAL_LOCK = RLock()
_MANUAL_NAME = re.compile(r"AbfuhrInfoLokal-Backup-\d{8}(?:-[A-Za-z0-9_-]+)?\.json")

def manual_backup_path(folder, entry_id, day):
    """Use a readable daily filename; isolate entries on name collisions."""
    folder = Path(folder)
    path = folder / f"AbfuhrInfoLokal-Backup-{day:%Y%m%d}.json"
    if path.exists() or path.is_symlink():
        try:
            if not path.is_symlink() and json.loads(path.read_text()).get('backup_owner') == entry_id:
                return path
        except (ValueError, OSError, AttributeError):
            pass
        path = folder / f"AbfuhrInfoLokal-Backup-{day:%Y%m%d}-{entry_id}.json"
    return path

@coordinated
def write_manual_backup(folder, entry_id, day, images, calendars, payload):
    with _MANUAL_LOCK:
        path = manual_backup_path(folder, entry_id, day)
        if path.is_symlink() or (path.exists() and json.loads(path.read_text()).get('backup_owner') != entry_id):
            raise ValueError('Backup belongs to another entry')
        return Backup(path, images, calendars).write({**payload, 'backup_owner': entry_id})

def manual_backups(folder, entry_id, images, calendars):
    """Return metadata for validated owned backups, without retaining every payload."""
    records = {}
    for path in Path(folder).glob('AbfuhrInfoLokal-Backup-*.json'):
        if not _MANUAL_NAME.fullmatch(path.name) or path.is_symlink() or not path.is_file():
            continue
        try:
            record = Backup(path, images, calendars).load()
            if record and record.get('backup_owner') == entry_id:
                records['manual:' + path.name] = {'date':record.get('date'),'size':path.stat().st_size}
        except (ValueError, OSError, TypeError, AttributeError):
            continue
    return records

def backup_timestamp(record):
    try:
        return datetime.fromisoformat(record['date']).timestamp()
    except (ValueError, TypeError, KeyError, OverflowError, OSError):
        return float('-inf')

def backup_date(record, lang):
    try:
        date = datetime.fromisoformat(record['date'])
    except (ValueError, TypeError, KeyError):
        return '–'
    return date.strftime('%d.%m.%Y, %H:%M Uhr' if lang == 'de' else '%Y-%m-%d, %H:%M')

def deletion_candidates(folder, entry_id, images, calendars):
    """Bind the displayed choice to an owned daily backup, including its content."""
    folder = Path(folder)
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError('Unsafe backup directory')
    records = manual_backups(folder, entry_id, images, calendars)
    for key, record in records.items():
        path = folder / key.removeprefix('manual:')
        if path.is_symlink() or not path.is_file():
            raise ValueError('Backup changed')
        record['digest'] = sha256(path.read_bytes()).hexdigest()
    return records


@coordinated
def delete_manual_backups(folder, entry_id, images, calendars, selected):
    """Validate the entire selection before moving any file out of circulation."""
    with _MANUAL_LOCK:
        current = deletion_candidates(folder, entry_id, images, calendars)
        if not selected or any(k not in current or current[k] != v for k,v in selected.items()):
            raise ValueError('Selection expired')
        from uuid import uuid4
        staged = []
        try:
            for key, record in selected.items():
                path = Path(folder) / key.removeprefix('manual:')
                temporary = path.with_name('.delete-' + uuid4().hex + '-' + path.name)
                path.rename(temporary)
                staged.append((path, temporary))
                if (temporary.is_symlink() or sha256(temporary.read_bytes()).hexdigest() != record['digest']
                        or Backup(temporary, images, calendars).load().get('backup_owner') != entry_id):
                    raise ValueError('Backup changed')
        except Exception:
            for path, temporary in reversed(staged):
                if not path.exists() and not path.is_symlink():
                    temporary.rename(path)
            raise
        try:
            for _, temporary in staged:
                temporary.unlink()
        finally:
            # Keep any files that could not be removed visible to the owner.
            for path, temporary in staged:
                if temporary.exists() and not path.exists() and not path.is_symlink():
                    temporary.rename(path)
