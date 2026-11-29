from pathlib import Path
import json, subprocess, sys
from PIL import Image, ImageDraw
root=Path('progress/evidence/task-20261129-05/critic/current/own-synthetic')
INK=(43,27,23,255); FILL=(217,145,74,255); LIGHT=(255,241,214,255)
COLS=['#141A33','#222B52','#3A3F73','#5B4A86','#FFF6D8','#FFD36E','#FFAA4C','#FF5FA2','#5FE3FF','#A8E0CC','#7CC4AF','#4F9585','#FFF1D6','#F2D9AE','#D9B47F','#F2F5F7','#C5CED6','#8C99A6','#56616E','#D9914A','#A9622F','#6E3B1E','#F0605A','#C73C3F','#8A2433','#5FA2F0','#3A6FC7']
def base(top=3,bottom=20,edge=INK):
 a=Image.new('RGBA',(24,24),(0,0,0,0));d=ImageDraw.Draw(a);d.rectangle((4,top,19,bottom),fill=FILL,outline=edge);return a
def sheet(frames, stem='hero_run',meta=None):
 p=root/'characters';p.mkdir(exist_ok=True);im=Image.new('RGBA',(24*len(frames),24));
 for i,f in enumerate(frames):im.alpha_composite(f,(24*i,0))
 png=p/(stem+'.png');im.save(png)
 if meta is not None:(p/(stem+'.json')).write_text(json.dumps(meta),encoding='utf-8')
 return png
def meta(**k):
 d={'frameWidth':24,'frameHeight':24,'frames':2,'fps':10,'loop':True,'anchor':{'x':12,'y':23},'squashFrames':[]};d.update(k);return d
cases={}
cases[1]=sheet([base(),base()], 'case1',meta())
im=Image.open(cases[1]);im.putpixel((8,8),(217,145,74,128));im.save(cases[1])
cases[2]=sheet([base(),base()], 'case2',meta());im=Image.open(cases[2]);im.putpixel((8,8),(1,2,3,255));im.save(cases[2])
cases[3]=sheet([base(),base()], 'case3',meta(frameHeight=23))
cases[4]=sheet([base(),base(top=2,bottom=19)], 'case4',meta())
cases[5]=sheet([base(),base(top=0,bottom=20)], 'case5',meta())
f=base();f.putpixel((0,0),FILL);cases[6]=sheet([f,base()], 'case6',meta())
f=base()
for i,c in enumerate(COLS[:25]): f.putpixel((7+i%5,8+i//5),(*bytes.fromhex(c[1:]),255))
cases[7]=sheet([f,base()], 'case7',meta())
cases[8]=sheet([base(edge=LIGHT),base(edge=LIGHT)], 'case8',meta())
r=root/'reference';r.mkdir(exist_ok=True);small=Image.new('RGBA',(320,180));
for y in range(180):
 for x in range(320): small.putpixel((x,y), FILL if (x+y)%2 else INK)
cases[9]=r/'R99-own.desktop.png';small.resize((640,360),Image.Resampling.NEAREST).save(cases[9])
good=sheet([base(),base()],'own_good',meta())
results={}
for n,png in {**cases,'good':good}.items():
 out=root/f'{n}.json';r=subprocess.run([sys.executable,'scripts/assets/check.py',str(png),'--json',str(out)],capture_output=True,text=True,encoding='utf-8')
 dat=json.loads(out.read_text()); failed=[c['id'] for c in dat['sheets'][0]['checks'] if c['status']=='fail']
 results[str(n)]={'exit':r.returncode,'failed':failed,'stdout':r.stdout}
 if n=='good': assert r.returncode==0 and not failed,(n,results[str(n)])
 else: assert n in failed and r.returncode==1,(n,results[str(n)])
(root/'summary.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
print('independent synthetic inputs: good passed; checks 1-9 each rejected their corresponding bad input')
