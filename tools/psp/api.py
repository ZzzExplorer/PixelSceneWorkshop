"""Structured scene API - the interface an AI (or a script) is supposed to use.

Nothing in here touches the Tiled GUI, so the same calls can be driven from a
CLI, an HTTP endpoint or a future natural-language layer:

    from psp.api import SceneAPI
    api = SceneAPI.create("new_room", "新房间", 12, 10)
    api.fill_floor(0, 2, 11, 9, "floor_brick_red")
    api.add_wall_band(0, 0, 11, "wall_terracotta")
    api.place_object("fur_bed_wood_02", tx=2, ty=8)
    api.set_properties("obj_bed", {"eventId": "ev_bed_intro"})
    api.save("tiled/maps/new_room.tmx")
    api.export()
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import assetsdb, exportcore, imageutil, paths, tiledio

GRID = 16


# --------------------------------------------------------------- registries
@dataclass
class TilesetRegistry:
    order: list[tuple[str, int, int]] = field(default_factory=list)   # (name, firstgid, count)
    asset_tiles: dict[str, tuple[int, dict]] = field(default_factory=dict)  # assetId -> (tileIndex, asset)
    map_by_name: dict[str, dict] = field(default_factory=dict)

    @classmethod
    def load(cls) -> "TilesetRegistry":
        reg = cls()
        meta = json.loads((paths.TILED_TILESETS / "tileset_map.json").read_text(encoding="utf-8"))
        for name, info in meta["tilesets"].items():
            reg.order.append((name, info["firstgid"], info["tilecount"]))
            reg.map_by_name[name] = info
        coll = tiledio.read_tileset(paths.TILED_TILESETS / "interiors_objects.tsx", 0)
        index = assetsdb.AssetIndex.load()
        for tile_id, entry in coll.tiles.items():
            aid = entry.get("properties", {}).get("assetId")
            if aid:
                asset = index.get(aid)
                if asset:
                    reg.asset_tiles[aid] = (tile_id, asset)
        return reg

    def firstgid(self, name: str) -> int:
        return self.map_by_name[name]["firstgid"]

    def asset(self, asset_id: str) -> dict:
        if asset_id not in self.asset_tiles:
            raise KeyError(f"asset '{asset_id}' is not in the collection tileset "
                           f"(run tools/build_tilesets.py after adding it to the index)")
        return self.asset_tiles[asset_id][1]

    def object_gid(self, asset_id: str) -> int:
        tile_id, _a = self.asset_tiles[asset_id]
        return self.firstgid("interiors_objects.tsx") + tile_id

    def surface_gid(self, asset_id: str) -> tuple[int, int, int]:
        """gid for a Floor/Wall asset -> (gid, tileW, tileH)"""
        asset = assetsdb.AssetIndex.load().get(asset_id)
        if not asset:
            raise KeyError(f"unknown asset {asset_id}")
        ts = asset.get("tileset")
        tile_id = asset.get("tileId")
        if ts is None or tile_id is None:
            raise KeyError(f"asset {asset_id} is not a grid tile (category {asset['category']})")
        name = Path(ts).name
        gid = self.firstgid(name) + int(tile_id)
        return gid, asset["width"], asset["height"]


def _anchors(start: int, end: int, size: int) -> list[int]:
    """Anchor cells along Y for large tiles covering [start..end].

    A tile of `size` grid cells anchored at cell c covers rows c-size+1 .. c, so
    the first anchor is start+size-1. The last anchor is forced flush with `end`
    (overlap is harmless because the same gid is placed twice).
    """
    if end < start:
        return []
    out = []
    c = start + size - 1
    while c < end:
        out.append(c)
        c += size
    out.append(end)
    return out


def _anchors_h(start: int, end: int, size: int) -> list[int]:
    """Anchor cells along X. A tile anchored at c covers columns c .. c+size-1."""
    if end < start:
        return []
    out = []
    c = start
    while c + size - 1 < end:
        out.append(c)
        c += size
    out.append(max(start, end - size + 1))
    return out


_DEFAULT_PROPS = {    "objectId": "", "displayName": "", "interactable": True, "highlightType": "outline",
    "interactionType": "investigate", "hitTestType": "alpha", "eventId": "",
    "conditionId": "", "repeatable": True, "visible": True, "sortingOrder": 0,
    "stateId": "default",
}


class SceneAPI:
    """Editable scene backed by a TMX map + the asset index."""

    def __init__(self, width: int, height: int, *, scene_id: str, scene_name: str,
                 grid: int = GRID, registry: TilesetRegistry | None = None,
                 map_path: Path | None = None):
        self.width = width
        self.height = height
        self.scene_id = scene_id
        self.scene_name = scene_name
        self.grid = grid
        self.reg = registry or TilesetRegistry.load()
        self.map_path = map_path
        self.map_properties: dict[str, Any] = {}
        self.locked_tile_layers: set[str] = set()
        self.tiles = {name: [0] * (width * height) for name in
                      ("Floor", "Walls", "GroundDecoration")}
        self.objects: dict[str, list[dict]] = {name: [] for name in
                                               ("Furniture", "Items", "Foreground", "Hotspots")}
        self._next_object_id = 1

    # ------------------------------------------------------------- creation
    @classmethod
    def create(cls, scene_id: str, scene_name: str, width: int, height: int, **kw) -> "SceneAPI":
        return cls(width, height, scene_id=scene_id, scene_name=scene_name, **kw)

    @classmethod
    def load(cls, map_path: Path) -> "SceneAPI":
        tmap = tiledio.read_map(Path(map_path))
        api = cls(tmap.width, tmap.height,
                  scene_id=tmap.properties.get("sceneId", Path(map_path).stem),
                  scene_name=tmap.properties.get("sceneName", Path(map_path).stem),
                  map_path=Path(map_path))
        api.map_properties.update(tmap.properties)
        for lname in api.tiles:
            layer = tmap.tile_layer(lname)
            if layer:
                api.tiles[lname] = list(layer.data)
                if layer.locked:
                    api.locked_tile_layers.add(lname)
        for olayer in tmap.object_layers:
            if olayer.name not in api.objects:
                api.objects[olayer.name] = []
            for o in olayer.objects:
                api.objects[olayer.name].append(api._object_from_tiled(o))
                api._next_object_id = max(api._next_object_id, o.id + 1)
        api._rebuild_ids()
        return api

    def _object_from_tiled(self, o: tiledio.MapObject) -> dict:
        props = dict(o.properties)
        # resolve the tile back to an assetId through the registry
        gid = o.gid & tiledio.GID_MASK if o.gid else 0
        asset_id = None
        for aid in self.reg.asset_tiles:
            if self.reg.object_gid(aid) == gid:
                asset_id = aid
                break
        return {
            "tiledId": o.id, "name": o.name, "type": o.type, "x": o.x, "y": o.y,
            "width": o.width, "height": o.height, "gid": o.gid, "rotation": o.rotation,
            "visible": o.visible, "props": props, "assetId": asset_id,
            "shape": o.shape, "points": o.points,
        }

    def _rebuild_ids(self) -> None:
        for ids in self.objects.values():
            for o in ids:
                o.setdefault("objectId", o["props"].get("objectId") or f"obj_{o['tiledId']}")

    # ----------------------------------------------------------- coordinates
    def _cell(self, x: int, y: int) -> int:
        return y * self.width + x

    def _set_tile(self, layer: str, x: int, y: int, gid: int) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.tiles[layer][self._cell(x, y)] = gid

    # -------------------------------------------------------------- surfaces
    def fill_floor(self, x0: int, y0: int, x1: int, y1: int, asset_id: str = "floor_brick_red") -> int:
        """Fill an inclusive tile rectangle with 48x32 floor patches.

        A patch anchored at cell (cx, cy) is drawn with its bottom-left corner at
        that cell, so it covers rows cy-1..cy and columns cx..cx+2.
        """
        gid, tw, th = self.reg.surface_gid(asset_id)
        cols, rows = tw // self.grid, th // self.grid
        placed = 0
        for cy in _anchors(y0, y1, rows):
            for cx in _anchors_h(x0, x1, cols):
                self._set_tile("Floor", cx, cy, gid)
                placed += 1
        return placed
    def add_wall_band(self, x0: int, top_y: int, x1: int, asset_id: str = "wall_terracotta") -> int:
        """Horizontal wall band, 2 tiles tall, starting at tile (x0, top_y)."""
        gid, tw, th = self.reg.surface_gid(asset_id)
        cols, rows = tw // self.grid, th // self.grid
        anchor_y = top_y + rows - 1
        placed = 0
        for cx in _anchors_h(x0, x1, cols):
            self._set_tile("Walls", cx, anchor_y, gid)
            placed += 1
        return placed

    def add_wall_column(self, x0: int, y0: int, y1: int, asset_id: str = "wall_terracotta") -> int:
        """Vertical wall band, 2 tiles wide, from tile row y0 to y1 (uses the rotated tileset)."""
        gid, tw, th = self.reg.surface_gid(asset_id)
        gid = self.reg.firstgid("walls_vertical.tsx") + (gid - self.reg.firstgid("walls.tsx"))
        cols, rows = th // self.grid, tw // self.grid
        placed = 0
        for cy in _anchors(y0, y1, rows):
            self._set_tile("Walls", x0, cy, gid)
            placed += 1
        return placed

    def add_ground_tile(self, asset_id: str, tx: int, ty: int) -> None:
        """Ground decoration (rugs) - a collection tile on the GroundDecoration layer."""
        self._set_tile("GroundDecoration", tx, ty, self.reg.object_gid(asset_id))

    # --------------------------------------------------------------- objects
    def place_object(self, asset_id: str, *, tx: int, ty: int, layer: str = "Furniture",
                     align: str = "center", props: dict | None = None, name: str | None = None) -> dict:
        """Place a furniture/item sprite.

        ty is the tile row whose bottom edge the sprite stands on; align=center
        centres the sprite on tile column tx, align=left puts its left edge on tx.
        """
        asset = self.reg.asset(asset_id)
        w, h = asset["width"], asset["height"]
        x = tx * self.grid if align == "left" else tx * self.grid + self.grid // 2 - w // 2
        y = ty * self.grid
        return self.add_object(asset_id, x, y, layer=layer, props=props, name=name)

    def add_object(self, asset_id: str, x: float, y: float, *, layer: str = "Furniture",
                   props: dict | None = None, name: str | None = None) -> dict:
        asset = self.reg.asset(asset_id)
        if layer not in self.objects:
            raise KeyError(f"unknown object layer {layer}")
        merged = dict(_DEFAULT_PROPS)
        merged.update({k: v for k, v in asset.get("defaults", {}).items()})
        merged["displayName"] = name or asset["name"]
        merged["objectId"] = (props or {}).get("objectId") or f"obj_{asset_id}_{self._next_object_id:02d}"
        merged.update(props or {})
        obj = {
            "tiledId": self._next_object_id,
            "assetId": asset_id,
            "name": merged["displayName"],
            "type": "Interactable",
            "x": float(x),
            "y": float(y),
            "width": asset["width"],
            "height": asset["height"],
            "gid": self.reg.object_gid(asset_id),
            "rotation": 0,
            "visible": bool(merged["visible"]),
            "props": {k: v for k, v in merged.items()},
            "shape": "rect",
            "points": [],
        }
        self._next_object_id += 1
        self.objects[layer].append(obj)
        return obj

    def add_hotspot(self, x: float, y: float, w: float, h: float, *, props: dict | None = None,
                    name: str = "hotspot") -> dict:
        merged = dict(_DEFAULT_PROPS)
        merged.update(props or {})
        merged["objectId"] = merged.get("objectId") or f"hotspot_{self._next_object_id:02d}"
        obj = {"tiledId": self._next_object_id, "assetId": None, "name": name, "type": "Interactable",
               "x": float(x), "y": float(y), "width": float(w), "height": float(h), "gid": 0,
               "rotation": 0, "visible": True, "props": merged, "shape": "rect", "points": []}
        self._next_object_id += 1
        self.objects["Hotspots"].append(obj)
        return obj

    def find(self, object_id: str) -> dict:
        for layer, objs in self.objects.items():
            for o in objs:
                if o["props"].get("objectId") == object_id:
                    return o
        raise KeyError(f"object {object_id} not found")

    def move_object(self, object_id: str, x: float | None = None, y: float | None = None,
                    tx: int | None = None, ty: int | None = None) -> dict:
        o = self.find(object_id)
        if tx is not None:
            o["x"] = tx * self.grid
        if ty is not None:
            o["y"] = ty * self.grid
        if x is not None:
            o["x"] = float(x)
        if y is not None:
            o["y"] = float(y)
        return o

    def remove_object(self, object_id: str) -> bool:
        for layer, objs in self.objects.items():
            for i, o in enumerate(objs):
                if o["props"].get("objectId") == object_id:
                    objs.pop(i)
                    return True
        return False

    def set_properties(self, object_id: str, props: dict) -> dict:
        o = self.find(object_id)
        o["props"].update(props)
        if "displayName" in props:
            o["name"] = props["displayName"]
        if "visible" in props:
            o["visible"] = bool(props["visible"])
        return o

    def list_objects(self, layer: str | None = None, interactable_only: bool = False) -> list[dict]:
        out = []
        for lname, objs in self.objects.items():
            if layer and lname != layer:
                continue
            for o in objs:
                if interactable_only and not o["props"].get("interactable"):
                    continue
                out.append({"objectId": o["props"].get("objectId"), "assetId": o["assetId"],
                            "name": o["name"], "layer": lname, "x": o["x"], "y": o["y"],
                            "width": o["width"], "height": o["height"],
                            "interactable": o["props"].get("interactable"),
                            "interactionType": o["props"].get("interactionType"),
                            "eventId": o["props"].get("eventId")})
        return out

    # ------------------------------------------------------------------ save
    def save(self, path: Path | None = None) -> Path:
        path = Path(path or self.map_path)
        m = tiledio.MapWriter(self.width, self.height, tilewidth=self.grid, tileheight=self.grid,
                              properties={**self.map_properties, "sceneId": self.scene_id,
                                          "sceneName": self.scene_name, "grid": str(self.grid)})
        for name, firstgid, _count in self.reg.order:
            m.add_tileset(firstgid, f"../tilesets/{name}")
        for lname in ("Floor", "Walls", "GroundDecoration"):
            m.add_tile_layer(lname, self.tiles[lname], locked=lname in self.locked_tile_layers)
        for lname in ("Furniture", "Items", "Foreground", "Hotspots"):
            colors = {"Furniture": "#a0a0ff", "Items": "#ffff80", "Foreground": "#80ffb0",
                      "Hotspots": "#ff8080"}
            objs = []
            for o in self.objects.get(lname, []):
                entry = {"id": o["tiledId"], "name": o["name"], "type": o["type"],
                         "x": o["x"], "y": o["y"]}
                if o["width"]:
                    entry["width"] = o["width"]
                if o["height"]:
                    entry["height"] = o["height"]
                if o["gid"]:
                    entry["gid"] = o["gid"]
                if o["rotation"]:
                    entry["rotation"] = o["rotation"]
                if not o["visible"]:
                    entry["visible"] = False
                entry["properties"] = dict(o["props"])
                if o.get("shape") in ("polygon", "polyline") and o.get("points"):
                    entry["shape"] = o["shape"]
                    entry["points"] = o["points"]
                objs.append(entry)
            m.add_object_layer(lname, objs, color=colors[lname])
        path.parent.mkdir(parents=True, exist_ok=True)
        m.save(path)
        self.map_path = path
        return path

    def export(self, out_dir: Path | None = None) -> dict:
        if not self.map_path or not Path(self.map_path).exists():
            self.save()
        out_dir = Path(out_dir or (paths.EXPORTS / self.scene_id))
        scene = exportcore.build_scene(Path(self.map_path), out_dir,
                                       scene_id=self.scene_id, scene_name=self.scene_name)
        return scene

    # -------------------------------------------------------------- validate
    def validate(self) -> dict:
        problems, warnings = [], []
        known_gids = set()
        for name, firstgid, count in self.reg.order:
            known_gids |= set(range(firstgid, firstgid + count))
        for lname, data in self.tiles.items():
            bad = [g for g in data if g and (g & tiledio.GID_MASK) not in known_gids]
            if bad:
                problems.append({"layer": lname, "issue": f"{len(bad)} gid(s) do not resolve to a tileset"})
        ids = {}
        for lname, objs in self.objects.items():
            for o in objs:
                oid = o["props"].get("objectId")
                ids[oid] = ids.get(oid, 0) + 1
                if o["gid"] and (o["gid"] & tiledio.GID_MASK) not in known_gids:
                    problems.append({"objectId": oid, "issue": "gid does not resolve"})
                if o["assetId"] is None and lname != "Hotspots":
                    problems.append({"objectId": oid, "issue": "missing assetId"})
                if o["x"] < 0 or o["y"] - o["height"] < 0 or o["x"] + o["width"] > self.width * self.grid \
                        or o["y"] > self.height * self.grid:
                    warnings.append({"objectId": oid,
                                     "issue": f"outside the map: ({o['x']},{o['y']}) {o['width']}x{o['height']}"})
        for oid, n in ids.items():
            if n > 1:
                problems.append({"objectId": oid, "issue": f"duplicate objectId x{n}"})
        # footprint overlap between furniture
        items = [(o["props"].get("objectId"), o) for o in self.objects["Furniture"]]
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i][1], items[j][1]
                fa = (self.reg.asset(a["assetId"]).get("footprint") or {}) if a["assetId"] else {}
                fb = (self.reg.asset(b["assetId"]).get("footprint") or {}) if b["assetId"] else {}
                ra = {"x": a["x"], "y": a["y"] - fa.get("height", 16),
                      "width": fa.get("width", a["width"]), "height": fa.get("height", 16)}
                rb = {"x": b["x"], "y": b["y"] - fb.get("height", 16),
                      "width": fb.get("width", b["width"]), "height": fb.get("height", 16)}
                ov = tiledio.overlap_rects(ra, rb)
                if ov and ov["area"] > 0.4 * min(ra["width"] * ra["height"], rb["width"] * rb["height"]):
                    warnings.append({"objects": [items[i][0], items[j][0]],
                                     "issue": f"footprint overlap {ov['area']}px2"})
        return {"sceneId": self.scene_id, "ok": not problems, "errors": problems, "warnings": warnings}

    # ------------------------------------------------------------ asset query
    @staticmethod
    def query_assets(category: str | None = None, tags: list[str] | None = None,
                     text: str | None = None, limit: int = 50) -> list[dict]:
        return assetsdb.AssetIndex.load().query(category=category, tags=tags, text=text, limit=limit)

    @staticmethod
    def get_asset(asset_id: str) -> dict | None:
        return assetsdb.AssetIndex.load().get(asset_id)
