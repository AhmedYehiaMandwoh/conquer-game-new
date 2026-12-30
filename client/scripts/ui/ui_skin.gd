class_name UiSkin
## Shared look of every screen.


static func build() -> Theme:
	var t := Theme.new()
	t.default_font_size = 12
	var gold := Color("f3e6c8")
	for type in ["PanelContainer", "Panel"]:
		t.set_stylebox("panel", type, _box("panel", 8, 12))
	for state in {"normal": "button", "hover": "button_hover", "pressed": "button_pressed", "disabled": "button_pressed"}.keys():
		t.set_stylebox(state, "Button", _box({"normal": "button", "hover": "button_hover", "pressed": "button_pressed", "disabled": "button_pressed"}[state], 4, 6))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", Color("ffe9c0"))
	t.set_stylebox("normal", "LineEdit", _box("field", 4, 6))
	t.set_stylebox("focus", "LineEdit", _box("button_hover", 4, 6))
	t.set_color("font_color", "Label", gold)
	t.set_color("font_outline_color", "Label", Color(0.05, 0.03, 0.06))
	t.set_constant("outline_size", "Label", 3)
	return t


static func _box(texture: String, margin: int, content: int) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = load("res://assets/ui/%s.png" % texture)
	s.set_texture_margin_all(margin)
	s.set_content_margin_all(content)
	return s


static func label(text: String, size := 12, color := Color("f3e6c8")) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


static func button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 28)
	b.pressed.connect(action)
	return b


## Adds a centred panel to a full-screen control and returns its column.
static func dialog(screen: Control, width: float) -> VBoxContainer:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = width
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	panel.add_child(box)
	return box
