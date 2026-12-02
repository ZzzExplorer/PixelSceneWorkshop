#!/usr/bin/env python3
"""Render annotated chunks of a source sheet (asset ids overlaid on the art).

This is the human/AI review helper: open the generated PNGs in
assets/review/ and you can read the assetId of every sprite directly from the
drawing, which is what makes configs/asset_names.json easy to fill in.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from psp import imageutil, paths  # noqa: E402

FONT = r"C:\Windows\Fonts\consola.ttf"


def font(size: int):
    try:
        return ImageFont.truetype(FONT, size)
    except Exception:
        return ImageFont.load_default()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(paths.source_root() / "Interiors_free/16x16/Interiors_free_16x16.png"))
    ap.add_argument("--grid", type=int, default=16)
    ap.add_argument("--chunk", type=int, default=320)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--out", default=str(paths.REVIEW / "sheet_overlay"))
    args = ap.parse_args()

    index = json.loads((paths.ASSETS / "asset_index.json").read_text(encoding="utf-8"))
    by_rect = {}
    for a in index["assets"]:
        sr = a["sourceRect"]
        by_rect[(sr["x"], sr["y"])] = a

    sheet = imageutil.load_rgba(args.sheet)
    out_base = Path(args.out)
    out_base.mkdir(parents=True, exist_ok=True)
    S = args.scale
    f = font(11)

    for i, y0 in enumerate(range(0, sheet.height, args.chunk)):
        crop = sheet.crop((0, y0, sheet.width, min(y0 + args.chunk, sheet.height)))
        big = crop.resize((crop.width * S, crop.height * S), Image.NEAREST)
        canvas = Image.new("RGBA", big.size, (38, 36, 46, 255))
        canvas.alpha_composite(big)
        d = ImageDraw.Draw(canvas)
        for gy in range(0, canvas.height, args.grid * S):
            d.line([(0, gy), (canvas.width, gy)], fill=(90, 88, 110, 255))
        for gx in range(0, canvas.width, args.grid * S):
            d.line([(gx, 0), (gx, canvas.height)], fill=(90, 88, 110, 255))
        for (bx, by), a in by_rect.items():
            rel_y = by - y0
            if rel_y < -a["height"] or rel_y > args.chunk:
                continue
            x0 = (bx) * S
            y0s = rel_y * S
            x1 = x0 + a["width"] * S
            y1 = y0s + a["height"] * S
            d.rectangle([x0, y0s, x1 - 1, y1 - 1], outline=(255, 90, 200, 255))
            label = a["assetId"]
            tw = d.textlength(label, font=f)
            d.rectangle([x0, y0s, x0 + tw + 4, y0s + 13], fill=(20, 18, 26, 235))
            d.text((x0 + 2, y0s), label, fill=(255, 230, 120, 255), font=f)
        d.text((4, canvas.height - 16), f"source y={y0}..{y0 + args.chunk}  scale={S}x  "
                                        f"box color=magenta  id=it_<y>_<x>", fill=(120, 255, 200, 255), font=f)
        p = out_base / f"chunk{i:02d}.png"
        canvas.save(p)
        print(p, canvas.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
