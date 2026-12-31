class_name Stage
extends Control
## The temple square behind sign-in and character selection. Everything on it is placed in the
## pixels of the picture and scaled together, so it lines up at any window size.

const ART := "res://assets/ui/login/"
const TEXT := 23
const PALE := Color("f4e6cf")

static var _layout := {}

var board := Control.new()
var size_in := Vector2.ONE
var _petals: Array[Dictionary] = []
var _wind := Control.new()


static func layout() -> Dictionary:
	if _layout.is_empty():
		_layout = Sprites.read_json(ART + "layout.json")
	return _layout


static func art(name: String) -> Texture2D:
	return load(ART + name)


func build(picture: String) -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	size_in = Vector2(layout().size[0], layout().size[1])
	board.size = size_in
	board.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(board)
	put(UiSkin.picture(art(picture), size_in), Rect2(Vector2.ZERO, size_in))
	_wind.mouse_filter = MOUSE_FILTER_IGNORE
	_wind.size = size_in
	_wind.draw.connect(_draw_petals)
	for i in 34:
		_petals.append(_petal(randf() * size_in.x, randf() * size_in.y))
	resized.connect(_fit)
	_fit()


func _fit() -> void:
	var k := maxf(size.x / size_in.x, size.y / size_in.y)
	board.scale = Vector2.ONE * k
	board.position = (size - size_in * k) / 2.0


func put(c: Control, r: Rect2) -> void:
	board.add_child(c)
	c.position = r.position
	c.size = r.size


## Call after everything else was placed: petals fall in front.
func finish() -> void:
	board.add_child(_wind)


func part(name: String) -> Rect2:
	var p: Array = layout().parts[name]
	return Rect2(p[0], p[1], p[2], p[3])


func burn(blades: Array, strength := 1.0) -> Flame:
	var f := Flame.new()
	f.fixed = blades
	f.burning = true
	f.modulate.a = strength
	board.add_child(f)
	return f


func _petal(x: float, y: float) -> Dictionary:
	return {"at": Vector2(x, y), "go": Vector2(randf_range(-46, -14), randf_range(26, 62)), "turn": randf() * TAU, "spin": randf_range(-2.2, 2.2), "big": randf_range(5, 13), "tone": randf()}


func _process(delta: float) -> void:
	for p in _petals:
		p.turn += p.spin * delta
		p.at += (p.go + Vector2(sin(p.turn * 0.9) * 26.0, 0)) * delta
		if p.at.y > size_in.y + 20 or p.at.x < -20:
			p.merge(_petal(randf_range(0.0, size_in.x * 1.2), -20.0), true)
	_wind.queue_redraw()


func _draw_petals() -> void:
	for p in _petals:
		_wind.draw_set_transform(p.at, p.turn, Vector2(1.0, 0.35 + 0.65 * absf(sin(p.turn * 1.7))))
		var b: float = p.big
		var c := Color("f7b6cd").lerp(Color("e47fa6"), p.tone)
		_wind.draw_colored_polygon(PackedVector2Array([Vector2(-b, 0), Vector2(-b * 0.4, -b * 0.55), Vector2(b * 0.6, -b * 0.5), Vector2(b, 0), Vector2(b * 0.5, b * 0.5), Vector2(-b * 0.5, b * 0.45)]), Color(c, 0.9))


static func nine(name: String, side: int, bright := 1.0) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = art(name + ".png")
	s.texture_margin_left = side
	s.texture_margin_right = side
	s.texture_margin_top = 14
	s.texture_margin_bottom = 14
	s.content_margin_top = 3
	s.content_margin_bottom = 3
	s.modulate_color = Color(bright, bright, bright)
	return s


static func paint(b: Button, name: String) -> void:
	for look: Array in [["normal", 1.0], ["hover", 1.22], ["pressed", 0.82], ["disabled", 0.6], ["hover_pressed", 1.1]]:
		b.add_theme_stylebox_override(look[0], nine(name, 38, look[1]))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())


static func button(text: String, name: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", TEXT)
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(c, PALE)
	b.add_theme_color_override("font_outline_color", Color(0.15, 0.05, 0.02, 0.8))
	b.add_theme_constant_override("outline_size", 3)
	b.clip_text = true
	paint(b, name)
	b.pressed.connect(action)
	Sound.dress(b)
	return b


static func field(hint: String, name: String) -> LineEdit:
	var f := LineEdit.new()
	f.placeholder_text = hint
	f.max_length = 72
	f.add_theme_font_size_override("font_size", TEXT)
	f.add_theme_color_override("font_color", PALE)
	f.add_theme_color_override("font_placeholder_color", Color("a89c90"))
	for look: Array in [["normal", 1.0], ["focus", 1.0]]:
		var s := nine(name, 52, look[1])
		s.texture_margin_left = 16
		s.content_margin_left = 14
		s.content_margin_right = 52
		f.add_theme_stylebox_override(look[0], s)
	f.add_theme_stylebox_override("focus", UiSkin.box(Color(0, 0, 0, 0), Color("d8a848"), 2, 5, 0))
	return f


static func text(words: String, points := TEXT, color := Color("b9ab9c")) -> Label:
	var l := Label.new()
	l.text = words
	l.mouse_filter = MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", points)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 0)
	return l
