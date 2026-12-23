"""Export the editable monastery TMX maps into the project's preview format.

Tiled itself renders the visual layers. Semantic rectangles retain their Tiled
coordinates in `navigation`, and Interaction rectangles become clickable
hotspots. The source map and TSX files remain the editable master.
"""
from __future__ import annotations
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
from . import paths

SEMANTIC = ('Collision', 'Entrance', 'SpawnPoint', 'Interaction', 'Event')

def is_monastery_map(path: Path) -> bool:
    root = ET.parse(path).getroot()
    groups = {g.get('name') for g in root.findall('objectgroup')}
    scene_id = next((p.get('value', '') for p in root.findall('./properties/property') if p.get('name') == 'sceneId'), '')
    return scene_id.startswith('New_') and {'Entrance', 'SpawnPoint'} <= groups

def _props(node):
    return {p.get('name'): p.get('value', p.text or '') for p in node.findall('./properties/property')}

def _number(value):
    n = float(value or 0)
    return int(n) if n.is_integer() else n

def build_scene(map_path: Path, out_dir: Path) -> dict:
    # Import lazily to preserve the existing project exporter for other maps.
    from . import exportcore
    map_path, out_dir = Path(map_path), Path(out_dir)
    root = ET.parse(map_path).getroot()
    props = _props(root)
    tw, th = int(root.get('tilewidth')), int(root.get('tileheight'))
    tiles_w, tiles_h = int(root.get('width')), int(root.get('height'))
    width, height = tw * tiles_w, th * tiles_h
    out_dir.mkdir(parents=True, exist_ok=True)
    obj_dir = out_dir / 'objects'
    obj_dir.mkdir(exist_ok=True)
    executable = shutil.which('tmxrasterizer') or r'C:\Program Files\Tiled\tmxrasterizer.exe'
    result = subprocess.run([str(executable), str(map_path.resolve()), str((out_dir / 'background.png').resolve())], capture_output=True, text=True)
    if result.returncode != 0 or not (out_dir / 'background.png').is_file():
        raise RuntimeError('Tiled render failed: ' + (result.stderr or result.stdout))
    with Image.open(out_dir / 'background.png') as im:
        if im.size != (width, height):
            raise ValueError(f'Tiled render size {im.size} differs from map {(width, height)}')
    Image.new('RGBA', (width, height)).save(out_dir / 'foreground.png')
    navigation = {name: [] for name in SEMANTIC}
    for group in root.findall('objectgroup'):
        name = group.get('name')
        if name not in navigation:
            continue
        for obj in group.findall('object'):
            navigation[name].append({
                'id': int(obj.get('id', '0')), 'name': obj.get('name', ''),
                'x': _number(obj.get('x')), 'y': _number(obj.get('y')),
                'width': _number(obj.get('width')), 'height': _number(obj.get('height')),
                'properties': _props(obj),
            })
    hotspots = []
    for i, area in enumerate(navigation['Interaction']):
        x, y, w, h = (area[k] for k in ('x', 'y', 'width', 'height'))
        p = area['properties']
        hotspots.append({
            'objectId': p.get('objectId', f"interaction_{area['id']}"),
            'tiledObjectId': area['id'], 'name': area['name'], 'layer': 'Hotspots', 'layerIndex': 6,
            'assetId': None, 'type': 'Interactable', 'x': x, 'y': y, 'width': w, 'height': h,
            'tiledX': x, 'tiledY': y, 'pivot': {'x': 0, 'y': 0, 'mode': 'top-left', 'world': {'x': x, 'y': y}},
            'sortY': y, 'sortingOrder': 0, 'visible': True, 'scale': 1, 'rotation': 0,
            'flip': {'h': False, 'v': False, 'd': False}, 'interactable': True,
            'highlightType': 'none', 'interactionType': p.get('action', 'inspect'), 'hitTestType': 'rectangle',
            'eventId': p.get('eventId', ''), 'conditionId': '', 'repeatable': True, 'stateId': 'default',
            'image': None, 'hasAlpha': None, 'hitArea': {'type': 'rectangle', 'rect': {'x': x, 'y': y, 'width': w, 'height': h}},
            'footprint': None, 'custom': p, 'renderIndex': i,
        })
    scene = {
        'schemaVersion': 1, 'sceneId': props.get('sceneId', map_path.stem),
        'sceneName': props.get('sceneName', map_path.stem), 'generatedAt': exportcore._now(),
        'mapFile': paths.rel(map_path), 'tileSize': tw,
        'mapSize': {'tilesW': tiles_w, 'tilesH': tiles_h, 'pxW': width, 'pxH': height},
        'imageSize': {'width': width, 'height': height},
        'backgroundImage': 'background.png', 'foregroundImage': 'foreground.png', 'objectImageRoot': 'objects/',
        'coordinateSystem': {'origin': 'top-left', 'xAxis': 'right', 'yAxis': 'down', 'unit': 'px',
                             'semanticRectangles': 'Tiled rectangles use their top-left coordinates'},
        'layers': [{'name': x, 'type': 'object', 'purpose': x} for x in SEMANTIC],
        'layerStats': {}, 'objects': hotspots, 'navigation': navigation,
        'stats': {'objects': len(hotspots), 'interactable': len(hotspots), 'bakedForegroundObjects': 0, 'uniqueImages': 0},
    }
    import json
    (out_dir / 'scene.json').write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return scene
