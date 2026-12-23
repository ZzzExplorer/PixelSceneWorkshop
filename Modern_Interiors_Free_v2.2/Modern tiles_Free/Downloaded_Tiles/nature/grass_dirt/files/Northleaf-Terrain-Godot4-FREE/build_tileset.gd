## Builds terrain_tileset.tres from tile_index.json (run once; the .tres ships ready-made).
## godot --headless --path . --script res://Northleaf-Terrain-Godot4/build_tileset.gd
extends SceneTree
var RULE := 1   # center terrain = top if at least RULE corners are top (1 = the autotiler keeps painted shapes clean; tested)

const ROOT := "res://Northleaf-Terrain-Godot4-FREE"
const MATS := ["grass", "dirt", "sand", "water", "stone", "snow"]
const COLORS := [Color("4c9a3a"), Color("8a5a32"), Color("d8c27a"), Color("2f6fb5"), Color("7a7a86"), Color("e8eef4")]
# corner bits measured from the tile pixels: TL, TR, BL, BR (1 = the "top" material)
const SHAPES := {"nw": [0,0,0,1], "n": [0,0,1,1], "ne": [0,0,1,0], "w": [0,1,0,1], "center": [1,1,1,1], "e": [1,0,1,0],
	"sw": [0,1,0,0], "s": [1,1,0,0], "se": [1,0,0,0], "inw": [0,1,1,1], "ine": [1,0,1,1], "isw": [1,1,0,1], "ise": [1,1,1,0]}
const CORNERS := [TileSet.CELL_NEIGHBOR_TOP_LEFT_CORNER, TileSet.CELL_NEIGHBOR_TOP_RIGHT_CORNER,
	TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_CORNER, TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_CORNER]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: RULE = int(args[0])
	var idx: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "/tile_index.json"))
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 16)
	ts.add_terrain_set(0)
	ts.set_terrain_set_mode(0, TileSet.TERRAIN_MODE_MATCH_CORNERS)
	for i in MATS.size():
		ts.add_terrain(0, i)
		ts.set_terrain_name(0, i, MATS[i])
		ts.set_terrain_color(0, i, COLORS[i])
	var src := TileSetAtlasSource.new()
	src.texture = load(ROOT + "/grass_dirt_sheet.png")
	src.texture_region_size = Vector2i(16, 16)
	ts.add_source(src, 0)
	var n := 0
	for name in idx.keys():
		var c := Vector2i(int(idx[name][0]), int(idx[name][1]))
		if "_on_" in name and name.ends_with("_center"):
			src.create_tile(c)   # tile stays usable by hand, just not part of the terrain
			n += 1
			continue
		src.create_tile(c)
		var td := src.get_tile_data(c, 0)
		td.terrain_set = 0
		var bits := [0, 0, 0, 0]
		var top := -1; var bot := -1
		if "_on_" in name and name.ends_with("_center"):
			continue   # identical to the base tile of the top material; keep it out of the autotiler
		if "_on_" in name:
			var parts: PackedStringArray = name.split("_on_")
			top = MATS.find(parts[0])
			var rest: String = parts[1]
			var shape := rest.substr(rest.rfind("_") + 1)
			bot = MATS.find(rest.substr(0, rest.rfind("_")))
			var sb: Array = SHAPES[shape]
			for k in 4: bits[k] = top if sb[k] == 1 else bot
			td.terrain = top if sb.count(1) >= RULE else bot
		else:
			var m := MATS.find(name.substr(0, name.rfind("_")))
			bits = [m, m, m, m]
			td.terrain = m
			td.probability = 1.0
		for k in 4:
			td.set_terrain_peering_bit(CORNERS[k], bits[k])
		n += 1
	var err := ResourceSaver.save(ts, "res://Northleaf-Terrain-Godot4-FREE/terrain_tileset_free.tres")
	print("RESULT built tiles=", n, " save_err=", err)
	quit()
