from pathlib import Path
from PIL import Image,ImageChops
import sys,xml.etree.ElementTree as E
sys.path.insert(0,str(Path('tools').resolve()))
import export_scene
bad=[];root=Path('reports/monastery_export_check/all')
for p in sorted(Path('tiled/maps').glob('New*.tmx')):
 out=root/p.stem;report=export_scene.export_one(p,out)
 if not report['validateOk']:bad.append((p.name,'validation',report['errors'][:2]))
 a=Image.open(out/'background.png').convert('RGBA');b=Image.open(Path('reports/new_maps_preview')/(p.stem+'.png')).convert('RGBA')
 if a.size!=b.size or ImageChops.difference(a,b).getbbox():bad.append((p.name,'render mismatch'))
 import json
 scene=json.loads((out/'scene.json').read_text(encoding='utf8'));m=E.parse(p).getroot()
 for name in ('Collision','Entrance','SpawnPoint','Interaction'):
  group=m.find("objectgroup[@name='%s']"%name);expected=len(group) if group is not None else 0
  if len(scene['navigation'][name])!=expected:bad.append((p.name,'navigation count',name))
print('new maps tested',len(list(Path('tiled/maps').glob('New*.tmx'))),'errors',len(bad));print(*bad[:10],sep='\n')
legacy=export_scene.export_one(Path('tiled/maps/example_house.tmx'),Path('reports/monastery_export_check/legacy'))
print('legacy',legacy['validateOk'],'objects',legacy['objects'],'errors',len(legacy['errors']))
raise SystemExit(bool(bad) or not legacy['validateOk'])
