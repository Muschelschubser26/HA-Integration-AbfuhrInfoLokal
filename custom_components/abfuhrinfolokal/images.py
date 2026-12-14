"""Validate and re-encode uploaded raster images, keep content-addressed files locally."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from .local_storage import atomic_write
from .backup_guard import coordinated
from PIL import Image

MAX_BYTES=2*1024*1024
SVG_MAX_BYTES=256*1024
MAX_FRAME_PIXELS=64_000_000
IMAGE_EXTENSIONS=r'(?:png|webp|gif|jpe?g|svg)'

def validate_svg(raw):
    """Strictly static, self-contained graphical SVG subset; never serve active code."""
    import re
    import xml.etree.ElementTree as ET
    if len(raw)>SVG_MAX_BYTES or b'<!' in raw or b'<?' in raw.lstrip().removeprefix(b'<?xml').split(b'?>',1)[-1]:raise ValueError('Unsafe SVG')
    root=ET.fromstring(raw);ns='{http://www.w3.org/2000/svg}'
    if root.tag not in ('svg',ns+'svg'):raise ValueError('Invalid SVG')
    tags={'svg','g','defs','path','rect','circle','ellipse','line','polyline','polygon','linearGradient','radialGradient','stop','clipPath','mask','pattern','title','desc','text','tspan','use','symbol'}
    attrs={'id','class','viewBox','width','height','x','y','x1','y1','x2','y2','cx','cy','r','rx','ry','d','points','fill','fill-opacity','fill-rule','stroke','stroke-width','stroke-opacity','stroke-linecap','stroke-linejoin','stroke-dasharray','stroke-dashoffset','opacity','transform','gradientTransform','gradientUnits','spreadMethod','offset','stop-color','stop-opacity','clip-path','clip-rule','clipPathUnits','mask','maskUnits','maskContentUnits','patternUnits','patternContentUnits','patternTransform','preserveAspectRatio','font-family','font-size','font-weight','text-anchor','dominant-baseline','dx','dy','href','style','version','vector-effect','color'}
    if len(list(root.iter()))>5000:raise ValueError('Complex SVG')
    for element in root.iter():
        if element.tag.removeprefix(ns) not in tags:raise ValueError('Unsupported SVG element')
        for k,v in element.attrib.items():
            k=k.removeprefix('{http://www.w3.org/1999/xlink}')
            if k not in attrs or len(v)>100000:raise ValueError('Unsafe SVG attribute')
            if k=='href' and not re.fullmatch(r'#[A-Za-z0-9_.:-]+',v):raise ValueError('External SVG reference')
            if k=='style' and re.search(r'[@\\]|expression|behavior|javascript|data:|https?:',v,re.I):raise ValueError('Unsafe SVG style')
            if re.search(r'url\s*\(',v,re.I) and not re.fullmatch(r'[^()]*?(?:url\(#[A-Za-z0-9_.:-]+\)[^()]*)+',v,re.I):raise ValueError('External SVG resource')
    box=root.get('viewBox','').replace(',',' ').split()
    if box:
        import math
        if len(box)!=4 or not all(math.isfinite(float(x)) for x in box) or not all(0<float(x)<=100000 for x in box[2:]):raise ValueError('Invalid SVG dimensions')
    elif not all(re.fullmatch(r'\d+(?:\.\d+)?(?:px)?',root.get(k,'')) and 0<float(root.get(k).removesuffix('px'))<=100000 for k in ('width','height')):raise ValueError('Missing SVG dimensions')
    return raw

def validated_image(raw, *, legacy=False):
    """Preserve animations and vector files; cap decoded pixel cost before loading."""
    if len(raw)>MAX_BYTES:raise ValueError('Image too large')
    if raw.lstrip().startswith(b'<'):
        return validate_svg(raw),'svg'
    with Image.open(BytesIO(raw)) as im:
        fmt=im.format
        if fmt not in ('PNG','JPEG','WEBP','GIF'):raise ValueError('Invalid image')
        w,h=im.size
        if not (1 if legacy else 64)<=min(w,h) or max(w,h)>2048:raise ValueError('Invalid image dimensions')
        frames=getattr(im,'n_frames',1)
        if w*h*frames>MAX_FRAME_PIXELS or frames>500:raise ValueError('Animation too large')
        for frame in range(frames):im.seek(frame);im.load()
        if frames>1 or fmt=='GIF':return raw,{'PNG':'png','WEBP':'webp','GIF':'gif'}[fmt]
        im.seek(0);im=im.convert('RGBA');im.thumbnail((512,512));buf=BytesIO();im.save(buf,format='PNG');return buf.getvalue(),'png'

@coordinated
def save_image(path,folder, *, legacy=False):
    with Path(path).open('rb') as f:raw=f.read(MAX_BYTES+1)
    data,extension=validated_image(raw,legacy=legacy)
    if len(data)>MAX_BYTES:raise ValueError('Optimized image too large')
    name=sha256(data).hexdigest()+'.'+extension;folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);target=folder/name
    if not target.exists():
        atomic_write(target,data)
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
        try:migrated[url]=save_image(old,folder,legacy=True)
        except (OSError,ValueError):continue
    for v in result.get('types',{}).values():
        if v.get('image') in migrated:v['image']=migrated[v['image']]
    if 'image_library' in result:result['image_library']={migrated.get(k,k):v for k,v in result['image_library'].items()}
    return result


@coordinated
def remove_image(url, folder):
    import re
    if not re.fullmatch(r'/abfuhrinfolokal_images/[0-9a-f]{64}\.'+IMAGE_EXTENSIONS,url):raise ValueError('Not an integration-owned image')
    path=Path(folder)/url.rsplit('/',1)[1]
    if path.is_symlink():raise ValueError('Invalid image path')
    path.unlink(missing_ok=True)


STANDARD_COLORS=[('gray', 'Grau', 'Grey', '#60656a'), ('yellow', 'Signalgelb', 'Signal yellow', '#FFD700'), ('blue', 'Blau', 'Blue', '#2876c8'), ('brown', 'Braun', 'Brown', '#795035'), ('red', 'Rot', 'Red', '#bc4141'), ('taupe', 'Taupe', 'Taupe', '#8b7668'), ('teal', 'Türkis', 'Teal', '#388d72'), ('green', 'Grün', 'Green', '#40894a'), ('olive', 'Olivgrün', 'Olive', '#76983e'), ('purple', 'Violett', 'Purple', '#8265a4')]


IMAGE_GROUPS = ('bin', 'container', 'three_d_bin', 'three_d_container')


def catalog_metadata(lang):
    """Only standard images have a fixed colour; special/custom images stay independent."""
    result = {}
    for shape in IMAGE_GROUPS:
        extension = 'png' if shape.startswith('three_d_') else 'svg'
        for key, de, en, color in STANDARD_COLORS:
            url = f'/abfuhrinfolokal_static/{shape}_{key}.{extension}'
            result[url] = {'group': shape, 'color': key, 'color_name': de if lang == 'de' else en, 'hex': color}
    return result


def standard_images(lang):
    """Complete type-major palette with stable local URLs."""
    labels = {'bin': ('Tonne', 'Bin'), 'container': ('Container', 'Container'),
              'three_d_bin': ('3D-Tonne', '3D bin'), 'three_d_container': ('3D-Container', '3D container')}
    idx = 0 if lang == 'de' else 1
    return {url: (labels[item['group']][idx] + ' – ' + item['color_name'], item['hex'])
            for url, item in catalog_metadata(lang).items()}
