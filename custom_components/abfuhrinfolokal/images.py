"""Validate and re-encode uploaded raster images, keep content-addressed files locally."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from tempfile import NamedTemporaryFile
import os
from PIL import Image

MAX_BYTES=5*1024*1024

def save_image(path,folder):
    with Path(path).open('rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Image too large')
    with Image.open(BytesIO(raw)) as im:
        if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height>16_000_000:raise ValueError('Invalid image')
        im.load(); im=im.convert('RGBA'); im.thumbnail((384,384)); buf=BytesIO(); im.save(buf,format='PNG'); data=buf.getvalue()
    name=sha256(data).hexdigest()+'.png'; folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);target=folder/name
    if not target.exists():
        with NamedTemporaryFile(dir=folder,delete=False) as f:f.write(data);tmp=f.name
        try:os.replace(tmp,target)
        finally:Path(tmp).unlink(missing_ok=True)
    return '/abfuhrinfolokal_images/'+name


def migrate_legacy_images(options, old_root, folder):
    """Only migrate valid legacy local raster files; keep originals untouched."""
    from copy import deepcopy
    import re
    result=deepcopy(options); migrated={}
    if result.get('image_schema',0)<2:
        legacy={'restmuell':'gray','gelbe_tonne':'yellow','papiertonne':'blue','biotonne':'brown','problemstoffsammlung':'red','sperrmuell':'taupe','glas':'teal','weihnachtsbaum':'green','gartenabfall':'olive','elektroschrott':'purple'}
        for item in result.get('types',{}).values():
            image=item.get('image') or ''
            if image.startswith('/abfuhrinfolokal_static/'):
                key=image.rsplit('/',1)[-1].removesuffix('.svg')
                if key in legacy:item['image']=f'/abfuhrinfolokal_static/bin_{legacy[key]}.svg'
        result['image_schema']=2
    paths=set(result.get('image_library',{}))|{v.get('image','') for v in result.get('types',{}).values()}
    for url in paths:
        if not isinstance(url,str) or not re.fullmatch(r'/local/abfuhrinfolokal/[A-Za-z0-9_/-]+\.(png|jpe?g|webp)',url,re.I) or '..' in url:continue
        old=Path(old_root)/url.removeprefix('/local/abfuhrinfolokal/')
        if not old.is_file() or not old.resolve().is_relative_to(Path(old_root).resolve()):continue
        try:migrated[url]=save_image(old,folder)
        except (OSError,ValueError):continue
    for v in result.get('types',{}).values():
        if v.get('image') in migrated:v['image']=migrated[v['image']]
    if 'image_library' in result:result['image_library']={migrated.get(k,k):v for k,v in result['image_library'].items()}
    return result


def remove_image(url, folder):
    import re
    if not re.fullmatch(r'/abfuhrinfolokal_images/[0-9a-f]{64}\.png',url):raise ValueError('Not an integration-owned image')
    path=Path(folder)/url.rsplit('/',1)[1]
    if path.is_symlink():raise ValueError('Invalid image path')
    path.unlink(missing_ok=True)


STANDARD_COLORS=[('gray', 'Grau', 'Grey', '#60656a'), ('yellow', 'Signalgelb', 'Signal yellow', '#FFD700'), ('blue', 'Blau', 'Blue', '#2876c8'), ('brown', 'Braun', 'Brown', '#795035'), ('red', 'Rot', 'Red', '#bc4141'), ('taupe', 'Taupe', 'Taupe', '#8b7668'), ('teal', 'Türkis', 'Teal', '#388d72'), ('green', 'Grün', 'Green', '#40894a'), ('olive', 'Olivgrün', 'Olive', '#76983e'), ('purple', 'Violett', 'Purple', '#8265a4')]


def standard_images(lang):
    """Stable names and colours; the existing waste-type assets remain valid."""
    return {f'/abfuhrinfolokal_static/{shape}_{key}.svg':((('Tonne' if lang=='de' else 'Bin') if shape=='bin' else ('Container' if lang=='de' else 'Container'))+' – '+(de if lang=='de' else en),color) for shape in ('bin','container') for key,de,en,color in STANDARD_COLORS}
