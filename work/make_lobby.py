from pathlib import Path
import xml.etree.ElementTree as E,shutil
P=Path('.');backup=P/'reports/new_maps_original_backup/New_school_center.tmx'
if not backup.exists():shutil.copy2(P/'tiled/maps/New_school_center.tmx',backup)
t=E.parse(P/'tiled/maps/campus_dorm_960.tmx');r=t.getroot()
for p in r.find('properties'):
 if p.get('name')=='sceneId':p.set('value','New_school_center')
 if p.get('name')=='sceneName':p.set('value','教学楼入口大厅')
i=list(r).index(r.find('layer'));r.insert(i,E.Element('tileset',{'firstgid':'600','source':'../tilesets/monastery_garden.tsx'}));r.insert(i+1,E.Element('tileset',{'firstgid':'700','source':'../tilesets/monastery_chapel.tsx'}));r.insert(i+2,E.Element('tileset',{'firstgid':'800','source':'../tilesets/monastery_corridor.tsx'}))
for l in r.findall('layer'):
 d=l.find('data');a=[v.strip() for v in d.text.split(',') if v.strip()]
 if l.get('name')=='Floor':a=['601' if j//30>=3 else '0' for j in range(len(a))]
 if l.get('name')=='GroundDecoration':a=['0']*len(a)
 d.text='\n'+','.join(a)+'\n'
for l in list(r):
 if l.tag=='objectgroup':r.remove(l)
g=E.SubElement(r,'objectgroup',{'id':'4','name':'Furniture','draworder':'index'});oid=1
def sprite(n,gid,x,y,w,h):
 global oid
 E.SubElement(g,'object',{'id':str(oid),'name':n,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
sprite('中厅地毯',705,192,258,96,165)
for x in (50,118,313,381):sprite('窗',463,x,41,49,32)
sprite('挂钟',459,183,35,23,23);sprite('公告栏',458,326,87,37,27)
sprite('教学楼走廊门',801,220,86,40,55)
for x in (77,380):sprite('立柱',704,x,130,24,70)
for x in (33,407):sprite('长椅',439,x,204,32,32)
for x in (24,426):sprite('盆栽',421,x,125,32,48)
sprite('中央花园出口',487,192,270,96,24)
def group(n,lid,items):
 global oid
 gr=E.SubElement(r,'objectgroup',{'id':str(lid),'name':n,'visible':'0'})
 for nm,x,y,w,h,pr in items:
  o=E.SubElement(gr,'object',{'id':str(oid),'name':nm,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});oid+=1
  if pr:
   ps=E.SubElement(o,'properties')
   for k,v in pr.items():E.SubElement(ps,'property',{'name':k,'value':str(v)})
group('Collision',5,[('左柱',78,113,22,17,{}),('右柱',381,113,22,17,{}),('左长椅',33,189,32,15,{}),('右长椅',407,189,32,15,{})]);group('Entrance',6,[('教学楼走廊',228,76,24,10,{'targetMap':'New_school_building.tmx','targetEntrance':'lobby'}),('中央花园',204,256,72,14,{'targetMap':'New_garden.tmx','targetEntrance':'教学楼'})]);group('SpawnPoint',7,[('来自教学楼走廊',232,92,16,16,{'entranceId':'corridor'}),('来自中央花园',232,235,16,16,{'entranceId':'garden'})]);group('Interaction',8,[('公告栏',326,88,37,10,{'action':'inspect','objectId':'school_notice'})]);r.set('nextobjectid',str(oid));r.set('nextlayerid','9');E.indent(t,space=' ');t.write(P/'tiled/maps/New_school_center.tmx',encoding='utf-8',xml_declaration=True)
# Switch the garden route to the vestibule and link the vestibule to the corridor.
p=P/'tiled/maps/New_garden.tmx';t=E.parse(p);r=t.getroot();o=r.find("objectgroup[@name='Entrance']/object[@name='教学楼']")
for x in o.find('properties'):
 if x.get('name')=='targetMap':x.set('value','New_school_center.tmx')
E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
p=P/'tiled/maps/New_school_building.tmx';t=E.parse(p);r=t.getroot();o=r.find("objectgroup[@name='Entrance']/object[@name='中央花园']");o.set('name','教学楼入口大厅')
for x in o.find('properties'):
 if x.get('name')=='targetMap':x.set('value','New_school_center.tmx')
 if x.get('name')=='targetEntrance':x.set('value','corridor')
o=r.find("objectgroup[@name='SpawnPoint']/object[@name='来自中央花园']");o.set('name','来自入口大厅');o.find("properties/property[@name='entranceId']").set('value','lobby');E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
