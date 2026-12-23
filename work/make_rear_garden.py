from pathlib import Path
import xml.etree.ElementTree as E
P=Path('.');W=39;H=20;r=E.Element('map',{'version':'1.10','tiledversion':'1.10.2','orientation':'orthogonal','renderorder':'right-down','width':str(W),'height':str(H),'tilewidth':'16','tileheight':'16','infinite':'0','nextlayerid':'8','nextobjectid':'1'})
ps=E.SubElement(r,'properties');E.SubElement(ps,'property',{'name':'sceneId','value':'New_rear_garden'});E.SubElement(ps,'property',{'name':'sceneName','value':'后花园'})
E.SubElement(r,'tileset',{'firstgid':'1','source':'../tilesets/monastery_garden.tsx'});E.SubElement(r,'tileset',{'firstgid':'100','source':'../tilesets/monastery_corridor.tsx'})
def layer(n,id,a):
 l=E.SubElement(r,'layer',{'id':str(id),'name':n,'width':str(W),'height':str(H)});E.SubElement(l,'data',{'encoding':'csv'}).text='\n'+',\n'.join(','.join(str(x) for x in a[y*W:(y+1)*W]) for y in range(H))+'\n'
ground=[1]*(W*H);road=[0]*(W*H)
for y in range(H):
 for x in range(W):
  if (5<=y<=8 and 0<=x<W) or (x in range(16,23) and 8<=y<=16) or (13<=y<=16 and 5<=x<=33):road[y*W+x]=2
layer('Ground',1,ground);layer('Road',2,road)
arch=E.SubElement(r,'objectgroup',{'id':'3','name':'Architecture','draworder':'index'});veg=E.SubElement(r,'objectgroup',{'id':'4','name':'Vegetation','draworder':'index'});obj=E.SubElement(r,'objectgroup',{'id':'5','name':'Decoration','draworder':'index'});oid=1
def sprite(g,n,gid,x,y,w,h):
 global oid
 E.SubElement(g,'object',{'id':str(oid),'name':n,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
for i in range(10):sprite(arch,'宿舍'+str(i+1),101+i,16+60*i,76,40,55)
for x,y in [(16,173),(88,194),(472,194),(544,173),(64,303),(496,303)]:sprite(veg,'乔木',3,x,y,64,69)
for x,y in [(132,178),(440,178),(143,274),(428,274)]:sprite(veg,'花坛',5,x,y,52,30)
sprite(obj,'喷泉',4,272,214,80,56)
for x in (199,380):sprite(obj,'花园长椅',9,x,284,44,23)
def rectgroup(n,id,items):
 global oid
 g=E.SubElement(r,'objectgroup',{'id':str(id),'name':n,'visible':'0'})
 for name,x,y,w,h,pr in items:
  o=E.SubElement(g,'object',{'id':str(oid),'name':name,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if pr:
   ps=E.SubElement(o,'properties')
   for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
rectgroup('Entrance',6,[('宿舍'+str(i+1),25+60*i,62,22,12,{'targetMap':f'New_dormitory_{i+1:02}.tmx','targetEntrance':'garden'}) for i in range(10)])
rectgroup('SpawnPoint',7,[('来自宿舍'+str(i+1),28+60*i,85,16,16,{'entranceId':'宿舍'+str(i+1)}) for i in range(10)])
r.set('nextobjectid',str(oid));E.indent(r,space=' ');E.ElementTree(r).write(P/'tiled/maps/New_rear_garden.tmx',encoding='utf-8',xml_declaration=True)
