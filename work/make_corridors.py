from pathlib import Path
from PIL import Image,ImageDraw
import xml.etree.ElementTree as E,random,shutil
P=Path(r'C:\Users\Sirai\Desktop\pixel\PixelSceneWorkshop'); A=P/'assets/campus/monastery_corridor';A.mkdir(exist_ok=True)
# red runner and ten individually labelled doors
im=Image.new('RGBA',(16,16),'#85534b');d=ImageDraw.Draw(im);rng=random.Random(102)
for _ in range(30):d.point((rng.randrange(16),rng.randrange(16)),fill=rng.choice(['#90594e','#794a45','#965d51']))
im.save(A/'runner.png')
patterns={'0':['111','101','101','101','111'],'1':['010','110','010','010','111'],'2':['111','001','111','100','111'],'3':['111','001','111','001','111'],'4':['101','101','111','001','001'],'5':['111','100','111','001','111'],'6':['111','100','111','101','111'],'7':['111','001','010','010','010'],'8':['111','101','111','101','111'],'9':['111','101','111','001','111']}
for n in range(1,12):
 im=Image.new('RGBA',(40,55));d=ImageDraw.Draw(im);d.polygon([(1,53),(1,20),(8,10),(16,5),(24,5),(32,10),(39,20),(39,53)],fill='#343f3b');d.polygon([(4,51),(4,21),(10,13),(17,9),(23,9),(30,13),(36,21),(36,51)],fill='#d5c8a8');d.polygon([(9,50),(9,22),(14,16),(18,13),(22,13),(27,16),(31,22),(31,50)],fill='#364844');d.polygon([(12,49),(12,23),(16,19),(19,17),(21,17),(24,19),(28,23),(28,49)],fill='#527870' if n%3 else '#8b6551');d.line((20,18,20,49),fill='#2e403c',width=2);d.rectangle((14,26,18,40),outline='#b6a183');d.rectangle((22,26,26,40),outline='#b6a183');d.point((18,43),fill='#e0bd79');d.point((22,43),fill='#e0bd79');d.rectangle((2,50,37,54),fill='#b7aa8c',outline='#484d43');d.rectangle((14,0,26,7),fill='#d5b77c',outline='#655d4b')
 label=str(n) if n<11 else '0';start=20-(len(label)*4-1)//2
 for i,ch in enumerate(label):
  for yy,row in enumerate(patterns[ch]):
   for xx,v in enumerate(row):
    if v=='1':d.point((start+i*4+xx,yy+1),fill='#595646')
 im.save(A/f'door_{n}.png')
# external image collection
names=['runner']+[f'door_{n}' for n in range(1,12)];ts=E.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_corridor','tilewidth':'40','tileheight':'55','tilecount':str(len(names)),'columns':'0','objectalignment':'bottomleft'})
for i,n in enumerate(names):
 w,h=Image.open(A/(n+'.png')).size;t=E.SubElement(ts,'tile',{'id':str(i)});E.SubElement(t,'image',{'source':'../../assets/campus/monastery_corridor/'+n+'.png','width':str(w),'height':str(h)})
E.indent(ts,space=' ');E.ElementTree(ts).write(P/'tiled/tilesets/monastery_corridor.tsx',encoding='utf-8',xml_declaration=True)
base=E.parse(P/'tiled/maps/campus_dorm_960.tmx').getroot();W,H=39,20
for filename,title,roomcount in [('New_school_building','教学楼走廊',6),('New_corridor','宿舍区走廊',10)]:
 backup=P/('reports/new_maps_original_backup/'+filename+'.tmx')
 if not backup.exists():shutil.copy2(P/('tiled/maps/'+filename+'.tmx'),backup)
 r=E.Element('map',{'version':'1.10','tiledversion':'1.10.2','orientation':'orthogonal','renderorder':'right-down','width':str(W),'height':str(H),'tilewidth':'16','tileheight':'16','infinite':'0','nextlayerid':'10','nextobjectid':'1'})
 props=E.SubElement(r,'properties');E.SubElement(props,'property',{'name':'sceneId','value':filename});E.SubElement(props,'property',{'name':'sceneName','value':title})
 for ts0 in base.findall('tileset'):r.append(E.fromstring(E.tostring(ts0)))
 E.SubElement(r,'tileset',{'firstgid':'600','source':'../tilesets/monastery_garden.tsx'});E.SubElement(r,'tileset',{'firstgid':'700','source':'../tilesets/monastery_corridor.tsx'})
 def layer(name,id,arr):
  l=E.SubElement(r,'layer',{'id':str(id),'name':name,'width':str(W),'height':str(H)});E.SubElement(l,'data',{'encoding':'csv'}).text='\n'+',\n'.join(','.join(str(x) for x in arr[y*W:(y+1)*W]) for y in range(H))+'\n'
 floor=[0]*(W*H);walls=[0]*(W*H);carpet=[0]*(W*H)
 for y in range(3,H):
  for x in range(W): floor[y*W+x]=601
 for x in range(0,W,3):walls[2*W+x]=486
 for y in range(3,H-1):walls[y*W]=483;walls[y*W+W-1]=484
 for x in range(W):
  if x not in range(17,23):walls[(H-1)*W+x]=485
 for y in range(9,13):
  for x in range(3,36):carpet[y*W+x]=700
 layer('Ground',1,floor);layer('Wall',2,walls);layer('GroundDetail',3,carpet)
 g=E.SubElement(r,'objectgroup',{'id':'4','name':'Architecture','draworder':'index'});oid=1
 def sprite(n,gid,x,y,w,h):
  global oid
  E.SubElement(g,'object',{'id':str(oid),'name':n,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
 xs=[16+60*i for i in range(10)] if roomcount==10 else [42+100*i for i in range(6)]
 for i,x in enumerate(xs): sprite(('宿舍' if roomcount==10 else ('教室' if i<5 else '办公室'))+(str(i+1) if i<roomcount and not(roomcount==6 and i==5) else ''),701+(i if i<10 else 10),x,88,40,55)
 sprite('中央花园出口',487,264,318,96,24)
 for x in (28,556):sprite('长椅',439,x,258,32,32)
 for x in (20,572):sprite('盆栽',421,x,302,32,48)
 def rectgroup(name,id,items):
  global oid
  gr=E.SubElement(r,'objectgroup',{'id':str(id),'name':name,'visible':'0'})
  for n,x,y,w,h,pr in items:
   o=E.SubElement(gr,'object',{'id':str(oid),'name':n,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
   if pr:
    ps=E.SubElement(o,'properties')
    for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
 coll=[('墙左',0,48,14,256,{}),('墙右',610,48,14,256,{})]+[('长椅',x,243,32,14,{}) for x in (28,556)]
 rectgroup('Collision',5,coll)
 ents=[];spawns=[]
 for i,x in enumerate(xs):
  if roomcount==10:n='宿舍'+str(i+1);dest=f'New_dormitory_{i+1:02}.tmx'
  elif i<5:n='教室'+str(i+1);dest=f'New_classroom_{i+1:02}.tmx'
  else:n='办公室';dest='New_office.tmx'
  ents.append((n,x+9,75,22,10,{'targetMap':dest,'targetEntrance':'corridor'}));spawns.append(('来自'+n,x+12,91,16,16,{'entranceId':'office' if n=='办公室' else n}))
 ents.append(('中央花园',276,305,72,12,{'targetMap':'New_garden.tmx','targetEntrance':'宿舍走廊' if roomcount==10 else '教学楼'}));spawns.append(('来自中央花园',304,279,16,16,{'entranceId':'garden'}))
 rectgroup('Entrance',6,ents);rectgroup('SpawnPoint',7,spawns)
 r.set('nextobjectid',str(oid));E.indent(r,space=' ');E.ElementTree(r).write(P/('tiled/maps/'+filename+'.tmx'),encoding='utf-8',xml_declaration=True)
