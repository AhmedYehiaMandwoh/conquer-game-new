class_name Slot
extends Control
## One square that shows an item or a skill. Things can be dragged between squares.

var hud: Hud
var place := ""  ## bag, gear, bar, shop, skill or show
var index := 0  ## bag slot or bar position
var gear := ""  ## gear slot name
var what := ""  ## item or skill name
var skill := false
var count := 0
var caption := ""  ## key shown in the corner
var hint := ""  ## faint word in an empty gear slot

static var _slot: StyleBoxTexture
static var _bright: StyleBoxTexture
static var _icons := {}  ## keeps every picture loaded while it is drawn
static var _missing: Texture2D  ## stands in for a picture the game does not have
var _over := false


static func make(hud_: Hud, place_: String, index_ := 0, size_ := 56.0) -> Slot:
	var s := Slot.new()
	s.hud = hud_
	s.place = place_
	s.index = index_
	s.custom_minimum_size = Vector2.ONE * size_
	s.size = s.custom_minimum_size
	return s


func _ready() -> void:
	_slot = UiSkin.nine("slot", 9)
	_bright = UiSkin.nine("slot_hover", 9)
	mouse_entered.connect(func() -> void:
		_over = true
		queue_redraw())
	mouse_exited.connect(func() -> void:
		_over = false
		queue_redraw())


func show_item(name: String, n := 1) -> void:
	if name != what or n != count or skill:
		what = name
		count = n
		skill = false
		queue_redraw()


func show_skill(name: String) -> void:
	what = name
	skill = name != ""
	queue_redraw()


func _process(_delta: float) -> void:
	if what != "" and hud.session.cooldown(what if skill else "potion" if hud.session.item(what).get("slot", "") == "potion" else "-") > 0.0:
		queue_redraw()
	elif has_meta("cooling"):
		remove_meta("cooling")
		queue_redraw()


func _draw() -> void:
	var all := Rect2(Vector2.ZERO, size)
	draw_style_box(_bright if _over else _slot, all)
	var font := get_theme_default_font()
	var inner := all.grow(-size.x * 0.09)
	if what == "":
		if hint != "":
			draw_string(font, Vector2(0, size.y / 2.0 + 5), hint, HORIZONTAL_ALIGNMENT_CENTER, size.x, 13, Color(1, 0.9, 0.7, 0.35))
	else:
		var known := true
		if skill:
			known = int(hud.session.stats.level) >= int(hud.session.skill(what).level)
		var path := "res://assets/ui/%s/%s.png" % ["skills" if skill else "items", what]
		draw_texture_rect(picture(path), inner, false, Color.WHITE if known and (count > 0 or place != "bar" or skill) else Color(0.55, 0.55, 0.58))
		if skill and not known:
			_text(font, "Lv.%d" % int(hud.session.skill(what).level), Vector2(0, size.y / 2.0 + 6), HORIZONTAL_ALIGNMENT_CENTER, 15)
		var cool := hud.session.cooldown(what if skill else "potion") if skill or hud.session.item(what).get("slot", "") == "potion" else 0.0
		if cool > 0.0 and place in ["bar", "skill", "bag"]:
			set_meta("cooling", true)
			_shade(inner, cool)
			if cool * float(hud.session.cool[what if skill else "potion"][1]) > 900.0 and skill:
				_text(font, str(ceili(cool * float(hud.session.cool[what][1]) / 1000.0)), Vector2(0, size.y / 2.0 + 8), HORIZONTAL_ALIGNMENT_CENTER, 20)
		if not skill and (count > 1 or place == "bar"):
			_text(font, str(count), Vector2(0, size.y - 7), HORIZONTAL_ALIGNMENT_RIGHT, 15)
	if caption != "":
		_text(font, caption, Vector2(0, 17), HORIZONTAL_ALIGNMENT_RIGHT, 13)


static func picture(path: String) -> Texture2D:
	if not _icons.has(path):
		_icons[path] = load(path) if ResourceLoader.exists(path) else missing()
	return _icons[path]


## A grey square with a cross, for an item or a skill whose picture is not in the build.
## A missing file leaves a plain square instead of breaking the screen that draws it.
static func missing() -> Texture2D:
	if _missing == null:
		var img := Image.create(32, 32, false, Image.FORMAT_RGBA8)
		img.fill(Color(0.22, 0.19, 0.24))
		for i in 32:
			img.set_pixel(i, i, Color(0.45, 0.4, 0.36))
			img.set_pixel(31 - i, i, Color(0.45, 0.4, 0.36))
		_missing = ImageTexture.create_from_image(img)
	return _missing


func _text(font: Font, text: String, at: Vector2, side: HorizontalAlignment, points: int) -> void:
	draw_string_outline(font, at, text, side, size.x - 6, points, 5, Color(0.04, 0.02, 0.03))
	draw_string(font, at, text, side, size.x - 6, points, Color("fff3d8"))


## A dark wedge that shrinks clockwise.
func _shade(r: Rect2, part: float) -> void:
	var c := r.get_center()
	var p := PackedVector2Array([c])
	var n := 28
	for i in n + 1:
		var a := -PI / 2.0 + TAU * (1.0 - part) + TAU * part * i / n
		var d := Vector2.from_angle(a)
		p.append(c + d * (r.size.x / 2.0 / maxf(absf(d.x), absf(d.y))))
	draw_colored_polygon(p, Color(0.02, 0.01, 0.02, 0.72))


func _get_tooltip(_at: Vector2) -> String:
	if what == "":
		return ""
	return hud.describe_skill(what) if skill else hud.describe_item(what, place)


func _gui_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed) or what == "":
		return
	if event.button_index == MOUSE_BUTTON_RIGHT or (event.button_index == MOUSE_BUTTON_LEFT and (event.double_click or place in ["bar", "shop"])):
		hud.use_slot(self, event.shift_pressed)
		accept_event()


func _get_drag_data(_at: Vector2) -> Variant:
	if what == "" or place in ["shop", "show"] or (place == "bar" and hud.bar_locked):
		return null
	var ghost := UiSkin.picture(picture("res://assets/ui/%s/%s.png" % ["skills" if skill else "items", what]), Vector2(56, 56))
	ghost.modulate.a = 0.8
	ghost.position = Vector2(-28, -28)
	var holder := Control.new()
	holder.add_child(ghost)
	set_drag_preview(holder)
	return {"from": self, "what": what, "skill": skill}


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.has("from") and hud.may_drop(data.from, self)


func _drop_data(_at: Vector2, data: Variant) -> void:
	hud.dropped(data.from, self)
