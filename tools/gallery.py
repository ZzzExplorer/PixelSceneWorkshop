#!/usr/bin/env python3
"""Render a labelled gallery of extracted assets (integer scale only).

Usage:
  python tools/gallery.py --ids it_712_33 it_730_117 --out assets/review/g1.png
  python tools/gallery.py --max-size 24 --out assets/review/small_items.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import imageutil, paths  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", default=[])
    ap.add_argument("--category", default=None)
    ap.add_argument("--max-size", type=int, default=None, help="only assets whose w and h <= this")
    ap.add_argument("--min-size", type=int, default=None)
    ap.add_argument("--y-min", type=int, default=None)
    ap.add_argument("--y-max", type=int, default=None)
    ap.add_argument("--w-min", type=int, default=None)
    ap.add_argument("--w-max", type=int, default=None)
    ap.add_argument("--h-min", type=int, default=None)
    ap.add_argument("--h-max", type=int, default=None)
    ap.add_argument("--curated", action="store_true", help="only human-confirmed assets")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--cell", type=int, default=150)
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--out", default=str(paths.REVIEW / "gallery.png"))
    args = ap.parse_args()

    index = json.loads((paths.ASSETS / "asset_index.json").read_text(encoding="utf-8"))
    assets = index["assets"]
    if args.ids:
        order = {v: i for i, v in enumerate(args.ids)}
        assets = [a for a in assets if a["assetId"] in order]
        assets.sort(key=lambda a: order[a["assetId"]])
    if args.category:
        assets = [a for a in assets if a["category"] == args.category]
    if args.max_size:
        assets = [a for a in assets if a["width"] <= args.max_size and a["height"] <= args.max_size]
    if args.min_size:
        assets = [a for a in assets if a["width"] >= args.min_size or a["height"] >= args.min_size]
    if args.y_min is not None:
        assets = [a for a in assets if a["sourceRect"]["y"] >= args.y_min]
    if args.y_max is not None:
        assets = [a for a in assets if a["sourceRect"]["y"] <= args.y_max]
    if args.w_min is not None:
        assets = [a for a in assets if a["width"] >= args.w_min]
    if args.w_max is not None:
        assets = [a for a in assets if a["width"] <= args.w_max]
    if args.h_min is not None:
        assets = [a for a in assets if a["height"] >= args.h_min]
    if args.h_max is not None:
        assets = [a for a in assets if a["height"] <= args.h_max]
    if args.curated:
        assets = [a for a in assets if a.get("curated")]

    cards = []
    for a in assets:
        p = paths.ROOT / a["path"]
        if not p.exists():
            continue
        im = imageutil.load_rgba(p)
        if a.get("tileset") and a.get("tileId") is not None:
            # atlas-backed tile: crop the single tile for the preview
            cols = max(1, im.width // a["width"])
            cx = (a["tileId"] % cols) * a["width"]
            cy = (a["tileId"] // cols) * a["height"]
            im = im.crop((cx, cy, cx + a["width"], cy + a["height"]))
        cards.append({"image": im, "label": a["assetId"],
                      "sub": "%dx%d %s" % (a["width"], a["height"], a["category"][:9])})
    out = imageutil.contact_sheet(cards, args.out, cols=args.cols, cell=args.cell, scale=args.scale,
                                  title=f"{len(cards)} assets")
    print(out, len(cards))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
