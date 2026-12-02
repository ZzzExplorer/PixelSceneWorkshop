extends TextureButton

@onready var outline: TextureRect = $Outline

func _ready() -> void:
	var mask := BitMap.new()
	mask.create_from_image_alpha(texture_normal.get_image(), 8.0 / 255.0)
	texture_click_mask = mask
	mouse_entered.connect(_set_outline.bind(true))
	mouse_exited.connect(_set_outline.bind(false))

func _set_outline(shown: bool) -> void:
	outline.visible = shown
