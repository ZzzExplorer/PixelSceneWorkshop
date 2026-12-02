# source_assets — 原始素材说明

本目录**不存放、不复制**原始素材，只记录来源与清单。原始素材始终原地只读：

```
D:\01-development\001-Project\Modern tiles_Free
```

所有脚本对它的访问方式只有「读」，从不写入、改名或删除（唯一写操作都发生在 `PixelSceneWorkshop/` 内）。

## 授权

`Modern tiles_Free/LICENSE.txt`：

```
FREE VERSION LICENSE:
CAN:    YOU CAN USE THE ASSET IN NON COMMERCIAL PROJECTS
        YOU CAN EDIT THE SPRITES AND USE THEM IN NON COMMERCIAL PROJECTS
CAN'T:  YOU CAN'T USE THE ASSET IN COMMERCIAL PROJECTS
        YOU CAN'T EDIT THE SPRITES AND USE THEM IN COMMERCIAL PROJECTS
        YOU CAN'T EDIT AND RESELL THE SPRITES
```

→ **只能用于非商业项目**。本项目生成的所有 PNG / 图集 / 导出图同样受此限制。

## 用到的文件

| 文件 | 用途 |
|---|---|
| `Interiors_free/16x16/Interiors_free_16x16.png` | 切图来源：家具 / 门窗 / 装饰 / 小道具（原生 16px） |
| `Interiors_free/16x16/Room_Builder_free_16x16.png` | 墙段(64x32)、地板块(48x32) → 生成 `assets/tilesets/*.png` |
| `Characters_free/Adam_idle_anim_16x16.png` 等 3 个 | Animation 类别（24 帧动画条） |

## 未使用的文件

* `Interiors_free/32x32/`、`48x48/`：经逐像素比对确认为 16px 版本的 2x / 3x 最近邻放大，使用会造成重复素材并破坏统一网格。
* `Characters_free/*_16x16.png`（整张 RPG Maker 角色表）、`Old/`、`free_overview.png`：与本次室内场景无关。

## 清单

完整的文件级清单（路径、尺寸、模式、alpha、颜色数、sha1、重复放大结论）见
`reports/asset_scan.json`，可读版见 `reports/asset_scan.md`（由 `python tools/scan_assets.py` 生成）。
