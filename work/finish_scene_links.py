from pathlib import Path
import xml.etree.ElementTree as E
P=Path('.')
def group(r,name,lid,items,oid):
 gr=E.SubElement(r,'objectgroup',{'id':str(lid),'name':name,'visible':'0'})
 for n,x,y,w,h,props in items:
  o=E.SubElement(gr,'object',{'id':str(oid),'name':n,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if props:
   ps=E.SubElement(o,'properties')
   for k,v in props.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
 return oid
p=P/'tiled/maps/New_cafeteria.tmx';t=E.parse(p);r=t.getroot();oid=int(r.get('nextobjectid'))
coll=[('配餐台',86,92,274,26,{}),('备餐柜',40,69,65,14,{}),('餐具柜',374,67,32,16,{})]
coll += [('餐桌',x,y,97,18,{}) for x in (56,175,294) for y in (172,244)]
oid=group(r,'Collision',8,coll,oid);oid=group(r,'Entrance',9,[('中央花园',200,306,49,14,{'targetMap':'New_garden.tmx','targetEntrance':'食堂'})],oid);oid=group(r,'SpawnPoint',10,[('来自中央花园',216,282,16,16,{'entranceId':'garden'})],oid);oid=group(r,'Interaction',11,[('取餐台',120,119,205,12,{'action':'eat','objectId':'serving_counter'}),('餐桌',175,214,97,10,{'action':'eat','objectId':'dining_table'})],oid);r.set('nextlayerid','12');r.set('nextobjectid',str(oid));E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
# Rear garden: avoid overlap and provide blocking footprints without blocking routes.
p=P/'tiled/maps/New_rear_garden.tmx';t=E.parse(p);r=t.getroot();vg=r.find("objectgroup[@name='Vegetation']")
for o in vg:
 if o.get('name')=='花坛' and o.get('x')=='132':o.set('x','156')
 if o.get('name')=='花坛' and o.get('x')=='440':o.set('x','416')
oid=int(r.get('nextobjectid'));coll=[('喷泉',280,184,64,25,{})]
for o in vg:
 x=int(o.get('x'));y=int(o.get('y'))
 if o.get('name')=='乔木':coll.append(('树干',x+26,y-14,14,12,{}))
 if o.get('name')=='花坛':coll.append(('花坛',x+3,y-22,46,18,{}))
oid=group(r,'Collision',8,coll,oid);oid=group(r,'Interaction',9,[('喷泉',280,210,64,10,{'action':'inspect','objectId':'rear_fountain'})],oid);r.set('nextlayerid','10');r.set('nextobjectid',str(oid));E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
# Add the stage door as scenery with an inspect action; it is not a topology exit.
p=P/'tiled/maps/New_grand_auditorium.tmx';t=E.parse(p);r=t.getroot();r.insert(list(r).index(r.find('layer')),E.Element('tileset',{'firstgid':'700','source':'../tilesets/monastery_corridor.tsx'}));g=r.find("objectgroup[@name='Furniture']");oid=int(r.get('nextobjectid'));o=E.Element('object',{'id':str(oid),'name':'舞台后门','gid':'701','x':'220','y':'65','width':'40','height':'55'});oid+=1;g.insert(5,o);r.set('nextobjectid',str(oid));E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
# The named base files remain immediately usable and open room 1's connections.
for kind in ('classroom','dormitory'):
 src=P/f'tiled/maps/New_{kind}_01.tmx';dst=P/f'tiled/maps/New_{kind}.tmx';t=E.parse(src);r=t.getroot()
 for pr in r.find('properties'):
  if pr.get('name')=='sceneId':pr.set('value',f'New_{kind}')
 E.indent(t,space=' ');t.write(dst,encoding='utf-8',xml_declaration=True)
