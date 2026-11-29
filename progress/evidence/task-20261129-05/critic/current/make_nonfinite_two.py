from pathlib import Path
import json
from PIL import Image
p=Path('progress/evidence/task-20261129-05/critic/current/nonfinite-two')
p.mkdir(parents=True,exist_ok=True)
Image.new('RGBA',(48,24),(255,0,0,0)).save(p/'item_nonfinite_two.png')
(p/'item_nonfinite_two.json').write_text('{"frameWidth":24,"frameHeight":24,"frames":2,"fps":NaN,"loop":true,"anchor":{"x":12,"y":12},"squashFrames":[]}',encoding='utf-8')
