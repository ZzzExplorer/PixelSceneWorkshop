#!/usr/bin/env python3
"""Check monastery resource paths, reciprocal transitions, and collision reachability."""
from pathlib import Path, PureWindowsPath
from collections import deque
import math
import bisect
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / 'tiled/maps'
errors=[]
def props(o): return {p.get('name'):p.get('value') for p in o.findall('./properties/property')}
def objects(root,name):
 g=root.find("objectgroup[@name='%s']"%name)
 return list(g) if g is not None else []
def rect(o):return tuple(float(o.get(k,0)) for k in ('x','y','width','height'))
def overlap(a,b):return a[0]<b[0]+b[2] and a[0]+a[2]>b[0] and a[1]<b[1]+b[3] and a[1]+a[3]>b[1]
def distance(a,b):
 ax,ay,aw,ah=rect(a);bx,by,bw,bh=rect(b)
 return math.hypot(ax+aw/2-bx-bw/2, ay+ah/2-by-bh/2)
files=sorted(MAPS.glob('New*.tmx'));roots={f.name:ET.parse(f).getroot() for f in files}
checked=set()
for f in files:
 r=roots[f.name];W=int(r.get('width'))*int(r.get('tilewidth'));H=int(r.get('height'))*int(r.get('tileheight'))
 for ts in r.findall('tileset'):
  source=ts.get('source')
  if not source:continue
  if Path(source).is_absolute() or PureWindowsPath(source).is_absolute():errors.append(f'{f.name}: absolute tileset path {source}')
  path=(f.parent/source).resolve()
  if not path.exists(): errors.append(f'{f.name}: missing tileset {source}');continue
  if path not in checked:
   checked.add(path)
   for img in ET.parse(path).getroot().iter('image'):
    src=img.get('source')
    if src and (Path(src).is_absolute() or PureWindowsPath(src).is_absolute()):errors.append(f'{path.name}: absolute image path {src}')
    if src and not (path.parent/src).resolve().is_file():errors.append(f'{path.name}: missing image {src}')
 # Validate every used GID against its actual sheet size or collection tile IDs.
 tile_sets=[]
 for ts in r.findall('tileset'):
  source=ts.get('source')
  if not source:continue
  path=(f.parent/source).resolve()
  if not path.exists():continue
  definition=ET.parse(path).getroot()
  ids={int(tile.get('id')) for tile in definition.findall('tile')}
  tile_sets.append((int(ts.get('firstgid')),int(definition.get('tilecount','0')),ids,definition.find('image') is None))
 tile_sets.sort(key=lambda item:item[0]);starts=[item[0] for item in tile_sets]
 used=[]
 for layer in r.findall('layer'):
  data=layer.find('data')
  if data is not None and data.get('encoding')=='csv':used.extend(int(x.strip()) for x in (data.text or '').split(',') if x.strip())
 used.extend(int(obj.get('gid')) for obj in r.iter('object') if obj.get('gid'))
 for raw in set(used):
  gid=raw & 0x1fffffff
  if not gid:continue
  idx=bisect.bisect_right(starts,gid)-1
  if idx<0:errors.append(f'{f.name}: GID {gid} has no tileset');continue
  first,count,ids,collection=tile_sets[idx];local=gid-first
  if (collection and local not in ids) or (not collection and local>=count):errors.append(f'{f.name}: GID {gid} refers to a missing tile')
 for o in objects(r,'Entrance'):
  pr=props(o);dest=pr.get('targetMap');key=pr.get('targetEntrance');dr=roots.get(dest)
  if dr is None:errors.append(f'{f.name}: {o.get("name")} points to missing {dest}');continue
  if key not in [props(s).get('entranceId') for s in objects(dr,'SpawnPoint')]:errors.append(f'{f.name}: {dest} has no spawn {key}')
  if f.name not in [props(e).get('targetMap') for e in objects(dr,'Entrance')]:errors.append(f'{f.name}: {dest} has no return route')
  destination_spawns=[sp for sp in objects(dr,'SpawnPoint') if props(sp).get('entranceId')==key]
  reverse=[e for e in objects(dr,'Entrance') if props(e).get('targetMap')==f.name]
  matching=[(sp,e,back) for sp in destination_spawns for e in reverse for back in objects(r,'SpawnPoint') if props(back).get('entranceId')==props(e).get('targetEntrance') and distance(sp,e)<=64 and distance(back,o)<=64]
  if not matching:errors.append(f'{f.name}: {o.get("name")} has no matching nearby return portal and spawn in {dest}')
 spawn_keys=[props(sp).get('entranceId') for sp in objects(r,'SpawnPoint')]
 if None in spawn_keys or len(spawn_keys)!=len(set(spawn_keys)):errors.append(f'{f.name}: missing or duplicate spawn entranceId')
 ids=[o.get('id') for o in r.iter('object')]
 if len(ids)!=len(set(ids)):errors.append(f'{f.name}: duplicate object IDs')
 for layer in r.findall('layer'):
  data=layer.find('data')
  if data is not None and data.get('encoding')=='csv':
   values=[x for x in (data.text or '').split(',') if x.strip()]
   if len(values)!=int(layer.get('width'))*int(layer.get('height')):errors.append(f'{f.name}: invalid tile count in {layer.get("name")}')
 blockers=[rect(o) for o in objects(r,'Collision')];entrances=objects(r,'Entrance');interactions=objects(r,'Interaction')
 for s in objects(r,'SpawnPoint'):
  x,y,w,h=rect(s);x=round((x+w/2)/4)*4;y=round((y+h/2)/4)*4;start=(x,y);body=(x-6,y-6,12,12)
  if any(overlap(body,b) for b in blockers):errors.append(f'{f.name}: spawn {s.get("name")} intersects collision');continue
  if any(overlap(body,rect(e)) for e in entrances):errors.append(f'{f.name}: spawn {s.get("name")} overlaps an entrance')
  q=deque([start]);seen={start}
  while q:
   x,y=q.popleft()
   for dx,dy in ((0,4),(0,-4),(4,0),(-4,0)):
    xx=x+dx;yy=y+dy;b=(xx-6,yy-6,12,12)
    if xx<6 or yy<6 or xx>W-6 or yy>H-6 or (xx,yy) in seen or any(overlap(b,o) for o in blockers):continue
    seen.add((xx,yy));q.append((xx,yy))
  for e in entrances:
   if not any(overlap((x-6,y-6,12,12),rect(e)) for x,y in seen):errors.append(f'{f.name}: {s.get("name")} cannot reach {e.get("name")}')
  for interaction in interactions:
   if not any(overlap((x-25,y-25,50,50),rect(interaction)) for x,y in seen):errors.append(f'{f.name}: {s.get("name")} cannot reach interaction {interaction.get("name")}')
print(f'maps={len(files)} external_tilesets={len(checked)} errors={len(errors)}')
for error in errors:print('ERROR',error)
raise SystemExit(bool(errors))
