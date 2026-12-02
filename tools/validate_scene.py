#!/usr/bin/env python3
"""Validate a Tiled map and/or an exported scene.

  python tools/validate_scene.py --map tiled/maps/example_house.tmx
  python tools/validate_scene.py --scene exports/example_house/scene.json
  python tools/validate_scene.py --map tiled/maps/example_house.tmx --fix-report
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import exportcore, paths, tiledio  # noqa: E402
from psp.api import SceneAPI  # noqa: E402


def validate_map(map_path: Path) -> dict:
    api = SceneAPI.load(map_path)
    res = api.validate()
    # extra map-level checks that need the parsed map
    tmap = tiledio.read_map(map_path)
    names = [l.name for l in tmap.tile_layers] + [l.name for l in tmap.object_layers]
    missing = [n for n, _t, _d in exportcore.LAYER_SPEC if n not in names]
    if missing:
        res["warnings"].append({"issue": f"missing standard layers: {missing}"})
    for ts in tmap.tilesets:
        if ts.image and not Path(ts.image).exists():
            res["errors"].append({"issue": f"tileset image missing: {ts.image}"})
        if ts.collection:
            for tid, entry in ts.tiles.items():
                if entry.get("image") and not Path(entry["image"]).exists():
                    res["errors"].append({"issue": f"tile {tid} image missing: {entry['image']}"})
    res["ok"] = not res["errors"]
    return res


def validate_export(scene_path: Path) -> dict:
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    return exportcore.validate_scene(scene, scene_path.parent)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map")
    ap.add_argument("--scene")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--fix-report", action="store_true", help="write reports/validation_<name>.json")
    args = ap.parse_args()
    if not args.map and not args.scene:
        args.map = str(paths.MAPS / f"{paths.load_project_config()['exampleSceneId']}.tmx")

    all_ok = True
    out = {}
    if args.map:
        res = validate_map(Path(args.map))
        out["map"] = res
        all_ok = all_ok and res["ok"]
        print(f"[validate] map {args.map}: {'OK' if res['ok'] else 'FAILED'} "
              f"errors={len(res['errors'])} warnings={len(res['warnings'])}")
        for e in res["errors"]:
            print("   [error]", e)
        for w in res["warnings"]:
            print("   [warn ]", w)
    if args.scene:
        res = validate_export(Path(args.scene))
        out["scene"] = res
        all_ok = all_ok and res["ok"]
        print(f"[validate] scene {args.scene}: {'OK' if res['ok'] else 'FAILED'} "
              f"errors={len(res['errors'])} warnings={len(res['warnings'])}")
        for e in res["errors"]:
            print("   [error]", e)
        for w in res["warnings"]:
            print("   [warn ]", w)

    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.fix_report:
        paths.REPORTS.mkdir(parents=True, exist_ok=True)
        name = Path(args.map or args.scene).stem
        p = paths.REPORTS / f"validation_{name}.json"
        p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[validate] report -> {p}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
