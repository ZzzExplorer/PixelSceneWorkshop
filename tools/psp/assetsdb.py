"""asset_index.json database + classification heuristics."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from PIL import Image

from . import paths

# Canonical category names (the spec's names). "Door & Window" contains spaces
# on purpose so that the JSON stays readable for designers.
CATEGORIES = ["Floor", "Wall", "Door & Window", "Furniture", "Decoration", "Item", "Animation"]

CATEGORY_FOLDER = {
    "Floor": "tilesets",
    "Wall": "tilesets",
    "Door & Window": "furniture",
    "Furniture": "furniture",
    "Decoration": "decorations",
    "Item": "items",
    "Animation": "animation",
}

CATEGORY_ALIASES = {
    "floor": "Floor", "wall": "Wall", "walls": "Wall",
    "door": "Door & Window", "window": "Door & Window",
    "doorwindow": "Door & Window", "door & window": "Door & Window",
    "furniture": "Furniture", "deco": "Decoration", "decoration": "Decoration",
    "decorations": "Decoration", "item": "Item", "items": "Item",
    "animation": "Animation", "anim": "Animation",
}


def normalize_category(name: str | None) -> str | None:
    if not name:
        return None
    return CATEGORY_ALIASES.get(name.strip().lower(), name)


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------- heuristics

def guess_category(width: int, height: int) -> str:
    """Very rough, non-authoritative classification.

    Anything produced by this function is flagged with needsReview=true; the
    curated mapping in configs/asset_names.json always wins.
    """
    w, h = width, height
    if w <= 16 and h <= 16:
        return "Item"             # plates, books, letters, sparkles
    if w >= 32 and h <= 20:
        return "Decoration"       # wall art / rug strip / banner
    if w >= 24 and h >= 24:
        return "Furniture"        # chairs, nightstands, lamps, cabinets
    if h >= 32:
        return "Furniture"        # tall & narrow (dresser, plants)
    if w >= 40:
        return "Decoration"
    return "Item"


def guess_tags(width: int, height: int, category: str) -> list[str]:
    tiles_w = math.ceil(width / 16)
    tiles_h = math.ceil(height / 16)
    tags = ["auto", f"{tiles_w}x{tiles_h}"]
    if tiles_w >= 3 and tiles_h >= 3:
        tags.append("large")
    if height <= 20:
        tags.append("flat")
    return tags


def guess_footprint(im: Image.Image, grid: int = 16) -> dict:
    """Estimate the floor area a sprite occupies.

    Heuristic: the horizontal extent of the pixels in the bottom 25% of the
    sprite (the part that touches the ground) and a depth between 1 and 2
    grid cells depending on how deep the sprite is.  Meant to be corrected in
    configs/asset_names.json when it matters for collision.
    """
    w, h = im.size
    a = im.getchannel("A")
    band = max(4, min(h, 8))
    xs = []
    for y in range(h - band, h):
        for x in range(w):
            if a.getpixel((x, y)) > 0:
                xs.append(x)
    if not xs:
        return {"x": 0, "y": max(0, h - grid), "width": w, "height": grid, "tiles": [round(w / grid, 2), 1]}
    minx, maxx = min(xs), max(xs)
    fw = max(grid, int(math.ceil((maxx - minx + 1) / grid)) * grid)
    depth = grid if h <= grid * 3 else grid * 2
    depth = min(depth, h)
    fx = int(minx - (fw - (maxx - minx + 1)) / 2)
    fx = max(0, min(fx, w - fw)) if w >= fw else 0
    return {
        "x": fx,
        "y": h - depth,
        "width": fw,
        "height": depth,
        "tiles": [round(fw / grid, 2), round(depth / grid, 2)],
    }


def pivot_bottom_center(im: Image.Image) -> dict:
    return {"x": im.width // 2, "y": im.height, "mode": "bottom-center"}


# ---------------------------------------------------------------- index store

class AssetIndex:
    def __init__(self, data: dict | None = None):
        self.data = data or {
            "schemaVersion": 1,
            "generatedAt": now_iso(),
            "baseGrid": 16,
            "counts": {},
            "sources": [],
            "assets": [],
        }

    # -- io ---------------------------------------------------------------
    @classmethod
    def load(cls, path: Path | None = None) -> "AssetIndex":
        path = path or (paths.ASSETS / "asset_index.json")
        if path.exists():
            return cls(json.loads(path.read_text(encoding="utf-8")))
        return cls()

    def save(self, path: Path | None = None) -> Path:
        path = path or (paths.ASSETS / "asset_index.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.data["generatedAt"] = now_iso()
        self.data["assets"].sort(key=lambda a: (a["category"], a["assetId"]))
        counts: dict[str, int] = {}
        for a in self.data["assets"]:
            counts[a["category"]] = counts.get(a["category"], 0) + 1
        self.data["counts"] = counts
        path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    # -- mutation ---------------------------------------------------------
    def upsert(self, asset: dict) -> dict:
        for i, old in enumerate(self.data["assets"]):
            if old["assetId"] == asset["assetId"]:
                merged = dict(old)
                merged.update({k: v for k, v in asset.items() if v is not None})
                self.data["assets"][i] = merged
                return merged
        self.data["assets"].append(asset)
        return asset

    def remove(self, asset_id: str) -> bool:
        before = len(self.data["assets"])
        self.data["assets"] = [a for a in self.data["assets"] if a["assetId"] != asset_id]
        return len(self.data["assets"]) != before

    def add_source(self, source: dict) -> None:
        src = self.data.setdefault("sources", [])
        for i, s in enumerate(src):
            if s.get("id") == source.get("id"):
                src[i] = source
                return
        src.append(source)

    # -- queries ----------------------------------------------------------
    def all(self) -> list[dict]:
        return list(self.data["assets"])

    def get(self, asset_id: str) -> dict | None:
        for a in self.data["assets"]:
            if a["assetId"] == asset_id:
                return a
        return None

    def query(self, category: str | None = None, tags: Iterable[str] | None = None,
              text: str | None = None, limit: int = 50, tag_mode: str = "all") -> list[dict]:
        cat = normalize_category(category)
        want = [t.lower() for t in (tags or [])]
        text = (text or "").lower()
        res = []
        for a in self.data["assets"]:
            if cat and a["category"] != cat:
                continue
            atags = [t.lower() for t in a.get("tags", [])]
            if want:
                hit = all(t in atags for t in want) if tag_mode == "all" else any(t in atags for t in want)
                if not hit:
                    continue
            if text:
                blob = " ".join([a.get("assetId", ""), a.get("name", ""), " ".join(a.get("tags", []))]).lower()
                if text not in blob:
                    continue
            res.append(a)
        res.sort(key=lambda a: (not a.get("curated", False), a.get("category", ""), a.get("name", "")))
        return res[:limit]

    def stats(self) -> dict:
        counts: dict[str, int] = {}
        for a in self.data["assets"]:
            counts[a["category"]] = counts.get(a["category"], 0) + 1
        return {"total": len(self.data["assets"]), "byCategory": counts,
                "needsReview": sum(1 for a in self.data["assets"] if a.get("needsReview")),
                "curated": sum(1 for a in self.data["assets"] if a.get("curated"))}


def make_asset(*, asset_id: str, name: str, category: str, tags: list[str], path: str,
               width: int, height: int, source_path: str, source_rect: dict,
               pivot: dict, footprint: dict, curated: bool = False,
               needs_review: bool = False, extra: dict | None = None) -> dict:
    asset = {
        "assetId": asset_id,
        "name": name,
        "category": normalize_category(category) or "Item",
        "tags": tags,
        "path": path,
        "width": width,
        "height": height,
        "sourcePath": source_path,
        "sourceRect": source_rect,
        "pivot": pivot,
        "footprint": footprint,
        "curated": curated,
        "needsReview": needs_review,
    }
    if extra:
        asset.update(extra)
    return asset
