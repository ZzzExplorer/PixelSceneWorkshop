"""Scene export: tiles -> background.png / foreground.png, objects -> scene.json.

Coordinate contract (the single source of truth for the whole project)
----------------------------------------------------------------------
* Map/GID space: Tiled orthogonal, origin top-left, +x right, +y down, unit = px.
* A tile placed at cell (cx, cy) is drawn with its **bottom-left** corner at
  ((cx+1)*tileW, (cy+1)*tileH) - this is Tiled's default for tiles that are
  larger than the grid, and it is what makes a 48x32 floor patch and a 64x32
  wall segment line up with the 16px grid.
* An object stores Tiled's raw (x, y) = the **bottom-left corner of its sprite**
  (tileset objectalignment = "bottomleft"). The exported sprite rectangle is
  therefore (x, y - height, width, height) with a top-left origin.
* engine_pivot_value = the suggested anchor in sprite-local pixels
  (bottom-centre by default), and `pivot.world` converts it to map pixels.
* Y-up engines: y_up = imageHeight - (y + height) for a top-left rect,
  or y_up = imageHeight - y for the bottom-left Tiled value.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from . import assetsdb, imageutil, paths, tiledio

LAYER_SPEC = [
    ("Floor", "tile", "地板"),
    ("Walls", "tile", "墙壁"),
    ("GroundDecoration", "tile", "地毯等地面装饰"),
    ("Furniture", "object", "独立家具"),
    ("Items", "object", "信件、书籍等小型物品"),
    ("Foreground", "object", "前景遮挡物"),
    ("Hotspots", "object", "自定义交互区域"),
]

INTERACTABLE_KEYS = ["objectId", "displayName", "interactable", "highlightType", "interactionType",
                     "hitTestType", "eventId", "conditionId", "repeatable", "visible",
                     "sortingOrder", "stateId"]


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class TileImageCache:
    def __init__(self):
        self._imgs: dict[str, Image.Image] = {}

    def get(self, path: str) -> Image.Image:
        if path not in self._imgs:
            self._imgs[path] = imageutil.load_rgba(path)
        return self._imgs[path]


def render_tile_layer(tmap: tiledio.TiledMap, layer: tiledio.TileLayer, out: Image.Image,
                      cache: TileImageCache, large_tile_align: str = "bottom-left") -> dict:
    stats = {"drawn": 0, "missingTileset": 0, "missingImage": 0}
    tw, th = tmap.tilewidth, tmap.tileheight
    for cy in range(layer.height):
        for cx in range(layer.width):
            gid = layer.data[cy * layer.width + cx] if cy * layer.width + cx < len(layer.data) else 0
            if not gid:
                continue
            ts, tile_id, flips = tmap.resolve(gid)
            if ts is None:
                stats["missingTileset"] += 1
                continue
            img_path = ts.image
            sx = sy = 0
            sw, sh = ts.tile_size(tile_id)
            if ts.collection:
                entry = ts.tiles.get(tile_id, {})
                img_path = entry.get("image")
                sx = sy = 0
            else:
                sx, sy, sw, sh = ts.source_rect(tile_id)
            if not img_path or not Path(img_path).exists():
                stats["missingImage"] += 1
                continue
            src = cache.get(img_path)
            patch = src.crop((sx, sy, sx + sw, sy + sh))
            patch = imageutil.flip_tile(patch, flips["flipH"], flips["flipV"], flips["flipD"])
            # cell bottom-left anchor
            px = cx * tw
            py = (cy + 1) * th - sh if large_tile_align == "bottom-left" else cy * th
            imageutil.paste_clipped(out, patch, px, py)
            stats["drawn"] += 1
    return stats


def layout_storage(size: int) -> str:
    """Tiled default: tile data is stored with its bottom-left corner at the cell bottom-left."""
    return "bottom-left"


def _prop(props: dict, key: str, default=None):
    v = props.get(key, default)
    return default if v is None or v == "" else v


def _coerce_bool(v, default=True) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "on")
    return bool(v) if v is not None else default


def build_scene(tmap_path: Path, out_dir: Path, *, scene_id: str | None = None,
                scene_name: str | None = None, copy_objects: bool = True) -> dict:
    tmap = tiledio.read_map(Path(tmap_path))
    map_w = tmap.width * tmap.tilewidth
    map_h = tmap.height * tmap.tileheight
    px_w = int(tmap.properties.get("exportWidth", map_w))
    px_h = int(tmap.properties.get("exportHeight", map_h))
    if not (0 < px_w <= map_w and 0 < px_h <= map_h):
        raise ValueError(f"Export canvas {px_w}x{px_h} must fit inside the map {map_w}x{map_h}")

    index = assetsdb.AssetIndex.load()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    obj_dir = out_dir / "objects"
    if obj_dir.exists():
        shutil.rmtree(obj_dir)
    obj_dir.mkdir(parents=True, exist_ok=True)

    cache = TileImageCache()

    background = Image.new("RGBA", (px_w, px_h), (0, 0, 0, 0))
    foreground = Image.new("RGBA", (px_w, px_h), (0, 0, 0, 0))

    layer_stats = {}
    for lname in ("Floor", "Walls", "GroundDecoration"):
        layer = tmap.tile_layer(lname)
        if layer and layer.visible:
            layer_stats[lname] = render_tile_layer(tmap, layer, background, cache)

    def tile_image_for(obj: tiledio.MapObject):
        if not obj.gid:
            return None, None, None
        ts, tile_id, flips = tmap.resolve(obj.gid)
        if ts is None:
            return None, None, None
        entry = ts.tiles.get(tile_id, {})
        img_path = entry.get("image") if ts.collection else ts.image
        asset_id = entry.get("properties", {}).get("assetId")
        if not asset_id and ts.properties.get("assetId"):
            asset_id = ts.properties["assetId"]
        if ts.collection and not asset_id:
            asset_id = f"{ts.name}_{tile_id}"
        return img_path, asset_id, flips

    objects_out = []
    baked_foreground = 0
    copied: dict[str, str] = {}
    layer_order = {name: i for i, (name, _t, _d) in enumerate(LAYER_SPEC)}

    for olayer in tmap.object_layers:
        lidx = layer_order.get(olayer.name, 99)
        for obj in olayer.objects:
            img_path, asset_id, flips = tile_image_for(obj)
            is_foreground_layer = olayer.name == "Foreground"
            bake = is_foreground_layer and not _coerce_bool(obj.properties.get("dynamic"), default=False)
            if bake and img_path and Path(img_path).exists():
                src = cache.get(img_path)
                patch = imageutil.flip_tile(src, flips["flipH"], flips["flipV"], flips["flipD"]) if flips else src
                w = obj.width or patch.width
                h = obj.height or patch.height
                if obj.rotation:
                    patch = patch.rotate(-obj.rotation, expand=True, resample=Image.NEAREST)
                imageutil.paste_clipped(foreground, patch, round(obj.x), round(obj.y - h))
                baked_foreground += 1
                continue

            asset = index.get(asset_id) if asset_id else None
            width = obj.width or (asset["width"] if asset else 0)
            height = obj.height or (asset["height"] if asset else 0)
            image_rel = None
            if asset and copy_objects:
                image_rel = f"objects/{asset['assetId']}.png"
                if asset["assetId"] not in copied:
                    src_png = paths.ROOT / asset["path"]
                    if src_png.exists():
                        shutil.copy2(src_png, obj_dir / f"{asset['assetId']}.png")
                    copied[asset["assetId"]] = image_rel

            props = obj.properties or {}
            pivot = (asset or {}).get("pivot") or {"x": width // 2, "y": height, "mode": "bottom-center"}
            sort_y = obj.y
            entry = {
                "objectId": str(_prop(props, "objectId", f"obj_{obj.id}")),
                "tiledObjectId": obj.id,
                "name": str(_prop(props, "displayName", obj.name or (asset or {}).get("name", ""))),
                "layer": olayer.name,
                "layerIndex": lidx,
                "assetId": asset_id,
                "type": obj.type or "Interactable",
                "x": round(obj.x, 3),
                "y": round(obj.y - height, 3),      # top-left, canvas space
                "width": width,
                "height": height,
                "tiledX": round(obj.x, 3),          # bottom-left, as authored in Tiled
                "tiledY": round(obj.y, 3),
                "pivot": {"x": pivot.get("x", width // 2), "y": pivot.get("y", height),
                          "mode": pivot.get("mode", "bottom-center"),
                          "world": {"x": round(obj.x, 3), "y": round(obj.y - height, 3)}},
                "sortY": round(sort_y, 3),
                "sortingOrder": int(_prop(props, "sortingOrder", 0) or 0),
                "visible": _coerce_bool(props.get("visible", True)) and obj.visible,
                "scale": 1,
                "rotation": obj.rotation,
                "flip": {"h": bool(flips["flipH"]) if flips else False,
                         "v": bool(flips["flipV"]) if flips else False,
                         "d": bool(flips["flipD"]) if flips else False},
                "interactable": _coerce_bool(props.get("interactable", False), default=False),
                "highlightType": str(_prop(props, "highlightType", "none")),
                "interactionType": str(_prop(props, "interactionType", "investigate")),
                "hitTestType": str(_prop(props, "hitTestType", "alpha")),
                "eventId": str(_prop(props, "eventId", "")),
                "conditionId": str(_prop(props, "conditionId", "")),
                "repeatable": _coerce_bool(props.get("repeatable", True)),
                "stateId": str(_prop(props, "stateId", "default")),
                "image": image_rel,
                "hasAlpha": None,
                "hitArea": None,
                "footprint": (asset or {}).get("footprint"),
                "custom": {k: v for k, v in props.items() if k not in INTERACTABLE_KEYS},
            }
            if image_rel:
                p = out_dir / image_rel
                if p.exists():
                    im = imageutil.load_rgba(p)
                    a = im.getchannel("A")
                    entry["hasAlpha"] = a.getextrema()[0] < 255
                    entry["imageSize"] = {"width": im.width, "height": im.height}
            # optional interaction area: polygon / rect from the Tiled object shape
            if obj.shape in ("polygon", "polyline") and obj.points:
                entry["hitArea"] = {"type": "polygon",
                                    "points": [[round(obj.x + px, 2), round(obj.y + py, 2)]
                                               for px, py in obj.points]}
            elif obj.width and obj.height and not obj.gid:
                entry["hitArea"] = {"type": "rectangle",
                                    "rect": {"x": round(obj.x, 2), "y": round(obj.y - obj.height, 2),
                                             "width": obj.width, "height": obj.height}}
            objects_out.append(entry)

    objects_out.sort(key=lambda o: (o["layerIndex"], o["sortY"], o["sortingOrder"], o["tiledObjectId"]))
    for i, o in enumerate(objects_out):
        o["renderIndex"] = i

    imageutil.save_png(background, out_dir / "background.png")
    if baked_foreground:
        imageutil.save_png(foreground, out_dir / "foreground.png")
    else:
        imageutil.save_png(foreground, out_dir / "foreground.png")   # keep the path stable

    scene = {
        "schemaVersion": 1,
        "sceneId": scene_id or tmap.properties.get("sceneId") or Path(tmap_path).stem,
        "sceneName": scene_name or tmap.properties.get("sceneName") or Path(tmap_path).stem,
        "generatedAt": _now(),
        "mapFile": paths.rel(tmap_path),
        "tileSize": tmap.tilewidth,
        "mapSize": {"tilesW": tmap.width, "tilesH": tmap.height, "pxW": map_w, "pxH": map_h},
        "imageSize": {"width": px_w, "height": px_h},
        "backgroundImage": "background.png",
        "foregroundImage": "foreground.png",
        "objectImageRoot": "objects/",
        "coordinateSystem": {
            "origin": "top-left",
            "xAxis": "right",
            "yAxis": "down",
            "unit": "px",
            "tilePlacement": "tiles are drawn with their bottom-left corner at the cell's bottom-left",
            "objectX": "sprite left (top-left origin)",
            "objectY": "sprite top (top-left origin)",
            "tiledObjectX": "Tiled raw value = sprite bottom-left x",
            "tiledObjectY": "Tiled raw value = sprite bottom-left y",
            "pivot": "suggested anchor relative to the sprite, bottom-center by default",
            "toYUpEngine": "y_up = imageHeight - y - height ; for the raw Tiled value y_up = imageHeight - tiledY",
        },
        "layers": [{"name": n, "type": t, "purpose": d} for n, t, d in LAYER_SPEC],
        "layerStats": layer_stats,
        "objects": objects_out,
        "stats": {
            "objects": len(objects_out),
            "interactable": sum(1 for o in objects_out if o["interactable"]),
            "bakedForegroundObjects": baked_foreground,
            "uniqueImages": len(copied),
        },
    }
    (out_dir / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    return scene


def validate_scene(scene: dict, out_dir: Path) -> dict:
    """Structural checks on the exported scene (assets, bounds, overlaps, ids)."""
    problems: list[dict] = []
    warnings: list[dict] = []
    w = scene["imageSize"]["width"]
    h = scene["imageSize"]["height"]
    ids: dict[str, int] = {}
    for o in scene["objects"]:
        oid = o["objectId"]
        ids[oid] = ids.get(oid, 0) + 1
        if not o["image"] and not o["hitArea"]:
            problems.append({"level": "error", "objectId": oid,
                             "issue": "object has neither an image nor a hit area"})
        if o["image"]:
            p = out_dir / o["image"]
            if not p.exists():
                problems.append({"level": "error", "objectId": oid, "issue": f"missing image {o['image']}"})
            else:
                im = imageutil.load_rgba(p)
                if im.getchannel("A").getextrema()[0] == 255:
                    problems.append({"level": "error", "objectId": oid,
                                     "issue": "image has no transparent pixel, alpha hit-test will not work"})
        if o["x"] < 0 or o["y"] < 0 or o["x"] + o["width"] > w or o["y"] + o["height"] > h:
            warnings.append({"level": "warning", "objectId": oid,
                             "issue": f"object rect leaves the map: ({o['x']},{o['y']} {o['width']}x{o['height']})"})
        if not o.get("assetId") and o["image"] is None and o["layer"] != "Hotspots":
            warnings.append({"level": "warning", "objectId": oid, "issue": "no assetId"})
    for oid, n in ids.items():
        if n > 1:
            problems.append({"level": "error", "objectId": oid, "issue": f"duplicate objectId ({n}x)"})

    # footprint overlaps (furniture that occupies the same floor area)
    foot = [(o["objectId"], {"x": o["x"], "y": o["y"] + o["height"] - (o["footprint"] or {}).get("height", 16),
                             "width": (o["footprint"] or {}).get("width", o["width"]),
                             "height": (o["footprint"] or {}).get("height", 16)})
            for o in scene["objects"] if o["layer"] == "Furniture" and o.get("footprint")]
    for i in range(len(foot)):
        for j in range(i + 1, len(foot)):
            ov = tiledio.overlap_rects(foot[i][1], foot[j][1])
            if ov and ov["area"] > 0.45 * min(foot[i][1]["width"] * foot[i][1]["height"],
                                              foot[j][1]["width"] * foot[j][1]["height"]):
                warnings.append({"level": "warning", "objects": [foot[i][0], foot[j][0]],
                                 "issue": f"footprints overlap by {ov['area']}px2"})
    return {"sceneId": scene["sceneId"], "errors": problems, "warnings": warnings,
            "ok": not problems}
