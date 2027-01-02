extends Node
## Goes from the city to the war map and home again, twice, with the keys and the mouse a player uses: --trip
## It lives beside the scenes, so it is still there when they change.
const FILE := "user://trip_test.json"

var bad := 0
var _book := {}      ## what every thing gives in the city, and what he is there
var out := "."
var hands := 0       ## what a real hand did to this window meanwhile


func check(what: String, ok: bool, more := "") -> void:
	print("CHECK %s: %s %s" % ["ok" if ok else "FAIL", what, more])
	if not ok:
		bad += 1


## The test marks its own keys and clicks with MINE. All else comes from whoever sits at the computer.
const MINE := 7


func _input(e: InputEvent) -> void:
	if e.device != MINE and (e is InputEventKey or e is InputEventMouse):
		hands += 1
		get_viewport().set_input_as_handled()


func _numbers() -> Dictionary:
	return JSON.parse_string(JSON.stringify({"items": Net.game.catalog.items, "stats": {"he": Net.session.stats}}))


func _changed() -> String:
	var now := _numbers()
	var s := ""
	for part: String in _book:
		for k: String in _book[part]:
			if now[part][k] != _book[part][k]:
				s += "%s: %s is now %s  " % [k, _book[part][k], now[part][k]]
	return s


func here() -> Node:
	return get_tree().current_scene


func secs(t: float) -> void:
	await get_tree().create_timer(t).timeout


func snap(name_: String) -> void:
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/trip_%s.png" % [out, name_])


func press(key: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.device = MINE
		e.physical_keycode = key
		e.keycode = key
		e.pressed = down
		Input.parse_input_event(e)
		await get_tree().process_frame
		await get_tree().process_frame


func click(at: Vector2) -> void:
	var m := InputEventMouseMotion.new()
	m.device = MINE
	m.position = at
	m.global_position = at
	get_viewport().push_input(m, true)
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.device = MINE
		e.button_index = MOUSE_BUTTON_LEFT
		e.position = at
		e.global_position = at
		e.pressed = down
		get_viewport().push_input(e, true)
		await get_tree().process_frame


## Waits until the other scene stands and the dark is gone. Gives back the seconds it took.
func arrive(id: String) -> float:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 40000:
		await get_tree().process_frame
		if here() and not Trip.busy and here().get("map") and here().map.id == id:
			break
	return (Time.get_ticks_msec() - t) / 1000.0


func rate() -> float:
	await secs(0.5)
	var t := Time.get_ticks_usec()
	for i in 120:
		await get_tree().process_frame
	return 120.0 * 1e6 / (Time.get_ticks_usec() - t)


func _ready() -> void:
	name = "TripCheck"
	for q in OS.get_cmdline_user_args():
		if q.begins_with("--out="):
			out = q.trim_prefix("--out=")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	get_window().mouse_passthrough = true                 # the real mouse goes through to what lies below
	await secs(1.0)
	Net.file = FILE
	Net.keep = true
	Net.own.gold = 1234
	Net.add("star_iron", 7)
	Net.bag_changed()
	var mine := JSON.stringify(Net.own)
	_book = _numbers()
	var nodes := []
	var video := []
	var speed := []
	for turn in [1, 2]:
		speed.append(await rate())
		nodes.append(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
		video.append(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
		check("away from the gate there is no way in", not here().at_gate())
		here().world.request_move(Vector2(44.5, 29.5))
		for i in 200:
			await secs(0.05)
			if here().path.is_empty():
				break
		check("he walks to the gate", here().at_gate(), str(here().me.position))
		if not here().at_gate():
			break
		await secs(0.3)
		check("it says what E does", "Enter Bellfall" in here()._prompt.text, here()._prompt.text)
		if turn == 1:
			await snap("gate")
		await press(KEY_E)
		await secs(0.34)
		if turn == 1:
			await snap("dark")
		var t := await arrive(here().map.id if here() and here().map.id != "twin_city" else JSON.parse_string(FileAccess.get_file_as_string("res://assets/war/war.json")).id)
		check("he stands in Bellfall", here().map.id != "twin_city" and here().me.position.y > -5.0, "%.1f s" % t)
		await secs(0.8)
		await secs(0.8)
		check("the city's birds are gone", not Sound._birds.playing)
		check("and the match's own numbers", _changed() != "")
		check("with the match's things only", Net.own.gear == {"weapon": "pole_1"} and int(Net.own.gold) == 0 and Net.session.amount("star_iron") == 0 and Net.session.amount("potion_hp") == 0)
		if turn == 1:
			await snap("bellfall")
		Net.add("potion_hp", 3)
		Net.bag_changed()
		check("what he finds he can use there", Net.session.amount("potion_hp") == 3)
		check("his save still holds his own things", JSON.stringify(JSON.parse_string(FileAccess.get_file_as_string(FILE))) == JSON.stringify(JSON.parse_string(mine)))
		here().hud.windows.show_window("system")
		await secs(0.4)
		if turn == 1:
			await snap("system")
		var way: Button
		for b: Button in here().hud.windows.find_children("*", "Button", true, false):
			if b.text == "Return to the city" and b.is_visible_in_tree():
				way = b
		check("the System window has the way home", way != null)
		if way == null:
			break
		await click(way.get_global_rect().get_center())
		t = await arrive("twin_city")
		check("he is home", here().map.id == "twin_city", "%.1f s" % t)
		await secs(0.5)
		check("before the gate, on free ground", here().me.position.distance_to(Vector3(here().HOME.x, 0, here().HOME.y)) < 0.5, str(here().me.position))
		check("things give what they gave before", _changed() == "", _changed())
		check("with all that was his", JSON.stringify(JSON.parse_string(JSON.stringify(Net.own))) == JSON.stringify(JSON.parse_string(mine)))
		if turn == 1:
			await snap("home")
		await secs(1.0)
		check("and the birds are back", Sound._birds.playing)
		check("no way home is offered in the city", not Net.match_on)
	speed.append(await rate())
	nodes.append(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	video.append(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
	check("nothing is left behind by a trip", nodes[2] <= nodes[1] + 5 and video[2] < video[1] * 1.05 + 20.0, "nodes %s, picture memory %s MB, fps %s" % [nodes, video, speed])
	await fallen(mine)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE))
	print("TRIP a real hand touched the window %d times" % hands)
	print("TOUR done, %d failed" % bad)
	get_tree().quit(1 if bad else 0)


## The circle takes his life in Bellfall, and the button he is then shown brings him home whole.
func fallen(mine: String) -> void:
	if here().map.id != "twin_city":
		check("he starts the third trip from the city", false)
		return
	here().world.request_move(Vector2(44.5, 29.5))
	for i in 200:
		await secs(0.05)
		if here().path.is_empty():
			break
	await secs(0.3)
	await press(KEY_E)
	await secs(0.5)
	await arrive(JSON.parse_string(FileAccess.get_file_as_string("res://assets/war/war.json")).id)
	check("he goes in a third time", here().map.id != "twin_city")
	if here().map.id == "twin_city":
		return
	while not here().loot.done:
		await get_tree().process_frame
	here().ring.begin()
	await secs(0.5)
	check("the circle is drawn", here().ring.on and here().ring._card.visible)
	await snap("ring")
	here().ring.hurt(9999.0)
	await secs(2.6)
	check("he has fallen, and the mouse is out", here().ring.down and Net.hp == 0.0 and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE)
	await snap("fallen")
	var way: Button
	for b: Button in here().hud.find_children("*", "Button", true, false):
		if b.text == "Return to the city" and b.is_visible_in_tree():
			way = b
	check("he is shown the way home", way != null)
	if way == null:
		return
	await click(way.get_global_rect().get_center())
	await arrive("twin_city")
	check("the button brings him home", here().map.id == "twin_city")
	await secs(0.5)
	check("alive and whole", Net.hp >= float(Net.session.stats.max_hp) - 0.5, "%.0f of %.0f" % [Net.hp, Net.session.stats.max_hp])
	check("things give what they gave before the fall", _changed() == "", _changed())
	check("with all that was his again", JSON.stringify(JSON.parse_string(JSON.stringify(Net.own))) == JSON.stringify(JSON.parse_string(mine)))
	var was: Vector3 = here().me.position
	here().world.request_move(Vector2(44.5, 29.5))
	await secs(1.5)
	check("and he walks", here().me.position.distance_to(was) > 1.0)
	await snap("home_again")
	# the last trip: he wins, and the gift is his at home
	var gold := int(Net.own.gold)
	here().world.request_move(Vector2(44.5, 29.5))
	for i in 200:
		await secs(0.05)
		if here().path.is_empty():
			break
	await secs(0.3)
	await press(KEY_E)
	await secs(0.5)
	await arrive(JSON.parse_string(FileAccess.get_file_as_string("res://assets/war/war.json")).id)
	check("he goes in to win", here().map.id != "twin_city")
	if here().map.id == "twin_city":
		return
	while not here().loot.done:
		await get_tree().process_frame
	here().ring.begin()
	await secs(0.5)
	here().ring.others(0)
	for i in 60:
		await secs(0.2)
		if here().ring.victory.ready_:
			break
	check("he has won, and the mouse is out", here().ring.won and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE)
	await snap("won")
	for b: Button in here().ring.victory.find_children("*", "Button", true, false):
		await click(b.get_global_rect().get_center())
	await arrive("twin_city")
	await secs(0.5)
	check("the gold is in his purse at home", here().map.id == "twin_city" and int(Net.own.gold) == gold + Prize.GOLD, "%d to %d" % [gold, int(Net.own.gold)])
	check("the cape is on his back at home", Prize.worn() and here().hero.cape_cloth != null and here().hero.parts.a_cape.visible)
	await snap("won_home")
