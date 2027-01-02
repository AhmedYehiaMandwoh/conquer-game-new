class_name Says
extends Control
## How people speak in the game: the line that tells which key does what, the name over a head, and the window of who talks to him,
## with the man himself in it, alive, and his words written one after another.

const INK := Color(0.055, 0.035, 0.045, 0.94)
const LINE := Color("c8963c")
## what a keeper says when he comes to trade
const GREETS := {
	"merchant": "Everything on this table was won back from the wild. Choose, and live a little longer.",
	"grocer": "Eat before you fight. A hungry arm is a slow arm.",
	"smith": "Hold it. Swing it. If it sings in your hand, it is yours.",
	"tailor": "Stand straight, let me see your shoulders. I have something that will suit you.",
	"jeweller": "Gold remembers whoever wore it last. Be worth remembering."}

var main: Node3D
var _cap: PanelContainer
var _key: Label
var _text: Label
var _row: PanelContainer
var _shown := ""
var _keys: PanelContainer

## the keys he needs first, and what they do; a name after ! is no action of Keys but stands as it is
const FIRST := [["forward", "left", "back", "right", "Move"], ["run", "Run"], ["jump", "Jump"], ["crouch", "Crouch, twice: lie down"], ["dodge", "Dodge"], ["stow", "Weapon on back"], ["talk", "Talk"], ["!Left click", "Strike"], ["mouse", "Mouse"], ["!Esc", "Settings"]]


static func over(scene: Node3D) -> Says:
	var s := Says.new()
	s.main = scene
	s.set_anchors_preset(Control.PRESET_FULL_RECT)
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scene._prompt.get_parent().add_child(s)
	return s


# ---------------------------------------------------------------- the line at the bottom
func _ready() -> void:
	main._prompt.self_modulate.a = 0.0                # its words are kept, this shows them
	_row = PanelContainer.new()
	_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_row.add_theme_stylebox_override("panel", _fade())
	add_child(_row)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_row.add_child(h)
	_cap = PanelContainer.new()
	_cap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cap.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(_cap)
	_cap.add_theme_stylebox_override("panel", _keycap())
	_key = UiSkin.label("", 12.5, Color("2a1606"))
	_key.add_theme_constant_override("outline_size", 0)
	_key.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_key.custom_minimum_size.x = 20
	_cap.add_child(_key)
	_text = UiSkin.label("", 13.5, Color("fff0cf"))
	_text.add_theme_constant_override("outline_size", 6)
	h.add_child(_text)
	_row.visible = false
	_keys = PanelContainer.new()
	_keys.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_keys.add_theme_stylebox_override("panel", _fade(70))
	add_child(_keys)
	_help()
	Keys.changed.connect(_help)


## What the keys do, for the first moments: each on its own cap.
func _help() -> void:
	for c in _keys.get_children():
		_keys.remove_child(c)
		c.queue_free()
	var rows := VBoxContainer.new()                   # two short rows: one long one ran over the chat
	rows.add_theme_constant_override("separation", 5)
	rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_keys.add_child(rows)
	var h: HBoxContainer
	for n in FIRST.size():
		var q: Array = FIRST[n]
		if n % 5 == 0:
			h = HBoxContainer.new()
			h.alignment = BoxContainer.ALIGNMENT_CENTER
			h.add_theme_constant_override("separation", 20)
			h.mouse_filter = Control.MOUSE_FILTER_IGNORE
			rows.add_child(h)
		var one := HBoxContainer.new()
		one.add_theme_constant_override("separation", 3)
		one.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(one)
		for i in q.size() - 1:
			var cap := PanelContainer.new()
			cap.mouse_filter = Control.MOUSE_FILTER_IGNORE
			cap.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			var b := UiSkin.box(Color(0.13, 0.085, 0.07, 0.95), Color("d9a548"), 1, 5, 0)
			b.border_width_bottom = 3
			b.content_margin_left = 7
			b.content_margin_right = 7
			b.content_margin_top = 1
			b.content_margin_bottom = 2
			cap.add_theme_stylebox_override("panel", b)
			var k := UiSkin.label(String(q[i]).trim_prefix("!") if String(q[i]).begins_with("!") else Keys.long(q[i]), 9, Color("ffdf8e"))
			k.add_theme_constant_override("outline_size", 0)
			cap.add_child(k)
			one.add_child(cap)
		var l := UiSkin.label(" " + q[-1], 9.5, Color("f6e8c8"))
		l.add_theme_constant_override("outline_size", 5)
		one.add_child(l)
	_keys.reset_size()


static func _keycap() -> StyleBoxFlat:
	var b := UiSkin.box(Color("f0c565"), Color("fff0b8"), 2, 7, 0)
	b.content_margin_left = 11
	b.content_margin_right = 11
	b.content_margin_top = 2
	b.content_margin_bottom = 3
	b.shadow_color = Color(0.25, 0.12, 0.02, 0.9)
	b.shadow_size = 1
	b.shadow_offset = Vector2(0, 4)
	return b


## A dark band that melts away to both sides, between two hairs of gold.
static func _fade(side := 110) -> StyleBoxTexture:
	var i := Image.create(256, 48, false, Image.FORMAT_RGBA8)
	for x in 256:
		var k := smoothstep(0.0, 0.30, x / 255.0) * smoothstep(0.0, 0.30, 1.0 - x / 255.0)
		for y in 48:
			var c := Color(INK.r, INK.g, INK.b, 0.80 * k)
			if y in [1, 46]:
				c = Color(LINE.r, LINE.g, LINE.b, k * k)
			i.set_pixel(x, y, c)
	var s := StyleBoxTexture.new()
	s.texture = ImageTexture.create_from_image(i)
	s.content_margin_left = side
	s.content_margin_right = side
	s.content_margin_top = 8
	s.content_margin_bottom = 9
	return s


func _process(_dt: float) -> void:
	var t: String = main._prompt.text if main._prompt.visible else ""
	if t != _shown:
		var fresh := _shown == ""
		_shown = t
		_row.visible = t != ""
		if t != "":
			var cut := t.find("   ")
			var one := t.count("   ") == 1             # one key and what it does; longer lines stand as they are
			_cap.visible = one
			_key.text = t.left(cut) if one else ""
			_text.text = t.substr(cut).strip_edges() if one else t
			_row.reset_size()
			if fresh:
				_row.modulate.a = 0.0
				create_tween().tween_property(_row, "modulate:a", 1.0, 0.14)
	_keys.visible = main._help.visible and main._help.modulate.a > 0.01
	_keys.modulate.a = main._help.modulate.a
	if _keys.visible:
		_keys.global_position = (main._help.get_global_rect().get_center() - _keys.size / 2.0).round()
	if _row.visible:
		var r: Rect2 = main._prompt.get_global_rect()
		_row.global_position = (r.get_center() - _row.size / 2.0).round()


# ---------------------------------------------------------------- the name over a head
static func tag(scene: Node3D, p: Dictionary, at: Vector3) -> void:
	var n: Label3D = scene._name(p.name, at, Color("ffdf8e"))
	n.font_size = 42
	n.outline_size = 14
	n.outline_modulate = Color(0.10, 0.04, 0.03, 0.95)
	if p.title and p.title != p.name:
		var l: Label3D = scene._name(String(p.title), at, Color("e9d6b4"))
		l.font_size = 25
		l.outline_size = 10
		l.outline_modulate = Color(0.10, 0.04, 0.03, 0.9)
		l.offset.y = -44


# ---------------------------------------------------------------- who speaks
## The man himself, from his chest up, as he stands there now.
static func alive(a: Actor, size: Vector2) -> Control:
	var frame := PanelContainer.new()
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var b := UiSkin.box(Color("1a1014"), LINE, 2, 10, 3)
	b.shadow_color = Color(0, 0, 0, 0.6)
	b.shadow_size = 8
	frame.add_theme_stylebox_override("panel", b)
	var box := SubViewportContainer.new()
	box.stretch = true
	box.custom_minimum_size = size
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(box)
	var v := SubViewport.new()
	v.msaa_3d = Viewport.MSAA_4X
	v.world_3d = a.node.get_world_3d()                 # the same place, seen through another eye
	box.add_child(v)
	var c := Camera3D.new()
	c.fov = 19.0
	c.near = 0.3
	c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	v.add_child(c)
	var ahead := a.node.global_basis.z.normalized()
	# people are not equally tall: the eye looks for the head itself, and stands back so that hat and shoulders are in
	var neck := a.node.global_position + Vector3(0, 1.62, 0)
	for s: Skeleton3D in a.node.find_children("*", "Skeleton3D", true, false):
		for i in s.get_bone_count():
			if s.get_bone_name(i).to_lower().get_slice(":", s.get_bone_name(i).count(":")) == "head":
				neck = s.global_transform * s.get_bone_global_pose(i).origin
	var aim := neck - Vector3(0, 0.05, 0)
	c.look_at_from_position(aim + ahead.rotated(Vector3.UP, 0.35) * 2.3 + Vector3(0, 0.08, 0), aim)
	c.current = true
	return frame


## The words come as they are spoken.
static func spoken(text: String, width: float, size := 11.5) -> Label:
	var l := UiSkin.wrapped(text, size, width, Color("fbeccb"))
	l.visible_ratio = 0.0
	l.ready.connect(func() -> void:
		if l.has_meta("said"):
			l.visible_ratio = 1.0
			return
		l.create_tween().tween_property(l, "visible_ratio", 1.0, maxf(0.3, text.length() * 0.022)))
	return l


## Name large, what he is small, and a stroke of gold that runs out.
static func heading(a: Actor) -> Control:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(UiSkin.label(a.info.name, 14, Color("ffdf8e")))
	if a.info.npc.title not in ["", a.info.name]:
		col.add_child(UiSkin.label(a.info.npc.title, 9, Color("c9a877")))
	var g := GradientTexture1D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([LINE, Color(LINE.r, LINE.g, LINE.b, 0)])
	var r := TextureRect.new()
	r.texture = g
	r.custom_minimum_size = Vector2(0, 2)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(r)
	return col


## The same for a keeper, over his goods. He says it once, not again at every purchase.
static func greet(w: Win, a: Actor, fresh: bool) -> void:
	var l: String = GREETS.get(a.info.npc.id, "Look around. Ask for what you need.")
	var text := speak(w, a, [l], 330.0, Vector2(104, 120))
	if not fresh:
		text.get_child(1).visible_characters = -1
		text.get_child(1).set_meta("said", true)


## Fills a window: the speaker on the left, his name and words on the right. Returns the column under them for what follows.
static func speak(w: Win, a: Actor, lines: Array, width := 340.0, face := Vector2(120, 140)) -> VBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	w.body.add_child(row)
	row.add_child(alive(a, face))
	var text := VBoxContainer.new()
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	text.add_theme_constant_override("separation", 12)
	row.add_child(text)
	text.add_child(heading(a))
	for l: String in lines:
		text.add_child(spoken(l, width))
	return text
