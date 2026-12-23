from pathlib import Path
import shutil,xml.etree.ElementTree as E,random
from PIL import Image,ImageDraw
P=Path(r'C:\Users\Sirai\Desktop\pixel\PixelSceneWorkshop');A=P/'assets/campus/monastery_chapel';A.mkdir(exist_ok=True)
backup=P/'reports/new_maps_original_backup/New_hall.tmx'
if not backup.exists():shutil.copy2(P/'tiled/maps/New_hall.tmx',backup)
def save(im,n):im.save(A/(n+'.png'))
# leaded glass assembled as three individual lancets in a stone frame
im=Image.new('RGBA',(72,62));d=ImageDraw.Draw(im)
for k in range(3):
 x=3+k*22;d.polygon([(x,56),(x,15),(x+9,2),(x+18,15),(x+18,56)],fill='#323e3d');d.polygon([(x+3,53),(x+3,17),(x+9,7),(x+15,17),(x+15,53)],fill='#cfbf9f');d.polygon([(x+5,51),(x+5,18),(x+9,11),(x+13,18),(x+13,51)],fill=['#679394','#68947b','#6d8f91'][k]);d.polygon([(x+9,21),(x+12,33),(x+9,45),(x+6,33)],fill=['#c78b77','#dab77a','#c78475'][k]);d.line((x+9,13,x+9,51),fill='#4e5b54');d.line((x+5,33,x+13,33),fill='#48554e')
d.rectangle((1,56,69,60),fill='#aa9b7d',outline='#3e4940');d.line((3,57,67,57),fill='#e4d8b7');save(im,'stained_window')
im=Image.new('RGBA',(84,31));d=ImageDraw.Draw(im);d.rectangle((2,3,81,14),fill='#855f49',outline='#343c38',width=2);d.line((5,5,78,5),fill='#b58a62');d.line((10,7,10,13),fill='#664b3e');d.line((42,7,42,13),fill='#664b3e');d.rectangle((5,15,78,21),fill='#bd936a',outline='#564a3c');d.rectangle((2,21,81,26),fill='#765541',outline='#343c38');d.rectangle((5,27,11,30),fill='#353d39');d.rectangle((72,27,78,30),fill='#353d39');save(im,'pew')
im=Image.new('RGBA',(94,38));d=ImageDraw.Draw(im);d.rectangle((4,18,89,33),fill='#89745f',outline='#454943',width=2);d.rectangle((0,8,93,19),fill='#e1d5b7',outline='#494e45',width=2);d.line((2,10,91,10),fill='#f1e5c9');d.rectangle((3,32,90,37),fill='#c9b99a',outline='#474c44');d.rectangle((39,12,55,32),fill='#e9dfc5',outline='#a49b84');d.rectangle((46,15,48,27),fill='#caa767');d.rectangle((43,19,51,21),fill='#caa767');d.rectangle((10,1,12,8),fill='#f4e0ad');d.rectangle((81,1,83,8),fill='#f4e0ad');save(im,'altar')
im=Image.new('RGBA',(30,40));d=ImageDraw.Draw(im);d.polygon([(1,7),(28,7),(25,15),(4,15)],fill='#bd8b5f',outline='#46423a');d.rectangle((5,15,24,35),fill='#8a6248',outline='#46423a');d.rectangle((3,35,27,39),fill='#b58a64',outline='#46423a');d.polygon([(4,4),(13,5),(15,7),(17,5),(26,4),(25,12),(17,12),(15,14),(13,12),(5,12)],fill='#eee0b9',outline='#7e664e');d.line((15,6,15,13),fill='#a78d6d');save(im,'lectern')
im=Image.new('RGBA',(24,70));d=ImageDraw.Draw(im);d.rectangle((5,9,18,59),fill='#dacbae',outline='#585a4d',width=2);d.line((9,11,9,57),fill='#eee0c1');d.rectangle((1,4,22,11),fill='#c3b69a',outline='#444b43',width=2);d.rectangle((3,59,20,65),fill='#c3b69a',outline='#444b43');d.rectangle((0,65,23,69),fill='#575a4d');save(im,'column')
im=Image.new('RGBA',(96,165),(128,77,68));d=ImageDraw.Draw(im);d.rectangle((0,0,95,164),outline='#684e44',width=2);d.line((3,0,3,164),fill='#c29b6f',width=2);d.line((92,0,92,164),fill='#c29b6f',width=2);rng=random.Random(4)
for _ in range(800):
 x=rng.randrange(7,89);y=rng.randrange(1,164);d.point((x,y),fill=rng.choice(['#89544b','#855047','#92584c']))
save(im,'runner')
names=['stained_window','pew','altar','lectern','column','runner'];ts=E.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_chapel','tilewidth':'96','tileheight':'165','tilecount':str(len(names)),'columns':'0','objectalignment':'bottomleft'})
for i,n in enumerate(names):
 w,h=Image.open(A/(n+'.png')).size;t=E.SubElement(ts,'tile',{'id':str(i)});E.SubElement(t,'image',{'source':'../../assets/campus/monastery_chapel/'+n+'.png','width':str(w),'height':str(h)})
E.indent(ts,space=' ');E.ElementTree(ts).write(P/'tiled/tilesets/monastery_chapel.tsx',encoding='utf-8',xml_declaration=True)
t=E.parse(P/'tiled/maps/campus_dorm_960.tmx');r=t.getroot()
for p in r.find('properties'):
 if p.get('name')=='sceneId':p.set('value','New_hall')
 if p.get('name')=='sceneName':p.set('value','礼拜堂')
r.insert(list(r).index(r.find('layer')),E.Element('tileset',{'firstgid':'600','source':'../tilesets/monastery_chapel.tsx'}))
for l in r.findall('layer'):
 d=l.find('data');a=[x.strip() for x in d.text.split(',') if x.strip()];
 if l.get('name')=='Floor':a=['4' if x in ('488','489') else x for x in a]
 if l.get('name')=='GroundDecoration':a=['0']*len(a)
 d.text='\n'+','.join(a)+'\n'
for l in list(r):
 if l.tag=='objectgroup':r.remove(l)
id=1;fg=E.SubElement(r,'objectgroup',{'id':'4','name':'Furniture','draworder':'index'})
def sprite(n,g,x,y,w,h):
 global id
 E.SubElement(fg,'object',{'id':str(id),'name':n,'gid':str(g),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});id+=1
sprite('中殿地毯',605,192,258,96,165)
for x in (44,204,364):sprite('彩绘玻璃窗',600,x,63,72,62)
for x in (16,440):
 for y in (137,228):sprite('立柱',604,x,y,24,70)
sprite('祭坛',602,193,112,94,38);sprite('讲经台',603,313,118,30,40)
for y in (147,188,229):
 for x in (72,324):sprite('礼拜长椅',601,x,y,84,31)
sprite('花园出口',487,192,270,96,24)
def rectgroup(name,lid,items):
 global id
 g=E.SubElement(r,'objectgroup',{'id':str(lid),'name':name,'visible':'0'})
 for n,x,y,w,h,props in items:
  o=E.SubElement(g,'object',{'id':str(id),'name':n,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});id+=1
  if props:
   ps=E.SubElement(o,'properties')
   for k,v in props.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
rectgroup('Collision',5,[('祭坛',195,92,90,20,{}),('讲经台',316,104,25,14,{})]+[('长椅',x,y-19,84,19,{}) for y in (147,188,229) for x in (72,324)])
rectgroup('Entrance',6,[('中央花园',204,256,72,14,{'targetMap':'New_garden.tmx','targetEntrance':'礼拜堂'})]);rectgroup('SpawnPoint',7,[('来自中央花园',230,235,16,16,{'entranceId':'garden'})]);rectgroup('Interaction',8,[('礼拜祭坛',210,114,60,12,{'action':'pray','objectId':'chapel_altar'}),('经书',310,120,30,12,{'action':'inspect','objectId':'chapel_book'})])
r.set('nextlayerid','9');r.set('nextobjectid',str(id));E.indent(t,space=' ');t.write(P/'tiled/maps/New_hall.tmx',encoding='utf-8',xml_declaration=True)
