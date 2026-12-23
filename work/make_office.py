from pathlib import Path
import shutil, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
P=Path(r'C:\Users\Sirai\Desktop\pixel\PixelSceneWorkshop')
backup=P/'reports/new_maps_original_backup/New_office.tmx'
if not backup.exists(): shutil.copy2(P/'tiled/maps/New_office.tmx',backup)
asset=P/'assets/campus/monastery_office_carpet.png'
im=Image.new('RGBA',(192,80),(129,78,68,255)); d=ImageDraw.Draw(im)
d.rectangle((0,0,191,79),outline=(86,60,57),width=2); d.rectangle((3,2,188,77),outline=(180,130,92),width=2); d.line((7,2,7,77),fill=(102,62,59),width=2); d.line((184,2,184,77),fill=(102,62,59),width=2)
for y in range(5,77,5):
 for x in range(12+(y%3)*3,180,13):
  d.point((x,y),fill=(143,87,76));
im.save(asset)
tsx=ET.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_office','tilewidth':'192','tileheight':'80','tilecount':'1','columns':'0','objectalignment':'bottomleft'})
tile=ET.SubElement(tsx,'tile',{'id':'0'}); ET.SubElement(tile,'image',{'source':'../../assets/campus/monastery_office_carpet.png','width':'192','height':'80'}); ET.indent(tsx,space=' '); ET.ElementTree(tsx).write(P/'tiled/tilesets/monastery_office.tsx',encoding='utf-8',xml_declaration=True)
tree=ET.parse(P/'tiled/maps/campus_dorm_960.tmx'); root=tree.getroot()
for prop in root.find('properties'):
 if prop.get('name')=='sceneId': prop.set('value','New_office')
 if prop.get('name')=='sceneName': prop.set('value','办公室')
idx=list(root).index(root.find('layer')); root.insert(idx,ET.Element('tileset',{'firstgid':'600','source':'../tilesets/monastery_office.tsx'}))
for layer in list(root):
 if layer.tag=='objectgroup': root.remove(layer)
nextid=1
f=ET.SubElement(root,'objectgroup',{'id':'4','name':'Furniture','draworder':'index'})
def obj(layer,name,gid,x,y,w,h):
 global nextid
 ET.SubElement(layer,'object',{'id':str(nextid),'name':name,'gid':str(gid),'x':str(x),'y':str(y),'width':str(w),'height':str(h)});nextid+=1
obj(f,'中央地毯',600,144,218,192,80)
for x in (65,132,295,362): obj(f,'窗',463,x,41,49,32)
obj(f,'挂钟',459,229,35,23,23)
obj(f,'左书架',432,25,97,64,48);obj(f,'右书架',432,390,97,64,48)
obj(f,'办公桌',474,198,122,82,39);obj(f,'台灯',423,248,105,16,32)
obj(f,'地球仪',418,127,105,16,32);obj(f,'文件柜',433,350,139,64,80)
obj(f,'阅读桌',442,75,175,32,32);obj(f,'椅子',440,82,202,16,32)
obj(f,'长凳',439,342,222,32,32);obj(f,'盆栽',421,20,244,32,48)
obj(f,'出口',487,192,270,96,24)
def rectgroup(name,items,layerid):
 global nextid
 g=ET.SubElement(root,'objectgroup',{'id':str(layerid),'name':name})
 for nm,x,y,w,h,props in items:
  o=ET.SubElement(g,'object',{'id':str(nextid),'name':nm,'x':str(x),'y':str(y),'width':str(w),'height':str(h)});nextid+=1
  if props:
   ps=ET.SubElement(o,'properties')
   for k,v in props.items(): ET.SubElement(ps,'property',{'name':k,'value':str(v)})
rectgroup('Collision',[('办公桌',198,105,82,17,{}),('左书架',25,78,64,18,{}),('右书架',390,78,64,18,{}),('文件柜',350,119,64,20,{}),('阅读桌',75,160,32,15,{})],5)
rectgroup('Entrance',[('返回教学楼走廊',204,257,72,14,{'targetMap':'New_school_building.tmx','targetEntrance':'office'})],6)
rectgroup('SpawnPoint',[('来自教学楼走廊',224,238,16,16,{'entranceId':'corridor'})],7)
rectgroup('Interaction',[('办公桌',204,117,70,10,{'action':'inspect','objectId':'office_desk'}),('书架',28,94,55,10,{'action':'inspect','objectId':'office_books'})],8)
root.set('nextlayerid','9');root.set('nextobjectid',str(nextid));ET.indent(tree,space=' ');tree.write(P/'tiled/maps/New_office.tmx',encoding='utf-8',xml_declaration=True)
