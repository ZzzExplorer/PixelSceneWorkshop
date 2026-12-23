from pathlib import Path
from PIL import Image,ImageDraw
import xml.etree.ElementTree as E
P=Path('.');A=P/'assets/campus/monastery_corridor'; im=Image.new('RGBA',(16,48));d=ImageDraw.Draw(im);d.rectangle((0,0,15,3),fill='#444942');d.rectangle((0,4,15,7),fill='#c9bc9e');d.line((14,8,14,39),fill='#d7caab',width=2);d.line((11,8,11,39),fill='#6e6c5c',width=2);d.rectangle((0,40,15,43),fill='#c9bc9e');d.rectangle((0,44,15,47),fill='#444942');im.save(A/'side_exit.png')
p=P/'tiled/tilesets/monastery_corridor.tsx';t=E.parse(p);r=t.getroot();r.set('tilecount','16');tile=E.SubElement(r,'tile',{'id':'15'});E.SubElement(tile,'image',{'source':'../../assets/campus/monastery_corridor/side_exit.png','width':'16','height':'48'});E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
def rectgroup(root,name,lid,items,oid):
 g=E.SubElement(root,'objectgroup',{'id':str(lid),'name':name,'visible':'0'})
 for n,x,y,w,h,pr in items:
  o=E.SubElement(g,'object',{'id':str(oid),'name':n,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if pr:
   ps=E.SubElement(o,'properties')
   for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
 return oid
# Prepare classroom copies as separately addressable rooms.
base=E.parse(P/'tiled/maps/New_classroom.tmx')
for num in range(1,6):
 t=E.ElementTree(E.fromstring(E.tostring(base.getroot())));r=t.getroot()
 for pr in r.find('properties'):
  if pr.get('name')=='sceneId':pr.set('value',f'New_classroom_{num:02}')
  if pr.get('name')=='sceneName':pr.set('value',f'教室{num}')
 oid=int(r.get('nextobjectid')); collisions=[('左墙',0,32,12,246,{}),('右墙',436,32,12,246,{}),('后墙',0,0,448,32,{})]
 for y in (149,202,255):
  for x in (66,137,264,335):collisions.append(('课桌',x+3,y-24,40,14,{}))
 collisions.append(('讲台',184,67,80,17,{}))
 oid=rectgroup(r,'Collision',8,collisions,oid)
 oid=rectgroup(r,'Entrance',9,[('教学楼走廊',200,274,49,14,{'targetMap':'New_school_building.tmx','targetEntrance':f'教室{num}'})],oid)
 oid=rectgroup(r,'SpawnPoint',10,[('来自教学楼走廊',216,252,16,16,{'entranceId':'corridor'})],oid)
 oid=rectgroup(r,'Interaction',11,[('黑板',153,44,140,12,{'action':'study','objectId':'class_board'}),('讲台',192,85,62,10,{'action':'study','objectId':'teacher_desk'})],oid)
 r.set('nextobjectid',str(oid));r.set('nextlayerid','12');E.indent(t,space=' ');t.write(P/f'tiled/maps/New_classroom_{num:02}.tmx',encoding='utf-8',xml_declaration=True)
# Dorms open onto the residential corridor and, at the west side, the rear garden.
base=E.parse(P/'tiled/maps/New_dormitory.tmx');r0=base.getroot();r0.insert(list(r0).index(r0.find('layer')),E.Element('tileset',{'firstgid':'700','source':'../tilesets/monastery_corridor.tsx'}))
w=30;wall=r0.find("layer[@name='Walls']/data");data=[int(x.strip()) for x in wall.text.split(',') if x.strip()]
for y in (9,10,11):data[y*w]=0
wall.text='\n'+','.join(map(str,data))+'\n';f=r0.find("objectgroup[@name='Furniture']");oid=int(r0.get('nextobjectid'));E.SubElement(f,'object',{'id':str(oid),'name':'后花园侧门','gid':'715','x':'0','y':'188','width':'16','height':'48'});oid+=1;r0.set('nextobjectid',str(oid))
for num in range(1,11):
 t=E.ElementTree(E.fromstring(E.tostring(r0)));r=t.getroot()
 for pr in r.find('properties'):
  if pr.get('name')=='sceneId':pr.set('value',f'New_dormitory_{num:02}')
  if pr.get('name')=='sceneName':pr.set('value',f'宿舍{num}')
 oid=int(r.get('nextobjectid'));coll=[('左墙上',0,48,14,92,{}),('左墙下',0,188,14,68,{}),('右墙',466,48,14,208,{}),('后墙',0,0,480,45,{})]
 coll += [('床',x,108,48,20,{}) for x in (69,136,296,363)]
 coll += [('储物柜',x,116,46,16,{}) for x in (20,414)]
 coll += [('洗漱台',208,101,64,13,{})]
 coll += [('箱子',x,145,30,10,{}) for x in (76,143,303,370)]
 coll += [('书桌',x,191,58,18,{}) for x in (40,117,305,382)]
 oid=rectgroup(r,'Collision',8,coll,oid)
 oid=rectgroup(r,'Entrance',9,[('宿舍区走廊',204,256,72,14,{'targetMap':'New_corridor.tmx','targetEntrance':f'宿舍{num}'}),('后花园',0,151,14,22,{'targetMap':'New_rear_garden.tmx','targetEntrance':f'宿舍{num}'})],oid)
 oid=rectgroup(r,'SpawnPoint',10,[('来自宿舍区走廊',228,231,16,16,{'entranceId':'corridor'}),('来自后花园',19,153,16,16,{'entranceId':'garden'})],oid)
 oid=rectgroup(r,'Interaction',11,[('洗漱台',220,115,40,10,{'action':'inspect','objectId':'washstand'}),('书桌',45,210,48,10,{'action':'study','objectId':'dorm_desk'})],oid)
 r.set('nextobjectid',str(oid));r.set('nextlayerid','12');E.indent(t,space=' ');t.write(P/f'tiled/maps/New_dormitory_{num:02}.tmx',encoding='utf-8',xml_declaration=True)
