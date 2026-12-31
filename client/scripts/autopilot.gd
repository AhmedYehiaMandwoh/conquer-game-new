class_name Autopilot
extends Node
## Debug builds only: drives the real client from the command line for end-to-end tests.
## godot -- --auto=user:password:CharName:class --walk=x,y --report=/path/prefix --seconds=8 --players=2 --look=1
##        [--tour=play|skills|hunt:grey_wolf|party:lead|party:join] [--partner=OtherCharacterName]
## The clock starts once that many players are visible, so parallel clients stay in step.

var main: Node

var _account := PackedStringArray()
var _walk := Vector2.INF
var _report := ""
var _seconds := 8.0
var _time := 0.0
var _log: Array[Dictionary] = []
var _walked := false
var _players := 1
var _look := 0
var _login := false  ## the account already exists
var _tour := ""  ## see tour.gd
var _partner := ""  ## the other player a two-client tour needs by name


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var kv := arg.split("=", true, 1)
		if kv.size() < 2:
			continue
		match kv[0]:
			"--auto": _account = kv[1].split(":")
			"--walk": _walk = Vector2(float(kv[1].split(",")[0]), float(kv[1].split(",")[1]))
			"--report": _report = kv[1]
			"--seconds": _seconds = float(kv[1])
			"--players": _players = int(kv[1])
			"--tour": _tour = kv[1]
			"--partner": _partner = kv[1]
			"--login": _login = true
			"--look": _look = int(kv[1])
	if _account.size() == 2:
		_capture_menus()
		return
	if _account.size() != 4:
		queue_free()
		return
	Net.ready_to_auth.connect(func() -> void:
		if main._token == "":  # otherwise main.gd is resuming the session
			_register_through_form())
	Net.message.connect(func(kind: String, data: Variant) -> void:
		if kind == "auth_ok" and main._character == 0:
			if data.characters.is_empty():
				main._characters.created.emit(_account[2], _account[3], _look)
			else:
				main._characters.chosen.emit(int(data.characters[0].id)))


func _register_through_form() -> void:
	var form: LoginScreen = main._login
	if not _login:
		form._swap.pressed.emit()
	form._user.text = _account[0]
	form._pass.text = _account[1]
	form._repeat.text = _account[1]
	form._go.pressed.emit()


## A real mouse click, so picking and coordinate conversion are tested too.
func _click(world_position: Vector2) -> void:
	var at := get_viewport().get_screen_transform() * get_viewport().canvas_transform * world_position
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		e.global_position = at
		Input.parse_input_event(e)


## --auto=user:password walks through sign-up and character creation with real clicks.
func _capture_menus() -> void:
	set_process(false)
	var t := Tour.new()
	t.main = main
	t.report = _report
	add_child(t)
	await t.menus(_account[0], _account[1])


func _process(delta: float) -> void:
	var w: World = main._world
	if w == null or w.me() == null:
		return
	if _time == 0.0 and w.actors.values().filter(func(a: Actor) -> bool: return a.is_player()).size() < _players:
		return
	if _tour != "":
		set_process(false)
		var t := Tour.new()
		t.main = main
		t.what = _tour
		t.report = _report
		t.partner = _partner
		add_child(t)
		t.begin()
		return
	_time += delta
	if has_meta("done"):
		if _time > _seconds + 6.0:  # stay visible until the other client finished recording
			get_tree().quit()
		return
	if not _walked and _time > _seconds * 0.4 and _walk != Vector2.INF:
		_walked = true
		_click(Iso.to_screen(_walk))
	var row := {}
	for a: Actor in w.actors.values():
		if not a.is_player():
			continue
		row[a.info.name] = [snappedf(a.tile.x, 0.01), snappedf(a.tile.y, 0.01), a.is_walking()]
	_log.append({"t": Time.get_unix_time_from_system(), "actors": row})
	if _time > _seconds:  # only now: saving a picture freezes the client for almost a second
		_shot("end")
		FileAccess.open(_report + ".json", FileAccess.WRITE).store_string(JSON.stringify(_log))
		set_meta("done", true)


func _shot(tag: String) -> void:
	if DisplayServer.get_name() != "headless":
		get_viewport().get_texture().get_image().save_png("%s_%s.png" % [_report, tag])
