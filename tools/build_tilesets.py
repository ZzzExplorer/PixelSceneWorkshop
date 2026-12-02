#!/usr/bin/env python3
"""Build every Tiled artefact from the assets:

  assets/tilesets/walls_64x32.png            8 wall segments  (Based on Tileset Image)
  assets/tilesets/walls_vertical_32x64.png   same 8 walls, rotated 90 for partitions
  assets/tilesets/floors_48x32.png           9 floor patches  (Based on Tileset Image)
  tiled/tilesets/*.tsx                       external tilesets
  tiled/tilesets/interiors_objects.tsx       Collection of Images (one tile per sprite)
  tiled/project.tiled-project                custom classes / enums / tileset list
  tiled/templates/<asset>.tx                 object templates with Interactable defaults
  tiled/maps/template_room.tmx               empty room with the 7 standard layers
  tiled/tilesets/tileset_map.json            firstgid bookkeeping used by the map builder

Everything is derived from the source pack; the pack itself is never modified.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from psp import assetsdb, imageutil, paths, tiledio  # noqa: E402

# (assetId, display name, source x, source y) - measured on Room_Builder_free_16x16.png
WALLS = [
    ("wall_terracotta", "陶土红墙面", 0, 80),
    ("wall_cream", "奶油黄墙面", 0, 112),
    ("wall_mint", "薄荷绿墙面", 0, 144),
    ("wall_wood_light", "浅木墙板", 0, 176),
    ("wall_wood_brown", "棕木墙板", 0, 208),
    ("wall_wood_red", "红木墙板", 0, 240),
    ("wall_carpet_gray", "灰色布面墙", 0, 272),
    ("wall_carpet_olive", "橄榄布面墙", 0, 304),
]
FLOORS = [
    ("floor_brick_red", "红砖地面", 176, 80),
    ("floor_tile_cream", "奶油方砖地面", 176, 112),
    ("floor_tile_mint", "薄荷花砖地面", 176, 144),
    ("floor_stone_gray", "灰色石板地面", 176, 176),
    ("floor_herringbone", "人字拼木地板", 176, 208),
    ("floor_carpet_light", "浅灰地毯", 224, 80),
    ("floor_carpet_mid", "中灰地毯", 224, 112),
    ("floor_carpet_soft", "柔灰地毯", 224, 144),
    ("floor_carpet_stripe", "条纹地毯", 224, 176),
]

WALL_W, WALL_H = 64, 32
FLOOR_W, FLOOR_H = 48, 32
GRID = 16


def build_atlas(entries, src: Image.Image, src_w: int, src_h: int, out_w: int, out_h: int,
                cols: int, out: Path, rotate: bool = False) -> tuple[Path, int, int]:
    rows = (len(entries) + cols - 1) // cols
    atlas = Image.new("RGBA", (cols * out_w, rows * out_h), (0, 0, 0, 0))
    for i, (aid, _name, sx, sy) in enumerate(entries):
        patch = src.crop((sx, sy, sx + src_w, sy + src_h))
        if rotate:
            patch = patch.transpose(Image.ROTATE_270)   # lossless 90 degree rotation
        if patch.size != (out_w, out_h):
            raise SystemExit(f"[error] {aid}: expected {out_w}x{out_h}, got {patch.size}")
        cx, cy = (i % cols) * out_w, (i // cols) * out_h
        atlas.alpha_composite(patch, (cx, cy))
    imageutil.save_png(atlas, out)
    return out, cols, rows


def main() -> int:
    paths.ensure_dirs()
    index = assetsdb.AssetIndex.load()
    supplemental = paths.ASSETS / "campus" / "asset_index.json"
    if supplemental.is_file():
        for asset in assetsdb.AssetIndex.load(supplemental).all():
            index.upsert(asset)

    src_path = paths.source_root() / "Interiors_free/16x16/Room_Builder_free_16x16.png"
    src = imageutil.load_rgba(src_path)
    src_rel = "Interiors_free/16x16/Room_Builder_free_16x16.png"

    # ---------------------------------------------------------------- walls
    walls_png, wcols, wrows = build_atlas(WALLS, src, WALL_W, WALL_H, WALL_W, WALL_H, 1,
                                          paths.TILESETS / "walls_64x32.png")
    vwalls_png, vcols, vrows = build_atlas(WALLS, src, WALL_W, WALL_H, WALL_H, WALL_W, 1,
                                           paths.TILESETS / "walls_vertical_32x64.png", rotate=True)
    floors_png, fcols, frows = build_atlas(FLOORS, src, FLOOR_W, FLOOR_H, FLOOR_W, FLOOR_H, 3,
                                          paths.TILESETS / "floors_48x32.png")

    wall_tiles = [{"id": i, "type": "WallSegment",
                   "properties": [{"name": "assetId", "value": aid}, {"name": "style", "value": aid[5:]}]}
                  for i, (aid, _n, _x, _y) in enumerate(WALLS)]
    floor_tiles = [{"id": i, "type": "FloorPatch",
                    "properties": [{"name": "assetId", "value": aid}, {"name": "style", "value": aid[6:]}]}
                   for i, (aid, _n, _x, _y) in enumerate(FLOORS)]

    write_image_tsx(paths.TILED_TILESETS / "walls.tsx", "walls", walls_png, WALL_W, WALL_H,
                    wcols, len(WALLS), wall_tiles, "Wall segments (64x32), tile horizontally")
    write_image_tsx(paths.TILED_TILESETS / "walls_vertical.tsx", "walls_vertical", vwalls_png,
                    WALL_H, WALL_W, vcols, len(WALLS), wall_tiles,
                    "Same wall styles rotated 90 degrees, for vertical partitions")
    write_image_tsx(paths.TILED_TILESETS / "floors.tsx", "floors", floors_png, FLOOR_W, FLOOR_H,
                    fcols, len(FLOORS), floor_tiles, "Floor patches (48x32), tile in a grid")

    # ------------------------------------------------- raw 16px grid tileset
    rb_cols = src.width // GRID
    rb_rows = src.height // GRID
    rb_tiles = []
    for ty in range(rb_rows):
        for tx in range(rb_cols):
            tid = ty * rb_cols + tx
            patch = src.crop((tx * GRID, ty * GRID, tx * GRID + GRID, ty * GRID + GRID))
            cov = sum(1 for p in patch.getchannel("A").getdata() if p > 0) / (GRID * GRID)
            kind = "empty" if cov == 0 else ("solid" if cov > 0.999 else "partial")
            rb_tiles.append({"id": tid, "type": "RoomTile",
                             "properties": [{"name": "coverage", "type": "float", "value": round(cov, 3)},
                                            {"name": "kind", "value": kind}]})
    write_image_tsx(paths.TILED_TILESETS / "room_builder_16.tsx", "room_builder_16",
                    src_path, GRID, GRID, rb_cols, rb_cols * rb_rows, rb_tiles,
                    "Raw Room_Builder sheet on the native 16px grid")

    # -------------------------------------------------------- collection set
    curated = [a for a in index.all() if a.get("curated") and a["category"] in
               ("Furniture", "Decoration", "Item", "Door & Window")]
    curated.sort(key=lambda a: (a["category"], a["name"]))
    curated = stable_order(curated)
    coll_tiles = []
    tsx_dir = paths.TILED_TILESETS
    for i, a in enumerate(curated):
        img_abs = paths.ROOT / a["path"]
        rel = Path(_relpath(img_abs, tsx_dir)).as_posix()
        coll_tiles.append({
            "id": i, "image": rel, "width": a["width"], "height": a["height"],
            "type": "Interactable",
            "properties": [
                {"name": "assetId", "value": a["assetId"]},
                {"name": "category", "value": a["category"]},
                {"name": "tags", "value": ", ".join(a.get("tags", []))},
                {"name": "pivotX", "type": "int", "value": a["pivot"]["x"]},
                {"name": "pivotY", "type": "int", "value": a["pivot"]["y"]},
            ],
        })
    tiledio.write_collection_tileset(tsx_dir / "interiors_objects.tsx", name="interiors_objects",
                                    tiles=coll_tiles, grid=GRID,
                                    objectalignment="bottomleft",
                                    properties=[{"name": "role", "value": "independent-furniture"}])

    # ------------------------------------------------------------ firstgids
    tileset_order = ["floors.tsx", "walls.tsx", "walls_vertical.tsx", "room_builder_16.tsx",
                     "interiors_objects.tsx"]
    counts = {"floors.tsx": len(FLOORS), "walls.tsx": len(WALLS), "walls_vertical.tsx": len(WALLS),
              "room_builder_16.tsx": rb_cols * rb_rows, "interiors_objects.tsx": len(coll_tiles)}
    firstgid = 1
    tsmap = {}
    for name in tileset_order:
        tsmap[name] = {"firstgid": firstgid, "tilecount": counts[name], "source": f"../tilesets/{name}"}
        firstgid += counts[name]
    (paths.TILED_TILESETS / "tileset_map.json").write_text(
        json.dumps({"tilesets": tsmap, "grid": GRID}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # --------------------------------------------------------------- project
    tiledio.write_project(paths.TILED / "project.tiled-project",
                          tilesets=[f"tilesets/{n}" for n in tileset_order],
                          templates=["templates/" + p.name for p in []],
                          maps_folder="maps")

    # ------------------------------------------------------------- templates
    for t in list(paths.TEMPLATES.glob("*.tx")):
        t.unlink()
    for i, a in enumerate(curated):
        props = tiledio.default_interactable_props(
            object_id=a["assetId"], display_name=a["name"],
            interactable=a["category"] in ("Furniture", "Item", "Door & Window"),
            highlight="none" if a["category"] == "Decoration" else "outline",
            interaction="pickup" if a["category"] == "Item" else "investigate",
            event_id="", sorting=0, state_id="default")
        tiledio.write_object_template(
            paths.TEMPLATES / f"{a['assetId']}.tx", name=a["name"],
            tileset_source="../tilesets/interiors_objects.tsx", tile_id=i,
            width=a["width"], height=a["height"], properties=props)

    # ------------------------------------------------------- register in index
    for i, (aid, name, sx, sy) in enumerate(WALLS):
        index.upsert(assetsdb.make_asset(
            asset_id=aid, name=name, category="Wall", tags=["wall", "segment", "64x32", "curated"],
            path=paths.rel(walls_png), width=WALL_W, height=WALL_H,
            source_path=src_rel, source_rect={"x": sx, "y": sy, "width": WALL_W, "height": WALL_H},
            pivot={"x": 0, "y": WALL_H, "mode": "bottom-left"},
            footprint={"x": 0, "y": WALL_H - GRID, "width": WALL_W, "height": GRID, "tiles": [4, 1]},
            curated=True, extra={"tileset": "tiled/tilesets/walls.tsx", "tileId": i,
                                 "note": "wall band, 2 tiles tall"}))
    for i, (aid, name, sx, sy) in enumerate(FLOORS):
        index.upsert(assetsdb.make_asset(
            asset_id=aid, name=name, category="Floor", tags=["floor", "patch", "48x32", "curated"],
            path=paths.rel(floors_png), width=FLOOR_W, height=FLOOR_H,
            source_path=src_rel, source_rect={"x": sx, "y": sy, "width": FLOOR_W, "height": FLOOR_H},
            pivot={"x": 0, "y": 0, "mode": "top-left"},
            footprint={"x": 0, "y": 0, "width": FLOOR_W, "height": FLOOR_H, "tiles": [3, 2]},
            curated=True, extra={"tileset": "tiled/tilesets/floors.tsx", "tileId": i,
                                 "note": "floor patch, 3x2 tiles"}))
    index.save()

    # ------------------------------------------------------------- empty room
    build_template_room(tsmap)

    print(json.dumps({
        "walls": len(WALLS), "floors": len(FLOORS), "collectionTiles": len(coll_tiles),
        "firstgids": tsmap, "templates": len(curated),
    }, ensure_ascii=False, indent=2))
    return 0


def _relpath(target: Path, start: Path) -> str:
    import os
    return os.path.relpath(target, start).replace("\\", "/")


ORDER_FILE_NAME = "collection_order.json"


def stable_order(curated: list[dict]) -> list[dict]:
    """Keep collection tile ids stable across rebuilds.

    New assets are *appended* instead of being re-sorted, so adding furniture
    never shifts the gids of furniture that is already placed in a map.
    (Removing an asset still compacts the list - do that before building maps.)
    """
    order_file = paths.TILED_TILESETS / ORDER_FILE_NAME
    previous: list[str] = []
    if order_file.exists():
        try:
            previous = json.loads(order_file.read_text(encoding="utf-8")).get("order", [])
        except Exception:  # noqa: BLE001
            previous = []
    by_id = {a["assetId"]: a for a in curated}
    ordered = [by_id[a] for a in previous if a in by_id]
    known = {a["assetId"] for a in ordered}
    fresh = [a for a in curated if a["assetId"] not in known]
    ordered.extend(fresh)
    removed = [a for a in previous if a not in by_id]
    order_file.write_text(json.dumps(
        {"_comment": "tile id order of interiors_objects.tsx - append-only so map gids stay valid",
         "order": [a["assetId"] for a in ordered],
         "removedSinceLastBuild": removed},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if fresh:
        print(f"[order] appended {len(fresh)} new tile(s): {', '.join(a['assetId'] for a in fresh)}")
    if removed:
        print(f"[order] WARNING: removed asset(s) shifted the ids after them: {', '.join(removed)}")
    return ordered


def write_image_tsx(tsx: Path, name: str, image: Path, tw: int, th: int, cols: int,
                    count: int, tiles: list[dict], comment: str) -> None:
    tiledio.write_image_tileset(
        tsx, name=name, image=_relpath(image, tsx.parent), image_width=image_width(image),
        image_height=image_height(image), tilewidth=tw, tileheight=th, columns=cols,
        tilecount=count, tiles=[{"id": t["id"], "type": t["type"],
                                 "properties": [{"name": "note", "value": comment}] + t["properties"]}
                                for t in tiles],
        objectalignment="bottomleft", grid=(GRID, GRID))


def image_width(p: Path) -> int:
    return imageutil.load_rgba(p).width


def image_height(p: Path) -> int:
    return imageutil.load_rgba(p).height


def build_template_room(tsmap: dict) -> None:
    """A 12x10 empty room with the 7 standard layers - the starting point for new scenes."""
    from psp import tiledio as T
    w, h = 12, 10
    m = T.MapWriter(w, h, tilewidth=GRID, tileheight=GRID,
                     properties={"sceneId": "template_room", "sceneName": "空白房间模板",
                                 "grid": "16", "layerSpec": "Floor,Walls,GroundDecoration,Furniture,Items,Foreground,Hotspots"})
    for name in ("floors.tsx", "walls.tsx", "walls_vertical.tsx", "room_builder_16.tsx", "interiors_objects.tsx"):
        m.add_tileset(tsmap[name]["firstgid"], tsmap[name]["source"])
    floor_gid = tsmap["floors.tsx"]["firstgid"] + 0
    data = [0] * (w * h)
    for y in range(2, h):
        for x in range(0, w):
            data[y * w + x] = floor_gid
    m.add_tile_layer("Floor", data)
    wall_data = [0] * (w * h)
    wall_gid = tsmap["walls.tsx"]["firstgid"]
    for x in range(0, w, 4):
        wall_data[x] = wall_gid
    m.add_tile_layer("Walls", wall_data)
    m.add_tile_layer("GroundDecoration", [0] * (w * h))
    m.add_object_layer("Furniture", [], color="#a0a0ff")
    m.add_object_layer("Items", [], color="#ffff80")
    m.add_object_layer("Foreground", [], color="#80ffb0")
    m.add_object_layer("Hotspots", [], color="#ff8080")
    m.save(paths.MAPS / "template_room.tmx")


if __name__ == "__main__":
    raise SystemExit(main())
