class_name Sprites
## Round pictures of people for the interface.


static func portrait(name: String, size: float) -> Control:
	var rect := TextureRect.new()
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.custom_minimum_size = Vector2.ONE * size
	rect.size = Vector2.ONE * size
	rect.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	rect.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var look := ShaderMaterial.new()
	look.shader = load("res://assets/shaders/portrait.gdshader")
	rect.material = look
	var face := "res://assets/ui/face_%s.png" % name
	if ResourceLoader.exists(face):
		rect.texture = load(face)
	else:
		rect.visible = false
	return rect
