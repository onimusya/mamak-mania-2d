from pathlib import Path
import json
from PIL import Image
root = Path('progress/evidence/task-20261129-05/critic/synthetic')
# 24x24 RGBA opaque rectangle with dark palette outline and palette fill.
def good():
    im = Image.new('RGBA',(48,24),(0,0,0,0))
    for off in (0,24):
      for y in range(2,22):
       for x in range(3,21):
        im.putpixel((off+x,y),(43,27,23,255) if x in (3,20) or y in (2,21) else (242,182,94,255))
    return im
meta={'frameWidth':24,'frameHeight':24,'frames':2,'fps':12,'loop':True,'anchor':{'x':12,'y':23},'squashFrames':[],'ground':True}
def save(name,img,md=meta):
    img.save(root/(name+'.png'))
    (root/(name+'.json')).write_text(json.dumps(md))
# good character
save('critic_good_run',good())
# 1 alpha
im=good(); im.putpixel((5,5),(43,27,23,128)); save('critic_alpha_run',im)
# 2 palette
im=good(); im.putpixel((5,5),(1,2,3,255)); save('critic_palette_run',im)
# 3 meta mismatch
md=dict(meta); md['frameWidth']=25; save('critic_size_run',good(),md)
# 4 baseline alter 2nd frame upward
im=Image.new('RGBA',(48,24),(0,0,0,0)); a=good(); im.paste(a.crop((0,0,24,24)),(0,0)); im.paste(a.crop((24,0,48,24)),(24,-1)); save('critic_baseline_run',im)
# 5 height alter but same bottom 2nd frame
im=good();
for y in range(0,2):
 for x in range(27,45): im.putpixel((x,y),(43,27,23,255) if x in (27,44) else (242,182,94,255))
save('critic_height_run',im)
# 6 stray
im=good(); im.putpixel((0,12),(43,27,23,255)); save('critic_stray_run',im)
# 7 item palette-colour count count over 16, use 17 palette RGB colours in interior; one frame metadata
im=Image.new('RGBA',(24,24),(0,0,0,0)); colors=[(20,26,51),(34,43,82),(58,63,115),(91,74,134),(255,246,216),(255,211,110),(255,170,76),(255,95,162),(95,227,255),(168,224,204),(124,196,175),(79,149,133),(255,241,214),(242,217,174),(217,180,127),(242,245,247),(197,206,214)]
for y in range(2,22):
 for x in range(2,22): im.putpixel((x,y), (*colors[((y-2)*20+x-2) % len(colors)],255))
save('item_critic_colours',im,{'frameWidth':24,'frameHeight':24,'frames':1,'fps':12,'loop':True,'anchor':{'x':12,'y':12},'squashFrames':[]})
# 8 no outline: light edge with dark fill
im=Image.new('RGBA',(24,24),(0,0,0,0))
for y in range(2,22):
 for x in range(3,21): im.putpixel((x,y),(255,227,161,255) if x in (3,20) or y in (2,21) else (143,74,37,255))
save('item_critic_outline',im,{'frameWidth':24,'frameHeight':24,'frames':1,'fps':12,'loop':True,'anchor':{'x':12,'y':12},'squashFrames':[]})
# 9 reference: logical 640x360 assembled out of 2x blocks
small=Image.new('RGBA',(320,180),(43,27,23,255)); small.resize((640,360),Image.Resampling.NEAREST).save(root/'R99-critic.desktop.png')
