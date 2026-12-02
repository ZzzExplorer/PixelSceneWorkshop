#!/usr/bin/env python3
"""Generate the demo scene (bedroom + kitchen + living room) through the API.

The scene is *code*, not a hand-edited file: re-running this script rebuilds
tiled/maps/example_house.tmx from scratch. Editing the map in Tiled and then
exporting works too - just don't re-run this script afterwards unless you want
the generated layout back.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import paths  # noqa: E402
from psp.api import SceneAPI  # noqa: E402

W, H = 44, 22          # tiles -> 704 x 352 px

# room floor ranges (inclusive tile coords)
BEDROOM = (2, 2, 13, 21)
KITCHEN = (16, 2, 27, 21)
LIVING = (30, 2, 41, 21)


def main() -> int:
    api = SceneAPI.create("example_house", "示例小屋（卧室 / 厨房 / 客厅）", W, H)

    # ---------------------------------------------------------------- floors
    api.fill_floor(*BEDROOM, "floor_tile_cream")
    api.fill_floor(*KITCHEN, "floor_stone_gray")
    api.fill_floor(*LIVING, "floor_brick_red")

    # ------------------------------------------------------------ back walls
    api.add_wall_band(0, 0, W - 1, "wall_terracotta")
    # vertical partitions: outer left, bedroom|kitchen, kitchen|living, outer right
    for x in (0, 14, 28, 42):
        api.add_wall_column(x, 0, H - 1, "wall_terracotta")

    # ------------------------------------------------------- ground deco (rugs)
    api.add_ground_tile("deco_rug_green_01", 6, 14)         # bedroom rug
    api.add_ground_tile("deco_rug_red_01", 33, 13)          # living rug
    api.add_ground_tile("deco_rug_green_small_01", 20, 15)  # small mat by the dining table

    # ------------------------------------------------------------- bedroom x2..13
    api.place_object("fur_bed_wood_02", tx=3, ty=7, align="left",
                     props=_interactable("obj_bed_01", "木制单人床", "investigate",
                                         "ev_bed_rest", highlight="outline"))
    api.place_object("fur_nightstand_purple_01", tx=6, ty=7, align="left",
                     props=_interactable("obj_nightstand_01", "紫色梳妆台", "investigate",
                                         "ev_nightstand_check", highlight="outline"))
    api.add_object("deco_lamp_red_01", 6 * 16 + 8, 6 * 16 + 8, layer="Furniture",
                   props=_interactable("obj_lamp_bedroom_01", "红色台灯", "none", "",
                                       highlight="bright", interactable=False))
    api.place_object("fur_wardrobe_wood_01", tx=10, ty=8, align="left",
                     props=_interactable("obj_wardrobe_01", "木制双门衣柜", "dialogue",
                                         "ev_wardrobe_look", highlight="outline"))
    api.place_object("window_red_frame_01", tx=8, ty=2, align="left",
                     props=_interactable("obj_window_bedroom_01", "红框窗户", "investigate",
                                         "ev_window_look", highlight="outline"))
    api.place_object("door_wood_01", tx=2, ty=2, align="left",
                     props=_interactable("obj_door_bedroom_01", "卧室门", "transition",
                                         "ev_go_kitchen", highlight="outline"))
    api.place_object("deco_painting_green_01", tx=5, ty=2, align="left",
                     props=_interactable("obj_painting_bedroom_01", "绿色风景画", "none", "",
                                         interactable=False))
    api.place_object("fur_dresser_wood_01", tx=2, ty=12, align="left",
                     props=_interactable("obj_dresser_01", "木制五斗柜", "investigate",
                                         "ev_dresser_open", highlight="outline"))
    api.place_object("deco_plant_pot_01", tx=2, ty=18, align="left",
                     props=_interactable("obj_plant_bedroom_01", "盆栽", "none", "",
                                         interactable=False))

    # ------------------------------------------------------------- kitchen x16..27
    api.place_object("fur_counter_kitchen_01", tx=16, ty=5, align="left",
                     props=_interactable("obj_counter_01", "厨房操作台", "investigate",
                                         "ev_counter_check", highlight="outline"))
    api.place_object("fur_stove_wood_01", tx=21, ty=7, align="left",
                     props=_interactable("obj_stove_01", "柴火炉灶", "investigate",
                                         "ev_stove_cook", highlight="outline"))
    api.place_object("fur_pantry_wood_01", tx=25, ty=7, align="left",
                     props=_interactable("obj_pantry_01", "木制餐具柜", "investigate",
                                         "ev_pantry_search", highlight="outline"))
    api.place_object("fur_table_dining_01", tx=18, ty=12, align="left",
                     props=_interactable("obj_dining_table_01", "六人餐桌", "investigate",
                                         "ev_table_look", highlight="outline"))
    api.add_object("item_bread_01", 20 * 16 + 4, 11 * 16, layer="Items",
                   props=_interactable("obj_bread_01", "面包", "pickup", "ev_bread_pickup",
                                       highlight="outline"))
    api.add_object("item_tomato_01", 17 * 16 + 6, 4 * 16 + 4, layer="Items",
                   props=_interactable("obj_tomato_01", "番茄", "pickup", "ev_tomato_pickup",
                                       highlight="outline"))
    api.place_object("item_cup_01", tx=20, ty=11, align="left",
                     props=_interactable("obj_cup_01", "水杯", "pickup", "ev_cup_pickup",
                                         highlight="outline"))
    api.place_object("deco_plant_pot_01", tx=26, ty=4, align="left",
                     props=_interactable("obj_plant_kitchen_01", "盆栽", "none", "",
                                         interactable=False))
    api.place_object("item_crate_01", tx=26, ty=17, align="left",
                     props=_interactable("obj_crate_kitchen_01", "木箱", "pickup", "ev_crate_pickup",
                                         highlight="outline"))

    # -------------------------------------------------------------- living x30..41
    api.place_object("fur_sofa_brown_01", tx=32, ty=9, align="left",
                     props=_interactable("obj_sofa_01", "棕色沙发", "investigate",
                                         "ev_sofa_rest", highlight="outline"))
    api.place_object("fur_table_low_01", tx=34, ty=12, align="left",
                     props=_interactable("obj_coffee_table_01", "矮木桌", "investigate",
                                         "ev_table_items", highlight="outline"))
    api.place_object("fur_bookshelf_color_01", tx=36, ty=5, align="left",
                     props=_interactable("obj_bookshelf_01", "彩色书架", "investigate",
                                         "ev_bookshelf_clue", highlight="outline"))
    api.place_object("fur_desk_green_01", tx=39, ty=7, align="left",
                     props=_interactable("obj_desk_01", "深绿书桌", "investigate",
                                         "ev_desk_note", highlight="outline"))
    api.place_object("fur_chair_brown_01", tx=39, ty=9, align="left",
                     props=_interactable("obj_chair_01", "棕色木椅", "none", "",
                                         interactable=False))
    api.place_object("item_letter_01", tx=40, ty=6, align="left",
                     props=_interactable("obj_letter_01", "信件", "pickup", "ev_letter_pickup",
                                         highlight="outline"))
    api.place_object("deco_globe_01", tx=41, ty=3, align="left",
                     props=_interactable("obj_globe_01", "地球仪", "dialogue", "ev_globe_look",
                                         highlight="outline"))
    api.place_object("deco_poster_map_01", tx=33, ty=2, align="left",
                     props=_interactable("obj_poster_01", "世界地图挂画", "none", "",
                                         interactable=False))
    api.place_object("window_blue_01", tx=38, ty=2, align="left",
                     props=_interactable("obj_window_living_01", "蓝天窗户", "investigate",
                                         "ev_window_sky", highlight="outline"))

    # ------------------------------------- foreground occlusion (baked to png)
    api.place_object("deco_plant_pot_01", tx=35, ty=10, align="left", layer="Foreground",
                     props={"objectId": "obj_plant_fg_01", "displayName": "前景盆栽",
                            "interactable": False, "dynamic": False})

    # -------------------------------------------------------- custom hit areas
    api.add_hotspot(30 * 16, 20 * 16, 3 * 16, 2 * 16,
                    props={"objectId": "hotspot_exit_01", "displayName": "出口",
                           "interactionType": "transition", "eventId": "ev_leave_house",
                           "interactable": True, "highlightType": "outline"})
    api.add_hotspot(16 * 16, 2 * 16 + 8, 8 * 16, 2 * 16, name="厨房窗台区域",
                    props={"objectId": "hotspot_counter_01", "displayName": "窗台",
                           "interactionType": "investigate", "eventId": "ev_windowsill",
                           "interactable": True, "hitTestType": "rectangle",
                           "highlightType": "none"})

    problems = api.validate()
    out = api.save(paths.MAPS / "example_house.tmx")
    print(f"[demo] saved {out}")
    print(f"[demo] objects={sum(len(v) for v in api.objects.values())} "
          f"errors={len(problems['errors'])} warnings={len(problems['warnings'])}")
    for p in problems["errors"][:10]:
        print("  [error]", p)
    for p in problems["warnings"][:10]:
        print("  [warn ]", p)
    return 0


def _interactable(object_id: str, display: str, interaction: str, event_id: str,
                  highlight: str = "outline", interactable: bool = True) -> dict:
    return {
        "objectId": object_id,
        "displayName": display,
        "interactable": interactable,
        "highlightType": highlight,
        "interactionType": interaction,
        "hitTestType": "alpha",
        "eventId": event_id,
        "repeatable": interaction != "pickup",
        "visible": True,
        "sortingOrder": 0,
        "stateId": "default",
    }


if __name__ == "__main__":
    raise SystemExit(main())
