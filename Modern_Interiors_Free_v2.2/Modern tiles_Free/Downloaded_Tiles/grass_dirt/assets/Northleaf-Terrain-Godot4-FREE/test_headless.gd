## godot --headless --path . --script res://Northleaf-Terrain-Godot4-FREE/test_headless.gd
extends SceneTree
func _initialize() -> void:
	var layer := TileMapLayer.new(); layer.tile_set = load("res://Northleaf-Terrain-Godot4-FREE/terrain_tileset_free.tres"); root.add_child(layer)
	var idx: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://Northleaf-Terrain-Godot4-FREE/tile_index.json"))
	var all: Array[Vector2i] = []
	for y in 14: for x in 14:
		all.append(Vector2i(x, y)); layer.set_cell(Vector2i(x, y), 0, Vector2i(int(idx["dirt_0"][0]), 0))
	var blob: Array[Vector2i] = []
	for y in 14: for x in 14:
		if Vector2(x - 7, y - 7).length() < 4.3: blob.append(Vector2i(x, y))
	layer.set_cells_terrain_connect(blob, 0, 0)
	var empty := 0
	for c in all: if layer.get_cell_atlas_coords(c).x < 0: empty += 1
	print("RESULT free grass-on-dirt blob: cells=", all.size(), " empty=", empty)
	quit()
