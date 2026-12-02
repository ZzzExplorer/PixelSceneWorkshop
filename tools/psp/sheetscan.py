"""Alpha-channel sprite sheet analysis.

The pack is a *sprite sheet*, not a uniform atlas: furniture is drawn at
arbitrary sizes on a 16px rhythm, several pixels away from its neighbours.
Cutting on a fixed grid therefore destroys multi-cell furniture, which is why
we detect connected opaque regions instead and only then snap the crop to the
pixel grid (while masking every pixel that does not belong to the component).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np
from PIL import Image
from scipy import ndimage

from . import imageutil


@dataclass
class Component:
    index: int
    bbox: tuple[int, int, int, int]          # tight content bbox, x,y,w,h
    area: int
    touches_edge: tuple[bool, bool, bool, bool]  # left, top, right, bottom of sheet
    mask: np.ndarray = field(repr=False)     # bool array, sheet size

    def crop_image(self, sheet: Image.Image, rect: tuple[int, int, int, int],
                   mask_to_component: bool = True) -> Image.Image:
        x, y, w, h = rect
        patch = sheet.crop((x, y, x + w, y + h)).convert("RGBA")
        if mask_to_component:
            m = self.mask[y:y + h, x:x + w]
            a = np.array(patch.getchannel("A"))
            a[~m] = 0
            patch.putalpha(Image.fromarray(a))
        return patch


def find_components(sheet: Image.Image, connectivity: int = 8,
                    min_area: int = 16, min_side: int = 4,
                    threshold: int = 1) -> list[Component]:
    arr = np.array(sheet.convert("RGBA").getchannel("A"))
    mask = arr >= threshold
    structure = np.ones((3, 3), dtype=int) if connectivity == 8 else np.array(
        [[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=int)
    labels, count = ndimage.label(mask, structure=structure)
    sh, sw = mask.shape
    out: list[Component] = []
    for idx, sl in enumerate(ndimage.find_objects(labels), start=1):
        if sl is None:
            continue
        y0, y1 = sl[0].start, sl[0].stop
        x0, x1 = sl[1].start, sl[1].stop
        w, h = x1 - x0, y1 - y0
        sub = labels[sl] == idx
        area = int(sub.sum())
        if area < min_area or w < min_side or h < min_side:
            continue
        comp_mask = labels == idx
        out.append(Component(
            index=len(out),
            bbox=(x0, y0, w, h),
            area=area,
            touches_edge=(x0 == 0, y0 == 0, x1 >= sw, y1 >= sh),
            mask=comp_mask,
        ))
    return out


def sheet_stats(sheet: Image.Image) -> dict:
    st = imageutil.describe(sheet)
    st["alphaLevels"] = len(set(sheet.getchannel("A").getdata()))
    return st


def grid_period_guess(sheet: Image.Image, candidates: Iterable[int] = (8, 16, 24, 32, 48)) -> dict:
    """Report how well the opaque content aligns to candidate grids.

    Used only for reporting / sanity checks; the extractor works on content
    bounding boxes and snaps afterwards.
    """
    res = []
    comps = find_components(sheet)
    for g in candidates:
        aligned = 0
        for c in comps:
            x, y, w, h = c.bbox
            if x % g == 0 and y % g == 0:
                aligned += 1
        res.append({"grid": g, "components": len(comps),
                    "alignedTopleft": aligned,
                    "ratio": round(aligned / max(1, len(comps)), 3)})
    return {"candidates": res}
