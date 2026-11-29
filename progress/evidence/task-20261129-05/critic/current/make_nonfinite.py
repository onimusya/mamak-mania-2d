from pathlib import Path
import json
from PIL import Image
p=Path('progress/evidence/task-20261129-05/critic/current/nonfinite')
p.mkdir(parents=True,exist_ok=True)
Image.new('RGBA',(24,24),(255,0,0,0)).save(p/'item_nonfinite.png')
# valid tiny opaque outlined block only uses palette; `NaN` Python decoder permits it despite strict JSON excluding it.
a={'frameWidth':24,'frameHeight':24,'frames':1,'fps':float('nan'),'loop':True,'anchor':{'x':12,'y':12},'squashFrames':[]}
(p/'item_nonfinite.json').write_text(json.dumps(a,allow_nan=True),encoding='utf-8')
