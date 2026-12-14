"""Build both release archives from checked, explicit tag metadata."""
import argparse
import ast
import json
from pathlib import Path
import re
from hashlib import sha256
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT/'custom_components/abfuhrinfolokal'
MANUALS=('AbfuhrInfoLokal-Bedienungsanleitung-DE.pdf','AbfuhrInfoLokal-User-Manual-EN.pdf')
FILES = (*MANUALS,'.gitignore','README.md','README_EN.md','CHANGELOG.md','RELEASE_NOTES.md','LICENSE','hacs.json')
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
    if hacs.get('persistent_directory')!='data': raise ValueError('Missing persistent runtime directory')
    if hacs.get('filename')!='HA-Integration-AbfuhrInfoLokal.zip' or hacs.get('zip_release') is not True: raise ValueError('Invalid HACS filename')
    return tag,stage,revision

def allowed(p,base):
    return p.is_file() and not p.is_symlink() and 'custom_components/abfuhrinfolokal/data/' not in p.relative_to(base).as_posix() and 'abfuhrinfolokal_data' not in p.relative_to(base).parts and not (base.name=='abfuhrinfolokal' and p.relative_to(base).parts[0]=='data') and not any(x in EXCLUDED for x in p.relative_to(base).parts) and p.suffix.lower() not in {'.pyc','.pyo','.db','.sqlite','.sqlite3','.log'}

def archive(path,base,paths):
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(paths):
            if not allowed(p,base): continue
            info=ZipInfo(p.relative_to(base).as_posix(),(2020,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
            z.writestr(info,p.read_bytes(),compresslevel=9)

def doc_bytes(root,name):
    with ZipFile(root/'Docs/Dokumentation.zip') as z:
        return z.read(name)

def doc_json(root,name):
    return json.loads(doc_bytes(root,name))

def write_doc_json(root,name,value):
    path=root/'Docs/Dokumentation.zip'
    with ZipFile(path) as z:
        files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    files[name]=(json.dumps(value,indent=2)+'\n').encode()
    tmp=path.with_suffix('.tmp')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(files.items()):
            info=ZipInfo(n,(2020,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
            z.writestr(info,b,compresslevel=9)
    tmp.replace(path)

def manual_fingerprint(root):
    """Block stale manuals after changes to implementation, assets or manual source."""
    paths=[*(root/'custom_components/abfuhrinfolokal').rglob('*'),*(root/'assets').rglob('*'),root/'scripts/manual_content.py',root/'scripts/build_manuals.py']
    h=sha256()
    for p in sorted(paths):
        if allowed(p,root):h.update(p.relative_to(root).as_posix().encode()+b'\0'+sha256(p.read_bytes()).digest())
    h.update(b'Docs/manual_release.json\0'+sha256(doc_bytes(root,'manual_release.json')).digest())
    return h.hexdigest()

def validate_manuals(root,revision):
    import fitz
    manifest=doc_json(root,'manual_manifest.json');release=doc_json(root,'manual_release.json')
    if manifest['revision']!=revision or release['revision']!=revision or manifest['source_sha256']!=manual_fingerprint(root):raise ValueError('Manuals must be rebuilt and reviewed for this source version')
    version,stage,number=revision.split('-'); structures=[]
    from datetime import date
    updated=date.fromisoformat(release['updated'])
    for index,name in enumerate(MANUALS):
        path=root/name
        if sha256(path.read_bytes()).hexdigest()!=manifest['pdf_sha256'][name]:raise ValueError('Manual checksum differs')
        with fitz.open(path) as doc:
            if not doc.is_pdf or doc.is_encrypted or doc.page_count<12:raise ValueError('Invalid manual')
            cover=doc[0].get_text();date_label=updated.strftime('%d %B %Y').lstrip('0') if index else updated.strftime('%d.%m.%Y')
            if any(x not in cover for x in (version,stage,number,date_label)) or revision not in doc.metadata['title']:raise ValueError('Manual release metadata differs')
            outline=doc.get_toc();heads={row[2]:row[1] for row in outline}
            if len(heads)!=doc.page_count or set(heads)!=set(range(1,doc.page_count+1)):raise ValueError('Incomplete bookmarks')
            toc_title='Table of contents' if index else 'Inhaltsverzeichnis';back='Back to table of contents' if index else 'Zum Inhaltsverzeichnis';toc=[n for n,title in heads.items() if title.startswith(toc_title)]
            if not toc or toc[0]!=3:raise ValueError('Incorrect TOC placement')
            expected=set(heads)-{1,*toc};seen=[];structure=[]
            for page in doc:
                p=page.number+1;links=page.get_links();destinations=[]
                for link in links:
                    # PyMuPDF exposes ReportLab internal Fit destinations as named links with 1-based page strings.
                    dst=link.get('page');target=(int(dst) if isinstance(dst,str) else dst+1) if isinstance(dst,(int,str)) else 0
                    if not 1<=target<=doc.page_count:raise ValueError('Invalid link destination')
                    destinations.append(target)
                    if p in toc and link['from'].y0<page.rect.height-55:
                        label=page.get_textbox(link['from']).strip();parts=label.splitlines()
                        if not parts or parts[-1].strip()!=str(target) or heads[target] not in label:raise ValueError('TOC label/destination mismatch')
                        seen.append(target)
                if p>1 and (back not in page.get_text() or not any(t==3 and l['from'].y0>page.rect.height-55 for l,t in zip(links,destinations))):raise ValueError('Missing return link')
                for block in page.get_text('dict')['blocks']:
                    if 'lines' not in block:continue
                    for line in block['lines']:
                        for span in line['spans']:
                            x0,y0,x1,y1=span['bbox']
                            if x0<20 or x1>page.rect.width-20 or y0<8 or y1>page.rect.height-8:raise ValueError('Text outside page')
                structure.append(destinations)
            if set(seen)!=expected or len(seen)!=len(expected):raise ValueError('Incomplete TOC')
            structures.append(structure)
    if structures[0]!=structures[1]:raise ValueError('Manual navigation differs between languages')


def build(tag,out,root=ROOT):
    expected,stage,revision=metadata(root)
    if tag!=expected: raise ValueError(f'Tag {tag} != {expected}')
    validate_manuals(root,revision)
    out.mkdir(parents=True,exist_ok=True)
    integ=root/'custom_components/abfuhrinfolokal'
    archive(out/'HA-Integration-AbfuhrInfoLokal.zip',integ,integ.rglob('*'))
    archive(out/f'Integration-AbfuhrInfoLokal-{revision}.zip',root,[*(root/f for f in FILES),*(p for d in DIRS for p in (root/d).rglob('*'))])
    # Audit the exact distributable bytes, including nested archives and PDF text.
    import importlib.util
    spec=importlib.util.spec_from_file_location('release_privacy_check',root/'scripts/privacy_check.py');privacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(privacy)
    for path in (out/'HA-Integration-AbfuhrInfoLokal.zip',out/f'Integration-AbfuhrInfoLokal-{revision}.zip'):
        try:privacy.check_archive(path)
        except Exception:
            for candidate in (out/'HA-Integration-AbfuhrInfoLokal.zip',out/f'Integration-AbfuhrInfoLokal-{revision}.zip'):candidate.unlink(missing_ok=True)
            raise

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tag',required=True);p.add_argument('--out',type=Path,default=ROOT/'build');p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.tag!=metadata()[0]: p.error('Tag and release metadata differ')
    if a.check: validate_manuals(ROOT,metadata()[2])
    else: build(a.tag,a.out)
