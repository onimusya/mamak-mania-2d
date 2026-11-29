from pathlib import Path
import json
from PIL import Image
p=Path('progress/evidence/task-20261129-05/critic/synthetic3/characters')
im=Image.new('RGBA',(48,24),(0,0,0,0))
# frame 0 is 17 px high (row 5..21); frame 1 is 20 px high (row 2..21), both clean outlined silhouettes.
for off,top in ((0,5),(24,2)):
  for y in range(top,22):
    for x in range(3,21): im.putpixel((off+x,y),(43,27,23,255) if x in (3,20) or y in (top,21) else (242,182,94,255))
im.save(p/'critic_height_run.png')
meta={'frameWidth':24,'frameHeight':24,'frames':2,'fps':12,'loop':True,'anchor':{'x':12,'y':23},'squashFrames':[],'ground':True}
(p/'critic_height_run.json').write_text(json.dumps(meta))
