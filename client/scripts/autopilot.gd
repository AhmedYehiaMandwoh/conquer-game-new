class_name Autopilot
extends Node
## Debug builds only: drives the real client from the command line for end-to-end tests.
## godot -- --auto=user:password:CharName:class --walk=x,y --report=/path/prefix --seconds=8 --players=2 --look=1 [--hunt=reed_bandit]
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
var _hunt := ""  ## monster kind to fight after walking
var _kills := 0
var _shots := 0.0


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
			"--hunt": _hunt = kv[1]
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


## --auto=user:password only captures the menu screens.
func _capture_menus() -> void:
	set_process(false)
	await get_tree().create_timer(2.0).timeout
	_shot("login")
	_register_through_form()
	await get_tree().create_timer(2.0).timeout
	_shot("create")
	get_tree().quit()


func _process(delta: float) -> void:
	var w: World = main._world
	if w == null or w.me() == null:
		return
	if _time == 0.0 and w.actors.values().filter(func(a: Actor) -> bool: return not a.is_monster()).size() < _players:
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
		if a.is_monster():
			continue
		row[a.info.name] = [snappedf(a.tile.x, 0.01), snappedf(a.tile.y, 0.01), a.is_walking()]
	_log.append({"t": Time.get_unix_time_from_system(), "actors": row})
	if _hunt != "":
		_fight(w, delta)
	if _time > _seconds * 0.6 and not has_meta("mid"):
		set_meta("mid", true)
		_shot("mid")
	if _time > _seconds:
		_shot("end")
		FileAccess.open(_report + ".json", FileAccess.WRITE).store_string(JSON.stringify(_log))
		set_meta("done", true)


## Clicks monsters with the real mouse until time runs out, saving a picture every second.
func _fight(w: World, delta: float) -> void:
	_shots += delta
	if w.target_id != 0 or w.me().is_walking():
		if w.target_id != 0 and _shots > 1.0:
			_shots = 0.0
			_kills += 1
			_shot("hunt%02d" % _kills)
		return
	if _shots < 0.4:
		return
	_shots = 0.0
	var best: Actor
	for a: Actor in w.actors.values():
		if a.is_monster() and a.is_alive() and not a.has_meta("dead") and a.info.monster == _hunt and (best == null or a.tile.distance_to(w.me().tile) < best.tile.distance_to(w.me().tile)):
			best = a
	if best == null:
		return
	if best.tile.distance_to(w.me().tile) < 7.0:
		_click(best.position + Vector2(0, -60))
	else:
		_click(Iso.to_screen(w.me().tile + (best.tile - w.me().tile).limit_length(6.0)))


func _shot(tag: String) -> void:
	if DisplayServer.get_name() != "headless":
		get_viewport().get_texture().get_image().save_png("%s_%s.png" % [_report, tag])
