from pathlib import Path
import xml.etree.ElementTree as E,random,shutil
from PIL import Image,ImageDraw
P=Path(r'C:\Users\Sirai\Desktop\pixel\PixelSceneWorkshop'); A=P/'assets/campus/monastery_garden'; A.mkdir(exist_ok=True)
backup=P/'reports/new_maps_original_backup/New_garden.tmx'
if not backup.exists():shutil.copy2(P/'tiled/maps/New_garden.tmx',backup)
rng=random.Random(28)
def save(im,n):im.save(A/(n+'.png'))
# Native-resolution hand-drawn materials, each reusable independently.
im=Image.new('RGBA',(16,16),(116,139,98,255));d=ImageDraw.Draw(im)
for i in range(48):
 x=rng.randrange(16);y=rng.randrange(16);d.point((x,y),fill=rng.choice([(107,131,91),(122,146,105),(128,150,110),(110,134,96)]))
save(im,'grass')
im=Image.new('RGBA',(16,16),(178,173,144,255));d=ImageDraw.Draw(im);d.line((0,0,15,0),fill=(153,151,129));d.line((0,0,0,15),fill=(153,151,129));d.line((1,1,15,1),fill=(191,185,154))
for i in range(20):d.point((rng.randrange(2,15),rng.randrange(3,15)),fill=rng.choice([(164,162,138),(185,178,148),(197,189,156)]))
save(im,'paving')
# Tree: shaded trunk, layered crowns, small irregular highlights.
im=Image.new('RGBA',(64,69));d=ImageDraw.Draw(im);d.ellipse((8,59,58,67),fill=(69,91,67,115));d.polygon([(27,42),(38,42),(39,60),(36,63),(27,61)],fill='#8b6650',outline='#3a4a3d');d.line((30,44,30,57),fill='#ad8263');d.line((36,48,36,59),fill='#705643')
d.polygon([(4,32),(7,23),(13,18),(15,11),(24,8),(28,4),(39,5),(43,9),(50,10),(53,16),(58,20),(61,29),(59,36),(54,41),(46,43),(40,46),(26,45),(20,43),(11,41),(6,37)],fill='#405d49',outline='#354f42')
for box,c in [((8,19,29,35),'#4e7052'),((19,10,43,31),'#547858'),((37,16,56,34),'#4a6d50'),((13,28,36,40),'#507452'),((31,26,53,40),'#4b6e50')]:d.ellipse(box,fill=c)
for i in range(145):
 x=rng.randrange(9,56); y=rng.randrange(10,41)
 if im.getpixel((x,y))[3] and rng.random()<.55:d.line((x,y,x+rng.randrange(1,4),y),fill=rng.choice(['#5d805e','#638563','#48694e','#74936d']))
save(im,'tree')
# Pool rim and central two-tier fountain.
im=Image.new('RGBA',(80,56));d=ImageDraw.Draw(im);d.ellipse((3,28,77,53),fill='#354344');d.ellipse((2,25,77,49),fill='#766e5f',outline='#363e3b',width=2);d.ellipse((5,24,74,46),fill='#cec4a5');d.ellipse((9,27,70,43),fill='#609493',outline='#7faeaa');d.arc((14,29,65,42),0,170,fill='#c6d4b3',width=1);d.rectangle((37,14,43,37),fill='#baaf96',outline='#40514b');d.ellipse((23,10,57,22),fill='#464d48');d.ellipse((25,9,55,19),fill='#d0c7ab');d.ellipse((28,11,52,17),fill='#78aaa3');d.line((40,2,40,11),fill='#c4ded1');d.line((36,7,40,2,44,7),fill='#c4ded1');d.line((33,30,31,38),fill='#b2d1c2');d.line((54,29,56,36),fill='#b2d1c2')
save(im,'fountain')
# Oval flower bed.
im=Image.new('RGBA',(52,30));d=ImageDraw.Draw(im);d.ellipse((1,5,50,28),fill='#46534a');d.ellipse((1,3,50,25),fill='#d4c7a4',outline='#4a5145',width=2);d.ellipse((5,6,46,21),fill='#586f50')
for x,y,c in [(11,11,'#eecb9a'),(19,8,'#f1d0b3'),(30,15,'#ddaa89'),(39,10,'#e4d6a1'),(16,18,'#a4b87e'),(35,19,'#d3cba1')]:d.rectangle((x,y,x+2,y+1),fill=c)
save(im,'flowerbed')
# Arched doorway / threshold. Arch is built at native pixel resolution.
def gate(name,door):
 im=Image.new('RGBA',(54,44));d=ImageDraw.Draw(im);d.polygon([(0,43),(0,26),(5,26),(5,16),(12,8),(20,3),(34,3),(42,8),(49,16),(49,26),(53,26),(53,43)],fill='#38413e');d.polygon([(3,39),(3,28),(8,28),(8,17),(14,10),(21,6),(33,6),(40,10),(46,17),(46,28),(50,28),(50,39)],fill='#d5c8a6');d.polygon([(10,38),(10,19),(16,12),(22,9),(32,9),(38,12),(44,19),(44,38)],fill='#394844');d.polygon([(13,38),(13,21),(18,16),(23,13),(31,13),(36,16),(41,21),(41,38)],fill=door);d.line((27,14,27,38),fill='#303c38',width=2);d.line((14,27,40,27),fill='#9f8260',width=2);d.rectangle((3,39,50,42),fill='#ab9d7f',outline='#ece0ba');d.rectangle((22,4,32,9),fill='#d9b479',outline='#75664d');d.point((26,6),fill='#725b47')
 for y in (27,32,36):d.line((3,y,8,y),fill='#aa9f87');d.line((46,y,50,y),fill='#aa9f87')
 save(im,name)
for n,c in [('gate_teal','#476e68'),('gate_rust','#8f6554'),('gate_brown','#7e7055')]:gate(n,c)
# Garden bench, with legs and slatted timber.
im=Image.new('RGBA',(44,23));d=ImageDraw.Draw(im);d.rectangle((4,2,39,11),fill='#9a7253',outline='#343d36',width=2);d.line((6,5,37,5),fill='#c1996c');d.rectangle((6,12,37,16),fill='#b38960',outline='#343d36');d.rectangle((8,17,11,22),fill='#3a433a');d.rectangle((32,17,35,22),fill='#3a433a');save(im,'bench')
names=['grass','paving','tree','fountain','flowerbed','gate_teal','gate_rust','gate_brown','bench']
ts=E.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_garden','tilewidth':'80','tileheight':'69','tilecount':str(len(names)),'columns':'0','objectalignment':'bottomleft'})
for i,n in enumerate(names):
 w,h=Image.open(A/(n+'.png')).size;t=E.SubElement(ts,'tile',{'id':str(i)});E.SubElement(t,'image',{'source':'../../assets/campus/monastery_garden/'+n+'.png','width':str(w),'height':str(h)})
E.indent(ts,space=' ');E.ElementTree(ts).write(P/'tiled/tilesets/monastery_garden.tsx',encoding='utf-8',xml_declaration=True)
W,H=36,20;root=E.Element('map',{'version':'1.10','tiledversion':'1.10.2','orientation':'orthogonal','renderorder':'right-down','width':str(W),'height':str(H),'tilewidth':'16','tileheight':'16','infinite':'0','nextlayerid':'9','nextobjectid':'1'})
ps=E.SubElement(root,'properties');E.SubElement(ps,'property',{'name':'sceneId','value':'New_garden'});E.SubElement(ps,'property',{'name':'sceneName','value':'中央花园'})
E.SubElement(root,'tileset',{'firstgid':'1','source':'../tilesets/monastery_garden.tsx'})
def layer(name,vals,id):
 l=E.SubElement(root,'layer',{'id':str(id),'name':name,'width':str(W),'height':str(H)});e=E.SubElement(l,'data',{'encoding':'csv'});e.text='\n'+',\n'.join(','.join(map(str,vals[y*W:(y+1)*W])) for y in range(H))+'\n'
grass=[1]*(W*H);road=[0]*(W*H)
for y in range(H):
 for x in range(W):
  if (7<=y<=13 and 3<=x<=32) or (x in range(4,9) or x in range(16,20) or x in range(27,32)) and (y<=7 or y>=13):road[y*W+x]=2
layer('Ground',grass,1);layer('Road',road,2)
objs=E.SubElement(root,'objectgroup',{'id':'3','name':'Architecture','draworder':'index'}); veg=E.SubElement(root,'objectgroup',{'id':'4','name':'Vegetation','draworder':'index'}); deco=E.SubElement(root,'objectgroup',{'id':'5','name':'Decoration','draworder':'index'});oid=1
def sprite(group,name,gid,x,y,w,h):
 global oid
 E.SubElement(group,'object',{'id':str(oid),'name':name,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
# top gates and bottom gates: visual anchors; bottom placed at lower corners.
for x,g,n in [(73,6,'教学楼'),(249,7,'礼拜堂'),(425,8,'食堂'),(73,6,'宿舍走廊'),(249,8,'修道院正门'),(425,7,'大礼堂')]:
 y=52 if len(objs)<3 else 302
 sprite(objs,n,g,x,y,54,44)
sprite(deco,'喷泉',4,248,181,80,56);sprite(deco,'长椅',9,266,234,44,23)
for x,y in [(18,119),(136,111),(378,111),(490,119),(17,253),(136,266),(378,266),(490,253)]:sprite(veg,'乔木',3,x,y,64,69)
for x,y in [(122,86),(401,86),(126,174),(397,174),(164,238),(359,238)]:sprite(veg,'花坛',5,x,y,52,30)
# Non-rendered semantic layers.
def rectgroup(name,id,items):
 global oid
 g=E.SubElement(root,'objectgroup',{'id':str(id),'name':name,'visible':'0'})
 for n,x,y,w,h,props in items:
  o=E.SubElement(g,'object',{'id':str(oid),'name':n,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if props:
   ps=E.SubElement(o,'properties')
   for k,v in props.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
rectgroup('Collision',6,[('喷泉',255,151,66,29,{}),('长椅',268,219,40,15,{})]+[('树干',x+26,y-14,14,12,{}) for x,y in [(18,119),(136,111),(378,111),(490,119),(17,253),(136,266),(378,266),(490,253)]]+[('花坛',x+3,y-22,46,18,{}) for x,y in [(122,86),(401,86),(126,174),(397,174),(164,238),(359,238)]])
targets=[('教学楼','New_school_building.tmx','garden',90,42),('礼拜堂','New_hall.tmx','garden',266,42),('食堂','New_cafeteria.tmx','garden',442,42),('宿舍走廊','New_corridor.tmx','garden',90,280),('修道院正门','New_main_gate.tmx','garden',266,280),('大礼堂','New_grand_auditorium.tmx','garden',442,280)]
rectgroup('Entrance',7,[(name,x,y,20,12,{'targetMap':dest,'targetEntrance':target}) for name,dest,target,x,y in targets])
rectgroup('SpawnPoint',8,[(name,x,y+16 if y<100 else y-16,16,16,{'entranceId':name}) for name,dest,target,x,y in targets])
root.set('nextobjectid',str(oid));E.indent(root,space=' ');E.ElementTree(root).write(P/'tiled/maps/New_garden.tmx',encoding='utf-8',xml_declaration=True)
