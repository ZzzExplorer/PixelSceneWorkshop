# 远山修道院地图交付说明

## 打开与位置

在 Tiled 中打开 `tiled/maps/` 下的 `New_*.tmx`。地图采用 16×16 网格，所用外部 TSX 和图片均按相对路径引用。`reports/new_maps_preview/` 为 Tiled 命令行实际渲染；`reports/new_maps_comparison/` 为对应参考和实际效果并排图。后花园与正门没有指定的场景截图，因此对照图左侧注明无参考。

## 场景与连接

- `New_garden`：中央花园，连接教学楼入口大厅、礼拜堂、食堂、宿舍区走廊、正门及大礼堂。
- `New_school_center`：教学楼入口大厅；从这里进入 `New_school_building` 教学楼走廊。走廊连接五间教室与办公室。
- `New_classroom`、`New_classroom_02` 至 `_05`：五间教室；`New_office`：办公室。
- `New_corridor`：宿舍区走廊；`New_dormitory`、`New_dormitory_02` 至 `_10`：十间宿舍。每间宿舍另有侧门连至 `New_rear_garden`。
- `New_hall`：礼拜堂；`New_cafeteria`：食堂；`New_grand_auditorium`：带舞台及球场的大礼堂；`New_main_gate`：正门。
- 修士区、图书馆依照最新要求不制作，也没有可用出口。

## 图层数据

`Collision` 是矩形碰撞范围；`Entrance` 的 `targetMap` 和 `targetEntrance` 指向目标地图和目标出生点；`SpawnPoint` 的 `entranceId` 供目标入口使用；`Interaction` 记录 `action` 和 `objectId`。这些功能图层默认隐藏，打开 Tiled 图层可见性即可编辑。渲染图不包含它们的轮廓。

## 检查和预览

- `python tools/validate_monastery_maps.py` 检查相对资源路径、实际图块编号、对象 ID、图层数据、双向目标、出生点与交互点，并以 12×12 像素碰撞框检查从出生点到所有出口的连通性。
- `python tools/render_monastery_maps.py` 运行本机 Tiled 的 `tmxrasterizer.exe` 并生成预览和并排图。脚本默认 Tiled 安装在 `C:\Program Files\Tiled`。
- 现有 `python tools/export_scene.py --map tiled/maps/New_garden.tmx` 可导出新地图；25 个新场景也已导出到 `exports/`。导出图由 Tiled 渲染，`scene.json` 的 `navigation` 保存碰撞、入口、出生点和交互矩形；交互矩形同时作为项目预览中的热点。导出的画面是扁平图像，正式游戏需要以可编辑 TMX 或分层数据实现角色前后遮挡。
- 双击 `start_monastery_preview.bat` 可打开本地漫游页。方向键/WASD 移动，接触入口自动切换，E 查看附近交互点。此页是用于检查地图的轻量预览，事件提示和场景切换需由正式游戏按照图层属性接入；它不是完整游戏实现。

对照图保留参考的主要布局及对象，但根据拓扑增加了中央花园的第六个出口、走廊中的全部房门，以及宿舍通往后花园的侧门；没有复制参考截图作为地图背景。办公室、礼拜堂、室外植被等使用了可独立复用的补充像素素材。教室和宿舍以同一功能布局为基础，调整了桌面和床品的细节。

自动检查显示 25 张地图、11 个外部图块集无引用或连通性错误；66 个入口均检查了配对出生点和附近的返回入口，10,881 个非空图块和对象的编号均有效；25 张新地图均通过项目导出验证，既有 `example_house` 导出回归测试也通过。浏览器自动操作对本地预览地址的访问被权限策略拒绝，故尚未完成实际键盘漫游的人工验证；正式游戏运行时接入、角色遮挡排序与剧情行为也需要项目方按上述属性实现。
