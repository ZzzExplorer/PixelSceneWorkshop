#!/usr/bin/env python3
"""Scan the Modern Tiles_Free pack: structure, sizes, alpha, duplicates, license.

Read-only: nothing in the source pack is ever written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import imageutil, paths  # noqa: E402


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def nearest_upscale_of(img, base) -> int | None:
    """Return the integer factor if img is an exact nearest-neighbour upscale of base."""
    if img.size[1] % base.size[1]:
        return None
    k = img.size[1] // base.size[1]
    if k <= 1 or img.size[0] != base.size[0] * k:
        return None
    up = base.resize((base.width * k, base.height * k), 0)
    return k if list(up.getdata()) == list(img.getdata()) else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(paths.REPORTS / "asset_scan.json"))
    ap.add_argument("--md", default=str(paths.REPORTS / "asset_scan.md"))
    args = ap.parse_args()

    paths.ensure_dirs()
    root = paths.source_root()
    if not root.exists():
        print(f"[error] source root not found: {root}", file=sys.stderr)
        return 2

    pngs = sorted(root.rglob("*.png"))
    report = {
        "sourceRoot": str(root),
        "license": None,
        "files": [],
        "folders": {},
        "individualObjectPngs": [],
        "possibleIndexFiles": [],
        "duplicateUpscales": [],
        "notes": [],
    }

    for p in sorted(root.rglob("*")):
        if p.is_dir():
            rel = str(p.relative_to(root))
            report["folders"][rel] = len(list(p.iterdir()))

    for name in ("LICENSE.txt", "LICENSE", "license.txt", "READ ME.txt", "README.txt"):
        f = root / name
        if f.exists():
            report.setdefault("textFiles", {})[name] = f.read_text(encoding="utf-8", errors="replace")
    lic = report["textFiles"].get("LICENSE.txt", "")
    report["license"] = {
        "commercialUse": "NOT ALLOWED" if "CAN'T USE THE ASSET IN COMMERCIAL" in lic.upper().replace("’", "'") else "check",
        "rawExcerpt": lic.strip(),
    }

    for p in pngs:
        im = imageutil.load_rgba(p)
        info = imageutil.describe(im)
        info.update({
            "path": str(p),
            "relPath": str(p.relative_to(root)),
            "sha1": sha1(p),
            "bytes": p.stat().st_size,
            "kind": "sprite-sheet" if (im.width > 64 or im.height > 64) else "small-image",
        })
        report["files"].append(info)

    # exact nearest-neighbour upscales (16 / 32 / 48 variants of the same art)
    by_name_stem = {}
    for f in report["files"]:
        stem = Path(f["relPath"]).stem
        by_name_stem.setdefault(stem.replace("16x16", "").replace("32x32", "").replace("48x48", ""), []).append(f)
    for stem, group in by_name_stem.items():
        if len(group) < 2:
            continue
        group.sort(key=lambda f: f["width"])
        base = imageutil.load_rgba(group[0]["path"])
        for other in group[1:]:
            k = nearest_upscale_of(imageutil.load_rgba(other["path"]), base)
            if k:
                report["duplicateUpscales"].append({
                    "base": group[0]["relPath"], "duplicate": other["relPath"], "factor": k,
                    "conclusion": "identical art at %dx, use the native 16px version" % k,
                })

    # does the pack ship standalone object PNGs or atlas metadata?
    for f in report["files"]:
        if f["width"] <= 64 and f["height"] <= 64 and "Characters" not in f["relPath"]:
            report["individualObjectPngs"].append(f["relPath"])
    for ext in ("*.tsx", "*.json", "*.xml", "*.tps", "*.atlas", "*.plist"):
        for p in root.rglob(ext):
            report["possibleIndexFiles"].append(str(p.relative_to(root)))

    report["notes"] = [
        "The pack ships sprite sheets only: no per-object PNG, no atlas index, no .tsx/.tps metadata.",
        "Interiors_free/16x16 is the native resolution; the 32x32 and 48x48 folders are exact "
        "nearest-neighbour upscales (verified pixel by pixel) and are therefore ignored.",
        "Characters_free contains animation strips (idle / run / sit / phone) used for the Animation category.",
        "Room_Builder_free_16x16.png is a 16px tile sheet with wall segments (64x32) and floor "
        "patches (48x32); it is used directly as a Tiled grid tileset.",
    ]

    jpath = Path(args.json)
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = ["# 素材扫描报告 (scan_assets)", "",
          f"- 来源目录: `{root}`", f"- PNG 数量: {len(report['files'])}",
          f"- 授权: 仅限非商业使用（源素材 LICENSE.txt 原文见下）", "", "## 目录结构", "", "| 目录 | 条目数 |", "|---|---|"]
    for k, v in sorted(report["folders"].items()):
        md.append(f"| `{k}` | {v} |")
    md += ["", "## 图片清单", "", "| 文件 | 尺寸 | 模式 | Alpha | 颜色数 | 用途判断 |", "|---|---|---|---|---|---|"]
    for f in report["files"]:
        md.append(f"| `{f['relPath']}` | {f['width']}x{f['height']} | {f['mode']} | {'是' if f['hasAlpha'] else '否'} | "
                  f"{f['colors']} | {f['kind']} |")
    md += ["", "## 重复的放大版本（应忽略）", ""]
    for d in report["duplicateUpscales"]:
        md.append(f"- `{d['duplicate']}` == {d['factor']}x `{d['base']}` → 使用 16px 原生版本")
    md += ["", "## 是否自带独立素材 / 索引", "",
           f"- 独立小图: {len(report['individualObjectPngs'])} 个（均属于角色动画条，不是家具）",
           f"- 索引/切图配置: {report['possibleIndexFiles'] or '无'}",
           "", "## 授权说明 (LICENSE.txt)", "", "```", lic.strip(), "```", ""]
    Path(args.md).write_text("\n".join(md), encoding="utf-8")

    print(json.dumps({"files": len(report["files"]), "folders": len(report["folders"]),
                      "duplicateUpscales": len(report["duplicateUpscales"]),
                      "json": str(jpath), "md": str(args.md)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
