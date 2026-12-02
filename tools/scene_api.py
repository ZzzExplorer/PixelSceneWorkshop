#!/usr/bin/env python3
"""Structured, GUI-free scene API for scripts and future AI control.

Every command prints a JSON result on stdout, so an agent can chain them.

Examples
--------
  python tools/scene_api.py assets --category Furniture --text 桌
  python tools/scene_api.py create-room --id room_a --name 房间A --w 12 --h 10 \
        --floor floor_brick_red --wall wall_terracotta --out tiled/maps/room_a.tmx
  python tools/scene_api.py add-object --map tiled/maps/room_a.tmx \
        --asset fur_bed_wood_02 --tx 2 --ty 8 --props "{\"eventId\":\"ev_bed\"}"
  python tools/scene_api.py set-props --map tiled/maps/room_a.tmx --id obj_x \
        --props "{\"interactable\":false}"
  python tools/scene_api.py export --map tiled/maps/room_a.tmx
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import paths  # noqa: E402
from psp.api import SceneAPI  # noqa: E402


def out(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description="PixelSceneWorkshop scene API")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("assets", help="query the asset library")
    p.add_argument("--category")
    p.add_argument("--tags", default="")
    p.add_argument("--text")
    p.add_argument("--limit", type=int, default=30)

    p = sub.add_parser("asset", help="show one asset")
    p.add_argument("--id", required=True)

    p = sub.add_parser("create-room", help="create a room map with floor + walls")
    p.add_argument("--id", required=True)
    p.add_argument("--name", default=None)
    p.add_argument("--w", type=int, required=True, help="room width in tiles")
    p.add_argument("--h", type=int, required=True, help="room height in tiles")
    p.add_argument("--floor", default="floor_brick_red")
    p.add_argument("--wall", default="wall_terracotta")
    p.add_argument("--out", required=True)
    p.add_argument("--margin", type=int, default=2, help="extra tiles added around the room")

    p = sub.add_parser("add-object", help="place an asset by tile position")
    p.add_argument("--map", required=True)
    p.add_argument("--asset", required=True)
    p.add_argument("--tx", type=int, required=True)
    p.add_argument("--ty", type=int, required=True)
    p.add_argument("--layer", default="Furniture")
    p.add_argument("--align", default="center", choices=["center", "left"])
    p.add_argument("--props", default="{}")

    p = sub.add_parser("move-object")
    p.add_argument("--map", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--tx", type=int)
    p.add_argument("--ty", type=int)
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)

    p = sub.add_parser("remove-object")
    p.add_argument("--map", required=True)
    p.add_argument("--id", required=True)

    p = sub.add_parser("set-props")
    p.add_argument("--map", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--props", required=True)

    p = sub.add_parser("list")
    p.add_argument("--map", required=True)
    p.add_argument("--layer")

    p = sub.add_parser("validate")
    p.add_argument("--map", required=True)

    p = sub.add_parser("export")
    p.add_argument("--map", required=True)
    p.add_argument("--out")

    args = ap.parse_args()

    if args.cmd == "assets":
        tags = [t for t in args.tags.split(",") if t]
        res = SceneAPI.query_assets(category=args.category, tags=tags, text=args.text, limit=args.limit)
        out({"count": len(res), "assets": [
            {"assetId": a["assetId"], "name": a["name"], "category": a["category"],
             "tags": a["tags"], "width": a["width"], "height": a["height"],
             "footprint": a["footprint"], "path": a["path"]} for a in res]})
        return 0

    if args.cmd == "asset":
        a = SceneAPI.get_asset(args.id)
        out(a or {"error": f"asset {args.id} not found"})
        return 0 if a else 1

    if args.cmd == "create-room":
        margin = args.margin
        W = args.w + margin * 2
        H = args.h + margin * 2
        api = SceneAPI.create(args.id, args.name or args.id, W, H)
        x0, x1 = margin, margin + args.w - 1
        y0, y1 = margin, margin + args.h - 1
        api.fill_floor(x0, y0, x1, y1, args.floor)
        api.add_wall_band(0, 0, W - 1, args.wall)
        api.add_wall_column(0, 0, H - 1, args.wall)
        api.add_wall_column(W - 2, 0, H - 1, args.wall)
        p = api.save(Path(args.out))
        out({"map": str(p), "size": [W, H], "floor": args.floor, "wall": args.wall,
             "validate": api.validate()})
        return 0

    api = SceneAPI.load(Path(args.map))

    if args.cmd == "add-object":
        props = json.loads(args.props)
        o = api.place_object(args.asset, tx=args.tx, ty=args.ty, layer=args.layer,
                             align=args.align, props=props)
        api.save()
        out({"added": {"objectId": o["props"]["objectId"], "x": o["x"], "y": o["y"],
                       "width": o["width"], "height": o["height"]}, "validate": api.validate()})
        return 0

    if args.cmd == "move-object":
        o = api.move_object(args.id, tx=args.tx, ty=args.ty, x=args.x, y=args.y)
        api.save()
        out({"moved": {"objectId": args.id, "x": o["x"], "y": o["y"]}, "validate": api.validate()})
        return 0

    if args.cmd == "remove-object":
        ok = api.remove_object(args.id)
        api.save()
        out({"removed": ok, "objectId": args.id})
        return 0 if ok else 1

    if args.cmd == "set-props":
        props = json.loads(args.props)
        o = api.set_properties(args.id, props)
        api.save()
        out({"objectId": args.id, "props": o["props"]})
        return 0

    if args.cmd == "list":
        out({"objects": api.list_objects(layer=args.layer)})
        return 0

    if args.cmd == "validate":
        res = api.validate()
        out(res)
        return 0 if res["ok"] else 1

    if args.cmd == "export":
        scene = api.export(Path(args.out) if args.out else None)
        out({"sceneId": scene["sceneId"], "objects": len(scene["objects"]),
             "outDir": paths.rel(Path(args.out)) if args.out else paths.rel(paths.EXPORTS / scene["sceneId"])})
        return 0

    ap.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
