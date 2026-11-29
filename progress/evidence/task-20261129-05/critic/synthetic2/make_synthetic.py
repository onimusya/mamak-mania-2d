from pathlib import Path
import json
from PIL import Image
root=Path('progress/evidence/task-20261129-05/critic/synthetic2')
ch=root/'characters'; it=root/'items'; ref=root/'reference'
meta={'frameWidth':24,'frameHeight':24,'frames':2,'fps':12,'loop':True,'anchor':{'x':12,'y':23},'squashFrames':[],'ground':True}
def base():
  im=Image.new('RGBA',(48,24),(0,0,0,0))
  for off in (0,24):
    for y in range(2,22):
      for x in range(3,21): im.putpixel((off+x,y),(43,27,23,255) if x in (3,20) or y in (2,21) else (242,182,94,255))
  return im
def save(folder,name,im,md):
  im.save(folder/(name+'.png')); (folder/(name+'.json')).write_text(json.dumps(md))
save(ch,'critic_good_run',base(),meta)
im=base(); im.putpixel((5,5),(43,27,23,128)); save(ch,'critic_alpha_run',im,meta)
im=base(); im.putpixel((5,5),(1,2,3,255)); save(ch,'critic_palette_run',im,meta)
md=dict(meta); md['frameWidth']=25; save(ch,'critic_size_run',base(),md)
im=Image.new('RGBA',(48,24),(0,0,0,0)); source=base(); im.paste(source.crop((0,0,24,24)),(0,0)); im.paste(source.crop((24,0,48,24)),(24,-1)); save(ch,'critic_baseline_run',im,meta)
im=base()
for y in range(0,2):
  for x in range(27,45): im.putpixel((x,y),(43,27,23,255) if x in (27,44) else (242,182,94,255))
save(ch,'critic_height_run',im,meta)
im=base(); im.putpixel((0,12),(43,27,23,255)); save(ch,'critic_stray_run',im,meta)
# item count: 17 palette colours in interior, ink outline remains valid.
colors=[(20,26,51),(34,43,82),(58,63,115),(91,74,134),(255,246,216),(255,211,110),(255,170,76),(255,95,162),(95,227,255),(168,224,204),(124,196,175),(79,149,133),(255,241,214),(242,217,174),(217,180,127),(242,245,247),(197,206,214)]
im=Image.new('RGBA',(24,24),(0,0,0,0))
for y in range(2,22):
  for x in range(3,21): im.putpixel((x,y),(43,27,23,255) if x in (3,20) or y in (2,21) else (*colors[((y-3)*16+x-4)%17],255))
itemmeta={'frameWidth':24,'frameHeight':24,'frames':1,'fps':12,'loop':True,'anchor':{'x':12,'y':12},'squashFrames':[]}
save(it,'item_critic_colours',im,itemmeta)
im=Image.new('RGBA',(24,24),(0,0,0,0))
for y in range(2,22):
  for x in range(3,21): im.putpixel((x,y),(255,227,161,255) if x in (3,20) or y in (2,21) else (143,74,37,255))
save(it,'item_critic_outline',im,itemmeta)
Image.new('RGBA',(320,180),(43,27,23,255)).resize((640,360),Image.Resampling.NEAREST).save(ref/'R99-critic.desktop.png')
