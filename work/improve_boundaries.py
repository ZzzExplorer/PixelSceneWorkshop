from pathlib import Path
import shutil,xml.etree.ElementTree as E
P=Path(r'C:\Users\Sirai\Desktop\pixel\PixelSceneWorkshop'); backup=Path(r'C:\Users\Sirai\Documents\Codex\2026-12-18\c-users-sirai-desktop-pixel-pixelsceneworkshop\work\collision_before');backup.mkdir(parents=True,exist_ok=True)
paths=[]
for patt in ('New_classroom*.tmx','New_dormitory*.tmx','New_cafeteria.tmx','New_office.tmx','New_hall.tmx','New_grand_auditorium.tmx','New_school_center.tmx','New_school_building.tmx','New_corridor.tmx'):paths.extend((P/'tiled/maps').glob(patt))
for p in paths:
 shutil.copy2(p,backup/p.name);t=E.parse(p);r=t.getroot();w=int(r.get('width'))*16;h=int(r.get('height'))*16;g=r.find("objectgroup[@name='Collision']");oid=int(r.get('nextobjectid'))
 # Previous side/top walls are replaced consistently; dorm's western rear-garden doorway is retained.
 if p.stem.startswith('New_dormitory'):
  boundaries=[('下墙左',0,h-16,192,16),('下墙右',288,h-16,w-288,16)]
 elif p.stem in ('New_corridor','New_school_building'):
  boundaries=[('上墙',0,0,w,32),('下墙左',0,h-16,264,16),('下墙右',360,h-16,w-360,16)]
 else:
  for o in list(g):
   if o.get('name') in ('左墙','右墙','后墙'):g.remove(o)
  left,right=(192,256) if p.stem.startswith('New_classroom') or p.stem=='New_cafeteria' else (192,288)
  boundaries=[('上墙',0,0,w,48),('左墙',0,48,12,h-64),('右墙',w-12,48,12,h-64),('下墙左',0,h-16,left,16),('下墙右',right,h-16,w-right,16)]
 if p.stem=='New_school_building':boundaries += [('走廊柱',x,89,24,15) for x in (104,204,304,404,504)]
 if p.stem=='New_hall':boundaries += [('礼拜堂柱',x,y,24,14) for x in (16,440) for y in (123,214)]
 if p.stem=='New_grand_auditorium':boundaries += [('长凳',358,229,32,15)]
 for n,x,y,ww,hh in boundaries:
  E.SubElement(g,'object',{'id':str(oid),'name':'边界-'+n,'x':str(x),'y':str(y),'width':str(ww),'height':str(hh)});oid+=1
 r.set('nextobjectid',str(oid));E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
print('updated maps',len(paths))
