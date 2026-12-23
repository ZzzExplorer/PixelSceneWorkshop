#!/usr/bin/env python3
"""Expose all PNGs in the asset pack as Tiled image collections and sheets."""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image
from psp import paths, tiledio

SOURCE = paths.ROOT / "Modern_Interiors_Free_v2.2"
OUTPUT = paths.TILED_TILESETS / "all_source_tiles"


def identifier(path: Path) -> str:
    text = path.as_posix()
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_")[:80] or "root"
    return f"{slug}_{hashlib.sha1(text.encode('utf-8')).hexdigest()[:10]}"


def main() -> int:
    if not SOURCE.is_dir():
        raise SystemExit(f"[error] asset directory not found: {SOURCE}")
    groups = defaultdict(list)
    for image in sorted(SOURCE.rglob("*")):
        if image.is_file() and image.suffix.lower() == ".png":
            groups[image.parent.relative_to(SOURCE)].append(image)
    if not groups:
        raise SystemExit(f"[error] no PNG images found in {SOURCE}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    generated = []
    count = 0
    for folder, images in sorted(groups.items()):
        name = identifier(folder)
        tsx = OUTPUT / f"{name}.tsx"
        # Preserve existing IDs if new files are added to a collection.
        old = {}
        if tsx.is_file():
            for tile in ET.parse(tsx).getroot().findall("tile"):
                element = tile.find("image")
                if element is not None:
                    old[element.get("source")] = int(tile.get("id"))
        next_id = max(old.values(), default=-1) + 1
        tiles = []
        for image in images:
            rel = Path(os.path.relpath(image, OUTPUT)).as_posix()
            if rel in old:
                tile_id = old[rel]
            else:
                tile_id, next_id = next_id, next_id + 1
            with Image.open(image) as im:
                width, height = im.size
            tiles.append({"id": tile_id, "image": rel, "width": width, "height": height})
            # Sheet-like images also get a native 16px grid for painting individual tiles.
            if re.search(r"tileset|tile.?sheet|sprite.?sheet|room.builder", image.stem, re.I) and width >= 16 and height >= 16 and width % 16 == 0 and height % 16 == 0:
                sheet_name = identifier(image.relative_to(SOURCE))
                sheet = OUTPUT / f"sheet_{sheet_name}.tsx"
                tiledio.write_image_tileset(sheet, name=f"sheet_{sheet_name}", image=rel,
                    image_width=width, image_height=height, tilewidth=16, tileheight=16,
                    columns=width // 16, tilecount=(width // 16) * (height // 16), tiles=[])
                generated.append(sheet)
        tiledio.write_collection_tileset(tsx, name=name, tiles=tiles)
        # Tiled requires tilecount to include holes left by removed images.
        if tiles:
            content = tsx.read_text(encoding="utf-8")
            content = content.replace(f'tilecount="{len(tiles)}"',
                                      f'tilecount="{max(t["id"] for t in tiles) + 1}"', 1)
            tsx.write_text(content, encoding="utf-8")
        generated.append(tsx)
        count += len(tiles)
    project_path = paths.TILED / "project.tiled-project"
    project = json.loads(project_path.read_text(encoding="utf-8"))
    prefix = "tilesets/all_source_tiles/"
    project["tilesets"] = [entry for entry in project.get("tilesets", [])
                           if not entry.get("path", "").startswith(prefix)]
    project["tilesets"].extend({"path": prefix + path.name} for path in sorted(generated))
    project_path.write_text(json.dumps(project, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"[import] {count} PNG images in {len(groups)} collections; {len(generated) - len(groups)} grid sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
