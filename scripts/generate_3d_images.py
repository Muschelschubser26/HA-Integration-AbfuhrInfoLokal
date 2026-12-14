"""Developer-only generator: derive consistent transparent 3D assets from the approved render.

Uses Pillow and NumPy only during asset generation, never in the integration runtime.
The two yellow originals provide consistent lighting and geometry; neutral fittings
and wheels are preserved when the standard palette is applied to the plastic.
"""
from pathlib import Path
import ast
from PIL import Image, ImageDraw, ImageColor
import numpy as np

R = Path(__file__).resolve().parents[1]
D = R / 'custom_components/abfuhrinfolokal'
W = D / 'www'

colors=ast.literal_eval(next(n.value for n in ast.parse((D/'images.py').read_text()).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='STANDARD_COLORS'))
src=Image.open(R/'assets/3d-render-reference.png').convert('RGB')
for shape,box,poly in [('bin',(45,225,240,510),[(11,44),(15,39),(13,31),(85,12),(112,15),(148,27),(158,34),(169,40),(182,47),(184,63),(166,71),(147,248),(144,254),(99,276),(88,279),(73,274),(48,257),(39,261),(28,258),(20,248),(17,232),(18,215),(24,206),(37,202),(27,65),(11,56)]),('container',(1100,225,1325,485),[(13,52),(19,34),(35,25),(153,14),(174,17),(193,26),(208,39),(217,49),(216,61),(207,67),(200,174),(190,181),(194,191),(192,205),(185,214),(174,216),(168,210),(165,201),(164,190),(107,206),(107,222),(103,236),(96,244),(85,245),(77,239),(74,227),(77,210),(52,197),(51,207),(45,216),(37,219),(30,214),(29,203),(32,187),(26,180),(20,81),(13,74)])]:
 im=src.crop(box); w,h=im.size; mask=Image.new('L',(w*4,h*4));ImageDraw.Draw(mask).polygon([(x*4,y*4) for x,y in poly],fill=255);mask=mask.resize(im.size,Image.Resampling.LANCZOS)
 arr=np.asarray(im).astype(float); r,g,b=arr.transpose(2,0,1); plastic=np.clip((np.minimum(r,g)-b-12)/45,0,1)[...,None]; # neutral wheels and fittings remain unchanged
 # Brightness of yellow plastic relative to the illuminated yellow reference; retain shading/highlights.
 intensity=np.clip((r*.55+g*.45)/235,0,1.15)[...,None]; highlight=np.clip((b-65)/170,0,0.65)[...,None]
 for key,de,en,hexcode in colors:
  target=np.array(ImageColor.getrgb(hexcode),dtype=float); shade=np.clip(target*intensity,0,255);shade=shade*(1-highlight)+255*highlight
  result=arr if key=='yellow' else arr*(1-plastic)+shade*plastic
  rgba=Image.fromarray(np.uint8(np.clip(result,0,255)),'RGB').convert('RGBA');rgba.putalpha(mask);rgba=rgba.crop(mask.getbbox());rgba.thumbnail((240,240),Image.Resampling.LANCZOS);canvas=Image.new('RGBA',(256,256));canvas.paste(rgba,((256-rgba.width)//2,(256-rgba.height)//2));canvas.save(W/f'three_d_{shape}_{key}.png',optimize=True)
