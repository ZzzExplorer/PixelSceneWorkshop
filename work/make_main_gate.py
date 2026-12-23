from pathlib import Path
from PIL import Image,ImageDraw
import xml.etree.ElementTree as E
P=Path('.');A=P/'assets/campus/monastery_garden'
im=Image.new('RGBA',(176,72));d=ImageDraw.Draw(im)
# stone pillars and iron fence, open central gateway
for x in (0,45,112,157):
 d.rectangle((x,17,x+18,69),fill='#bfb59c',outline='#4b5249',width=2);d.rectangle((x-1,13,x+19,20),fill='#d6c9aa',outline='#4b5249',width=2);d.line((x+3,29,x+15,29),fill='#a09885');d.line((x+3,46,x+15,46),fill='#a09885');d.rectangle((x-2,65,x+20,71),fill='#998f7a',outline='#4b5249')
for left,right in ((19,44),(131,156)):
 d.line((left,32,right,32),fill='#3b4941',width=3);d.line((left,56,right,56),fill='#3b4941',width=3)
 for x in range(left+3,right,7):d.line((x,27,x,61),fill='#3b4941',width=2);d.point((x,25),fill='#c4af83')
d.line((63,24,88,5,113,24),fill='#414b42',width=5);d.line((65,24,88,8,111,24),fill='#d6c8a6',width=2);d.rectangle((81,7,95,12),fill='#c3aa7c');save=A/'entrance_fence.png';im.save(save)
ts=P/'tiled/tilesets/monastery_garden.tsx';t=E.parse(ts);r=t.getroot();r.set('tilecount','10');tile=E.SubElement(r,'tile',{'id':'9'});E.SubElement(tile,'image',{'source':'../../assets/campus/monastery_garden/entrance_fence.png','width':'176','height':'72'});E.indent(t,space=' ');t.write(ts,encoding='utf-8',xml_declaration=True)
# Front gate, a terminal area linked back to the central garden.
W,H=30,17;r=E.Element('map',{'version':'1.10','tiledversion':'1.10.2','orientation':'orthogonal','renderorder':'right-down','width':str(W),'height':str(H),'tilewidth':'16','tileheight':'16','infinite':'0','nextlayerid':'8','nextobjectid':'1'})
p=E.SubElement(r,'properties');E.SubElement(p,'property',{'name':'sceneId','value':'New_main_gate'});E.SubElement(p,'property',{'name':'sceneName','value':'修道院正门'});E.SubElement(r,'tileset',{'firstgid':'1','source':'../tilesets/monastery_garden.tsx'})
def layer(n,id,arr):
 l=E.SubElement(r,'layer',{'id':str(id),'name':n,'width':str(W),'height':str(H)});E.SubElement(l,'data',{'encoding':'csv'}).text='\n'+',\n'.join(','.join(str(x) for x in arr[y*W:(y+1)*W]) for y in range(H))+'\n'
layer('Ground',1,[1]*(W*H));road=[0]*(W*H)
for y in range(H):
 for x in range(W):
  if 11<=x<=18 or 7<=y<=10 and 4<=x<=25:road[y*W+x]=2
layer('Road',2,road)
g=E.SubElement(r,'objectgroup',{'id':'3','name':'Architecture'});oid=1
def spr(n,gid,x,y,w,h):
 global oid
 E.SubElement(g,'object',{'id':str(oid),'name':n,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
spr('修道院正门',10,152,147,176,72)
for x,y in [(34,106),(382,106),(25,260),(391,260)]:spr('乔木',3,x,y,64,69)
for x,y in [(107,216),(321,216)]:spr('花坛',5,x,y,52,30)
def group(n,lid,items):
 global oid
 gr=E.SubElement(r,'objectgroup',{'id':str(lid),'name':n,'visible':'0'})
 for nm,x,y,w,h,pr in items:
  o=E.SubElement(gr,'object',{'id':str(oid),'name':nm,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if pr:
   ps=E.SubElement(o,'properties')
   for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
group('Collision',4,[('左栅栏',152,113,65,25,{}),('右栅栏',264,113,64,25,{}),('花坛',110,194,46,18,{}),('花坛',324,194,46,18,{})]);group('Entrance',5,[('中央花园',208,0,64,12,{'targetMap':'New_garden.tmx','targetEntrance':'修道院正门'})]);group('SpawnPoint',6,[('来自中央花园',232,18,16,16,{'entranceId':'garden'})]);r.set('nextobjectid',str(oid));E.indent(r,space=' ');E.ElementTree(r).write(P/'tiled/maps/New_main_gate.tmx',encoding='utf-8',xml_declaration=True)
