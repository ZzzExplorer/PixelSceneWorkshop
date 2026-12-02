#!/usr/bin/env python3
"""Extract furniture / decoration / item sprites from the sprite sheets.

Design notes
------------
* The sheet is *not* a uniform grid atlas, so we never cut on a fixed grid.
  We detect connected opaque regions (8-connectivity) and keep each region as
  one sprite, which is what makes multi-cell furniture (beds, sofas,
  wardrobes, kitchen counters) come out complete.
* The saved crop is snapped **outward** to the 16px pixel grid so that every
  exported PNG keeps its original tile alignment (a 3x4 bed stays 3x4 cells and
  its transparent margin is preserved). Pixels that belong to a neighbouring
  sprite are masked out, so snapping can never "steal" a neighbour.
* Sprites touching the sheet border are likely truncated by the free-version
  crop; they are skipped and reported instead of being cut by force.
* Every decision is written to reports/extraction_report.json, and the naming
  overrides live in configs/asset_names.json (edit + re-run to fix mistakes).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from psp import assetsdb, imageutil, paths, sheetscan  # noqa: E402


def load_json(path: Path, default):
    if Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return default


def rect_key(box) -> str:
    return "%d,%d,%d,%d" % (box[0], box[1], box[2], box[3])


def overlaps(region: dict, box) -> bool:
    x, y, w, h = box
    return not (x >= region["x"] + region["width"] or x + w <= region["x"]
                or y >= region["y"] + region["height"] or y + h <= region["y"])


def category_dir(category: str) -> Path:
    folder = assetsdb.CATEGORY_FOLDER[category]
    return getattr(paths, {"tilesets": "TILESETS", "furniture": "FURNITURE",
                           "decorations": "DECORATIONS", "items": "ITEMS",
                           "animation": "ANIMATION"}[folder])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(paths.CONFIGS / "extract_config.json"))
    ap.add_argument("--names", default=str(paths.CONFIGS / "asset_names.json"))
    ap.add_argument("--clean", action="store_true", help="delete previously generated sprite PNGs first")
    ap.add_argument("--no-sheets", action="store_true", help="skip contact sheets")
    args = ap.parse_args()

    paths.ensure_dirs()
    cfg = load_json(Path(args.config), {})
    names = load_json(Path(args.names), {})
    by_rect = names.get("byRect", {})
    skip_rects = set(names.get("skip", []))

    if args.clean:
        for folder in (paths.FURNITURE, paths.DECORATIONS, paths.ITEMS, paths.ANIMATION):
            if folder.exists():
                for p in folder.glob("*.png"):
                    p.unlink()

    index = assetsdb.AssetIndex.load()
    keep_ids: set[str] = set()
    report = {"sheets": [], "skipped": [], "truncated": [], "renamed": []}
    sheet_assets: list[dict] = []

    for sheet_cfg in cfg.get("sheets", []):
        if sheet_cfg.get("kind") == "tiles":
            continue
        src = paths.source_root() / sheet_cfg["path"]
        if not src.exists():
            report["skipped"].append({"sheet": sheet_cfg["id"], "reason": "missing file", "path": str(src)})
            continue
        sheet = imageutil.load_rgba(src)
        sheet_assets.append({"id": sheet_cfg["id"], "path": sheet_cfg["path"],
                             "width": sheet.width, "height": sheet.height,
                             "kind": sheet_cfg.get("kind")})
        index.add_source({
            "id": sheet_cfg["id"], "path": sheet_cfg["path"], "width": sheet.width,
            "height": sheet.height, "kind": sheet_cfg.get("kind"), "note": sheet_cfg.get("note", ""),
            "duplicateUpscales": [],
        })

        if sheet_cfg.get("kind") == "animation":
            fw = sheet_cfg.get("frameWidth", cfg.get("grid", 16))
            fh = sheet_cfg.get("frameHeight", 32)
            frames = sheet_cfg.get("frames") or sheet.width // max(1, fw)
            asset_id = "anim_%s" % sheet_cfg["id"].replace("char_", "")
            out = paths.ANIMATION / f"{asset_id}.png"
            imageutil.save_png(sheet, out)
            asset = assetsdb.make_asset(
                asset_id=asset_id, name=f"{sheet_cfg.get('anchorCharacter','Character')} animation {sheet_cfg['id']}",
                category="Animation", tags=["animation", "character", sheet_cfg.get("anchorCharacter", "").lower(),
                                            f"{frames}f"],
                path=paths.rel(out), width=sheet.width, height=sheet.height,
                source_path=sheet_cfg["path"],
                source_rect={"x": 0, "y": 0, "width": sheet.width, "height": sheet.height},
                pivot=assetsdb.pivot_bottom_center(sheet), footprint=assetsdb.guess_footprint(sheet),
                curated=False, needs_review=True,
                extra={"animation": {"frameWidth": fw, "frameHeight": fh, "frames": frames,
                                     "fps": sheet_cfg.get("fps", 8), "looping": True,
                                     "layout": "horizontal"}},
            )
            index.upsert(asset)
            keep_ids.add(asset_id)
            report["sheets"].append({"id": sheet_cfg["id"], "components": frames, "exported": 1,
                                     "kind": "animation"})
            continue

        comps = sheetscan.find_components(
            sheet,
            connectivity=cfg.get("connectivity", 8),
            min_area=cfg.get("minArea", 24),
            min_side=cfg.get("minSide", 4),
        )
        grid = cfg.get("grid", 16)
        exported = 0
        for comp in comps:
            box = comp.bbox
            key = rect_key(box)
            if key in skip_rects:
                report["skipped"].append({"sheet": sheet_cfg["id"], "rect": key, "reason": "config skip"})
                continue
            if any(overlaps(r, box) for r in cfg.get("excludeRegions", [])):
                report["skipped"].append({"sheet": sheet_cfg["id"], "rect": key, "reason": "excluded region"})
                continue
            truncated = comp.touches_edge[2] or comp.touches_edge[3]
            if truncated and cfg.get("skipTruncated", True):
                report["truncated"].append({"sheet": sheet_cfg["id"], "rect": key,
                                           "reason": "touches sheet border (free-version crop)"})
                continue

            if cfg.get("snapToGrid", True):
                crop = imageutil.snap_rect(*box, grid, sheet.width, sheet.height)
            else:
                crop = (box[0], box[1], box[2], box[3])
            pad = int(cfg.get("padding", 0))
            if pad:
                crop = (crop[0], crop[1], crop[2] + pad, crop[3] + pad)
            patch = comp.crop_image(sheet, crop, mask_to_component=cfg.get("maskNeighbours", True))

            name_cfg = by_rect.get(key, {})
            if name_cfg:
                category = assetsdb.normalize_category(name_cfg.get("category")) or assetsdb.guess_category(*box[2:])
                asset_id = name_cfg.get("id") or ("it_%d_%d" % (box[1], box[0]))
                display = name_cfg.get("name") or asset_id
                tags = list(dict.fromkeys(name_cfg.get("tags", []) + ["curated"]))
                curated = True
                needs_review = bool(name_cfg.get("needsReview", False))
                report["renamed"].append({"rect": key, "assetId": asset_id, "name": display})
            else:
                category = assetsdb.guess_category(*box[2:])
                asset_id = "it_%d_%d" % (box[1], box[0])
                display = "unclassified_%dx%d_%d_%d" % (box[2], box[3], box[1], box[0])
                tags = assetsdb.guess_tags(box[2], box[3], category)
                curated = False
                needs_review = True

            if asset_id in keep_ids:
                asset_id = f"{asset_id}_{box[1]}_{box[0]}"
            out_dir = category_dir(category)
            out = out_dir / f"{asset_id}.png"
            imageutil.save_png(patch, out)

            pivot = assetsdb.pivot_bottom_center(patch)
            if name_cfg.get("pivot"):
                pivot.update(name_cfg["pivot"])
            footprint = assetsdb.guess_footprint(patch, grid)
            if name_cfg.get("footprint"):
                footprint.update(name_cfg["footprint"])
            asset = assetsdb.make_asset(
                asset_id=asset_id, name=display, category=category, tags=tags,
                path=paths.rel(out), width=patch.width, height=patch.height,
                source_path=sheet_cfg["path"],
                source_rect={"x": crop[0], "y": crop[1], "width": crop[2], "height": crop[3]},
                pivot=pivot, footprint=footprint, curated=curated, needs_review=needs_review,
                extra={"contentRect": {"x": box[0] - crop[0], "y": box[1] - crop[1],
                                       "width": box[2], "height": box[3]},
                       "sourceSheetId": sheet_cfg["id"]},
            )
            index.upsert(asset)
            keep_ids.add(asset_id)
            exported += 1

        report["sheets"].append({"id": sheet_cfg["id"], "components": len(comps), "exported": exported})

    # drop assets that no longer exist (e.g. after a config change)
    stale = [a["assetId"] for a in index.all()
             if a.get("sourceSheetId") and a["assetId"] not in keep_ids]
    for sid in stale:
        index.remove(sid)
    report["removedStale"] = stale

    index.save()
    stats = index.stats()

    if not args.no_sheets:
        build_contact_sheets(index)

    report["stats"] = stats
    rp = paths.REPORTS / "extraction_report.json"
    rp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"exported": sum(s["exported"] for s in report["sheets"]),
                      "truncated": len(report["truncated"]),
                      "stats": stats, "report": str(rp)}, ensure_ascii=False, indent=2))
    return 0


def build_contact_sheets(index: assetsdb.AssetIndex) -> None:
    """One annotated sheet per category so a human can verify the cuts."""
    for category in ("Furniture", "Decoration", "Item", "Door & Window"):
        items = [a for a in index.all() if a["category"] == category]
        if not items:
            continue
        cards = []
        for a in items:
            p = paths.ROOT / a["path"]
            if not p.exists():
                continue
            im = imageutil.load_rgba(p)
            cards.append({"image": im, "label": a["assetId"],
                          "sub": "%dx%d" % (a["width"], a["height"])})
        out = paths.REVIEW / f"contact_{category.replace(' & ', '_').replace(' ', '_')}.png"
        imageutil.contact_sheet(cards, out, cols=9, cell=110, scale=2,
                                title=f"{category}  ({len(cards)} sprites)  label = assetId")
        print(f"[contact] {out}")


if __name__ == "__main__":
    raise SystemExit(main())
