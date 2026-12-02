#!/usr/bin/env python3
"""Acceptance self-check: verifies the generated project end to end.

    python tools/selfcheck.py

Exit code 0 = everything required by the task is present and consistent.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import assetsdb, imageutil, paths, tiledio  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))


def main() -> int:
    paths.ensure_dirs()
    cfg = paths.load_project_config()
    index = assetsdb.AssetIndex.load()
    scene_id = cfg["exampleSceneId"]

    # ---------------------------------------------------------- asset index
    required = ["assetId", "name", "category", "tags", "path", "width", "height",
                "sourcePath", "sourceRect", "pivot", "footprint"]
    missing = [(a.get("assetId"), [f for f in required if f not in a]) for a in index.all()]
    bad = [m for m in missing if m[1]]
    check("asset_index.json 字段完整", not bad, f"{len(bad)} 条缺字段" if bad else f"{len(index.all())} 条")
    check("素材类别合法", all(a["category"] in assetsdb.CATEGORIES for a in index.all()),
          str(index.stats()["byCategory"]))

    paths_missing = [a["assetId"] for a in index.all() if not (paths.ROOT / a["path"]).exists()]
    check("素材文件全部存在", not paths_missing, ", ".join(paths_missing[:4]))

    size_bad = []
    alpha_bad = []
    for a in index.all():
        p = paths.ROOT / a["path"]
        if not p.exists():
            continue
        im = imageutil.load_rgba(p)
        if a.get("tileset"):
            # atlas-backed tile asset: width/height describe the tile, not the atlas
            if a["width"] > im.width or a["height"] > im.height:
                size_bad.append(a["assetId"])
        elif (im.width, im.height) != (a["width"], a["height"]):
            size_bad.append(a["assetId"])
        if a["category"] in ("Furniture", "Item", "Decoration", "Door & Window", "Animation"):
            if "A" not in im.mode:
                alpha_bad.append(a["assetId"])
    check("索引尺寸与图片一致", not size_bad, ", ".join(size_bad[:4]))
    check("家具/道具 PNG 均带 Alpha 通道", not alpha_bad, ", ".join(alpha_bad[:4]))

    curated = [a for a in index.all() if a.get("curated")]
    check("已人工确认的素材 >= 20", len(curated) >= 20, f"{len(curated)} 个")

    # ------------------------------------------------------------- tilesets
    tsx_files = sorted(paths.TILED_TILESETS.glob("*.tsx"))
    check("外部 Tileset 数量 >= 4", len(tsx_files) >= 4, ", ".join(p.name for p in tsx_files))
    ts_ok = True
    ts_detail = []
    for p in tsx_files:
        try:
            ts = tiledio.read_tileset(p, 1)
        except Exception as exc:  # noqa: BLE001
            ts_ok = False
            ts_detail.append(f"{p.name}: {exc}")
            continue
        if ts.collection:
            imgs = [e.get("image") for e in ts.tiles.values() if e.get("image")]
            if not imgs or not all(Path(i).exists() for i in imgs):
                ts_ok = False
                ts_detail.append(f"{p.name}: 有图片缺失")
        else:
            if not ts.image or not Path(ts.image).exists():
                ts_ok = False
                ts_detail.append(f"{p.name}: 图片缺失")
            elif ts.columns * ts.tilewidth + 2 * ts.margin > imageutil.load_rgba(ts.image).width + ts.spacing:
                ts_ok = False
                ts_detail.append(f"{p.name}: 列数/间距超出图片宽度")
    check("Tileset 结构与图片匹配", ts_ok, "; ".join(ts_detail))

    floors = tiledio.read_tileset(paths.TILED_TILESETS / "floors.tsx", 1)
    walls = tiledio.read_tileset(paths.TILED_TILESETS / "walls.tsx", 1)
    coll = tiledio.read_tileset(paths.TILED_TILESETS / "interiors_objects.tsx", 1)
    check("地板集为 48x32 网格图", floors.tilewidth == 48 and floors.tileheight == 32,
          f"{floors.tilewidth}x{floors.tileheight} cols={floors.columns}")
    check("墙集为 64x32 网格图", walls.tilewidth == 64 and walls.tileheight == 32,
          f"{walls.tilewidth}x{walls.tileheight}")
    check("家具集为 Collection of Images", coll.collection and len(coll.tiles) > 20,
          f"{len(coll.tiles)} 个独立瓦片")

    # -------------------------------------------------------------- project
    proj = json.loads((paths.TILED / "project.tiled-project").read_text(encoding="utf-8"))
    types = {t["name"]: t for t in proj.get("propertyTypes", [])}
    need_members = {"objectId", "displayName", "interactable", "highlightType", "interactionType",
                    "hitTestType", "eventId", "conditionId", "repeatable", "visible",
                    "sortingOrder", "stateId"}
    inter = types.get("Interactable", {})
    members = {m["name"] for m in inter.get("members", [])}
    check("project.tiled-project 定义 Interactable 类", inter.get("type") == "class" and need_members <= members,
          f"缺少 {sorted(need_members - members)}" if need_members - members else f"{len(members)} 个属性")
    for enum_name in ("HighlightType", "InteractionType", "HitTestType"):
        e = types.get(enum_name, {})
        check(f"枚举 {enum_name} 存在", e.get("type") == "enum" and len(e.get("values", [])) >= 3,
              ",".join(e.get("values", [])))

    # ------------------------------------------------------------------ map
    map_path = paths.MAPS / f"{scene_id}.tmx"
    check("示例地图存在", map_path.exists(), str(map_path))
    tmap = tiledio.read_map(map_path)
    names = [l.name for l in tmap.tile_layers] + [l.name for l in tmap.object_layers]
    expected = ["Floor", "Walls", "GroundDecoration", "Furniture", "Items", "Foreground", "Hotspots"]
    check("7 个标准图层且顺序正确", names == expected, " > ".join(names))

    known = set()
    for ts in tmap.tilesets:
        known |= set(range(ts.firstgid, ts.firstgid + max(ts.tilecount, len(ts.tiles))))
    bad_gid = sum(1 for l in tmap.tile_layers for g in l.data if g and (g & tiledio.GID_MASK) not in known)
    check("地图内所有 GID 均可解析", bad_gid == 0, f"{bad_gid} 个无效 GID")

    objs = [o for l in tmap.object_layers for o in l.objects]
    ids = [o.properties.get("objectId") for o in objs]
    check("对象 objectId 唯一", len(ids) == len(set(ids)), f"{len(ids)} 个对象")
    interactable = [o for o in objs if o.properties.get("interactable") in (True, "true", 1)]
    check("可交互对象 >= 3", len(interactable) >= 3, f"{len(interactable)} 个")
    kinds = {o.properties.get("interactionType") for o in objs if o.properties.get("interactable") in (True, "true", 1)}
    check("包含 investigate 与 pickup 交互", {"investigate", "pickup"} <= kinds, ",".join(sorted(kinds)))
    check("对象模板已生成", len(list(paths.TEMPLATES.glob("*.tx"))) >= 20,
          f"{len(list(paths.TEMPLATES.glob('*.tx')))} 个 .tx")

    # --------------------------------------------------------------- export
    out = paths.EXPORTS / scene_id
    scene_file = out / "scene.json"
    check("scene.json 已生成", scene_file.exists(), str(scene_file))
    scene = json.loads(scene_file.read_text(encoding="utf-8"))
    for key in ("sceneId", "sceneName", "imageSize", "mapSize", "tileSize", "backgroundImage",
                "foregroundImage", "objects", "coordinateSystem"):
        check(f"scene.json 含 {key}", key in scene)
    bg = out / scene["backgroundImage"]
    check("background.png 尺寸与地图一致",
          bg.exists() and imageutil.load_rgba(bg).size == (scene["imageSize"]["width"], scene["imageSize"]["height"]))
    fg = out / scene["foregroundImage"]
    check("foreground.png 已生成", fg.exists(),
          "包含烘焙前景对象" if scene["stats"].get("bakedForegroundObjects") else "空前景")
    imgs = [o["image"] for o in scene["objects"] if o.get("image")]
    check("独立对象图片齐全", all((out / i).exists() for i in imgs), f"{len(imgs)} 张")
    by_file = {}
    for o in scene["objects"]:
        if o.get("image"):
            by_file.setdefault(o["image"], set()).add(o["assetId"])
    shared_ok = all(len(v) == 1 for v in by_file.values())
    reused = len(imgs) - len(by_file)
    check("同一素材复用同一图片（不重复生成）", shared_ok and reused >= 1,
          f"{len(imgs)} 次引用 -> {len(by_file)} 个文件，复用 {reused} 次")
    check("对象含坐标/锚点/翻转字段",
          all({"x", "y", "width", "height", "pivot", "flip", "renderIndex"} <= set(o) for o in scene["objects"]))
    check("拾取类对象不可重复",
          all((not o["repeatable"]) for o in scene["objects"] if o["interactionType"] == "pickup"))

    # -------------------------------------------------------------- preview
    for f in ("index.html", "app.js", "style.css"):
        check(f"preview/{f} 存在", (paths.PREVIEW / f).exists())
    app_js = (paths.PREVIEW / "app.js").read_text(encoding="utf-8")
    check("预览使用 alpha 命中检测", "getImageData" in app_js and "renderIndex" in app_js)
    check("预览关闭插值缩放", "imageSmoothingEnabled = false" in app_js)

    # --------------------------------------------------------------- report
    print("\n================ PixelSceneWorkshop 自检 ================")
    ok_all = True
    for name, ok, detail in RESULTS:
        print(f" [{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail else ""))
        ok_all = ok_all and ok
    passed = sum(1 for _n, ok, _d in RESULTS if ok)
    print(f"---------------------------------------------------------")
    print(f" {passed}/{len(RESULTS)} 项通过  {'全部通过' if ok_all else '存在问题'}")
    report = {"ok": ok_all, "passed": passed, "total": len(RESULTS),
              "items": [{"name": n, "ok": o, "detail": d} for n, o, d in RESULTS]}
    (paths.REPORTS / "selfcheck.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                  encoding="utf-8")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
