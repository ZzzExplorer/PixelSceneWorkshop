from pathlib import Path
from PIL import Image,ImageDraw
import random,xml.etree.ElementTree as E,shutil
P=Path('.');A=P/'assets/campus/monastery_auditorium';A.mkdir(exist_ok=True)
backup=P/'reports/new_maps_original_backup/New_grand_auditorium.tmx'
if not backup.exists():shutil.copy2(P/'tiled/maps/New_grand_auditorium.tmx',backup)
def save(im,n):im.save(A/(n+'.png'))
im=Image.new('RGBA',(282,146),'#779689');d=ImageDraw.Draw(im);d.rectangle((0,0,281,145),outline='#e2dab5',width=2);rng=random.Random(22)
for _ in range(600):
 x=rng.randrange(3,279);y=rng.randrange(3,143);d.point((x,y),fill=rng.choice(['#739183','#7d9b8b','#809c8c']))
save(im,'court')
im=Image.new('RGBA',(186,40));d=ImageDraw.Draw(im);d.rectangle((0,6,185,29),fill='#b78461',outline='#4c463f',width=2);d.line((3,13,182,13),fill='#996e53');d.line((4,21,181,21),fill='#a37457');d.rectangle((0,29,185,38),fill='#8e634b',outline='#4a403c',width=2);d.line((3,31,182,31),fill='#c2956e');
for x in (14,62,106,154):d.line((x,8,x,12),fill='#a37155')
save(im,'stage')
im=Image.new('RGBA',(34,45));d=ImageDraw.Draw(im);d.polygon([(1,1),(32,1),(30,37),(25,42),(18,44),(7,40),(3,38)],fill='#95645c',outline='#493e3b',width=2)
for x in (7,13,20,27):d.line((x,4,x-1,37),fill='#b07b6b');d.line((2,3,31,3),fill='#c3987e');save(im,'curtain')
im=Image.new('RGBA',(122,27));d=ImageDraw.Draw(im);d.rectangle((2,1,4,23),fill='#5c5e56',outline='#3a403d');d.rectangle((117,1,119,23),fill='#5c5e56',outline='#3a403d');d.rectangle((5,5,116,20),fill='#a2a88c',outline='#4a5049');
for x in range(9,116,7):d.line((x,6,x,19),fill='#dfd4a8')
for y in (8,13,18):d.line((6,y,115,y),fill='#dfd4a8')
d.rectangle((0,22,8,26),fill='#494b45');d.rectangle((113,22,121,26),fill='#494b45');save(im,'net')
im=Image.new('RGBA',(42,29));d=ImageDraw.Draw(im);d.rectangle((1,9,40,27),fill='#9b704e',outline='#3f423b',width=2);d.line((4,13,37,13),fill='#c09268');
for x in (5,17,29):d.ellipse((x,1,x+10,11),fill='#d8b773',outline='#625a45');d.arc((x+2,2,x+8,9),190,310,fill='#f0d7a1')
save(im,'balls')
im=Image.new('RGBA',(74,35));d=ImageDraw.Draw(im);d.rectangle((1,12,72,26),fill='#527a6d',outline='#3a4741',width=2);d.rectangle((4,15,69,19),fill='#73978a');d.rectangle((7,27,11,34),fill='#4b5d50');d.rectangle((62,27,66,34),fill='#4b5d50')
for x,c in [(12,'#8ca9aa'),(29,'#bd8e74'),(48,'#aab98a')]:
 d.rectangle((x+4,2,x+7,10),fill=c,outline='#555f57');d.polygon([(x+3,9),(x+8,9),(x+10,13),(x+1,13)],fill=c,outline='#555f57')
save(im,'trophy_table')
names=['court','stage','curtain','net','balls','trophy_table'];ts=E.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_auditorium','tilewidth':'282','tileheight':'146','tilecount':str(len(names)),'columns':'0','objectalignment':'bottomleft'})
for i,n in enumerate(names):
 w,h=Image.open(A/(n+'.png')).size;t=E.SubElement(ts,'tile',{'id':str(i)});E.SubElement(t,'image',{'source':'../../assets/campus/monastery_auditorium/'+n+'.png','width':str(w),'height':str(h)})
E.indent(ts,space=' ');E.ElementTree(ts).write(P/'tiled/tilesets/monastery_auditorium.tsx',encoding='utf-8',xml_declaration=True)
t=E.parse(P/'tiled/maps/campus_dorm_960.tmx');r=t.getroot()
for p in r.find('properties'):
 if p.get('name')=='sceneId':p.set('value','New_grand_auditorium')
 if p.get('name')=='sceneName':p.set('value','大礼堂')
r.insert(list(r).index(r.find('layer')),E.Element('tileset',{'firstgid':'600','source':'../tilesets/monastery_auditorium.tsx'}))
d=r.find("layer[@name='GroundDecoration']/data");vals=[x.strip() for x in d.text.split(',') if x.strip()];d.text='\n'+','.join(['0']*len(vals))+'\n'
for l in list(r):
 if l.tag=='objectgroup':r.remove(l)
g=E.SubElement(r,'objectgroup',{'id':'4','name':'Furniture','draworder':'index'});oid=1
def sprite(n,gid,x,y,w,h):
 global oid
 E.SubElement(g,'object',{'id':str(oid),'name':n,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
sprite('球场',600,31,249,282,146)
for x in (35,103,328,396):sprite('窗',463,x,41,49,32)
sprite('舞台',601,147,87,186,40);sprite('舞台左幕',602,148,70,34,45);sprite('舞台右幕',602,299,70,34,45)
sprite('球网',603,111,181,122,27);sprite('球筐',604,265,228,42,29);sprite('奖杯桌',605,365,145,74,35);sprite('书架',432,370,93,64,48)
sprite('长凳',439,358,244,32,32);sprite('盆栽',421,18,248,32,48);sprite('盆栽',421,431,248,32,48);sprite('中央花园出口',487,192,270,96,24)
def group(n,lid,items):
 global oid
 gr=E.SubElement(r,'objectgroup',{'id':str(lid),'name':n,'visible':'0'})
 for nm,x,y,w,h,pr in items:
  o=E.SubElement(gr,'object',{'id':str(oid),'name':nm,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if pr:
   ps=E.SubElement(o,'properties')
   for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
group('Collision',5,[('舞台',148,61,184,26,{}),('球网',111,170,122,11,{}),('球筐',266,215,40,13,{}),('奖杯桌',365,128,74,17,{}),('书架',370,75,64,18,{})]);group('Entrance',6,[('中央花园',204,256,72,14,{'targetMap':'New_garden.tmx','targetEntrance':'大礼堂'})]);group('SpawnPoint',7,[('来自中央花园',228,235,16,16,{'entranceId':'garden'})]);group('Interaction',8,[('球筐',266,230,40,10,{'action':'play','objectId':'sports_equipment'}),('奖杯',370,146,65,12,{'action':'inspect','objectId':'trophies'})])
r.set('nextobjectid',str(oid));r.set('nextlayerid','9');E.indent(t,space=' ');t.write(P/'tiled/maps/New_grand_auditorium.tmx',encoding='utf-8',xml_declaration=True)
