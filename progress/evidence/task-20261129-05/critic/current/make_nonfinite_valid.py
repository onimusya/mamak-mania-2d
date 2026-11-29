from pathlib import Path
from PIL import Image,ImageDraw
p=Path('progress/evidence/task-20261129-05/critic/current/nonfinite-valid')
p.mkdir(parents=True,exist_ok=True)
im=Image.new('RGBA',(48,24),(0,0,0,0))
d=ImageDraw.Draw(im)
for x in (0,24):
 d.rectangle((x+6,4,x+17,15),fill='#D9914A',outline='#2B1B17')
im.save(p/'item_nonfinite_valid.png')
(p/'item_nonfinite_valid.json').write_text('{"frameWidth":24,"frameHeight":24,"frames":2,"fps":NaN,"loop":true,"anchor":{"x":12,"y":12},"squashFrames":[]}',encoding='utf-8')
