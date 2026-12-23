#!/usr/bin/env python3
"""Export a Tiled map to background/foreground PNG + scene.json (+ objects/).

Usage:
  python tools/export_scene.py --map tiled/maps/example_house.tmx --out exports/example_house
  python tools/export_scene.py --all
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import exportcore, monastery_export, paths  # noqa: E402


def export_one(map_path: Path, out_dir: Path) -> dict:
    scene = (monastery_export.build_scene(map_path, out_dir)
             if monastery_export.is_monastery_map(map_path)
             else exportcore.build_scene(map_path, out_dir))
    check = exportcore.validate_scene(scene, out_dir)
    report = {
        "sceneId": scene["sceneId"],
        "outDir": paths.rel(out_dir),
        "background": paths.rel(out_dir / "background.png"),
        "foreground": paths.rel(out_dir / "foreground.png"),
        "objects": scene["stats"]["objects"],
        "interactable": scene["stats"]["interactable"],
        "bakedForeground": scene["stats"]["bakedForegroundObjects"],
        "validateOk": check["ok"],
        "errors": check["errors"],
        "warnings": check["warnings"],
    }
    (out_dir / "export_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", help="path to a .tmx")
    ap.add_argument("--out", help="output directory")
    ap.add_argument("--all", action="store_true", help="export every map in tiled/maps")
    args = ap.parse_args()

    jobs: list[tuple[Path, Path]] = []
    if args.all:
        for m in sorted(paths.MAPS.glob("*.tmx")):
            jobs.append((m, paths.EXPORTS / m.stem))
    elif args.map:
        m = Path(args.map)
        jobs.append((m, Path(args.out) if args.out else paths.EXPORTS / m.stem))
    else:
        m = paths.MAPS / f"{paths.load_project_config()['exampleSceneId']}.tmx"
        if not m.exists():
            ap.error("no --map given and the example scene does not exist yet")
        jobs.append((m, paths.EXPORTS / m.stem))

    ok = True
    results = []
    for m, out in jobs:
        if not m.exists():
            print(f"[error] map not found: {m}", file=sys.stderr)
            ok = False
            continue
        r = export_one(m, out)
        results.append(r)
        print(f"[export] {m.name} -> {paths.rel(out)}  objects={r['objects']} "
              f"interactable={r['interactable']} foregroundBaked={r['bakedForeground']} "
              f"validate={'OK' if r['validateOk'] else 'FAILED'}")
        for e in r["errors"][:8]:
            print("   [error]", e)
        for w in r["warnings"][:8]:
            print("   [warn ]", w)
        ok = ok and r["validateOk"]
    write_scene_index()
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def write_scene_index() -> None:
    """exports/index.json -> the preview page uses it to list every exported scene."""
    scenes = []
    for d in sorted(paths.EXPORTS.iterdir() if paths.EXPORTS.exists() else []):
        sj = d / "scene.json"
        if d.is_dir() and sj.exists():
            try:
                data = json.loads(sj.read_text(encoding="utf-8"))
            except Exception:
                continue
            scenes.append({"sceneId": data.get("sceneId", d.name), "sceneName": data.get("sceneName", ""),
                           "dir": d.name, "objects": len(data.get("objects", []))})
    idx = {"generatedAt": exportcore._now(), "scenes": scenes}
    (paths.EXPORTS / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
