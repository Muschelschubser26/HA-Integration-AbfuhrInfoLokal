"""Atomic integration-owned files. No writes under /config/www."""
from pathlib import Path
import base64, json, os, re
from tempfile import NamedTemporaryFile
from hashlib import sha256
from .engine import LIMIT

def atomic_write(path, data):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data);f.flush();os.fsync(f.fileno());tmp=f.name
    try:os.replace(tmp,p)
    finally:Path(tmp).unlink(missing_ok=True)

def read_upload(path):
    with Path(path).open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('File exceeds size limit')
    return raw

def persist_calendar(folder,raw):
    name=sha256(raw).hexdigest()+('.zip' if raw.startswith(b'PK') else '.ics')
    path=Path(folder)/name
    if not path.exists():atomic_write(path,raw)
    return str(path)

def clear_managed_files(root):
    """Remove content-addressed, integration-owned uploads, never external paths."""
    root=Path(root)
    for directory,pattern in (('images',r'[0-9a-f]{64}\.png'),('calendars',r'[0-9a-f]{64}\.(?:ics|zip)')):
        folder=root/directory
        if folder.is_symlink():raise ValueError('Unsafe local directory')
        if folder.exists():
            for path in folder.iterdir():
                if path.is_file() and not path.is_symlink() and re.fullmatch(pattern,path.name):path.unlink()

class Backup:
    def __init__(self, path, images, calendars):
        self.path=Path(path);self.images=Path(images);self.calendars=Path(calendars)
    def write(self, payload):
        data=dict(payload);files={}
        for directory,kind in ((self.images,'images'),(self.calendars,'calendars')):
            if directory.exists():
                for f in directory.iterdir():
                    if f.is_file() and not f.is_symlink() and re.fullmatch(r'[0-9a-f]{64}\.(png|ics|zip)',f.name):
                        raw=f.read_bytes()
                        if len(raw)>LIMIT or sha256(raw).hexdigest()!=f.stem:raise ValueError('Invalid local file')
                        files[f'{kind}/{f.name}']=base64.b64encode(raw).decode('ascii')
        data['files']=files;atomic_write(self.path,json.dumps(data,ensure_ascii=False,separators=(',',':')).encode());return self.path.stat().st_size
    def load(self):
        if not self.path.exists():return None
        data=json.loads(self.path.read_text())
        if not isinstance(data,dict) or not all(isinstance(data.get(k),dict) for k in ('options','history','sent')):raise ValueError('Invalid backup')
        self.validate_files(data);return data
    def validate_files(self,data):
        files=[]
        for name,encoded in data.get('files',{}).items():
            if not re.fullmatch(r'(images/[0-9a-f]{64}\.png|calendars/[0-9a-f]{64}\.(ics|zip))',name):raise ValueError('Invalid backup path')
            folder,file=name.split('/');raw=base64.b64decode(encoded,validate=True)
            if len(raw)>LIMIT or sha256(raw).hexdigest()!=Path(file).stem:raise ValueError('Invalid backup data')
            files.append(((self.images if folder=='images' else self.calendars)/file,raw))
        return files
    def restore_files(self,data):
        # Content addressed files are immutable. Never overwrite unrelated or legacy files.
        for path,raw in self.validate_files(data):
            if path.exists() and path.read_bytes()==raw:continue
            atomic_write(path,raw)
