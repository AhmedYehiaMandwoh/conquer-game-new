class_name Tour
extends Node
## Debug builds only: plays the real game with real mouse and key events and checks the result.
## --tour=play     a new character: jump, shop, map, fight, quest, chat, windows
## --tour=skills   next to the training dummies: every learned skill
## --tour=move     walking, running, breath, jumps, clicks on the interface, walls and awnings
## --tour=trial:solo, trial:lead, trial:join, trial:fail    the Co-Solo Trial from the keeper to the smith
## --tour=party:lead, party:join    a party of two, its talk, its leadership and the trial it starts
## --tour=monkey    the Monkey King: his own art, the slam's wind-up and strike, and the frame it lands on
## --tour=copies   the six copies: drawn, each with its own number, and in front of and behind him
## --tour=jump     the jump: the frame follows the share of the air time spent, across the whole arc
## --tour=combo    next to the training dummies: twelve plain blows, watched frame by frame
## --tour=hunt:grey_wolf   looks for that beast and fights it
## --tour=field    the view's zoom, the ground under a fall, and one click that jumps
## --tour=deaths   a beast felled by a copy's blow, by the last blow of a chain, and after coming back
## --tour=hud      the bottom-right button row: inside the window at 1920x1080 and at 1280x720, with a picture of each

var main: Node
var what := ""
var report := ""
var partner := ""  ## the other client's character, for the tours that need two
var results := {}

var _ctrl := false
var _frames := PackedFloat32Array()


func _process(delta: float) -> void:
	_frames.append(delta)


func w() -> World:
	return main._world


func hud() -> Hud:
	return main._hud


func s() -> Session:
	return main._session


func shift(down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = KEY_SHIFT
	e.physical_keycode = KEY_SHIFT
	e.pressed = down
	Input.parse_input_event(e)


func begin() -> void:
	await wait(2.5)
	if what != "move":
		shift(true)  # the other tours run, as anyone in a hurry would
	if what == "play":
		await _play()
		check("tour finished", results.has("walking and hits make sound"))
	elif what == "skills":
		await _skills()
	elif what == "move":
		await _move()
	elif what.begins_with("trial:"):
		await _trial(what.substr(6))
	elif what.begins_with("party:"):
		await _party(what.substr(6))
	elif what == "monkey":
		await _monkey()
	elif what == "copies":
		await _copies()
	elif what == "jump":
		await _jump()
	elif what == "combo":
		await _blows()
	elif what.begins_with("hunt:"):
		await _hunt(what.substr(5))
	elif what == "hud":
		await _hud()
	elif what == "field":
		await _field()
	elif what == "deaths":
		await _deaths()
	_finish()


func _finish() -> void:
	var failed := results.keys().filter(func(k: String) -> bool: return not results[k])
	print("TOUR %s: %d checks, %d failed %s" % [what, results.size(), failed.size(), failed])
	_frames.sort()
	print("FRAMES %d, middle %.1f ms, slowest 1 in 100 %.1f ms, on %s" % [_frames.size(), _frames[_frames.size() / 2] * 1000.0, _frames[int(_frames.size() * 0.99)] * 1000.0, RenderingServer.get_video_adapter_name()])
	print("SOUNDS ", Sound.played)
	get_tree().quit(1 if failed or results.size() < 2 else 0)


func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout


func until(cond: Callable, limit := 8.0) -> bool:
	var end := Time.get_ticks_msec() + int(limit * 1000)
	while Time.get_ticks_msec() < end:
		if w() and w().me() and cond.call():
			return true
		await get_tree().process_frame
	return false


func check(name: String, ok: bool) -> void:
	results[name] = ok
	print("CHECK %s %s" % ["ok  " if ok else "FAIL", name])


func shot(tag: String) -> void:
	if DisplayServer.get_name() == "headless":
		return  # nothing is drawn, so there is nothing to keep
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s_%s.png" % [report, tag])


func mouse(at: Vector2, down: bool, button := MOUSE_BUTTON_LEFT) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = button
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if down and button == MOUSE_BUTTON_LEFT else 0
	e.pressed = down
	e.ctrl_pressed = _ctrl
	e.position = at
	e.global_position = at
	Input.parse_input_event(e)


func move(at: Vector2, held := false) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	e.relative = Vector2(3, 3)
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0
	Input.parse_input_event(e)


func click(at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	move(at)
	await get_tree().process_frame
	mouse(at, true, button)
	await get_tree().process_frame
	mouse(at, false, button)
	await get_tree().process_frame


func click_world(at: Vector2) -> void:
	await click(get_viewport().get_screen_transform() * get_viewport().canvas_transform * at)


func middle(c: Control) -> Vector2:
	return get_viewport().get_screen_transform() * c.get_global_rect().get_center()


func key(code: Key, text := "") -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = down
		if text != "":
			e.unicode = text.unicode_at(0)
		Input.parse_input_event(e)
		await get_tree().process_frame


func find_button(root: Node, text: String) -> Button:
	for c in root.find_children("*", "Button", true, false):
		if c.text == text and c.is_visible_in_tree():
			return c
	return null


func find_tip(root: Node, tip: String) -> Button:
	for c in root.find_children("*", "Button", true, false):
		if c.tooltip_text == tip and c.is_visible_in_tree():
			return c
	return null


func npc(role: String, title := "") -> Actor:
	for a: Actor in w().actors.values():
		if a.is_npc() and a.info.npc.role == role and (title == "" or a.info.npc.title == title):
			return a
	return null


func foe(kind: String) -> Actor:
	var best: Actor
	for a: Actor in w().actors.values():
		if a.is_monster() and a.is_alive() and not a.has_meta("dead") and a.info.monster == kind and (best == null or a.tile.distance_to(w().me().tile) < best.tile.distance_to(w().me().tile)):
			best = a
	return best


## Walks with the large map, like a player would.
func travel(to: Vector2, limit := 25.0) -> bool:
	if not hud().windows.is_open("map"):
		await key(KEY_M)
		await wait(0.3)
	var map: MapView = hud().windows._map
	await click(get_viewport().get_screen_transform() * (map.get_global_transform() * map.to_view(to)))
	await key(KEY_M)
	return await until(func() -> bool: return w().me().tile.distance_to(to) < 1.6, limit)


func type(field: LineEdit, text: String) -> void:
	await click(middle(field))
	for c in text:
		await key(OS.find_keycode_from_string(c.to_upper()), c)


func menus(user: String, password: String) -> void:
	what = "menus"
	await wait(2.5)
	var l: LoginScreen = main._login
	await shot("login")
	await click(middle(l._forgot))
	check("forgot password explains", l._status.text != "")
	await click(middle(l._swap))
	check("register mode", l._registering and l._repeat.visible)
	await type(l._user, user)
	await type(l._pass, password)
	await type(l._repeat, "wrong")
	await click(middle(l._go))
	check("different passwords are refused", l._status.text.contains("match"))
	await shot("register")
	l._repeat.clear()
	await type(l._repeat, password)
	await click(middle(l._go))
	await wait(1.5)
	check("account opens character creation", main._characters != null and main._characters._creating)
	var c: CharacterScreen = main._characters
	if c == null:
		_finish()
		return
	for k: String in ["archer", "mage", "assassin", "warrior"]:
		await click(middle(find_button(c, k.capitalize())))
		await wait(0.3)
		check("choose " + k, c._kind == k)
		await shot("create_" + k)
	for i in 2:
		if i == 1:
			await click(middle(find_button(c, "+ New Character")))
			await wait(0.2)
		await click(get_viewport().get_screen_transform() * (c._heroes[1 - i].get_global_transform() * (c._heroes[1 - i].size * Vector2(0.62, 0.5))))
		check("click the %s" % ["woman", "man"][i], c._look == 1 - i)
		var field: LineEdit = c.find_children("*", "LineEdit", true, false)[0]
		await type(field, "h" + user.right(8) + ["a", "b"][i])
		await click(middle(find_button(c, "Create")))
		await wait(1.2)
		check("character %d created" % (i + 1), c._list.size() == i + 1 and not c._creating)
	await shot("list")
	await click(middle(find_button(c, "Enter World")))
	await wait(3.0)
	check("enters the world", main._world != null)
	_finish()


func _play() -> void:
	await shot("1_start")
	var from := w().me().tile
	_ctrl = true
	await click_world(Iso.to_screen(from + Vector2(4, 1)))
	_ctrl = false
	check("ctrl click jumps", await until(func() -> bool: return w().me().is_flying(), 2.0))
	await wait(0.15)
	await shot("2_jump")
	check("lands where clicked", await until(func() -> bool: return not w().me().is_flying() and w().me().tile.distance_to(from + Vector2(4, 1)) < 1.0, 3.0))
	# the market
	await travel(Vector2(28.5, 42.5))
	await wait(0.5)
	var stall: Rect2 = w()._stalls[0]
	for r in w()._stalls:
		if r.get_center().distance_to(w().me().position) < stall.get_center().distance_to(w().me().position):
			stall = r
	await click_world(stall.get_center() + Vector2(0, stall.size.y * 0.1))
	check("stall opens shop and bag", await until(func() -> bool: return hud().windows.is_open("shop") and hud().windows.is_open("inventory"), 10.0))
	await wait(0.5)
	await shot("3_shop")
	var gold := int(s().bag.gold)
	var b := find_button(hud().windows._win.shop, "Buy")
	if b:
		await click(middle(b))
	check("buying costs gold", await until(func() -> bool: return int(s().bag.gold) < gold, 3.0))
	gold = int(s().bag.gold)
	await click(middle(hud().windows._bag[0]), MOUSE_BUTTON_RIGHT)
	check("right click sells", await until(func() -> bool: return int(s().bag.gold) > gold, 3.0))
	await key(KEY_ESCAPE)
	await key(KEY_ESCAPE)
	check("escape closes windows", not hud().windows.is_open("shop") and not hud().windows.is_open("inventory"))
	# quest
	await key(KEY_M)
	await wait(0.4)
	await shot("4_map")
	await key(KEY_M)
	check("map click walks", await travel(Vector2(20.5, 14.5), 40.0))
	await wait(0.5)
	await click_world(npc("quest").position + Vector2(0, -90))
	check("elder talks", await until(func() -> bool: return hud().windows.is_open("talk"), 6.0))
	await wait(0.3)
	await shot("5_quest")
	b = find_button(hud().windows._win.talk, "Accept")
	if b:
		await click(middle(b))
	check("quest accepted", await until(func() -> bool: return not s().quests.active.is_empty(), 3.0))
	await key(KEY_ESCAPE)
	# training dummies
	check("walk to the yard", await travel(Vector2(28.5, 24.2), 40.0))
	await wait(0.4)
	var d := foe("training_dummy")
	await click_world(d.position + Vector2(0, -70))
	check("click attacks", await until(func() -> bool: return d.info.hp < d.info.max_hp, 6.0))
	await shot("6_fight")
	var mp := float(s().stats.mp)
	await key(KEY_1)
	check("key 1 casts", await until(func() -> bool: return float(s().stats.mp) < mp, 3.0))
	await wait(0.2)
	await shot("7_skill")
	await wait(1.0)
	await shot("8_fight")
	# chat
	await key(KEY_ENTER)
	for c in "hello":
		await key(OS.find_keycode_from_string(c.to_upper()), c)
	await key(KEY_ENTER)
	check("chat arrives", await until(func() -> bool: return hud()._lines.any(func(l: Dictionary) -> bool: return l.channel == "world" and l.text == "hello"), 3.0))
	check("typing did not trigger keys", not hud().windows.is_open("character"))
	for k: Array in [[KEY_C, "character"], [KEY_K, "skills"], [KEY_Q, "quest"], [KEY_G, "guild"], [KEY_ESCAPE, "system"]]:
		if k[1] != "system":
			await key(k[0])
		else:
			hud().windows.toggle("system")
		await wait(0.4)
		check("window " + k[1], hud().windows.is_open(k[1]))
		if k[1] == "skills":
			await _drag_skill()
		await shot("9_" + k[1])
		await key(KEY_ESCAPE)
		await wait(0.1)
	check("music plays", Sound._music.playing)
	check("walking and hits make sound", Sound.played.has("step_stone") and Sound.played.keys().any(func(k: String) -> bool: return k.begins_with("wood_")))


## Drags the third skill onto the tenth square of the bar.
func _drag_skill() -> void:
	var slots: Array = hud().windows._win.skills.find_children("*", "Slot", true, false)
	if slots.size() < 3:
		check("drag skill to bar", false)
		return
	var a := middle(slots[2])
	var b := middle(hud()._bar[9])
	move(a)
	await get_tree().process_frame
	mouse(a, true)
	for i in 9:
		await get_tree().process_frame
		move(a.lerp(b, i / 8.0), true)
	await get_tree().process_frame
	mouse(b, false)
	await wait(0.2)
	check("drag skill to bar", hud()._bar[9].what == slots[2].what)


func _skills() -> void:
	await travel(Vector2(28.5, 24.4) if s().kind in ["warrior", "assassin"] else Vector2(28.5, 26.5), 40.0)
	await wait(0.6)
	var n := 0
	for k in s().skills():
		n += 1
		if int(s().skill(k).level) > int(s().stats.level):
			continue
		var d := foe("training_dummy")
		if d:
			w().target_id = int(d.info.id)
		var mp := float(s().stats.mp)
		w().cast(k)
		check("cast " + k, await until(func() -> bool: return float(s().stats.mp) < mp or s().cooldown(k) > 0.0, 5.0))
		for i in 3:
			await wait([0.1, 0.22, 0.25][i])
			await shot("%s_%d_%s_%d" % [s().kind, n, k, i])
		await wait(1.6)
	await shot("%s_end" % s().kind)


## A dummy that stands; the classes take different ones, so tests can run side by side.
func _mark() -> Actor:
	var up := w().actors.values().filter(func(a: Actor) -> bool: return a.is_monster() and a.info.monster == "training_dummy" and a.is_alive() and not a.has_meta("dead"))
	up.sort_custom(func(x: Actor, y: Actor) -> bool: return x.info.id < y.info.id)
	return up[["warrior", "mage", "archer", "assassin"].find(w().me().info["class"]) % up.size()] if up else null


## Follows this player for a while: gaits seen, speed, and how much the feet slide.
func _watch(seconds: float) -> Dictionary:
	var a := w().me()
	var out := {"kinds": {}, "slide": 0.0, "speed": 0.0, "hop": 0.0}
	var end := Time.get_ticks_msec() + int(seconds * 1000)
	var last := a.tile + a._error
	var n := 0
	while Time.get_ticks_msec() < end and a.is_walking():
		await get_tree().process_frame
		var dt := get_process_delta_time()
		var kind := String(a._sprite.animation).get_slice("_", 0)
		out.kinds[kind] = out.kinds.get(kind, 0) + 1
		var at := a.tile + a._error
		out.hop = maxf(out.hop, at.distance_to(last) - 6.0 * dt)
		last = at
		n += 1
		out.speed = a._speed
		if n > 6 and a._act == "" and kind in Actor.GAITS and a.is_walking():  # what one planted foot moves against the ground, per second
			out.slide = maxf(out.slide, absf(a._sprite.speed_scale * Sprites.stride(a._model, kind) - a._seen))
	return out


func _hop(to: Vector2) -> bool:
	_ctrl = true
	await click_world(Iso.to_screen(to))
	_ctrl = false
	return await until(func() -> bool: return w().me().is_flying(), 0.8)


func _landed() -> bool:
	return await until(func() -> bool: return not w().me().is_flying(), 2.0)


func _blocked(p: Vector2) -> bool:
	var meta := Sprites.read_json("res://assets/world/objects.json")
	for o: Dictionary in w().map.objects:
		var f: Array = meta[o.type].footprint
		if absf(p.x - o.x) < f[0] / 2.0 and absf(p.y - o.y) < f[1] / 2.0:
			return true
	return w().map.legend[w().map.tiles[int(p.y)][int(p.x)]].get("blocked", false)


func _move() -> void:
	var a := w().me()
	await wait(0.5)
	# down the open road south of the city
	var start := a.tile
	w().request_move(Vector2(31.5, 66.0))
	check("starts to walk", await until(func() -> bool: return a.is_walking(), 2.0))
	var walk := await _watch(1.6)
	await shot("1_walk")
	await wait(0.4)  # taking a picture stalls the client
	print("walk ", walk)
	check("walking is the default gait", walk.kinds.keys() == ["walk"] or walk.kinds.keys() == ["idle", "walk"])
	check("walking feet do not slide", walk.slide < 0.05)
	shift(true)
	await until(func() -> bool: return a._gait == "run", 1.0)
	var run := await _watch(1.0)
	await shot("2_run")
	print("run ", run)
	check("shift runs, through the gait in between", run.kinds.has("brisk") and run.kinds.has("run"))
	check("running feet do not slide", run.slide < 0.05)
	check("running is faster", run.speed > walk.speed * 1.8)
	check("no hop when the gait changes", walk.hop < 0.12 and run.hop < 0.12)
	check("running costs breath", hud()._breath != null and float(hud()._breath.get_meta("part")) < 0.98)
	shift(false)
	check("letting go walks again", await until(func() -> bool: return a._gait == "walk", 1.0))
	# the leap
	await click_world(Iso.to_screen(a.tile + Vector2(0, 1.5)))
	check("a click walks there", await until(func() -> bool: return not a.is_walking(), 8.0))
	var from := a.tile
	check("ctrl click jumps", await _hop(from + Vector2(-0.6, -5)))
	var high := 0.0
	var small := 1.0
	var grounded := true
	var shown := false
	while a.is_flying():
		await get_tree().process_frame
		high = maxf(high, a.height())
		small = minf(small, a._shadow.transform.x.x)
		grounded = grounded and a.position.distance_to(Iso.to_screen(a.tile + a._error)) < 0.5 and a._shadow.position == Vector2.ZERO
		if not shown and a.height() > 70.0:
			shown = true
			await shot("3_jump")
	check("a clear arc", high > 80.0)
	check("the shadow stays on the ground and shrinks", grounded and small < 0.8)
	var dust := w()._sorted.get_children().filter(func(n: Node) -> bool: return n is Dust)
	check("dust where it lands", dust.size() == 1 and dust[0].position.distance_to(a.position) < 60.0)
	await wait(0.5)
	var rest := await _rest_after(a.tile + Vector2(-1, 3), a.tile)
	print("rest between leaps %.2f s" % rest)
	check("a short rest between leaps", rest > 0.2 and rest < 0.5)
	await _landed()
	await wait(0.08)
	await shot("4_dust")
	await wait(0.5)
	# clicks on the interface belong to the interface
	_ctrl = true
	await click(middle(hud()._bar[5]))
	await key(KEY_I)
	await wait(0.4)
	await click(middle(hud().windows._win.inventory))
	_ctrl = false
	check("ctrl click on bar and window does not jump", not await until(func() -> bool: return a.is_flying(), 0.7))
	await key(KEY_I)
	# around the market: behind an awning, and leaps against stall, wall and hall
	shift(true)
	var stall: Dictionary
	for o: Dictionary in w().map.objects:
		if o.type.begins_with("stall") and (stall.is_empty() or Vector2(o.x, o.y).distance_to(a.tile) < Vector2(stall.x, stall.y).distance_to(a.tile)):
			stall = o
	var middle_ := Vector2(stall.x, stall.y)
	var behind := middle_ + Vector2(-2.9, -2.4)
	await travel(behind, 25.0)
	await until(func() -> bool: return not a.is_walking(), 4.0)
	await wait(0.6)
	await shot("5_awning")
	var open: bool = w()._holes.any(func(h: Array) -> bool: return h[0] == a and h[2] > 0.9)
	var covered: bool = w()._tall.any(func(t: Sprite2D) -> bool: return t.position.y > a.position.y and Rect2(t.position + t.offset, t.region_rect.size).has_point(a.chest()))
	print("behind the awning at %s: covered %s, window %s" % [a.tile, covered, open])
	check("an awning never hides the player", open or not covered)
	var bad := 0
	var hops := 0
	for to: Vector2 in [middle_, middle_ + Vector2(3, 3), middle_ + Vector2(-1, 6), middle_ + Vector2(5, -1), middle_ + Vector2(0, -4), middle_, middle_ + Vector2(-6, 0), behind]:
		await wait(0.45)
		var before := a.tile
		if await _hop(to):
			hops += 1
			await wait(0.15)
			if hops == 2:
				await shot("6_over")
			await _landed()
			await wait(0.1)
			for o: Vector2 in [Vector2(0.15, 0.15), Vector2(-0.15, 0.15), Vector2(0.15, -0.15), Vector2(-0.15, -0.15)]:
				if _blocked(a.tile + o):
					bad += 1
			var step := a.tile
			w().request_move(before)
			await wait(0.35)
			if a.tile.distance_to(step) < 0.1 and before.distance_to(step) > 0.6:
				print("stuck at ", step)
				bad += 1
	print("%d leaps around the stall" % hops)
	check("leaps never end inside or stuck to something", bad == 0 and hops >= 5)
	shift(false)


## Keeps asking for the next leap; returns the seconds between a landing and the leap that was allowed.
func _rest_after(to: Vector2, next: Vector2) -> float:
	await _hop(to)
	await _landed()
	var from := Time.get_ticks_msec()
	while Time.get_ticks_msec() - from < 2000 and not w().me().is_flying():
		w().request_jump(next)
		for i in 9:
			await get_tree().process_frame
	return (Time.get_ticks_msec() - from) / 1000.0


func t() -> Trial:
	return main._trial


func _trial(part: String) -> void:
	check("walk to the portal", await travel(Vector2(41.8, 31.6), 45.0))
	await wait(0.6)
	var keeper := npc("trial")
	await click_world(keeper.position + Vector2(0, -80))
	check("the warden opens the board", await until(func() -> bool: return t().board.visible, 8.0))
	await wait(0.3)
	await shot("t1_board")
	var gold := int(s().bag.gold)
	var gear := str(s().bag.gear)
	match part:
		"solo", "fail":
			await click(middle(find_button(t().board, "Solo")))
		"lead":
			await click(middle(find_button(t().board, "Co-op (2-3 players)")))
			check("a companion joins", await until(func() -> bool: return find_button(t().board, "Start") != null, 60.0))
			await wait(0.4)
			await shot("t2_group")
			await click(middle(find_button(t().board, "Start")))
		"join":
			check("a group is waiting", await until(func() -> bool: return find_button(t().board, "Join") != null, 60.0))
			await click(middle(find_button(t().board, "Join")))
	check("the arena opens", await until(func() -> bool: return t().inside() and w().map.id == "trial_court", 30.0))
	await wait(1.0)
	await shot("t3_lobby")
	if part == "fail":
		check("defeat", await until(func() -> bool: return t().state.get("state", "") == "failed", 290.0))
		await shot("t4_defeat")
		check("back in the city", await until(func() -> bool: return w().map.id == "twin_city" and t().board != null and t().board.visible, 12.0))
		await wait(0.6)
		await shot("t5_again")
		check("nothing was lost", int(s().bag.gold) == gold and str(s().bag.gear) == gear and float(s().stats.hp) == float(s().stats.max_hp))
		await click(middle(find_button(t().board, "Try again")))
		check("try again starts anew", await until(func() -> bool: return t().inside() and t().state.get("state", "") == "lobby", 10.0))
		await wait(1.0)
		await click(middle(find_button(t().view, "Leave trial")))
		check("leaving works", await until(func() -> bool: return w().map.id == "twin_city", 6.0))
		return
	var seen := {}
	var jumped := 0
	var pictures := {}
	var frames := _frames.size()
	var end := Time.get_ticks_msec() + 330000
	while Time.get_ticks_msec() < end and t().inside() and t().state.get("state", "") not in ["rewards", "failed", "return"]:
		var st := String(t().state.get("state", ""))
		seen[st] = true
		var me := w().me()
		if not pictures.has(st) and st in ["wave1", "wave2", "miniboss"] and w().actors.values().any(func(a: Actor) -> bool: return a.is_monster() and a.is_alive() and a.tile.distance_to(me.tile) < 4.0):
			pictures[st] = true
			await shot("t4_" + st)
		var danger: TrialMark = null
		for m: TrialMark in t()._marks.values():
			if is_instance_valid(m) and m._age > 0.35 and Geometry2D.is_point_in_polygon(me.position - m.position, m.shape(1.1)):
				danger = m
		if danger:
			if not pictures.has("mark " + st):
				pictures["mark " + st] = true
				await shot("t5_mark_" + st)
			var way := (me.tile - Vector2(20, 20)).normalized().rotated(randf_range(1.8, 4.4)) * 5.0
			_ctrl = true
			await click_world(Iso.to_screen(me.tile + way))
			_ctrl = false
			if await until(func() -> bool: return w().me().is_flying(), 0.4):
				jumped += 1
				await until(func() -> bool: return not w().me().is_flying(), 1.5)
			continue
		if float(s().stats.hp) < float(s().stats.max_hp) * 0.45:
			await key(KEY_F1)
		var target: Actor = w().actors.get(w().target_id)
		if target == null or not target.is_alive() or target.has_meta("dead"):
			var best: Actor
			for a: Actor in w().actors.values():
				if a.is_monster() and a.is_alive() and not a.has_meta("dead") and (best == null or a.tile.distance_to(me.tile) < best.tile.distance_to(me.tile)):
					best = a
			if best:
				var at := best.position + Vector2(0, -50)
				if Rect2(Vector2(330, 130), Vector2(1250, 740)).has_point(get_viewport().canvas_transform * at):
					await click_world(at)
				else:
					w().request_attack(best)
		elif randf() < 0.3:
			await key([KEY_1, KEY_2, KEY_4][randi() % 3])
		await wait(0.2)
	var used := _frames.slice(frames)
	used.sort()
	print("TRIAL states %s, jumps %d, median frame %.1f ms, worst 1%% %.1f ms" % [seen.keys(), jumped, used[used.size() / 2] * 1000.0, used[int(used.size() * 0.99)] * 1000.0])
	check("every stage was played", seen.has("wave1") and seen.has("wave2") and seen.has("miniboss"))
	check("jumped out of marks", jumped > 0)
	check("victory", await until(func() -> bool: return t().view != null and t().view._result != null and t().state.state == "rewards", 6.0))
	await wait(0.8)
	await shot("t6_reward")
	check("gold arrived", int(s().bag.gold) > gold)
	check("star iron arrived", s().amount("star_iron") >= 2)
	var home := find_button(t().view, "Return to Twin City")
	if home:
		await click(middle(home))
	check("back in the city", await until(func() -> bool: return w().map.id == "twin_city", 6.0))
	await wait(1.0)
	await shot("t7_home")
	check("walk to the smith", await travel(Vector2(32.0, 43.4), 40.0))
	await wait(0.4)
	await click_world(npc("shop", "Weapons").position + Vector2(0, -80))
	check("the smith tempers", await until(func() -> bool: return hud().windows.is_open("shop") and find_button(hud().windows._win.shop, "Temper") != null, 8.0))
	await wait(0.4)
	await shot("t8_smith")
	var attack := int(s().stats.attack)
	await click(middle(find_button(hud().windows._win.shop, "Temper")))
	check("the weapon got better", await until(func() -> bool: return int(s().bag.get("forge", 0)) == 1 and int(s().stats.attack) > attack, 3.0))
	await wait(0.4)
	await shot("t9_tempered")


## The Monkey King, checked where only pixels can tell: his own art rather than a
## fallback, and the wind-up and the strike drawn in that order, with the damage
## landing on the frame the manifest says the blow connects on.
func _monkey() -> void:
	var me := w().me()
	check("the class is the monkey king", String(s().kind) == "monkey_king")
	check("his own art is loaded, not a fallback", me.model() == "monkey_king_m")
	var meta: Dictionary = Sprites.read_json("res://assets/characters/monkey_king_m.json")
	var needed := ["idle", "walk", "run", "attack", "attack2", "attack3", "sweep", "hit", "death", "jump", "look", "slam", "slam_windup"]
	var missing := needed.filter(func(n: String) -> bool: return not meta.anims.has(n))
	check("the manifest carries every animation the game plays (%d, missing %s)" % [meta.anims.size(), str(missing)], missing.is_empty())
	var frames: SpriteFrames = Sprites.character("monkey_king_m")
	check("the slam has both of its animations", frames.has_animation("slam_0") and frames.has_animation("slam_windup_0"))
	check("walk to the dummies", await travel(Vector2(28.5, 26.5), 45.0))
	await wait(0.6)
	var dummy := foe("training_dummy")
	check("a dummy to strike", dummy != null)
	if dummy == null:
		_finish()
		return
	# First cast: measured, with nothing in the way. Saving a picture freezes the
	# client for the better part of a second, so no picture is taken here.
	var run := await _monkey_slam(me, dummy)
	check("the staff is planted for the slam", run.planted)
	check("the wind-up is drawn as its own animation", run.windup)
	check("the strike follows the wind-up", run.struck != "")
	check("the blow is drawn as the slam", run.landed.begins_with("slam") and not run.landed.begins_with("slam_windup"))
	# The frame the blow is drawn on can only be as sharp as the runner's own frame rate:
	# an animation frame lasts 50ms here while the runner draws one frame every 80ms or
	# more, so the hit frame is often skipped outright. The slack below is two drawn
	# frames, and the line above the check prints what was actually seen.
	var drop := frames.get_frame_count("slam_0") / frames.get_animation_speed("slam_0")
	var anim_frame := drop / float(maxi(1, frames.get_frame_count("slam_0"))) * 1000.0
	var slack := maxi(1, int(ceil(2.0 * run.step / anim_frame)))
	var want := int(round(Sprites.hit("monkey_king_m", "slam") * float(maxi(1, frames.get_frame_count("slam_0") - 1))))
	print("SLAM drawn frame %d of %d (the manifest's hit frame is %d), a drawn frame every %.0fms against a %.0fms animation frame, damage told %.2fs after the blow" % [run.frame, frames.get_frame_count("slam_0"), want, run.step, anim_frame, run.late])
	check("the damage lands on the hit frame (saw %d, the manifest says %d, +-%d at %.0fms a frame)" % [run.frame, want, slack, run.step], absi(run.frame - want) <= slack)
	check("the blow is told within a blink of landing (%.2fs late)" % run.late, run.late <= 0.5)
	var warm := float(s().skill("pillar_slam").get("warmup_s", 0.0))
	check("the wind-up lasts the server's %.2fs (took %.2fs)" % [warm, run.took], warm <= 0.0 or absf(run.took - warm) < 0.35)
	# Second cast: the three pictures, taken where they belong.
	while s().cooldown("pillar_slam") > 0.0:
		await get_tree().process_frame
	var shots := await _monkey_pictures(me, dummy)
	check("the pictures were taken (%d of 3)" % shots, shots == 3)


## One slam, watched frame by frame, with nothing in the way of the measurement.
func _monkey_slam(me: Actor, dummy: Actor) -> Dictionary:
	var run := {"planted": false, "windup": false, "struck": "", "landed": "", "frame": -1, "took": 0.0, "late": 0.0, "step": 0.0}
	w().target_id = int(dummy.info.id)
	await until(func() -> bool: return not String(me._sprite.animation).begins_with("attack"), 4.0)
	w().request_move(me.tile)  # an ordinary blow must not land in the middle of this
	await wait(0.6)
	w().target_id = int(dummy.info.id)
	var before := float(dummy.info.hp)
	w().cast("pillar_slam")
	run.planted = await until(func() -> bool: return String(me._sprite.animation).begins_with("slam_windup"), 6.0)
	run.windup = String(me._sprite.animation).begins_with("slam_windup")
	var began := Time.get_ticks_msec()
	var started := -1
	var seen: Array = []  # every drawn frame of the slam, [ms since it began, animation, frame]
	var steps: Array = []  # how long a drawn frame lasts, so the check knows its own sharpness
	var last := began
	for i in 900:
		await get_tree().process_frame
		var now := String(me._sprite.animation)
		var ms := Time.get_ticks_msec()
		steps.append(ms - last)
		last = ms
		if now.begins_with("slam") and not now.begins_with("slam_windup"):
			if started < 0:
				started = ms
			seen.append([ms - started, now, me._sprite.frame])
			if run.struck == "":
				run.struck = now
		if float(dummy.info.hp) < before:
			# The client is told the blow is coming and plays the slam so that its hit frame
			# falls on the server's damage moment. The damage packet itself can arrive after
			# the slam has gone back to idle at this frame rate, so the frame the blow is
			# drawn on is read from the frames it played, at the instant it connects.
			var at := _slam_hit_ms(me)
			var best: Array = []
			for one: Array in seen:
				if best.is_empty() or absi(int(one[0]) - at) < absi(int(best[0]) - at):
					best = one
			if best.is_empty():
				run.landed = now
				run.frame = me._sprite.frame
				run.took = float(ms - began) / 1000.0
			else:
				run.landed = String(best[1])
				run.frame = int(best[2])
				run.late = float(ms - (started + at)) / 1000.0
				run.took = float(started + at - began) / 1000.0
			steps.sort()
			run.step = float(steps[int(steps.size() / 2.0)]) if not steps.is_empty() else 0.0
			break
	return run


## The three pictures, each taken on the thing it names: the wind-up, the blow, the damage.
func _monkey_pictures(me: Actor, dummy: Actor) -> int:
	var shots := 0
	w().target_id = int(dummy.info.id)
	await until(func() -> bool: return not String(me._sprite.animation).begins_with("attack"), 4.0)
	w().request_move(me.tile)
	await wait(0.6)
	w().target_id = int(dummy.info.id)
	var before := float(dummy.info.hp)
	w().cast("pillar_slam")
	if await until(func() -> bool: return String(me._sprite.animation).begins_with("slam_windup"), 6.0):
		await wait(0.3)
		await shot("m1_windup")
		shots += 1
	if await until(func() -> bool: return String(me._sprite.animation).begins_with("slam") and not String(me._sprite.animation).begins_with("slam_windup"), 4.0):
		await wait(0.05)
		await shot("m2_strike")
		shots += 1
	var hit := float(dummy.info.hp) < before
	if not hit:
		hit = await until(func() -> bool: return float(dummy.info.hp) < before, 4.0)
	if hit:
		await shot("m3_damage")
		shots += 1
	return shots


## How far into the slam the manifest puts the hit frame, in milliseconds.
func _slam_hit_ms(me: Actor) -> int:
	var sf: SpriteFrames = me._sprite.sprite_frames
	if sf == null or not sf.has_animation("slam_0"):
		return 0
	var drop := sf.get_frame_count("slam_0") / sf.get_animation_speed("slam_0")
	return int(round(Sprites.hit(me.model(), "slam") * drop * 1000.0))



func _copies() -> void:
	var me := w().me()
	check("walk to the dummies", await travel(Vector2(28.5, 26.5), 45.0))
	await wait(0.6)
	var dummy := foe("training_dummy")
	check("a dummy to strike", dummy != null)
	if dummy == null:
		_finish()
		return
	# the copies come first, on a plain cast: an auto-attack would take the swing the cast waits for
	var numbers := w()._air.get_child_count()
	w().cast("clone_call")
	check("six copies answer", await until(func() -> bool: return w()._ghosts.get(int(me.info.id), []).size() == 6, 6.0))
	var ghosts: Array = w()._ghosts.get(int(me.info.id), [])
	print("DIAG ghosts %d, hp %d, mp %d" % [ghosts.size(), int(me.info.get("hp", -1)), int(me.info.get("mp", -1))])
	var drawn := 0
	for g: AnimatedSprite2D in ghosts:
		if g.is_visible_in_tree() and g.sprite_frames != null:
			drawn += 1
	check("all six are drawn (%d of 6)" % drawn, drawn == 6 and ghosts.size() == 6)
	await wait(0.45)
	await shot("c1_copies")
	# then he strikes, and every copy strikes with him: six blows, six numbers
	var before := int(dummy.info.hp)
	w().request_attack(dummy)
	check("his blow brings six more", await until(func() -> bool: return w()._air.get_child_count() >= numbers + 6, 6.0))
	var left := int(dummy.info.hp) if is_instance_valid(dummy) else 0
	check("the dummy lost what he and the six took (%d -> %d)" % [before, left], left < before)
	# the layer: the copies sit in the same y-sorted node as everyone else, so the ones further up the
	# screen are drawn first (behind him) and the ones further down are drawn over him
	check("the copies are in the same sorted layer as he is", ghosts.all(func(g: AnimatedSprite2D) -> bool: return g.get_parent() == me.get_parent() and (me.get_parent() as Node2D).y_sort_enabled))
	# they gather around the beast, not around him, so behind and in front is measured from the beast
	var middle: float = dummy.position.y if is_instance_valid(dummy) else me.position.y
	var behind := 0
	var front := 0
	for g: AnimatedSprite2D in ghosts:
		if g.position.y < middle - 1.0:
			behind += 1
		elif g.position.y > middle + 1.0:
			front += 1
	check("copies both behind (%d) and in front (%d) of the beast" % [behind, front], behind > 0 and front > 0)
	# let them settle into their places before anything is measured
	var settled := false
	var last: Array[Vector2] = []
	for _round in 60:
		await wait(0.1)
		var now: Array[Vector2] = []
		for g: AnimatedSprite2D in ghosts:
			now.append(Iso.to_tile(g.position))
		settled = now.size() == last.size()
		for i in now.size():
			if settled and now[i].distance_to(last[i]) > 0.02:
				settled = false
		last = now
		if settled:
			break
	check("the copies settle into their places", settled)
	# the spacing: no two copies crowd each other, and none crowds him
	var spots: Array[Vector2] = last
	var least := 99.0
	for i in spots.size():
		for j in range(i + 1, spots.size()):
			least = minf(least, spots[i].distance_to(spots[j]))
	var nearest := 99.0
	for spot: Vector2 in spots:
		nearest = minf(nearest, spot.distance_to(me.tile))
	print("SPACING copies %d, closest pair %.2f tiles, closest to him %.2f tiles" % [spots.size(), least, nearest])
	check("no two copies are within 1.5 tiles (closest pair %.2f)" % least, least >= 1.5)
	check("no copy is within 1.5 tiles of him (closest %.2f)" % nearest, nearest >= 1.5)
	# tiles are not enough: a tile behind him still lands on his back, so the room is measured on screen
	# too, for every pair of them and for him, as 80 px apart across or 150 px apart down
	var tight := 99.0
	var tight_dx := 0.0
	var tight_dy := 0.0
	var tight_pair := ""
	for i in spots.size():
		for j in range(i + 1, spots.size() + 1):
			var other := me.tile if j == spots.size() else spots[j]
			var sa := Iso.to_screen(spots[i])
			var sb := Iso.to_screen(other)
			var dx := absf(sa.x - sb.x)
			var dy := absf(sa.y - sb.y)
			var room := maxf(dx / 80.0, dy / 150.0)
			if room < tight:
				tight = room
				tight_dx = dx
				tight_dy = dy
				tight_pair = "copy %d to %s" % [i, "him" if j == spots.size() else "copy %d" % j]
	print("SCREEN closest pair is %s, %.0f px across, %.0f px down (80 across or 150 down is clear)" % [tight_pair, tight_dx, tight_dy])
	check("no two of them crowd on screen (%s: %.0f px across, %.0f px down)" % [tight_pair, tight_dx, tight_dy], tight >= 1.0)
	var home := me.tile
	await travel(home + Vector2(0.2, 2.2), 10.0)
	await wait(0.4)
	await shot("c2_in_front")
	await travel(home - Vector2(0.2, 2.2), 10.0)
	await wait(0.4)
	await shot("c3_behind")


## The jump: the frame is chosen from the share of the air time spent, so it must advance with it
## across the whole arc, not jump from the first frame to the last.
func _jump() -> void:
	var me := w().me()
	var frames: SpriteFrames = me._sprite.sprite_frames
	var row := Iso.row(me._angle)
	var anim := "jump_%d" % row
	check("the jump art is loaded (%s)" % anim, frames.has_animation(anim))
	if not frames.has_animation(anim):
		_finish()
		return
	var count := frames.get_frame_count(anim)
	check("the jump art has 12 frames (%d)" % count, count == 12)
	var home := me.tile
	w().request_jump(home + Vector2(6.0, 0))
	check("he leaves the ground", await until(func() -> bool: return me.is_flying(), 4.0))
	var seen := {}
	var worst := 0
	var samples := 0
	var wrong_row := 0
	var shot_air := false
	var was_u := 0.0
	while me.is_flying() and samples < 900:
		await get_tree().process_frame
		if not me.is_flying():
			break
		samples += 1
		if not String(me._sprite.animation).begins_with("jump_"):
			wrong_row += 1
		var u: float = clampf(1.0 - me._air / me._air_time, 0.0, 1.0)
		var expected: int = mini(count - 1, int(u * count))
		var was: int = mini(count - 1, int(was_u * count))  # the frame belongs to the last draw
		var off: int = mini(absi(me._sprite.frame - expected), absi(me._sprite.frame - was))
		seen[me._sprite.frame] = true
		print("JUMP u %.3f drawn %d expected %d (was %d) off %d" % [u, me._sprite.frame, expected, was, off])
		if not shot_air and u >= 0.45:  # one picture at the top of the arc, for the eye
			shot_air = true
			await shot("air")
		worst = maxi(worst, off)
		was_u = u
	check("the air time was sampled (%d frames)" % samples, samples > 4)
	check("the frame follows the air time across the arc (worst %d off, %d frames seen)" % [worst, seen.size()], worst <= 1 and seen.size() >= 4)
	check("he is drawn as jumping all the way (%d frames not)" % wrong_row, wrong_row == 0)


## A party of two played by two clients: one leads, one joins. The leader hands
## the lead over by leaving, is invited back, and finally drops inside the arena.
func _party(part: String) -> void:
	var win: Win = hud().windows._win.party
	if part == "lead":
		await _party_lead(win)
	else:
		await _party_join(win)


func _party_lead(win: Win) -> void:
	await key(KEY_P)
	check("the party window opens", hud().windows.is_open("party"))
	await wait(0.4)
	await shot("p1_empty")
	await click(middle(find_button(win, "Create party")))
	check("a party of one", await until(func() -> bool: return s().party.members.size() == 1 and s().party.leader, 10.0))
	await wait(0.5)
	check("the frame shows the party", hud()._party.visible and hud()._party_title.text.contains("1 / 5"))
	await shot("p2_created")
	# an invitation nobody answers must expire, and say so to the one who waited
	await type(hud().windows._party_name, partner)
	await click(middle(find_button(win, "Invite")))
	check("the first invitation goes out", await until(func() -> bool: return _said("Invitation sent to"), 10.0))
	await wait(150.0)  # two minutes is the invitation's life; the extra half minute
	# leaves the other client time to answer it and be refused before this one invites again
	check("an unanswered invitation leaves the party alone", s().party.members.size() == 1)
	await click(middle(find_button(win, "Invite")))
	check("the companion joins", await until(func() -> bool: return s().party.members.size() == 2, 90.0))
	await wait(0.6)
	check("the frame shows two", hud()._party.visible and hud()._party_title.text.contains("2 / 5"))
	await shot("p3_two")
	await _party_say("party-talk-a")
	check("party talk arrives", await until(func() -> bool: return _line("party-talk-b"), 90.0))
	# the leader removes the member, and the member is told even though he is out
	await click(middle(find_tip(win, "Remove from the party")))
	check("the member is removed", await until(func() -> bool: return s().party.members.size() == 1, 15.0))
	await wait(0.5)
	await shot("p4_kicked")
	await click(middle(find_button(win, "Invite")))
	check("the invitation is declined", await until(func() -> bool: return _line("declined your invitation"), 90.0))
	await click(middle(find_button(win, "Invite")))
	check("the companion comes back", await until(func() -> bool: return s().party.members.size() == 2, 90.0))
	await wait(0.5)
	# the lead is handed over by leaving, and taken back as a member
	await click(middle(find_button(win, "Leave party")))
	check("the party is left", await until(func() -> bool: return s().party.members.is_empty(), 10.0))
	check("the frame goes away", not hud()._party.visible)
	check("the new leader invites back", await until(func() -> bool: return find_button(win, "Accept") != null, 90.0))
	await wait(0.3)
	await click(middle(find_button(win, "Accept")))
	check("back in the party as a member", await until(func() -> bool: return s().party.members.size() == 2 and not s().party.leader, 15.0))
	await wait(0.6)
	check("the frame marks the leader", hud()._party.visible and hud()._party_title.text.contains("2 / 5"))
	await shot("p5_member")
	await _party_warden()
	check("a member cannot start", find_button(t().board, "Start") == null)
	check("the arena opens", await until(func() -> bool: return t().inside() and w().map.id == "trial_court", 60.0))
	await wait(1.5)
	await shot("p6_arena")
	# this client now goes quiet, exactly as a lost connection would
	_finish()


func _party_join(win: Win) -> void:
	check("an invitation arrives", await until(func() -> bool: return hud().windows.is_open("party") and find_button(win, "Accept") != null, 120.0))
	await wait(0.4)
	await shot("j1_invite")
	await wait(126.0)  # let this one expire, unanswered
	await click(middle(find_button(win, "Accept")))
	check("an expired invitation is refused", await until(func() -> bool: return _line("That invitation has expired"), 15.0))
	check("no party was joined", s().party.members.is_empty())
	check("invited again", await until(func() -> bool: return find_button(win, "Accept") != null, 90.0))
	await wait(0.3)
	await click(middle(find_button(win, "Accept")))
	check("the party is joined", await until(func() -> bool: return s().party.members.size() == 2 and not s().party.leader, 15.0))
	await wait(0.6)
	check("the frame shows two", hud()._party.visible and hud()._party_title.text.contains("2 / 5"))
	await shot("j2_joined")
	check("party talk arrives", await until(func() -> bool: return _line("party-talk-a"), 90.0))
	await _party_say("party-talk-b")
	# the leader removes this player, who is told directly rather than through the party
	check("the removal is announced to us", await until(func() -> bool: return _line("You were removed from the party"), 30.0))
	check("we are out of the party", await until(func() -> bool: return s().party.members.is_empty(), 15.0))
	await shot("j3_kicked")
	check("invited again after the kick", await until(func() -> bool: return find_button(win, "Accept") != null, 90.0))
	await wait(0.3)
	await click(middle(find_button(win, "Decline")))
	check("the decline leaves us out", await until(func() -> bool: return find_button(win, "Create party") != null, 15.0))
	check("invited a third time", await until(func() -> bool: return find_button(win, "Accept") != null, 90.0))
	await wait(0.3)
	await click(middle(find_button(win, "Accept")))
	check("the party is joined again", await until(func() -> bool: return s().party.members.size() == 2 and not s().party.leader, 15.0))
	check("the lead hands over", await until(func() -> bool: return s().party.leader and s().party.members.size() == 1, 40.0))
	await wait(0.6)
	await type(hud().windows._party_name, partner)
	await click(middle(find_button(win, "Invite")))
	check("the member comes back", await until(func() -> bool: return s().party.members.size() == 2, 90.0))
	await wait(0.4)
	await _party_warden()
	check("the leader may start", find_button(t().board, "Start") != null)
	await shot("j4_board")
	await click(middle(find_button(t().board, "Start")))
	check("the arena opens", await until(func() -> bool: return t().inside() and w().map.id == "trial_court", 60.0))
	check("the dropped member left the party", await until(func() -> bool: return s().party.members.size() == 1, 90.0))
	check("the drop was announced", await until(func() -> bool: return _line("left the party"), 15.0))
	await wait(1.0)
	await shot("j5_alone")
	var leave := find_button(t().view, "Leave trial")
	check("the trial can be left", leave != null)
	# One synthetic click can be lost at the runner's frame rate, so the button is
	# pressed again until the city answers. The presses are reported either way, so a
	# button that never answers reads as a stuck trial and not as a missed click.
	var presses := 0
	var give_up := Time.get_ticks_msec() + 20000
	while Time.get_ticks_msec() < give_up and w().map.id != "twin_city":
		if is_instance_valid(t().view):
			var button := find_button(t().view, "Leave trial")
			if button != null:
				await click(middle(button))
				presses += 1
		await wait(1.4)
	print("LEAVE presses %d, map %s, trial %s" % [presses, w().map.id, str(t().state.get("state", ""))])
	check("back in the city (%d presses)" % presses, w().map.id == "twin_city")
	await wait(0.5)
	await shot("j6_city")



## Walks both clients to the keeper and opens the board in front of him.
func _party_warden() -> void:
	if hud().windows.is_open("party"):
		await key(KEY_P)
	await wait(0.3)
	check("walk to the portal", await travel(Vector2(41.8, 31.6), 60.0))
	await wait(0.8)
	# One world click can be lost at the runner's frame rate, so the warden is asked
	# again until the board answers. The presses are reported either way, so a warden
	# who never answers reads as a broken board and not as a missed click.
	var presses := 0
	var give_up := Time.get_ticks_msec() + 15000
	while Time.get_ticks_msec() < give_up and not (t().board != null and t().board.visible):
		var keeper := npc("trial")
		if keeper != null:
			await click_world(keeper.position + Vector2(0, -80))
			presses += 1
		await wait(1.2)
	check("the warden opens the board (%d presses)" % presses, t().board != null and t().board.visible)
	await wait(0.6)


## Types a line on the party tab and sends it, as a player would.
func _party_say(text: String) -> void:
	await click(middle(hud()._tabs["party"]))
	await wait(0.3)
	await type(hud()._chat_in, text)
	await key(KEY_ENTER)
	await wait(0.4)


func _line(text: String) -> bool:
	for l: Dictionary in hud()._lines:
		if String(l.get("channel", "")) == "party" and String(l.get("text", "")).contains(text):
			return true
	return false


func _said(text: String) -> bool:
	for l: Dictionary in hud()._lines:
		if String(l.get("text", "")).contains(text):
			return true
	return false


func anim_now(a: Actor) -> String:
	return "%s:%d" % [a._sprite.animation, a._sprite.frame]


## The nearest monster well outside this player's reach, for the held-button rule.
func _away() -> Actor:
	var me := w().me()
	var out: Actor = null
	for a: Actor in w().actors.values():
		if not a.is_monster() or not a.is_alive() or a.has_meta("dead"):
			continue
		if a.tile.distance_to(me.tile) > me.reach + 1.0 and (out == null or a.tile.distance_to(me.tile) < out.tile.distance_to(me.tile)):
			out = a
	return out


## The bottom-right button row, at the size the game is played at and at a narrow one: every
## button and its caption must sit inside the window, with the last one clear of the right edge.
func _hud() -> void:
	check("the world is up", await until(func() -> bool: return w() != null and w().me() != null, 20.0))
	await wait(0.8)
	# get_visible_rect() is the stretched layout, always 1920x1080; the window is what was asked for
	var win := DisplayServer.window_get_size()
	print("SIZE %dx%d" % [win.x, win.y])
	await _hud_fits(win)
	await shot("hud")


func _hud_fits(win: Vector2i) -> void:
	var screen := get_viewport().get_visible_rect().size  # the space the interface is laid out in
	var off := ""
	for b: Button in hud().menu:
		var r := b.get_global_rect()
		if r.size.x <= 0.0 or r.position.x < 0.0 or r.end.x > screen.x or r.end.y > screen.y:
			off = "%s at %.0f..%.0f in %.0f" % [b.tooltip_text, r.position.x, r.end.x, screen.x]
			break
	var last := hud().menu[-1].get_global_rect() if hud().menu.size() > 0 else Rect2()
	check("%d menu buttons in a %dx%d window (laid out in %dx%d), the last ends %.0f px before the edge" % [hud().menu.size(), win.x, win.y, int(screen.x), int(screen.y), screen.x - last.end.x], off == "" and hud().menu.size() > 0)


## Every way a death arrives must fell the body and mark the ground, exactly once: a copy's blow, the
## last blow of a chain, and a creature that comes back to life with the same id.
func _deaths() -> void:
	check("the world is up", await until(func() -> bool: return w() != null and w().me() != null, 20.0))
	var m := _bleeder()
	check("a creature that bleeds is on the map", m != null)
	if m == null:
		return
	var id := int(m.info.id)
	# a copy's blow: the server sends it as its own message, with the player it belongs to
	# The mark is asked for by identity: the ground keeps at most BLOOD_MAX marks, so a full
	# ground never grows a bigger count, and an old mark going away leaves the count as it was.
	var had := w()._blood.duplicate()
	var found := {"mark": null}
	m.set_health(1)
	w().copy({"id": w().self_id, "by": 0, "target": id, "damage": 9, "hp": 0})
	check("a copy's blow fells him", await until(func() -> bool: return m._act == "death", 3.0))
	check("a copy's blow marks the ground", await until(_fresh_mark.bind(m.position, had, found), 8.0))
	# the same id comes back to life: he must be able to fall and bleed again
	m.set_health(60)
	check("he stands up again with the same id", await until(func() -> bool: return m.is_alive() and m._act != "death", 3.0))
	# the last blow of a chain, which arrives as a run of hits in one message
	had = w()._blood.duplicate()
	found = {"mark": null}
	m.set_health(1)
	w().strike({"id": w().self_id, "skill": "blow", "round": 3, "of": 3,
		"hits": [{"id": id, "hp": 1, "damage": 2}, {"id": id, "hp": 0, "damage": 3}]})
	check("the last blow of a chain fells him", await until(func() -> bool: return m._act == "death", 3.0))
	check("the last blow of a chain marks the ground", await until(_fresh_mark.bind(m.position, had, found), 8.0))
	print("marks after both falls: ", w()._blood.size())


## The nearest creature on the map that bleeds, for the death checks.
func _bleeder() -> Actor:
	var best: Actor = null
	for a: Actor in w().actors.values():
		if not a.is_monster() or String(a.info.get("monster", "")) == "training_dummy" or not a.is_alive():
			continue
		if best == null or a.tile.distance_to(w().me().tile) < best.tile.distance_to(w().me().tile):
			best = a
	return best


## The view zooms and comes back, a window keeps its own wheel, and one click jumps: the marker is
## drawn at once, waits on the ground and turns red where nobody could land.
func _field() -> void:
	check("the world is up", await until(func() -> bool: return w() != null and w().me() != null, 20.0))
	await wait(0.8)
	var middle := get_viewport().get_visible_rect().size / 2.0
	var start := w().zoom
	await move(middle)
	await mouse(middle, true, MOUSE_BUTTON_WHEEL_UP)
	await wait(0.4)
	check("the wheel zooms in", w().zoom > start)
	await mouse(middle, true, MOUSE_BUTTON_WHEEL_DOWN)
	await wait(0.4)
	check("the wheel zooms out again", is_equal_approx(w().zoom, start))
	w().set_zoom(1.6)
	await wait(0.3)
	await mouse(middle, true, MOUSE_BUTTON_WHEEL_UP)
	await wait(0.3)
	check("the zoom stops at 1.6", is_equal_approx(w().zoom, 1.6))
	w().set_zoom(0.7)
	await wait(0.3)
	await mouse(middle, true, MOUSE_BUTTON_WHEEL_DOWN)
	await wait(0.3)
	check("the zoom stops at 0.7", is_equal_approx(w().zoom, 0.7))
	await key(KEY_HOME)
	await wait(0.35)
	check("Home goes back to normal", is_equal_approx(w().zoom, 1.0))
	hud().windows.toggle("character")
	await wait(0.7)
	# the wheel has to be over the window itself: a wheel at the middle of the screen is over the world
	var win: Control = hud().windows._win["character"]
	var over := middle(win)
	Input.warp_mouse(over)
	await move(over)
	await wait(0.6)
	check("the pointer is over the window", get_viewport().gui_get_hovered_control() != null)
	await mouse(over, true, MOUSE_BUTTON_WHEEL_UP)
	await wait(0.5)
	check("a wheel over a window does not zoom", is_equal_approx(w().zoom, 1.0))
	hud().windows.toggle("character")
	await wait(0.4)
	# water and walls cannot be landed on
	var bad := Vector2(-1, -1)
	for y in range(int(w().me().tile.y) - 8, int(w().me().tile.y) + 8):
		for x in range(int(w().me().tile.x) - 8, int(w().me().tile.x) + 8):
			if bad.x < 0.0 and not w().can_land(Vector2(x + 0.5, y + 0.5)):
				bad = Vector2(x + 0.5, y + 0.5)
	check("the ground says what cannot be landed on", bad.x >= 0.0)
	# one click jumps, and the marker waits until he is down
	_ctrl = true
	await click_world(Iso.to_screen(w().me().tile + Vector2(2.0, 2.0)))
	_ctrl = false
	check("Ctrl + click jumps", await until(func() -> bool: return w().me().is_flying(), 2.0))
	check("the jump's marker is drawn at once and waits", w()._marker_hold and w()._marker.modulate.a > 0.5)
	check("he lands again", await until(func() -> bool: return not w().me().is_flying(), 8.0))
	check("the marker lets go once he is down", not w()._marker_hold)
	# clicking a person: when two stand close enough that their boxes overlap, the one in front is
	# taken, and the same one every time rather than whoever the dictionary yields first
	var npcs := w().actors.values().filter(func(a: Actor) -> bool: return a.is_npc())
	var tried := 0
	var wrong := ""
	for a: Actor in npcs:
		var at := a.position + Vector2(0, -20)
		var want: Actor = null
		for b: Actor in npcs:
			if b.contains(at) and (want == null or b.position.y > want.position.y or (is_equal_approx(b.position.y, want.position.y) and int(b.info.id) < int(want.info.id))):
				want = b
		if want == null:
			continue
		var got := w().npc_at(at)
		var again := w().npc_at(at)
		tried += 1
		if got != want or got != again:
			wrong = "at %s wanted %d, got %d then %d" % [at, int(want.info.id), int(got.info.id) if got else 0, int(again.info.id) if again else 0]
			break
	check("a click on a person takes the one in front, the same one every time (%d checked)" % tried, wrong == "" and tried > 0)
	if wrong != "":
		print("npc_at: ", wrong)
	# straw does not bleed
	var d := _mark()
	if d:
		# only the ground around the dummy: a beast bleeding across the map is not his doing
		var n := _blood_near(d.position).size()
		w().bleed(d)
		check("a training dummy leaves no blood", _blood_near(d.position).size() == n)


func _blows() -> void:
	check("a dummy stands nearby", await until(func() -> bool: return _mark() != null, 12.0))
	var d := _mark()
	if d == null:
		return
	if d.tile.distance_to(w().me().tile) > 4.0:  # a fresh character starts across the city
		await travel(Vector2(28.5, 22.5))
		d = _mark()
		if d == null:
			return
	await click_world(d.position + Vector2(0, -40))
	var a := w().me()
	check("starts to fight", await until(func() -> bool: return a._act == "attack", 12.0))
	# a held button keeps the fight on a foe already in reach and never picks up a distant one
	var held := w().next_foe(null)
	check("a held button fights only what is in reach", held == null or held.tile.distance_to(a.tile) <= a.reach)
	var away := _away()
	if away:
		var picked := w().next_foe(away)
		check("a held button never runs off to a distant foe", picked != away and (picked == null or picked.tile.distance_to(a.tile) <= a.reach))
	var seen := {}
	var gap := 0.0
	var longest := 0.0
	var cuts := 0
	var last := ""
	var slow := PackedFloat32Array()
	var began := Time.get_ticks_msec()
	var taken := 0
	var settled := 0
	while Time.get_ticks_msec() - began < 14000:
		await get_tree().process_frame
		var dt := get_process_delta_time()
		if taken >= 24:  # taking pictures is slow in itself, and the frame after the last one still shows it
			settled += 1
			if settled > 3:
				slow.append(dt)
				if dt > 0.025:
					print("slow frame %.0f ms at %d ms in %s" % [dt * 1000.0, Time.get_ticks_msec() - began, anim_now(a)])
		if not is_instance_valid(d) or not d.is_alive() or d.has_meta("dead"):  # felled: on to another; that pause is not the fighter's
			d = _mark()
			if d:
				await click_world(d.position + Vector2(0, -40))
				await until(func() -> bool: return a._act == "", 3.0)  # the last blow at the felled one ends
				await until(func() -> bool: return a._act == "attack", 6.0)
			gap = 0.0
			continue
		var anim := String(a._sprite.animation)
		if a._act == "attack":
			seen[anim.get_slice("_", 0)] = seen.get(anim.get_slice("_", 0), 0) + 1
			gap = 0.0
		else:
			gap += dt
			longest = maxf(longest, gap)
		if a._act == "attack" and anim != last:
			cuts += 1
		last = anim
		if report != "" and taken < 24 and Time.get_ticks_msec() - began > taken * 125:
			taken += 1
			var at: Vector2 = get_viewport().get_screen_transform() * get_viewport().canvas_transform * a.position
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().get_region(Rect2i(int(at.x) - 260, int(at.y) - 330, 520, 440)).save_png("%s_blow%02d.png" % [report, taken])
	slow.sort()
	print("BLOWS %s, changes %d, longest pause %.0f ms, frame middle %.1f ms, slowest %.1f ms" % [seen, cuts, longest * 1000.0, slow[slow.size() / 2] * 1000.0, slow[-1] * 1000.0])
	check("all three blows are used", seen.size() == 3)
	check("no pause between blows", longest < 0.05)
	if DisplayServer.get_name() == "Windows":
		check("no slow frame in a fight", slow[-1] < 0.034)
	# walking away stops the blow at once
	await click_world(a.position + Vector2(-420, 160))
	check("walks away from a fight", await until(func() -> bool: return a.is_walking() and a._act == "", 1.5))


func _hunt(kind: String) -> void:
	check("a %s is on the map" % kind, foe(kind) != null)
	if foe(kind) == null:
		return
	# walk up to it; it wanders, so aim again until it is close
	for i in 6:
		if foe(kind) and foe(kind).tile.distance_to(w().me().tile) > 5.0:
			# a beast can stand where he cannot walk, and then the path comes back empty and he
			# never moves: aim at the nearest tile beside it that he can land on
			var goal := foe(kind).tile
			await travel(goal if w().can_land(goal) else _landing_beside(goal), 9.0)
	check("reached " + kind, foe(kind) != null and foe(kind).tile.distance_to(w().me().tile) < 9.0)
	# Every mark on the ground before the fight starts: the mark for this kill is the one that
	# is not among them. Taken here because the mark is laid while the body falls, so anything
	# counted after the blow is already on the ground and can never look new.
	var had_marks := w()._blood.duplicate()
	await shot(kind + "_0")
	var id := 0
	for i in 8:  # beasts move, so a click can miss
		var a := foe(kind)
		if a == null:
			break
		await click_world(a.position + Vector2(0, -50))
		if await until(func() -> bool: return w().target_id != 0, 0.6):
			id = w().target_id
			break
	check("click targets " + kind, id != 0)
	check("fights " + kind, await until(func() -> bool: return not _up(id) or w().actors[id].info.hp < w().actors[id].info.max_hp, 15.0))
	var f1 := String(hud()._potions[0].what)  # F1 holds whatever the bag puts there, not a fixed name
	var before := s().amount(f1)
	for i in 3:
		await wait(0.6)
		# The server sends no "stats" when a blow lands (harm() only returns the hit), so the
		# drawn health is the fresher of the two in a fight: it comes from the hit and health
		# messages, which carry the server's own hp. s().stats can sit stale until the fight ends.
		if float(w().me().info.hp) < 0.6 * float(w().me().info.max_hp):  # others may have joined in
			await key(KEY_F1)
		await shot("%s_%d" % [kind, i + 1])
	var spot: Vector2 = w().actors[id].position if w().actors.has(id) else w().me().position
	var end := Time.get_ticks_msec() + 75000
	while _up(id) and w().me().is_alive() and Time.get_ticks_msec() < end:
		if w().actors.has(id):
			spot = w().actors[id].position  # where he is now: the last place he stood is where he falls
		if float(w().me().info.hp) < 0.6 * float(w().me().info.max_hp):
			await key(KEY_F1)
		await key([KEY_1, KEY_2, KEY_3][randi() % 3])
		if w().target_id != id and _up(id):
			w().request_attack(w().actors[id])
		await wait(0.5)
	check("defeated " + kind, w().me().is_alive() and not _up(id))
	# the ground is marked while the body falls, and the mark is there to be seen
	# the ground is marked where the beast fell, so count the marks around that spot, not the whole map:
	# another beast falling elsewhere must not stand in for this one
	# The mark is asked for by identity, not by count. A count cannot tell the mark laid for
	# this kill from one a beast in the same pack laid beside it, and an old mark going away
	# at the same moment leaves the count where it was, which reads as "no blood".
	var found := {"mark": null}
	var bled := await until(_fresh_mark.bind(spot, had_marks, found), 10.0)
	var mark: Node2D = found.mark
	if not bled:  # say what the world looked like, so a red run explains itself
		var a: Actor = w().actors.get(id)
		print("no blood: the body is there ", a != null, ", dead ", a.get_meta("dead", false) if a else "-",
			", falling ", a._act if a else "-", ", marks near the spot ", _blood_near(spot).size(),
			", all of them already on the ground before the fight (", had_marks.size(), " marks then)")
	check("blood on the ground under " + kind, mark != null)
	await wait(0.7)
	await shot(kind + "_blood")
	print("his mark is at ", mark.position if mark != null else "-", ", ", spot.distance_to(mark.position) if mark != null else -1.0, " from where he fell")
	# The same mark stays on the ground after the body has gone: that is the point of it. An
	# older mark going away, or another beast's mark arriving, changes nothing here.
	var gone := await until(func() -> bool: return not w().actors.has(id), 25.0)
	var kept := mark != null and is_instance_valid(mark) and not mark.is_queued_for_deletion() \
		and mark.position.distance_to(spot) < 260.0
	print("after the fall: the body is gone ", gone, ", his mark still on the ground ", kept,
		", marks near the spot ", _blood_near(spot).size())
	check("the mark outlives the body", kept)
	await shot(kind + "_blood_after")  # the picture the runner insists on: the mark with the body gone
	print("potions used: ", before - s().amount(f1))
	await wait(0.4)
	await shot(kind + "_4")
	# Space takes the nearest thing on the ground. The first try is from where the fight ended, since he
	# was standing over the body; if that is not enough, walk to the drop and try again. Either way the
	# answer is that this drop's own id has gone, so a second beast falling cannot fail it.
	var lying := w().drops.size()
	if lying > 0:
		var near: Drop = null
		for d: Drop in w().drops.values():
			if near == null or d.position.distance_to(w().me().position) < near.position.distance_to(w().me().position):
				near = d
		var at := Iso.to_tile(near.position)
		var n := int(near.info.id)
		await key(KEY_SPACE)
		var took := await until(func() -> bool: return not w().drops.has(n), 3.0)
		print("space where he stood: drop ", n, " at ", at, ", him at ", w().me().tile, ", taken ", took)
		if not took:
			# A drop lies where the body fell, and that tile need not be one he can stand on:
			# FindPath then answers with nothing, he never moves, and the check fails with him
			# standing still. So he walks to the drop's own tile when he can land on it, and to
			# the first of its eight neighbours that he can when he cannot.
			var to := at if w().can_land(at) else _landing_beside(at)
			w().request_move(to)
			var close := await until(func() -> bool: return w().me().tile.distance_to(to) < 1.0, 10.0)
			await key(KEY_SPACE)
			took = await until(func() -> bool: return not w().drops.has(n), 5.0)
			print("space after walking: drop at ", at, " (he can stand there ", w().can_land(at),
				"), walked to ", to, ", within reach ", close, ", him at ", w().me().tile, ", taken ", took)
		check("space picks something up off the ground", took)

	# A potion is only drunk when he is short of health: at full health the server answers
	# "You do not need that now." and nothing changes, which reads exactly like a dead key.
	# So he is put short of health first, and the numbers asked for are the server's own
	# (s().stats), not the drawn health, which can differ from what the server decides on.
	await _hurt()
	if w().me().is_alive() and minf(float(s().stats.hp), float(w().me().info.hp)) < float(s().stats.max_hp) - 20.0:
		await until(func() -> bool: return s().cooldown("potion") <= 0.0, 3.0)  # the server's cooldown, not a guess
		var in_slot := String(hud()._potions[0].what)  # read it as it is pressed: the bag moves about
		var had := s().amount(in_slot)
		var hp := float(s().stats.hp)
		var drawn := float(w().me().info.hp)
		await key(KEY_F1)
		var drank := await until(func() -> bool: return s().amount(in_slot) < had \
			or float(s().stats.hp) > hp or float(w().me().info.hp) > drawn, 3.0)
		print("F1 held ", in_slot, " ", had, " now ", s().amount(in_slot), "; hp ", hp, " now ", s().stats.hp)
		if not drank:  # a red run has to say what the server saw, or it explains nothing
			print("no drink: server hp %s of %s, drawn hp %s of %s, cooldown %.2f, last line: %s" % [
				s().stats.hp, s().stats.max_hp, w().me().info.hp, w().me().info.max_hp,
				s().cooldown("potion"), _last_line()])
		check("F1 drinks the potion in its slot and heals", drank)


## The first tile beside a point he can stand on, for a drop that fell where nobody can walk.
## The four sides come before the corners, since a corner is further from the drop than the
## reach the pickup allows. The order is fixed, so a red run can be repeated.
func _landing_beside(at: Vector2) -> Vector2:
	for step: Vector2 in [Vector2(0, 1), Vector2(1, 0), Vector2(0, -1), Vector2(-1, 0),
			Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
		if w().can_land(at + step):
			return at + step
	return at


## Puts him short of full health, which is the only state a potion is drunk in: the fight
## usually leaves him short, and when it does not, the nearest beast is asked to open him
## up. The wait is bounded, and what happened is printed either way.
func _hurt(short := 20.0, limit := 20.0) -> void:
	if minf(float(s().stats.hp), float(w().me().info.hp)) < float(s().stats.max_hp) - short:
		return
	var a := foe("grey_wolf")
	if a == null:
		print("nothing to open him up: hp %s of %s and no grey_wolf on the map" % [s().stats.hp, s().stats.max_hp])
		return
	await travel(a.tile, 12.0)
	var end := Time.get_ticks_msec() + int(limit * 1000)
	while Time.get_ticks_msec() < end and minf(float(s().stats.hp), float(w().me().info.hp)) >= float(s().stats.max_hp) - short:
		await wait(0.5)
	print("opened him up: hp %s of %s" % [s().stats.hp, s().stats.max_hp])


## The last line the client was told, so a failed check can repeat what the server said.
func _last_line() -> String:
	var lines := hud()._chat_log.text.split("\n", false)
	return String(lines[lines.size() - 1]) if lines.size() > 0 else ""


## How many marks the ground holds within reach of a point, for the blood checks.
## True once a blood mark that was not there before this kill lies near the spot, and it
## remembers the nearest one: the mark laid where he fell, not a pack-mate's beside it.
func _fresh_mark(spot: Vector2, had: Array, found: Dictionary) -> bool:
	var best: Node2D = null
	for b: Node2D in _blood_near(spot):
		if had.has(b):
			continue  # laid before this kill: not his
		if best == null or b.position.distance_to(spot) < best.position.distance_to(spot):
			best = b
	if best == null:
		return false
	found.mark = best
	return true


## The blood marks lying within reach of a point, as the nodes themselves: only a node can
## say whether it was laid for this kill or was already there.
func _blood_near(at: Vector2, within := 260.0) -> Array:
	var out := []
	for b: Node2D in w()._blood:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and b.position.distance_to(at) < within:
			out.append(b)
	return out


func _marks_near(at: Vector2, within := 260.0) -> int:
	var n := 0
	for b: Node2D in w()._blood:
		if is_instance_valid(b) and b.position.distance_to(at) < within:
			n += 1
	return n


func _up(id: int) -> bool:
	return w().actors.has(id) and w().actors[id].is_alive() and not w().actors[id].has_meta("dead")
