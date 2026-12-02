"""Pixel-art friendly image helpers. No interpolation is ever used."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\consola.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]


def _font(size: int = 12):
    for f in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


def load_rgba(path: Path | str) -> Image.Image:
    im = Image.open(path)
    im.load()
    return im.convert("RGBA")


def alpha_bbox(im: Image.Image, threshold: int = 1) -> tuple[int, int, int, int] | None:
    a = im.getchannel("A")
    if threshold > 1:
        a = a.point(lambda v: 255 if v >= threshold else 0)
    return a.getbbox()


def trim(im: Image.Image) -> Image.Image:
    box = alpha_bbox(im)
    if not box:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    return im.crop(box)


def save_png(im: Image.Image, path: Path | str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format="PNG", optimize=False)
    return path


def snap_rect(x: int, y: int, w: int, h: int, grid: int, clip_w: int | None = None,
              clip_h: int | None = None) -> tuple[int, int, int, int]:
    """Expand a rectangle outward to a whole number of grid cells."""
    import math

    sx = math.floor(x / grid) * grid
    sy = math.floor(y / grid) * grid
    ex = math.ceil((x + w) / grid) * grid
    ey = math.ceil((y + h) / grid) * grid
    if clip_w is not None:
        ex = min(ex, clip_w)
    if clip_h is not None:
        ey = min(ey, clip_h)
    sx = max(0, sx)
    sy = max(0, sy)
    return sx, sy, ex - sx, ey - sy


def scale_nearest(im: Image.Image, factor: int) -> Image.Image:
    if factor <= 1:
        return im.copy()
    return im.resize((im.width * factor, im.height * factor), Image.NEAREST)


def contact_sheet(items: Sequence[dict], out_path: Path | str, *, cols: int = 8,
                  cell: int = 132, scale: int = 2, background: tuple = (32, 30, 40, 255),
                  title: str = "") -> Path:
    """items: list of dicts with keys image (PIL), label (str), sub (str)."""
    if not items:
        items = []
    rows = max(1, (len(items) + cols - 1) // cols)
    header = 22 if title else 0
    head_h = header
    sheet = Image.new("RGBA", (cols * cell, rows * (cell + 16) + head_h), background)
    d = ImageDraw.Draw(sheet)
    font = _font(11)
    font_small = _font(9)
    if title:
        d.text((6, 4), title, fill=(235, 235, 245, 255), font=_font(13))
    for i, it in enumerate(items):
        cx = (i % cols) * cell
        cy = head_h + (i // cols) * (cell + 16)
        d.rectangle([cx, cy, cx + cell - 1, cy + cell + 14], outline=(70, 66, 86, 255))
        im = it["image"]
        # integer scaling only: pixel art must never be resampled
        k = max(1, min(scale, (cell - 6) // max(1, im.width), (cell - 6) // max(1, im.height)))
        im2 = scale_nearest(im, k)
        if im2.width > cell - 4 or im2.height > cell - 4:
            im2 = im2.crop((0, 0, min(im2.width, cell - 4), min(im2.height, cell - 4)))
        sheet.alpha_composite(im2, (cx + (cell - im2.width) // 2, cy + (cell - im2.height) // 2))
        d.text((cx + 3, cy + cell + 1), it.get("label", ""), fill=(245, 220, 130, 255), font=font)
        if it.get("sub"):
            d.text((cx + 3, cy + cell + 1 + 11), it["sub"], fill=(160, 200, 240, 255), font=font_small)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


def paste_clipped(canvas: Image.Image, src: Image.Image, x: int, y: int) -> None:
    """alpha_composite with clipping outside of the canvas."""
    cw, ch = canvas.size
    sx0 = max(0, -x)
    sy0 = max(0, -y)
    sx1 = min(src.width, cw - x)
    sy1 = min(src.height, ch - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    canvas.alpha_composite(src.crop((sx0, sy0, sx1, sy1)), (x + sx0, y + sy0))


def flip_tile(im: Image.Image, flip_h: bool, flip_v: bool, flip_d: bool) -> Image.Image:
    out = im
    if flip_d:
        out = out.transpose(Image.TRANSPOSE)   # diagonal flip (x<->y)
    if flip_h:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    if flip_v:
        out = out.transpose(Image.FLIP_TOP_BOTTOM)
    return out


def is_faithful_palette(im: Image.Image) -> bool:
    """True when the image only contains fully opaque or fully transparent pixels."""
    alphas = set(im.getchannel("A").getdata())
    return alphas <= {0, 255}


def describe(im: Image.Image) -> dict:
    box = alpha_bbox(im)
    return {
        "width": im.width,
        "height": im.height,
        "mode": im.mode,
        "hasAlpha": "A" in im.mode,
        "contentBox": {"x": box[0], "y": box[1], "width": box[2] - box[0], "height": box[3] - box[1]} if box else None,
        "colors": len(set(im.getdata())),
        "hardAlpha": is_faithful_palette(im),
    }


def unique_palette_union(images: Iterable[Image.Image]) -> set:
    pal = set()
    for im in images:
        pal |= set(im.getdata())
    return pal
