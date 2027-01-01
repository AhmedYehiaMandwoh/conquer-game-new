class_name UiSkin
## Shared look of every screen: gold frames drawn by tools/ui/skin.py.

const K := 1.7  ## text sizes are written for a 1080p screen divided by this
const GOLD := Color("ffd97a")
const PALE := Color("f3e6c8")

static var _boxes := {}


static func tex(name: String) -> Texture2D:
	return load("res://assets/ui/skin/%s.png" % name)


## A frame whose corners keep their size. margin: border kept unstretched; content: inner space.
static func nine(name: String, margin: float, content := 0.0) -> StyleBoxTexture:
	var key := "%s %s %s" % [name, margin, content]
	if not _boxes.has(key):
		var s := StyleBoxTexture.new()
		s.texture = tex(name)
		s.set_texture_margin_all(margin)
		s.set_content_margin_all(content if content > 0.0 else margin)
		_boxes[key] = s
	return _boxes[key]


static func build() -> Theme:
	var t := Theme.new()
	t.default_font_size = int(12 * K)
	for type in ["PanelContainer", "Panel"]:
		t.set_stylebox("panel", type, nine("panel", 34, 26))
	for b in ["Button", "OptionButton"]:
		t.set_stylebox("normal", b, nine("button", 14, 11))
		t.set_stylebox("hover", b, nine("button_hover", 14, 11))
		t.set_stylebox("pressed", b, nine("button_down", 14, 11))
		t.set_stylebox("disabled", b, nine("button_off", 14, 11))
		t.set_stylebox("focus", b, StyleBoxEmpty.new())
		t.set_color("font_color", b, Color("ffe9c0"))
		t.set_color("font_disabled_color", b, Color("9a8c7c"))
	t.set_stylebox("normal", "LineEdit", box(Color(0.05, 0.035, 0.04, 0.9), Color("7a5a2c"), 2, 5, 9))
	t.set_stylebox("focus", "LineEdit", box(Color(0, 0, 0, 0), GOLD, 2, 5, 9))
	t.set_color("font_color", "Label", PALE)
	t.set_color("font_outline_color", "Label", Color(0.05, 0.03, 0.06))
	t.set_constant("outline_size", "Label", 5)
	t.set_stylebox("panel", "TooltipPanel", nine("plate", 16, 14))
	t.set_color("font_color", "TooltipLabel", PALE)
	t.set_font_size("font_size", "TooltipLabel", int(10 * K))
	var groove := box(Color("120c0e"), Color("6b4c28"), 1, 4, 0)
	groove.content_margin_top = 5
	groove.content_margin_bottom = 5
	t.set_stylebox("slider", "HSlider", groove)
	t.set_stylebox("grabber_area", "HSlider", box(Color("b8862e"), Color("ffd97a"), 1, 4, 0))
	t.set_stylebox("grabber_area_highlight", "HSlider", box(Color("d8a23a"), Color("ffd97a"), 1, 4, 0))
	t.set_stylebox("scroll", "VScrollBar", box(Color(0.05, 0.035, 0.04, 0.7), Color("4a361e"), 1, 4, 4))
	for g in ["grabber", "grabber_highlight", "grabber_pressed"]:
		t.set_stylebox(g, "VScrollBar", box(Color("8a6428"), Color("d8b060"), 1, 4, 4))
	return t


static func box(fill: Color, edge: Color, border: int, radius: int, content: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = edge
	s.set_border_width_all(border)
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(content)
	return s


static func label(text: String, size := 12.0, color := PALE) -> Label:
	var l := Label.new()
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", int(size * K))
	l.add_theme_color_override("font_color", color)
	return l


static func wrapped(text: String, size: float, width: float, color := PALE) -> Label:
	var l := label(text, size, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	return l


static func button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 46)
	b.focus_mode = Control.FOCUS_NONE  # so that Space jumps and never presses it again
	b.pressed.connect(action)
	Sound.dress(b)
	return b


## Small square button with a gold pictogram.
static func icon(glyph: String, tip: String, action: Callable, size := 34.0) -> Button:
	var b := Button.new()
	b.icon = tex("g_" + glyph)
	b.expand_icon = true
	b.tooltip_text = tip
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2.ONE * size
	b.size = Vector2.ONE * size
	for s in ["normal", "hover", "pressed", "disabled"]:
		b.add_theme_stylebox_override(s, nine("slot_hover" if s == "hover" else "slot", 9, 5))
	b.pressed.connect(action)
	Sound.dress(b)
	return b


## A glossy bar in a gold groove with a caption on top.
static func bar(color: String, size := 10.0) -> TextureProgressBar:
	var b := TextureProgressBar.new()
	b.texture_under = tex("bar")
	b.texture_progress = tex("fill_" + color)
	b.nine_patch_stretch = true
	b.stretch_margin_left = 3
	b.stretch_margin_right = 3
	b.stretch_margin_top = 3
	b.stretch_margin_bottom = 3
	b.step = 0.0
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := label("", size, Color.WHITE)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_child(l)
	return b


static func fill(b: Range, value: float, top: float, caption := "") -> void:
	b.max_value = maxf(top, 1.0)
	b.value = value
	b.get_child(0).text = caption


static func picture(t: Texture2D, size: Vector2) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = size
	r.size = size
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


## Adds a centred panel to a full-screen control and returns its column.
static func dialog(screen: Control, width: float) -> VBoxContainer:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = width
	center.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	panel.add_child(column)
	return column
