extends Node
## Plays the scene by itself: --shots takes pictures, --walk tests moving and walls, --bench measures speed.
var main: Node3D
var bad := 0


func check(what: String, ok: bool, more := "") -> void:
	print("CHECK %s: %s %s" % ["ok" if ok else "FAIL", what, more])
	if not ok:
		bad += 1


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var out := "."
	for q in a:
		if q.begins_with("--out="):
			out = q.trim_prefix("--out=")
	await get_tree().create_timer(1.0).timeout
	if "--shots" in a:
		await shots(out)
	if "--walk" in a:
		await walk()
	if "--play" in a:
		await play(out)
	if "--hero" in a:
		await hero(out)
	if "--bench" in a:
		await bench(out)
	print("TOUR done, %d failed" % bad)
	get_tree().quit(1 if bad else 0)


func snap(file: String) -> void:
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(file)
	print("SHOT ", file)


func place(x: float, z: float, yaw: float, pitch := -0.12, d := 4.6) -> void:
	main.me.position = Vector3(x, 0.01, z)
	main.me.velocity = Vector3.ZERO
	main.me.reset_physics_interpolation()
	main.yaw = yaw
	main.face = yaw
	main.pitch = pitch
	main.want = d
	main.dist = d


const PLACES := [["plaza", 22.9, 29.6, 1.85, -0.06, 5.2], ["trees", 43.2, 40.4, 0.9, 0.02, 4.6], ["market", 34.5, 41.2, -0.55, -0.1, 5.0], ["canal", 50.5, 31.0, 1.57, -0.12, 5.0], ["temple", 24.5, 21.0, -2.3, 0.05, 5.2]]


func shots(out: String) -> void:
	for p: Array in PLACES:
		place(p[1], p[2], p[3], p[4], p[5])
		await get_tree().create_timer(0.7).timeout
		await snap("%s/%s.png" % [out, p[0]])
	place(40.5, 38.0, 0.8)
	main.set_high(true)
	main.blend = 1.0
	await snap("%s/high.png" % out)
	main.high = false
	main.blend = 0.0


func go(dir: Vector3, secs: float) -> Vector3:
	main.steer = dir
	for i in int(secs * 60):
		await get_tree().physics_frame
	main.steer = Vector3.ZERO
	return main.me.position


func walk() -> void:
	main.fast = true
	place(23.5, 35.0, 0.0)
	var a: Vector3 = main.me.position
	main.steer = Vector3(0, 0, 1)
	await get_tree().create_timer(0.7).timeout
	var clip: String = main.anim.current_animation
	var b := await go(Vector3(0, 0, 1), 1.0)
	check("he runs across the plaza", b.z - a.z > 7.0, "%.1f tiles in 1.7 s" % (b.z - a.z))
	check("the run clip plays", clip == "run", clip)
	place(24.0, 32.0, 0.0)
	b = await go(Vector3(1, 0, 0), 2.0)
	check("the pond's rail stops him", b.x < 26.4, "x %.2f" % b.x)
	place(23.5, 13.0, 0.0)
	b = await go(Vector3(-1, 0, 0), 2.0)
	check("the temple stops him", b.x > 19.9, "x %.2f" % b.x)
	place(51.0, 25.0, 0.0)
	b = await go(Vector3(1, 0, 0), 2.0)
	check("the canal stops him", b.x < 54.1, "x %.2f" % b.x)
	place(51.0, 31.0, 0.0)
	b = await go(Vector3(1, 0, 0), 2.0)
	check("the bridge carries him over", b.x > 58.5, "x %.2f" % b.x)
	place(9.0, 21.5, 0.0)
	b = await go(Vector3(-1, 0, 0), 2.0)
	check("the city wall stops him", b.x > 5.9, "x %.2f" % b.x)
	place(28.5, 20.6, 0.0)
	b = await go(Vector3(0, 0, 1), 1.0)
	check("a dummy stops him", b.z < 22.2, "z %.2f" % b.z)
	place(35.0, 24.0, 0.0)
	main.hop = true
	var top := 0.0
	for i in 70:
		await get_tree().physics_frame
		top = maxf(top, main.me.position.y)
	check("he jumps and lands", top > 1.8 and main.me.position.y < 0.05, "top %.2f" % top)
	main.high = true
	await get_tree().create_timer(1.0).timeout
	var s: Vector2 = main.cam.unproject_position(main.me.position + Vector3(0, 1, 0))
	check("the high camera centres on him", s.distance_to(get_viewport().get_visible_rect().size / 2) < 60, str(s))
	main.high = false
	main.fast = false


func bench(out: String) -> void:
	main.ui.visible = not "--bare" in OS.get_cmdline_user_args()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for p: Array in PLACES + [["high", 40.5, 38.0, 0.8, 0.0, 5.0]]:
		place(p[1], p[2], p[3], p[4], p[5])
		main.set_high(p[0] == "high")
		main.blend = 1.0 if main.high else 0.0
		await get_tree().create_timer(0.6).timeout
		var n := 0
		var worst := 0.0
		var t0 := Time.get_ticks_usec()
		var last := t0
		while Time.get_ticks_usec() - t0 < 2000000:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			worst = maxf(worst, (now - last) / 1000.0)
			last = now
			n += 1
		print("BENCH %s %.0f fps, slowest frame %.1f ms, %d k triangles" % [p[0], n / ((last - t0) / 1000000.0), worst, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
		await snap("%s/real_%s.png" % [out, p[0]])
	main.set_high(false)
	main.blend = 0.0
	main.ui.visible = true
	place(24.0, 40.6, 1.57, -0.1, 4.2)
	await get_tree().create_timer(0.5).timeout
	main.fast = true
	main.steer = Vector3(1, 0, 0)
	for i in 4:
		await get_tree().create_timer(0.11).timeout
		await snap("%s/real_run%d.png" % [out, i])
	main.hop = true
	await get_tree().create_timer(0.35).timeout
	await snap("%s/real_jump.png" % out)
	main.steer = Vector3.ZERO
	place(38.0, 30.0, 0.0, -0.1, 4.6)       # his face, as others see it
	main.face = PI
	await get_tree().create_timer(0.5).timeout
	await snap("%s/real_face.png" % out)


## Him alone, from four sides, running, turning, and with the staff alight.
func hero(out: String) -> void:
	main.ui.visible = false
	for q in main.find_children("*", "Label3D", true, false):
		q.visible = false
	var c := Camera3D.new()
	c.fov = 34.0
	c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	main.add_child(c)
	c.make_current()
	place(37.0, 30.0, 0.0)
	main.face = 0.0
	var at: Vector3 = main.me.position
	for v: Array in [["front", 0.0, 1.3, 6.2], ["three", 0.7, 1.4, 6.2], ["side", 1.57, 1.3, 6.2], ["back", 3.0, 1.5, 6.2], ["face", 0.3, 1.95, 2.0]]:
		c.position = at + Vector3(sin(v[1]) * v[3], v[2], cos(v[1]) * v[3])
		c.look_at(at + Vector3(0, 1.2 if v[0] != "face" else 1.8, 0))
		await get_tree().create_timer(0.7).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
	main.hero.fight = 1.6
	c.position = at + Vector3(2.2, 1.5, 4.0)
	c.look_at(at + Vector3(0, 1.12, 0))
	await get_tree().create_timer(0.3).timeout
	await snap("%s/hero_glow.png" % out)
	place(24.0, 35.5, 1.57)
	main.fast = true
	main.steer = Vector3(1, 0, 0)
	for i in 3:
		await get_tree().create_timer(0.4).timeout
		at = main.me.position
		c.position = at + Vector3(-1.5 + i * 1.5, 1.5, 4.8)
		c.look_at(at + Vector3(0.3, 1.1, 0))
		await snap("%s/hero_run%d.png" % [out, i])
	main.steer = Vector3.ZERO
	main.fast = false
	await get_tree().create_timer(0.5).timeout
	place(37.0, 30.0, 0.0)
	main.face = 0.0
	at = main.me.position
	c.position = at + Vector3(-1.5, 1.5, 2.1)            # the hand on the staff
	c.look_at(at + Vector3(-0.35, 1.15, 0.1))
	await get_tree().create_timer(0.7).timeout
	await snap("%s/hero_hand.png" % out)
	for v: Array in [["crouch", 1], ["prone", 2]]:
		main.set_stance(v[1])
		c.position = at + Vector3(3.6, 1.5, 3.4)
		c.look_at(at + Vector3(0, 0.6, 0))
		await get_tree().create_timer(1.0).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
	main.set_stance(0)
	for v: Array in [["attack1", 0.3], ["jab", 0.2], ["sweep", 0.36], ["slam", 0.3]]:
		await get_tree().create_timer(0.3).timeout
		main._play(v[0], 0.5)
		c.position = at + Vector3(3.6, 1.9, 3.9)
		c.look_at(at + Vector3(0, 1.3, 0))
		await get_tree().create_timer(v[1]).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
		await get_tree().create_timer(0.9).timeout
	main.me.position = Vector3(AWNING.x, 4.2, AWNING.y)      # on the cloth of a stall
	main.me.velocity = Vector3.ZERO
	await get_tree().create_timer(1.3).timeout
	at = main.me.position
	c.position = at + Vector3(2.4, 1.2, 4.6)
	c.look_at(at + Vector3(0, 0.95, 0))
	await snap("%s/hero_awning.png" % out)


const AWNING := Vector2(38.0, 45.5)


func press(key: Key, down := true) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = key
	e.keycode = key
	e.pressed = down
	Input.parse_input_event(e)
	await get_tree().process_frame
	await get_tree().process_frame


func tap(key: Key) -> void:
	await press(key)
	await press(key, false)


func click(at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	var m := InputEventMouseMotion.new()
	m.position = at
	m.global_position = at
	get_viewport().push_input(m, true)
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = button
		e.position = at
		e.global_position = at
		e.pressed = down
		get_viewport().push_input(e, true)
		await get_tree().process_frame


func center(c: Control) -> Vector2:
	return c.get_global_rect().get_center()


func secs(t: float) -> void:
	await get_tree().create_timer(t).timeout


## The mouse, the keys, the shops, the stances, and what his feet and cape do.
func play(out: String) -> void:
	var hud: Hud = main.hud
	var w: Windows = hud.windows
	place(23.5, 27.0, 0.0)
	await secs(0.5)
	await tap(KEY_CTRL)
	check("Ctrl brings the mouse", main.mouse_out())
	var mp := int(Net.mp)
	await click(center(hud.bar_slot(0)))
	check("a click on a square uses the skill", main._act == "jab" and Net.mp < mp, main._act)
	await secs(0.9)
	await click(center(hud.menu[2]))
	check("a click on Inventory opens it", w.is_open("inventory"))
	await secs(0.3)
	await snap("%s/ui_bag.png" % out)
	await tap(KEY_ESCAPE)
	check("Esc closes it", not w.any_open())
	await tap(KEY_CTRL)
	check("Ctrl puts the mouse away", not main.mouse_out())
	# keys
	w.show_window("keys")
	await secs(0.3)
	await snap("%s/ui_keys.png" % out)
	w._asking = "slot_2"
	await tap(KEY_F)
	check("a skill moves to F", Keys.find(KEY_F) == "slot_2" and hud.bar_slot(1).caption == "F", hud.bar_slot(1).caption)
	w._asking = "slot_3"
	await tap(KEY_G)
	check("a key that was taken is exchanged", Keys.find(KEY_G) == "slot_3" and Keys.find(KEY_3) == "guild")
	w.close_top()
	await tap(KEY_F)
	check("F now casts it", main._act == "raise", main._act)
	await secs(1.0)
	Keys.reset()
	# stances
	await tap(KEY_C)
	check("C crouches", main.stance == 1)
	await secs(0.6)
	await tap(KEY_C)
	check("C again stands up", main.stance == 0)
	await secs(0.6)
	await tap(KEY_C)
	await tap(KEY_C)
	check("C twice lies down", main.stance == 2)
	var a: Vector3 = main.me.position
	var b := await go(Vector3(0, 0, 1), 1.0)
	check("he crawls", main.anim.current_animation == "crawl" and b.z - a.z > 0.5 and b.z - a.z < 1.2, "%.2f" % (b.z - a.z))
	main.hop = true
	await secs(0.3)
	check("jump gets him up", main.stance == 0)
	a = main.me.position
	b = await go(Vector3(0, 0, 1), 1.0)
	check("without Shift he walks", b.z - a.z > 1.5 and b.z - a.z < 2.8, "%.2f" % (b.z - a.z))
	await press(KEY_SHIFT)
	a = main.me.position
	b = await go(Vector3(0, 0, -1), 1.0)
	await press(KEY_SHIFT, false)
	check("with Shift he runs", a.z - b.z > 4.5, "%.2f" % (a.z - b.z))
	# trade
	place(31.5, 49.7, PI)
	await secs(0.4)
	await tap(KEY_E)
	check("E opens the smith's shop", w.is_open("shop") and w.is_open("inventory"))
	await secs(0.3)
	await snap("%s/ui_smith.png" % out)
	var gold := int(Net.own.gold)
	var s0: int = Net.session.stats.attack
	Net.send("temper", {"npc": w.shop_id})
	check("the smith strengthens the weapon", int(Net.own.forge) == 1 and int(Net.own.gold) == gold - 60 and Net.session.stats.attack > s0, "attack %d to %d" % [s0, Net.session.stats.attack])
	while w.close_top():
		pass
	place(38.5, 47.7, PI)
	await secs(0.3)
	await tap(KEY_E)
	gold = Net.own.gold
	Net.send("buy", {"npc": w.shop_id, "item": "armor_monkey_1", "n": 1})
	var at := Net.session.find("armor_monkey_1")
	check("the tailor sells armour", at >= 0 and int(Net.own.gold) == gold - 520)
	var d0: int = Net.session.stats.defense
	Net.send("use", {"slot": at})
	check("worn, it protects", Net.own.gear.get("armor", "") == "armor_monkey_1" and Net.session.stats.defense > d0, "defense %d to %d" % [d0, Net.session.stats.defense])
	Net.send("sell", {"npc": w.shop_id, "slot": Net.session.find("potion_hp"), "n": 1})
	check("and buys", Net.session.amount("potion_hp") == 4)
	await secs(0.3)
	await snap("%s/ui_tailor.png" % out)
	while w.close_top():
		pass
	w.show_window("character")
	await secs(0.8)
	await snap("%s/ui_character.png" % out)
	w.close_top()
	# a blow
	place(28.5, 24.3, PI)
	await secs(0.4)
	var q: Actor = main.world.actors[228]
	main.strike()
	await secs(0.6)
	check("a blow lands on the dummy", int(q.info.hp) < int(q.info.max_hp), "%d of %d" % [q.info.hp, q.info.max_hp])
	# the map walks him
	place(37.0, 33.0, 0.0)
	await secs(0.3)
	main.world.request_move(Vector2(24.0, 24.5))
	await secs(4.5)
	check("a click on the map walks him round the pond", main.world.me().tile.distance_to(Vector2(24.0, 24.5)) < 1.5, str(main.world.me().tile))
	# feet, cape and staff
	place(37.0, 31.0, 0.0)
	await secs(0.8)
	check("his boots touch the ground", absf(main.hero.steps.lift[0]) < 0.06 and absf(main.hero.steps.lift[1]) < 0.06, str(main.hero.steps.lift))
	main.me.position = Vector3(AWNING.x, 4.2, AWNING.y)
	await secs(1.4)
	check("and the cloth of a stall", main.me.position.y > 1.5 and absf(main.hero.steps.lift[0]) < 0.08 and absf(main.hero.steps.lift[1]) < 0.08, "height %.2f, %s" % [main.me.position.y, main.hero.steps.lift])
	for v: Array in [["standing", 0.0], ["walking", 0.5], ["running", 1.0]]:
		place(24.0, 40.6, 1.57)
		main.fast = v[1] > 0.6
		main.steer = Vector3(1, 0, 0) if v[1] > 0.0 else Vector3.ZERO
		var near := 9.0
		var high := -90.0
		for i in 90:
			await get_tree().physics_frame
			near = minf(near, cape_gap())                # from the first step: that is when it flew
			high = maxf(high, cape_rise())
		main.steer = Vector3.ZERO
		check("the staff stays out of the cape, %s" % v[0], near > 0.05, "nearest %.2f m" % near)
		check("the cape hangs or streams, never stands out, %s" % v[0], high < 60.0, "%.0f degrees" % high)
	main.fast = false


func bone(n: String) -> Vector3:
	var s: Skeleton3D = main.hero.skel
	return (s.global_transform * s.get_bone_global_pose(s.find_bone(n))).origin


func cape_gap() -> float:
	var s: Skeleton3D = main.hero.skel
	var t := s.global_transform * s.get_bone_global_pose(s.find_bone("pole"))
	var up := t.basis.y.normalized()
	var best := 9.0
	for c in 6:
		for j in 7:
			var p := bone("cape%d_%d" % [c, j])
			best = minf(best, p.distance_to(Geometry3D.get_closest_point_to_segment(p, t.origin - up * 1.1, t.origin + up * 1.55)))
	return best


func cape_rise() -> float:
	var d := bone("cape2_6") - bone("cape2_1")
	return rad_to_deg(Vector3.DOWN.angle_to(d))
