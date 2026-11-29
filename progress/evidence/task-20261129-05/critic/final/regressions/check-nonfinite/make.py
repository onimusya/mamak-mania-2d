import shutil
from pathlib import Path
p = Path(__file__).resolve().parent
source = p.parents[1] / 'synthetic' / 'characters' / 'critic_good_run.png'
shutil.copy2(source, p / 'item_nonfinite.png')
(p / 'item_nonfinite.json').write_text('{"frameWidth":24,"frameHeight":24,"frames":2,"fps":NaN,"loop":true,"anchor":{"x":12,"y":20},"squashFrames":[]}\n', encoding='utf-8', newline='\n')
