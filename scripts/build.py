"""Build both release archives from checked, explicit tag metadata."""
import argparse
import ast
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT/'custom_components/abfuhrinfolokal'
FILES = ('.gitignore','README.md','README_EN.md','CHANGELOG.md','RELEASE_NOTES.md','LICENSE','hacs.json')
DIRS = ('.github','assets','custom_components','Docs','Tests','scripts')
EXCLUDED = {'.git','__pycache__','.pytest_cache','.venv','venv','build','dist','node_modules','.storage','secrets.yaml','.env'}

def metadata(root=ROOT):
    component = root/'custom_components/abfuhrinfolokal'
    manifest = json.loads((component/'manifest.json').read_text())
    revision = next(ast.literal_eval(n.value) for n in ast.parse((component/'const.py').read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REVISION' for t in n.targets))
    m = re.fullmatch(r'(\d+\.\d+\.\d+)-(Beta|Prod)-R(\d{4,})',revision)
    if not m: raise ValueError('Invalid revision')
    version, stage, number = m.groups()
    tag = f'{version}-beta.{int(number)}' if stage=='Beta' else version
    if manifest['version'] != tag: raise ValueError('Manifest and revision disagree')
    hacs=json.loads((root/'hacs.json').read_text())
    if hacs.get('filename')!='HA-Integration-AbfuhrInfoLokal.zip' or hacs.get('zip_release') is not True: raise ValueError('Invalid HACS filename')
    return tag,stage,revision

def allowed(p,base):
    return p.is_file() and not p.is_symlink() and not any(x in EXCLUDED for x in p.relative_to(base).parts) and p.suffix.lower() not in {'.pyc','.pyo','.db','.sqlite','.sqlite3','.log'}

def archive(path,base,paths):
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(paths):
            if not allowed(p,base): continue
            info=ZipInfo(p.relative_to(base).as_posix(),(2020,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
            z.writestr(info,p.read_bytes(),compresslevel=9)

def build(tag,out,root=ROOT):
    expected,stage,revision=metadata(root)
    if tag!=expected: raise ValueError(f'Tag {tag} != {expected}')
    out.mkdir(parents=True,exist_ok=True)
    integ=root/'custom_components/abfuhrinfolokal'
    archive(out/'HA-Integration-AbfuhrInfoLokal.zip',integ,integ.rglob('*'))
    archive(out/f'Integration-AbfuhrInfoLokal-{revision}.zip',root,[*(root/f for f in FILES),*(p for d in DIRS for p in (root/d).rglob('*'))])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tag',required=True);p.add_argument('--out',type=Path,default=ROOT/'build');p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.tag!=metadata()[0]: p.error('Tag and release metadata differ')
    if not a.check: build(a.tag,a.out)
