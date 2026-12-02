# PixelSceneWorkshop — 像素室内场景工具链

用 **Tiled 1.12 + Modern Tiles_Free** 搭建的一套「画房间 → 摆家具 → 标交互 → 一键导出 → 浏览器验证」的像素场景工作流。
所有素材都来自本地素材包，没有下载任何付费资源，原始素材未被修改。

> ⚠️ **授权提醒（重要）**：素材包 Modern Tiles_Free 只允许**非商业**使用，禁止商用、禁止转售；
> 本仓库里 `assets/`、`exports/`、`preview/` 下的 PNG 都是它的衍生素材，同样受此限制。
> 因此本仓库默认 **Private**；若要公开或用于商业项目，必须自行购买商业授权并替换素材。详见第 13 节。

> 一句话验收：`setup.bat` → 用 Tiled 打开 `tiled/project.tiled-project` → `start_preview.bat` → 浏览器里鼠标悬停家具会描边、点击显示 `objectId / eventId`、信件可以拾取消失。
>
> **已经建好、只想改场景？** 看第 15 节「日常编辑流程」：Tiled 改图 → 双击 `export.bat` → 浏览器 Ctrl+F5。

## 0. 成果预览

| 文件 | 内容 |
|---|---|
| `reports/scene_composite.png` | 由 `background.png + 各对象 + foreground.png` 合成的示例场景（导出数据的真实结果） |
| `reports/preview_full.png` | 浏览器预览页实拍（2x 缩放，右侧为对象/场景信息面板） |
| `reports/preview_hover.png` | 悬停书桌时的 1px 描边局部放大（验证"只有桌子本身高亮"） |
| `assets/review/curated_overview.png` | 56 件已确认素材总览（assetId 即图块名） |
| `assets/review/sheet_overlay/chunk0*.png` | 原素材表 4 倍放大 + 每个 sprite 的 assetId 标注（挑图/校对用） |
| `reports/selfcheck.json` | 43 项自动验收结果 |

---

## 1. 环境检查结果（本机实测）

| 项 | 结果 |
|---|---|
| 素材目录 | `D:\01-development\001-Project\Modern tiles_Free`（64 个 PNG，8 个目录） |
| 素材授权 | `LICENSE.txt`：**仅允许非商业使用**，禁止商用、禁止转售。见第 13 节 |
| Python | 3.11.5（`D:\00-Software\Anaconda3\python.exe`） |
| Pillow / numpy / scipy | 10.0.1 / 1.24.3 / 1.11.3（已安装，无需额外安装） |
| Tiled | 原本**未安装** → 已通过 `winget install --id Tiled.Tiled -e` 安装 **1.12.2**（`C:\Program Files\Tiled\tiled.exe`） |
| 素材索引 / 独立家具图 | 素材包**没有**提供：没有独立 PNG、没有 atlas/.tsx/.tps 索引 → 必须自行切图（已完成，见第 3 节） |

素材包结构（递归扫描结果，详见 `reports/asset_scan.md`）：

```text
Modern tiles_Free/
├─ Interiors_free/16x16/Interiors_free_16x16.png     256x1424  家具/门窗/装饰/小道具
├─ Interiors_free/16x16/Room_Builder_free_16x16.png  272x368   墙壁(64x32)+地板(48x32)，16px 网格
├─ Interiors_free/32x32/、48x48/                     与 16px 版逐像素完全相同，只是 2x/3x 最近邻放大（脚本已验证）
├─ Characters_free/                                  角色动画条（用于 Animation 类别）
└─ Old/、free_overview.png                          旧版素材与总览图，未使用
```

**原生像素规格 = 16px**（32/48 目录是放大副本，一律忽略，避免重复素材与糊图）。

---

## 2. 目录结构

```text
PixelSceneWorkshop/
├─ source_assets/          # 原素材包的说明与清单（不复制、不改动原图）
├─ assets/
│  ├─ tilesets/            # 生成：floors_48x32.png / walls_64x32.png / walls_vertical_32x64.png
│  ├─ furniture/           # 生成：独立家具与门窗 PNG（透明背景）
│  ├─ decorations/         # 生成：地毯/挂画/盆栽/台灯…（含拼合窗帘）
│  ├─ items/               # 生成：信件/书/面包/番茄…小道具
│  ├─ animation/           # 生成：角色动画条
│  ├─ review/              # 生成：切图质检图（contact sheet、带 assetId 的标注图）
│  └─ asset_index.json     # 生成：素材索引（277 条，其中 56 条已人工命名）
├─ tiled/
│  ├─ project.tiled-project    # 自定义类 / 枚举 / 图块集清单
│  ├─ tilesets/                # floors.tsx walls.tsx walls_vertical.tsx room_builder_16.tsx interiors_objects.tsx
│  ├─ templates/               # 39 个 .tx 对象模板（预置 Interactable 全部字段）
│  └─ maps/                    # example_house.tmx、template_room.tmx
├─ tools/                  # 全部脚本（见第 4 节）
├─ exports/example_house/  # background.png / foreground.png / scene.json / objects/*.png
├─ preview/                # 浏览器预览页（index.html + app.js + style.css）
├─ configs/                # project.json / extract_config.json / asset_names.json / prefabs.json / curation_seed.json
├─ reports/                # 扫描、切图、校验、自检报告
├─ requirements.txt · setup.bat · start_preview.bat
```

---

## 3. 素材预处理与自动切图

### 3.1 思路：不做「固定网格切碎」

素材包是**手工排布的 sprite sheet**，家具尺寸不规则（32x48 的床、64x32 的厨房台面、96x32 的长桌…），
固定 16px 网格切会把它切成碎片。`tools/extract_sprites.py` 的做法：

1. 读 alpha 通道，用 **8-连通区域标记**（`scipy.ndimage.label`）找出每一件独立素材的连通块；
2. 取连通块的**紧致包围盒**，再**向外对齐到 16px 网格**（保留原有贴图对齐关系与透明边距）；
3. 裁切时**只保留该连通块的像素**，把邻接素材的像素涂透明 → 对齐网格不会"偷"到旁边的图；
4. **跨多格家具自然保持完整**（床、书柜、沙发、厨房柜全部是一次性切出的整件）；
5. 触碰素材表右/下边界的连通块（免费版裁切导致的不完整素材）**不强行切**，记入 `reports/extraction_report.json` 的 `truncated` 列表（本次 9 个）；
6. 面积过小的碎片（<24px）丢弃；
7. 每件素材记录 `sourcePath + sourceRect`，并计算 `pivot`（默认底部中心）与 `footprint`（底部接触面积估算，可人工修正）。

### 3.2 命名与人工确认

自动切出的素材先按尺寸启发式分类，标记 `needsReview: true`。
人工（本次）确认了 **56 个** 会用到的素材，写入 `configs/asset_names.json`（以 `源图 x,y,w,h` 为 key），
再重跑切图即可得到稳定 ID（`fur_bed_wood_02`、`deco_rug_green_01`、`item_letter_01` …）。

```bash
python tools/curate.py            # 把 configs/curation_seed.json（按 assetId）转成 sourceRect 键
python tools/extract_sprites.py   # 重新切图，同名 key 自动应用人工命名
```

其余 **221 个**素材保留自动 ID（`it_<y>_<x>`）并标记 `needsReview`，**没有乱猜名字**。

### 3.3 修正切图 / 质检

* 质检图：`assets/review/contact_*.png`（分类总览）、`assets/review/sheet_overlay/chunk0*.png`
  （原图 4 倍放大，每个素材框上直接标 assetId，便于挑图）。
* 改错：直接编辑 `configs/asset_names.json` 里对应 `x,y,w,h` 条的 `name / category / tags / pivot / footprint`，
  或把该 key 放进 `skip` 数组跳过，然后重跑 `extract_sprites.py`（`--clean` 可先清空旧图）。
* 多块拼一体的家具（沙发/窗帘这种模块化素材）：`configs/prefabs.json` 声明由哪些素材按 `dx` 拼合，
  `tools/compose_prefabs.py` 生成一张**完整透明 PNG**（只拼接原始像素，不重绘）。

### 3.4 类别

`Floor / Wall / Door & Window / Furniture / Decoration / Item / Animation`。
本次分布：Floor 9、Wall 8、Door & Window 4、Furniture 73、Decoration 13、Item 167、Animation 3（共 277，其中 56 条已人工命名）。

### 3.5 asset_index.json 字段

```json
{
  "assetId": "fur_desk_green_01",
  "name": "深绿书桌",
  "category": "Furniture",
  "tags": ["desk", "study", "writing", "table", "curated"],
  "path": "assets/furniture/fur_desk_green_01.png",
  "width": 32, "height": 32,
  "sourcePath": "Interiors_free/16x16/Interiors_free_16x16.png",
  "sourceRect": { "x": 576, "y": 576, "width": 32, "height": 32 },
  "pivot": { "x": 16, "y": 32, "mode": "bottom-center" },
  "footprint": { "x": 0, "y": 16, "width": 32, "height": 16, "tiles": [2.0, 1.0] },
  "curated": true, "needsReview": false
}
```

---

## 4. 脚本一览

| 脚本 | 作用 |
|---|---|
| `tools/scan_assets.py` | 递归扫描素材包：尺寸/透明通道/颜色数/重复放大版本/授权，输出 `reports/asset_scan.{json,md}` |
| `tools/extract_sprites.py` | 连通域切图 + 命名覆盖 + 索引生成 + 质检图 |
| `tools/curate.py` | 把 curation seed（按 assetId）转成 sourceRect 命名表 |
| `tools/compose_prefabs.py` | 模块化素材拼成完整家具（窗帘等） |
| `tools/build_tilesets.py` | 生成墙/地板图集、5 个 .tsx、project 文件、39 个 .tx 模板、空房间模板 |
| `tools/make_demo_scene.py` | 通过 API 生成示例小屋地图（代码即场景） |
| `tools/export_scene.py` | 导出 background/foreground/objects/scene.json（`--all` 导出全部地图） |
| `tools/validate_scene.py` | 校验地图或导出结果（GID、引用、越界、重叠、重复 ID） |
| `tools/scene_api.py` | **面向 AI 的结构化接口**（命令行 JSON I/O，见第 8 节） |
| `tools/api_server.py` | 同一套接口的 HTTP JSON 版本 |
| `tools/selfcheck.py` | 43 项验收自检（当前 43/43 通过） |
| `export.bat` | 一键导出 + 校验（日常改完图就跑这个，不会覆盖手改内容） |
| `tools/annotate_sheet.py` / `tools/gallery.py` | 人工/AI 挑图辅助（标注图、缩略图墙） |

运行方式（都在项目根目录）：

```bash
python tools/scan_assets.py
python tools/extract_sprites.py
python tools/compose_prefabs.py
python tools/build_tilesets.py
python tools/make_demo_scene.py
python tools/export_scene.py --map tiled/maps/example_house.tmx
python tools/validate_scene.py --map tiled/maps/example_house.tmx --scene exports/example_house/scene.json
python tools/selfcheck.py
```

或直接双击 **`setup.bat`**（检查依赖 → 扫描 → 切图 → 建 Tiled 工程 → 生成场景 → 导出）。

---

## 5. Tiled 工程

打开方式：Tiled → 文件 → 打开项目 → `tiled/project.tiled-project`（会自动带上图块集与自定义类）。

### 5.1 图块集（全部为外部 .tsx）

| 文件 | 类型 | Tile Size | 说明 | firstgid |
|---|---|---|---|---|
| `floors.tsx` | Based on Tileset Image | **48x32**，3 列，margin 0 / spacing 0 | 9 种地板图案（红砖/奶白方砖/薄荷/石板/人字拼/4 种地毯） | 1 |
| `walls.tsx` | Based on Tileset Image | **64x32**，1 列 | 8 种墙面（含踢脚线），横向平铺 | 10 |
| `walls_vertical.tsx` | Based on Tileset Image | **32x64**，1 列 | 同上 8 种墙纸旋转 90°，用作竖直隔墙 | 18 |
| `room_builder_16.tsx` | Based on Tileset Image | **16x16**，17 列 | 原始 Room_Builder 全表（391 格），每格带 `coverage/kind` 属性，供自由取用 | 26 |
| `interiors_objects.tsx` | **Collection of Images** | 每格独立尺寸 | 39 件独立家具/装饰/道具/门窗，`objectalignment=bottomleft` | 417 |

> 为什么地板/墙不是 16x16？实测这两种图案**不是 16px 周期**（脚本用像素比较验证过），
> 强行切成 16x16 会出现明显接缝。因此保留美术本来的 48x32 / 64x32 单元：
> 一个笔刷格 = 一块完整图案，图案内部无缝，平铺时按单元对齐即可（示例地图即如此绘制）。
> 16px 仍是**逻辑网格**（地图 tile size 16、家具锚点、碰撞都按 16px 算）。

### 5.2 图层规范（`template_room.tmx` 与 `example_house.tmx` 均遵守）

| # | 图层 | 类型 | 用途 |
|---|---|---|---|
| 1 | Floor | Tile Layer | 地板（48x32 图案块） |
| 2 | Walls | Tile Layer | 顶部墙带 + 竖向隔墙 |
| 3 | GroundDecoration | Tile Layer | 地毯等地面装饰（Collection 图块，直接烘焙进背景） |
| 4 | Furniture | Object Layer | 独立家具（一个家具 = 一个对象） |
| 5 | Items | Object Layer | 信件、书、食物等小物品（画在家具之上，解决"桌面物品"层级问题） |
| 6 | Foreground | Object Layer | 前景遮挡物，默认烘焙进 `foreground.png`；加 `dynamic=true` 则保留为独立对象 |
| 7 | Hotspots | Object Layer | 无贴图的交互区域（矩形/多边形） |

### 5.3 自定义类 Interactable（project.tiled-project → Property Types）

`Interactable`（class，橙色）：`objectId(string)`、`displayName(string)`、`interactable(bool=true)`、
`highlightType(enum HighlightType: none/outline/bright)`、`interactionType(enum InteractionType: investigate/pickup/dialogue/transition)`、
`hitTestType(enum HitTestType: alpha/rectangle/polygon)`、`eventId(string)`、`conditionId(string)`、
`repeatable(bool=true)`、`visible(bool=true)`、`sortingOrder(int=0)`、`stateId(string=default)`。

* 所有家具对象的 `类(class)` 都是 `Interactable`，在属性面板里直接下拉/勾选；
* `tiled/templates/*.tx`（39 个）为每件家具预置了上述 12 个字段的默认值：在 Tiled 的 **模板面板**（视图 → 视图 → 模板）
  里把模板拖进地图即可，不用每次重填。

### 5.4 摆放约定（避免 Tiled 与导出的位置不一致）

* 家具图块集 `objectalignment = bottomleft` → **Tiled 里对象坐标 = 贴图左下角**；
* 摆放时把家具"脚底"对到地面格线上，导出后位置与 Tiled 完全一致；
* `pivot`（默认底部中心）只作为**渲染锚点建议**写给引擎，不改变对象坐标。

---

## 6. 坐标规范与引擎换算

| 概念 | 约定 |
|---|---|
| 地图坐标 | 正交、原点**左上**、+x 右、+y 下、单位 px |
| 图块绘制 | 图块**左下角**对齐所在格子的左下角（Tiled 对大图块的默认行为；`floors.tsx` 48x32 即按此对齐） |
| 对象坐标（Tiled 原始） | `tiledX/tiledY` = 贴图**左下角** |
| 对象矩形（scene.json） | `x,y` = 贴图**左上角**，`width/height` = 贴图尺寸，可直接 `drawImage` |
| 渲染锚点 | `pivot = {x, y, mode:"bottom-center"}`，`pivot.world` = 该锚点在地图上的像素坐标 |
| 深度排序 | `layerIndex`（0=Floor…6=Hotspots）→ `sortY`（脚底 y）→ `sortingOrder`；最终顺序写在 `renderIndex` |

换算到其他引擎：

```text
Unity / Godot (y-up, 原点左下):
  y_up_rect_top = imageHeight - (y + height)        // 用 x,y,width,height 时
  y_up_anchor   = imageHeight - tiledY              // 用 tiledX/tiledY 时
  world_pos     = (x / PPU, y_up / PPU)，PPU = 16（或缩放后）
Phaser / Pixi (y-down, 原点左上): 直接用 x, y, width, height
基于脚底对齐的引擎: 把对象定位到 (pivot.world.x, pivot.world.y)，贴图 origin 设为 (0.5, 1.0)
```

---

## 7. 导出（`tools/export_scene.py`）

输出 `exports/example_house/`：

```text
background.png   704x352   Floor + Walls + GroundDecoration 烘焙而成（不含可交互/可变状态家具）
foreground.png   704x352   只有 Foreground 图层中"静态前景"对象（本示例=前景盆栽）；否则全透明
objects/<assetId>.png     每个素材只导出一次（26 个文件，被 27 处对象引用 → 同素材复用）
scene.json
export_report.json
```

`scene.json` 主要字段：

```jsonc
{
  "schemaVersion": 1,
  "sceneId": "example_house",
  "sceneName": "示例小屋（卧室 / 厨房 / 客厅）",
  "tileSize": 16,
  "mapSize": { "tilesW": 44, "tilesH": 22, "pxW": 704, "pxH": 352 },
  "imageSize": { "width": 704, "height": 352 },
  "backgroundImage": "background.png",
  "foregroundImage": "foreground.png",
  "objectImageRoot": "objects/",
  "coordinateSystem": { "...": "见第 6 节，运行时可直接读" },
  "layers": [ { "name": "Floor", "type": "tile", "purpose": "地板" }, "..." ],
  "objects": [
    {
      "objectId": "obj_desk_01", "tiledObjectId": 22,
      "name": "深绿书桌", "layer": "Furniture", "layerIndex": 3,
      "assetId": "fur_desk_green_01", "type": "Interactable",
      "x": 624, "y": 80, "width": 32, "height": 32,     // 左上角（画布坐标）
      "tiledX": 624, "tiledY": 112,                    // 左下角（Tiled 原始值）
      "pivot": { "x": 16, "y": 32, "mode": "bottom-center", "world": { "x": 624, "y": 80 } },
      "sortY": 112, "sortingOrder": 0, "renderIndex": 15,
      "visible": true, "scale": 1, "rotation": 0,
      "flip": { "h": false, "v": false, "d": false },
      "interactable": true, "highlightType": "outline",
      "interactionType": "investigate", "hitTestType": "alpha",
      "eventId": "ev_desk_note", "conditionId": "", "repeatable": true, "stateId": "default",
      "image": "objects/fur_desk_green_01.png",
      "hasAlpha": true,
      "hitArea": null,                                  // Hotspots 会是 rectangle / polygon
      "footprint": { "x": 0, "y": 16, "width": 32, "height": 16, "tiles": [2.0, 1.0] }
    }
  ],
  "stats": { "objects": 29, "interactable": 23, "bakedForegroundObjects": 1, "uniqueImages": 26 }
}
```

### Alpha 方案

* **不额外生成 Alpha Mask**：独立 PNG 自带透明通道，引擎直接 `getImageData/drawImage` 使用；
* `hasAlpha` 字段在导出时已检查（全书桌等少数满格小图会是 `false`，此时引擎应回退矩形命中）；
* 描边/提亮：预览页用「8 方向膨胀 alpha 轮廓 + 原图覆盖」实现，等价于 Shader 的 outline；
  引擎侧用同一张 PNG 的 alpha 采样即可（`scene.json` 不需要提供额外资源）。

### Tiled 侧注意事项（已实现）

* GID 取低 29 位，翻转位 `0x80000000/0x40000000/0x20000000` 会被解析并写入 `flip`；
* 外部 tileset 引用、图片相对路径、`objectalignment` 全部按 Tiled 实际行为处理；
* 读图块数据支持 Tiled 的四种编码：`csv`、`base64`、`base64+zlib`、`base64+gzip`（`zstd` 需装 `zstandard`），
  所以在 Tiled 里改完保存（默认 base64+zlib）后仍能直接导出。

---

## 8. AI / 脚本接口

`tools/scene_api.py` 的每个命令都输出 JSON，可被 agent 直接串联：

```bash
# 查素材库
python tools/scene_api.py assets --category Furniture --tags bed --text 床 --limit 5
python tools/scene_api.py asset --id fur_bed_wood_02

# 新建房间（自动铺地板 + 顶部墙带 + 左右墙），可指定地板/墙样式
python tools/scene_api.py create-room --id room_a --name 房间A --w 12 --h 10 \
       --floor floor_tile_mint --wall wall_cream --out tiled/maps/room_a.tmx

# 加/移动/删除对象，改交互属性
python tools/scene_api.py add-object --map tiled/maps/room_a.tmx --asset fur_bed_wood_02 \
       --tx 2 --ty 8 --props "{\"eventId\":\"ev_bed_rest\"}"
python tools/scene_api.py move-object --map tiled/maps/room_a.tmx --id obj_fur_bed_wood_02_01 --tx 4 --ty 8
python tools/scene_api.py set-props --map tiled/maps/room_a.tmx --id obj_fur_bed_wood_02_01 \
       --props "{\"interactable\":false,\"visible\":true}"
python tools/scene_api.py remove-object --map tiled/maps/room_a.tmx --id obj_fur_bed_wood_02_01

# 保存 / 校验 / 导出 / 查询
python tools/scene_api.py list --map tiled/maps/example_house.tmx --layer Furniture
python tools/scene_api.py validate --map tiled/maps/example_house.tmx
python tools/scene_api.py export --map tiled/maps/example_house.tmx
```

Python 侧（同一套实现，`tools/psp/api.py`）：

```python
from psp.api import SceneAPI
api = SceneAPI.create("room_b", "房间B", 20, 14)
api.fill_floor(2, 2, 17, 13, "floor_brick_red")
api.add_wall_band(0, 0, 19, "wall_terracotta")
api.place_object("fur_sofa_brown_01", tx=6, ty=9)
api.set_properties("obj_sofa", {"eventId": "ev_sofa_rest"})
api.save("tiled/maps/room_b.tmx")
print(api.export())
```

HTTP 版（可选，便于将来的自然语言层调用）：

```bash
python tools/api_server.py --port 8018
curl http://127.0.0.1:8018/assets?category=Furniture
curl -X POST http://127.0.0.1:8018/command -d "{\"command\":\"list\",\"args\":{\"map\":\"tiled/maps/example_house.tmx\"}}"
```

场景生成逻辑全部在 `tools/psp/`（`api.py` / `exportcore.py` / `tiledio.py`），**与 Tiled 界面完全解耦**。

---

## 9. 预览工具

```bash
双击 start_preview.bat        # 起 http://127.0.0.1:8017 并自动打开浏览器
# 或者 python -m http.server 8017 --bind 127.0.0.1
```

`preview/index.html` 读取 `exports/<scene>/scene.json` + `background.png` + `foreground.png` + `objects/*.png`，
不依赖任何游戏引擎。功能对应验收项：

| 功能 | 实现 |
|---|---|
| 像素清晰 | `image-rendering: pixelated` + `imageSmoothingEnabled=false`，缩放只用整数倍（1x–6x，Ctrl+滚轮或 +/−） |
| 还原场景 | 按 `renderIndex` 依次绘制 background → 对象 → foreground |
| 悬停描边 | alpha 轮廓膨胀 1px（outline）/ 叠加提亮（bright） |
| Alpha 命中 | 每个素材的 alpha 缓存成 `ImageData`，鼠标坐标换算到贴图局部像素后查表 |
| 重叠优先 | 从 `renderIndex` 最大（最上层）往下找第一个命中 |
| 离开取消 | `mouseleave` / 未命中即清除高亮 |
| 点击提示 | 右侧面板显示 name / objectId / eventId / interactionType / hitTestType / 坐标 + 操作日志 |
| 检测区域 | 勾选「显示检测区域」画虚线框并半透明染色真正参与命中的像素；「显示占地」画 footprint |
| 拾取移除 | `interactionType=pickup` 且 `repeatable=false` 的对象点击后从场景移除，「重置场景」恢复 |

底部状态栏实时显示 `(世界坐标) → 对象名 · objectId · event=...`，便于核对数据。

**改完地图后**：`python tools/export_scene.py` → 浏览器刷新（Ctrl+F5）即可看到更新（预览不缓存 scene.json）。

---

## 10. 示例场景（`tiled/maps/example_house.tmx`）

44x22 格（704x352 px），三间房：卧室 / 厨房 / 客厅，30 个对象（29 个独立对象 + 1 个烘焙前景），23 个可交互。

| 房间 | 内容 |
|---|---|
| 卧室（左） | 木制单人床、紫色梳妆台、红色台灯、木制双门衣柜、五斗柜、红框窗户、木门、风景画、绿色地毯、盆栽 |
| 厨房（中） | 厨房操作台、柴火炉灶、木制餐具柜、六人餐桌、面包、番茄、水杯、木箱、小方毯、盆栽 |
| 客厅（右） | 棕色沙发、矮木桌、彩色书架、深绿书桌、棕色木椅、信件、地球仪、世界地图挂画、蓝天窗户、红纹地毯、前景盆栽（烘焙进 foreground.png） |

三个"必做"交互（其余为演示用）：

| objectId | 名称 | interactionType | eventId | 说明 |
|---|---|---|---|---|
| `obj_desk_01` | 深绿书桌 | investigate | `ev_desk_note` | 点击调查桌面线索 |
| `obj_bookshelf_01` | 彩色书架 | investigate | `ev_bookshelf_clue` | 点击获取线索 |
| `obj_letter_01` | 信件 | pickup | `ev_letter_pickup` | 点击拾取，`repeatable=false` → 预览中消失 |

另有 `transition`（门）、`dialogue`（衣柜/地球仪）、`none`（纯装饰）三种类型，以及两个 Hotspot（无贴图交互区，矩形/alpha 各一）。

---

## 11. 验收对照

| # | 要求 | 状态 | 证据 |
|---|---|---|---|
| 1 | Tiled 能直接打开示例场景 | ✅ | 已实际用 Tiled 1.12.2 打开 `project.tiled-project` + `example_house.tmx`，无报错，5 个 tileset 与 7 个图层正常 |
| 2 | 可用笔刷画墙/地板 | ✅ | `floors.tsx`(48x32)、`walls.tsx`(64x32)、`walls_vertical.tsx`(32x64) 均为 Based on Tileset Image，Margin/Spacing=0，Tile Size 正确；示例地图即用其绘制 |
| 3 | 完整家具独立摆放 | ✅ | `interiors_objects.tsx` 为 Collection of Images（39 格），每个家具是一个对象（`Furniture` 层） |
| 4 | 可直接配置交互属性 | ✅ | `Interactable` 类 + 3 个枚举 + 39 个 `.tx` 模板；Tiled 属性面板已验证显示全部字段 |
| 5 | 一键导出 | ✅ | `python tools/export_scene.py`（一条命令，含校验） |
| 6 | 浏览器预览完整场景 | ✅ | 已在 Edge 实测 `http://127.0.0.1:8017/preview/index.html` |
| 7 | 悬停桌子只有桌子高亮 | ✅ | 实测：书桌 1px 黄色描边，其他对象不受影响（`reports/preview_hover.png` 为实测截图放大） |
| 8 | 透明区域不误触发 | ✅ | 实测：桌角/桌腿间透明像素命中为空，状态栏显示"无对象" |
| 9 | 点击触发事件提示 | ✅ | 实测：面板显示 `obj_desk_01 / ev_desk_note`，日志记录点击 |
| 10 | 改图重导出后预览更新 | ✅ | 重跑 `make_demo_scene.py` + `export_scene.py` 后刷新即更新（本次反复验证多次） |
| 11 | 新增家具不用改加载器 | ✅ | 预览/导出全部由 `scene.json` 的 `assetId/image/renderIndex` 驱动，新增家具只需导出 |
| 12 | 脚本有运行方法且不破坏原素材 | ✅ | 全部为读原素材 + 写生成目录；`scan_assets.py` 只读；`selfcheck.py` 43/43 |

`python tools/selfcheck.py` 当前输出：**43/43 PASS**（详见 `reports/selfcheck.json`）。

---

## 12. 尚未解决的问题 / 需要人工处理的事

1. **素材是免费版（约 1%）**：没有冰箱、浴缸、电视等；部分素材在原表右/下边界被裁断（9 个），已跳过未切。
2. **221 个自动素材未命名**：`asset_index.json` 中 `needsReview: true`。它们可用（有尺寸/类别/坐标），
   但名字是 `it_<y>_<x>`。命名方式见 3.3，属于人工（或后续 AI 视觉标注）工作。
3. **地板/墙以 48x32、64x32 为图块单位**：因为图案不是 16px 周期。好处是原生无缝，代价是"一格 = 一块图案"
   （一个房间宽度需按 3 格、高度按 2 格对齐）。若想要 16x16 逐格笔刷，需要美术提供 16px 周期版本，本工具不伪造。
4. **墙段接缝**：源素材每 64px 自带竖向分隔线（画师设计），平铺后能看到；不是拼接错误。
5. **footprint 是估算值**：由底部若干行的 alpha 宽度推算，用于重叠检查与摆放参考；精确碰撞体需要人工在
   `asset_names.json` 里覆盖 `footprint`。
6. **没有碰撞层/寻路数据**：Hotspots 只是交互区域，不是物理碰撞。
7. **预览的拾取移除只在本次会话生效**：刷新即恢复（避免误改导出数据）。
8. **`zstd` 压缩的 TMX 需要额外装 `zstandard`**（Tiled 里手动选择该压缩时才会遇到）。
9. **对象模板未做拖拽实测**：`.tx` 已按 Tiled 1.10+ 格式生成（39 个），Tiled 能列出；但"拖模板进地图"这一步
   需要人工在 Tiled 模板面板里操作一次确认（GUI 拖拽不在本次自动化范围内）。
10. **32x32/48x48 素材副本未使用**（已验证是 16px 的 2x/3x 放大），如需要高分辨率导出可改用它们，但会破坏统一 16px 网格。

---

## 13. 素材授权（必读）

`Modern tiles_Free/LICENSE.txt` 原文：

```text
FREE VERSION LICENSE:
CAN:      YOU CAN USE THE ASSET IN NON COMMERCIAL PROJECTS
          YOU CAN EDIT THE SPRITES AND USE THEM IN NON COMMERCIAL PROJECTS
CAN'T:    YOU CAN'T USE THE ASSET IN COMMERCIAL PROJECTS
          YOU CAN'T EDIT THE SPRITES AND USE THEM IN COMMERCIAL PROJECTS
          YOU CAN'T EDIT AND RESELL THE SPRITES
```

→ 本工具链产出的所有图（切图、图集、导出 PNG）**仅可用于非商业项目**；
原始素材目录 `Modern tiles_Free` **未被写入或删除任何文件**（所有脚本只读该目录，输出到本项目）。

---

## 14. 快速排错

| 现象 | 处理 |
|---|---|
| `setup.bat` 报素材目录不存在 | 改 `configs/project.json` 的 `sourceRoot`，或设环境变量 `PSP_SOURCE_ROOT` |
| Tiled 打开地图提示找不到 tileset | 用 `tiled/project.tiled-project` 打开（不要单独双击 .tmx），路径是相对 `tiled/maps/` 的 |
| 预览空白 / 控制台 404 | 必须用 `start_preview.bat`（http），不能直接双击 `index.html`（file:// 无法 fetch） |
| 家具在 Tiled 里的位置和导出不一致 | 检查是否用了 `objectalignment=bottomleft` 的图块集，且对象坐标是贴图左下角 |
| 新增家具后 Tiled 里看不到 | 先在 `configs/asset_names.json` 命名 → `extract_sprites.py` → `build_tilesets.py` |
| `setup.bat` 只跑一行就结束 | 本机 PATH 里 `python` 是 `Scripts\python.bat` 转发脚本，批处理必须用 `call python`（本项目已改好）；旧版脚本请更新 |

---

## 15. 日常编辑流程（Tiled 改图 → 导出 → 预览）

> 只在 Tiled 里改图，**不要**再跑 `setup.bat` / `make_demo_scene.py`：那两个会用代码重新生成 `example_house.tmx`，把手改内容覆盖掉。
> 想保留示例场景又要大改，先 `文件 → 另存为` 成 `tiled/maps/my_room.tmx`，之后用 `export.bat my_room`。

### 15.1 打开

Tiled → 文件 → 打开项目 → `tiled/project.tiled-project` → 双击 `maps/example_house.tmx`。
右下角「图块集」应有 5 个页签：`floors`、`interiors_objects`、`room_builder_16`、`walls`、`walls_vertical`；
右上角「图层」应是 Floor → Walls → GroundDecoration → Furniture → Items → Foreground → Hotspots。

打开 **视图 → 对齐到网格**（Snap to Grid），网格 16px；家具"脚底"对到格线上，位置就不会歪。

### 15.2 画地板 / 墙（Tile Layer）

| 要画什么 | 选哪个图层 | 选哪个图块集 | 一个图块覆盖 | 点击位置 |
|---|---|---|---|---|
| 地板 | Floor | `floors`（48x32） | 向上 1 行、向右 2 列 | 想让这块图案**底行**所在的格子 |
| 顶部墙面 | Walls | `walls`（64x32） | 向上 1 行、向右 3 列 | 墙带的**下沿**那一行 |
| 竖向隔墙 | Walls | `walls_vertical`（32x64） | 向上 3 行、向右 1 列 | 隔墙的**底端**那一行 |

Tiled 把大于格子的图块按**左下角**对齐点击的格子，所以"点哪里"要按上表来，否则会整体偏一格。
同一块地板按 3 列 × 2 行的节奏连续点，图案才是无缝的（源素材的图案周期就是 48x32）。

### 15.3 摆家具（Object Layer）

两种方式，效果一样（都是"一件家具 = 一个对象"）：

* **方式 A（直接放图块）**：点中 `Furniture` 图层 → 图块集切到 `interiors_objects` → 点中某件家具 → 在地图上单击。
* **方式 B（用模板）**：视图 → 视图 → 模板，把 `tiled/templates/*.tx` 拖进地图；模板已预置 12 个 Interactable 字段，不用每次重填。
  （模板对象在 TMX 里是"稀疏对象 + template 引用"，导出脚本已支持解析并回填 gid/尺寸/默认属性，这一点做过实测。）

放到 **Items** 层的物品会画在 Furniture 之上 —— 桌面上的信件/书/杯子就放这一层，不会被桌子盖住。
**Foreground** 层的对象默认烘焙进 `foreground.png`；想让它仍然是可单独隐藏/移动的运行时对象，就给它加布尔属性 `dynamic=true`。
**Hotspots** 层用矩形工具拖一块区域，做无贴图的交互区。

### 15.4 改交互属性

选中对象 → 左侧「属性」面板：

1. `名称`：给策划看的名字（也会写进 `displayName` 的默认值）；
2. `类`：`Interactable`（不要改，改成别的导出会按普通对象处理）；
3. 「自定义属性」里逐项填：
   * `objectId`：**场景内唯一**（重复会被 `validate_scene.py` 报错）
   * `displayName` / `interactable` / `highlightType`(下拉) / `interactionType`(下拉) / `hitTestType`(下拉)
   * `eventId` / `conditionId` / `repeatable` / `visible` / `sortingOrder` / `stateId`

改完 `Ctrl+S` 保存。

### 15.5 导出 + 预览

```text
双击 export.bat                  # 导出 example_house 并自动校验（等价于下面两条命令）
python tools/export_scene.py --map tiled/maps/my_room.tmx --out exports/my_room
python tools/validate_scene.py --map tiled/maps/my_room.tmx --scene exports/my_room/scene.json
```

然后浏览器 **Ctrl+F5** 刷新预览页即可看到变化（`scene.json` 不走缓存）。
新增的场景会出现在预览页左上角的下拉列表里（`exports/index.json` 自动维护）。

### 15.6 三个容易踩的坑

1. **不要拖对象四角的缩放手柄**：那会改对象的 `width/height`，导出时被当作目标渲染尺寸，家具会被拉变形。要换大小请换素材。
2. **不要把对象拖出地图**：导出会给出越界警告（对象仍会导出，但引擎里会画在画面外）。
3. **新增/删除家具素材会改变 gid**：`configs/asset_names.json` 命名 → `extract_sprites.py` → `build_tilesets.py` 之后，图块集里家具的顺序可能变化，
   旧地图里的对象会指向错误的贴图。做法：先建好素材再做地图；或改完素材后在 Tiled 里逐个重新点一遍对象。
