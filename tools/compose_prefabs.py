#!/usr/bin/env python3
"""Compose multi-part furniture (e.g. modular sofas) into a single PNG.

The pack draws wide sofas as separate arm / seat pieces. A scene object must be
one sprite, so we stitch the pieces once at build time, cache the result under
assets/furniture/ and index it like any other asset.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from psp import assetsdb, imageutil, paths  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(paths.CONFIGS / "prefabs.json"))
    args = ap.parse_args()

    paths.ensure_dirs()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    index = assetsdb.AssetIndex.load()
    out_stats = []
    wanted = {p["id"] for p in cfg.get("prefabs", [])}
    for old in list(index.all()):
        if old.get("composedOf") and old["assetId"] not in wanted:
            p = paths.ROOT / old["path"]
            if p.exists():
                p.unlink()
            index.remove(old["assetId"])
            out_stats.append({"removed": old["assetId"]})
    for prefab in cfg.get("prefabs", []):
        parts = []
        for part in prefab["parts"]:
            a = index.get(part["asset"])
            if not a:
                raise SystemExit(f"[error] prefab {prefab['id']}: unknown part {part['asset']}")
            im = imageutil.load_rgba(paths.ROOT / a["path"])
            parts.append((im, int(part.get("dx", 0)), int(part.get("dy", 0))))
        width = max(dx + im.width for im, dx, _ in parts)
        height = max(dy + im.height for im, _, dy in parts)
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        for im, dx, dy in parts:
            canvas.alpha_composite(im, (dx, dy))
        if prefab.get("trim", True):
            canvas = imageutil.trim(canvas)
        width, height = canvas.size
        category = assetsdb.normalize_category(prefab["category"]) or "Furniture"
        out_dir = {"Furniture": paths.FURNITURE, "Decoration": paths.DECORATIONS,
                   "Item": paths.ITEMS, "Door & Window": paths.FURNITURE}.get(category, paths.FURNITURE)
        out = out_dir / f"{prefab['id']}.png"
        imageutil.save_png(canvas, out)
        asset = assetsdb.make_asset(
            asset_id=prefab["id"], name=prefab["name"], category=category,
            tags=list(dict.fromkeys(prefab.get("tags", []) + ["curated", "composed"])),
            path=paths.rel(out), width=width, height=height,
            source_path=cfg.get("_source", "configs/prefabs.json"),
            source_rect={"x": 0, "y": 0, "width": width, "height": height},
            pivot=assetsdb.pivot_bottom_center(canvas),
            footprint=assetsdb.guess_footprint(canvas),
            curated=True, needs_review=False,
            extra={"composedOf": [p["asset"] for p in prefab["parts"]],
                   "sourceNote": "stitched from modular source sprites, no repaint"},
        )
        index.upsert(asset)
        out_stats.append({"assetId": prefab["id"], "size": [width, height], "path": paths.rel(out)})
    index.save()
    print(json.dumps(out_stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
