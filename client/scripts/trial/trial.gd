class_name Trial
extends Node
## The Co-Solo Trial on the client. main.gd hands it every "trial..." message and each new world;
## nothing else in the game knows about it.

var world: World
var hud: Hud
var state := {}  ## the last picture of the running trial
var board: TrialBoard
var view: TrialView

var _marks := {}  ## id -> TrialMark
var _asked := false  ## the player opened the board
var _result := {}  ## shown until the player closes it, also after the way home


## Called after the player entered a map. An arena gets its own overlay, a city the board.
func attach(w: World, h: Hud) -> void:
	world = w
	hud = h
	_marks.clear()
	board = null
	view = null
	_asked = false
	if inside():
		_result = {}
		view = TrialView.new()
		view.setup(self)
		hud.add_child(view)
		return
	state = {}
	board = TrialBoard.create(self)
	hud.windows.add_child(board)
	for a: Actor in world.actors.values():
		if a.is_npc() and a.info.npc.role == "trial":
			a.mark("quest")
	if not _result.is_empty() and not _result.won:
		board.show_result(_result)
	elif not _result.is_empty():
		hud.say("system", "Smith Garo can temper your weapon with Star Iron.")
	_result = {}


func inside() -> bool:
	return world != null and is_instance_valid(world) and world.map.get("instance", false)


## The keeper was spoken to. Returns whether the conversation belongs to the trial.
func greeted(data: Dictionary) -> bool:
	var a: Actor = world.actors.get(int(data.id)) if world else null
	if a == null or not a.is_npc() or a.info.npc.role != "trial":
		return false
	a.face(world.me().tile)
	Sound.play("whisper", 0.0, -6.0)
	_asked = true
	ask("board")
	return true


func ask(action: String, id := "") -> void:
	Net.send("trial", {"action": action, "id": id})


func receive(kind: String, data: Dictionary) -> void:
	if world == null or not is_instance_valid(world):
		return
	match kind:
		"trial_board":
			if board and (_asked or data.has("mine") or board.visible):
				_asked = false
				board.show_offer(data)
		"trial":
			state = data
			if view:
				view.show_state(data)
		"trial_mark":
			var m := TrialMark.new()
			m.setup(data)
			_marks[int(data.id)] = m
			world.add_below(m)
			_wind_up(m, data)
		"trial_blow": _blow(data)
		"trial_calm":
			if _marks.has(int(data.id)):
				_marks[int(data.id)].fade()
				_marks.erase(int(data.id))
		"trial_roar":
			var a: Actor = world.actors.get(int(data.id))
			if a:
				a.swing(a, 1500.0)
				Sound.any("bear", 0.0, 2.0)
				world.effect("aura", a.position, 3.0, a)
			if view:
				view.banner("It is enraged!", Color("ff7a4a"))
		"trial_over":
			_result = data
			if view:
				view.show_result(data)


## The attacker raises its claws shortly before the blow lands.
func _wind_up(m: TrialMark, data: Dictionary) -> void:
	var by: Actor = world.actors.get(int(data.by))
	if by == null:
		return
	var aim := Vector2(data.dir[0], data.dir[1]) if data.kind != "circle" else Vector2(data.at[0], data.at[1]) - by.tile
	if aim.length() > 0.1:
		by.face(by.tile + aim)
	if data.kind == "rush":
		return
	await get_tree().create_timer(maxf(0.05, float(data.ms) / 1000.0 - 0.32)).timeout
	if is_instance_valid(by) and is_instance_valid(m) and not m.fading and by.is_alive() and by._act == "":
		by.swing(by, 720.0)


func _blow(data: Dictionary) -> void:
	var m: TrialMark = _marks.get(int(data.id))
	_marks.erase(int(data.id))
	var by: Actor = world.actors.get(int(data.by))
	if m and is_instance_valid(m):
		m.strike()
		if m.info.kind == "circle":
			world.effect("fire", m.position, float(m.info.radius) * 0.9)
		var d := Dust.new(1.6)
		d.position = by.position if by and m.info.kind != "circle" else m.position
		world.add_sorted(d)
		Sound.any("clash", 0.0, -5.0)
	for h: Dictionary in data.hits if data.get("hits") else []:
		var v: Actor = world.actors.get(int(h.id))
		if v:
			var hit := {"target": h.id, "damage": h.damage, "hp": h.hp}
			if h.has("crit"):
				hit.crit = true
			world._land(v, hit, by)
