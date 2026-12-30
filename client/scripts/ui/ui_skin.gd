class_name UiSkin
## Shared look of every screen.


const K := 1.7  ## text sizes are written for a 1080p screen divided by this


static func build() -> Theme:
	var t := Theme.new()
	t.default_font_size = int(12 * K)
	for type in ["PanelContainer", "Panel"]:
		t.set_stylebox("panel", type, box(Color(0.07, 0.045, 0.05, 0.93), Color("b98a3c"), 3, 10, 22))
	t.set_stylebox("normal", "Button", box(Color("5a1d18"), Color("9a7030"), 2, 6, 10))
	t.set_stylebox("hover", "Button", box(Color("82291f"), Color("ffd97a"), 2, 6, 10))
	t.set_stylebox("pressed", "Button", box(Color("3a120f"), Color("ffd97a"), 2, 6, 10))
	t.set_stylebox("disabled", "Button", box(Color("2c2322"), Color("55462f"), 2, 6, 10))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", Color("ffe9c0"))
	t.set_stylebox("normal", "LineEdit", box(Color("150e10"), Color("6b4c28"), 2, 5, 10))
	t.set_stylebox("focus", "LineEdit", box(Color(0, 0, 0, 0), Color("ffd97a"), 2, 5, 10))
	t.set_color("font_color", "Label", Color("f3e6c8"))
	t.set_color("font_outline_color", "Label", Color(0.05, 0.03, 0.06))
	t.set_constant("outline_size", "Label", 5)
	return t


static func box(fill: Color, edge: Color, border: int, radius: int, content: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = edge
	s.set_border_width_all(border)
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(content)
	s.shadow_color = Color(0, 0, 0, 0.35)
	s.shadow_size = border * 2
	return s


static func label(text: String, size := 12, color := Color("f3e6c8")) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", int(size * K))
	l.add_theme_color_override("font_color", color)
	return l


static func button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 46)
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
	box.add_theme_constant_override("separation", 14)
	panel.add_child(box)
	return box
