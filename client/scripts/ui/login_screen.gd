class_name LoginScreen
extends Control
## Sign in, or create an account.

signal submitted(kind: String, username: String, password: String)

var _registering := false
var _title := UiSkin.label("Twin Realms", 26, Color("ffd97a"))
var _user := LineEdit.new()
var _pass := LineEdit.new()
var _repeat := LineEdit.new()
var _status := UiSkin.label("", 11, Color("ff9a86"))
var _go: Button
var _swap: Button


func _ready() -> void:
	var box := UiSkin.dialog(self, 260)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_title)
	for f: Array in [[_user, "Username"], [_pass, "Password"], [_repeat, "Repeat password"]]:
		var field: LineEdit = f[0]
		field.placeholder_text = f[1]
		field.max_length = 72
		field.secret = f[0] != _user
		field.text_submitted.connect(func(_t: String) -> void: _submit())
		box.add_child(field)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(230, 30)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_go = UiSkin.button("", _submit)
	_swap = UiSkin.button("", func() -> void: _set_mode(not _registering))
	box.add_child(_go)
	box.add_child(_swap)
	box.add_child(_status)
	box.add_child(UiSkin.button("Exit", func() -> void: get_tree().quit()))
	_set_mode(false)
	_user.grab_focus()


func _set_mode(registering: bool) -> void:
	_registering = registering
	_repeat.visible = registering
	_go.text = "Create account" if registering else "Sign in"
	_swap.text = "Back to sign in" if registering else "New player? Register"
	_status.text = ""


func _submit() -> void:
	if _go.disabled:
		return
	if _registering and _pass.text != _repeat.text:
		show_status("The passwords do not match.")
		return
	submitted.emit("register" if _registering else "login", _user.text.strip_edges(), _pass.text)


func show_status(text: String) -> void:
	_status.text = text


func set_enabled(on: bool) -> void:
	_go.disabled = not on
