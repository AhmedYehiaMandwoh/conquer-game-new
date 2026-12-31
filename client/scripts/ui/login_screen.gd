class_name LoginScreen
extends Stage
## Sign in, or create an account.

signal submitted(kind: String, username: String, password: String)

const PATH := "user://settings.cfg"

var _registering := false
var _user := Stage.field("Username", "field_user")
var _pass := Stage.field("Password", "field_lock")
var _repeat := Stage.field("Repeat Password", "field_lock")
var _status := Stage.text("", 20, Color("ffc0a8"))
var _plate := PanelContainer.new()
var _go: Button
var _swap: Button
var _remember := Button.new()
var _forgot := Button.new()
var _online := false


func _ready() -> void:
	build("back.jpg")
	var heroes: Dictionary = Stage.layout().heroes
	burn(heroes.warrior_m.blades, 0.5)
	for f: LineEdit in [_pass, _repeat]:
		f.secret = true
	for f: LineEdit in [_user, _pass, _repeat]:
		f.text_submitted.connect(func(_t: String) -> void: _submit())
	put(_user, part("field_user"))
	put(_pass, part("field_lock"))
	put(_repeat, Rect2(part("field_lock").position + Vector2(0, 61), part("field_lock").size))
	_go = Stage.button("", "gold", _submit)
	_swap = Stage.button("", "red", func() -> void: _set_mode(not _registering))
	put(_go, part("gold"))
	put(_swap, part("red"))
	put(Stage.button("Exit", "red", func() -> void: get_tree().quit()), Rect2(part("red").position + Vector2(0, 125), part("red").size))
	_build_row()
	var version := Stage.text("v" + str(ProjectSettings.get_setting("application/config/version")), 18, Color("9a8c80"))
	version.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	put(version, Rect2(part("red").position + Vector2(0, 179), Vector2(425, 26)))
	_plate.add_theme_stylebox_override("panel", UiSkin.box(Color(0.10, 0.05, 0.05, 0.9), Color("b98a3c"), 2, 6, 10))
	_plate.mouse_filter = MOUSE_FILTER_IGNORE
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size.x = 470
	_plate.add_child(_status)
	put(_plate, Rect2(778, 822, 490, 40))
	_plate.visible = false
	finish()
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	_user.text = cfg.get_value("login", "user", "")
	_remember.button_pressed = _user.text != ""
	_set_mode(false)
	(_pass if _user.text != "" else _user).grab_focus()


func _build_row() -> void:
	var box := part("check")
	_remember.toggle_mode = true
	_remember.text = "Remember Me"
	_remember.flat = true
	_remember.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_remember.tooltip_text = "Keeps your username on this computer. The password is never stored."
	_forgot.text = "Forgot Password?"
	_forgot.flat = true
	_forgot.alignment = HORIZONTAL_ALIGNMENT_RIGHT
	for b: Button in [_remember, _forgot]:
		b.add_theme_font_size_override("font_size", 20)
		for s in ["normal", "hover", "pressed", "focus", "hover_pressed"]:
			b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
		b.add_theme_color_override("font_color", Color("b9ab9c") if b == _remember else Color("e8c78a"))
		for c in ["font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(c, Color("ffe6b0"))
		Sound.dress(b)
	put(UiSkin.picture(Stage.art("check.png"), box.size), box)
	put(_remember, Rect2(box.position + Vector2(34, -4), Vector2(170, 32)))
	put(_forgot, Rect2(1040, box.position.y - 4, 190, 32))
	var tick := Control.new()
	tick.mouse_filter = MOUSE_FILTER_IGNORE
	tick.draw.connect(func() -> void:
		if _remember.button_pressed:
			tick.draw_polyline(PackedVector2Array([Vector2(5, 13), Vector2(11, 19), Vector2(21, 5)]), Color("ffd27a"), 3.5, true))
	put(tick, box)
	_remember.toggled.connect(func(_on: bool) -> void: tick.queue_redraw())
	_forgot.pressed.connect(func() -> void: show_status("Passwords cannot be recovered by e-mail yet. Please ask the owner of this server."))


func _set_mode(registering: bool) -> void:
	_registering = registering
	_repeat.visible = registering
	var gold := part("gold")
	var red := part("red")
	var down := Vector2(0, 62) if registering else Vector2.ZERO
	_go.position = gold.position + down
	_swap.position = red.position + down
	_go.text = "Create Account" if registering else "Sign In"
	_swap.text = "Back to Sign In" if registering else "New Player? Register"
	for c: CanvasItem in [_remember, _forgot]:
		c.visible = not registering
	for c in board.get_children():
		if c is TextureRect and c.size == part("check").size:
			c.visible = not registering
	show_status("")


func _submit() -> void:
	if _go.disabled:
		return
	if _registering and _pass.text != _repeat.text:
		show_status("The passwords do not match.")
		return
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	cfg.set_value("login", "user", _user.text.strip_edges() if _remember.button_pressed else "")
	cfg.save(PATH)
	submitted.emit("register" if _registering else "login", _user.text.strip_edges(), _pass.text)


func show_status(text_: String) -> void:
	_status.text = text_
	_plate.visible = text_ != ""


func set_enabled(on: bool) -> void:
	_go.disabled = not on
