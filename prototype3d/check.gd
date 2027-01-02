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
	if "--levels" in a:
		await levels(out)
	if "--faces" in a:
		await faces(out)
	if "--hero" in a:
		await hero(out)
	if "--dodge" in a:
		await dodge(out)
	if "--walls" in a:
		await walls(out)
	if "--strikes" in a:
		await load("res://strike_check.gd").new().run(self, out)
	if "--stow" in a:
		await load("res://stow_check.gd").new().run(self, out)
	if "--arms" in a:
		await load("res://arms_check.gd").new().run(self, out)
	if "--says" in a:
		await load("res://says_check.gd").new().run(self, out)
	if "--feats" in a:
		await load("res://feats_check.gd").new().run(self, out)
	if "--cape" in a:
		await cape(out)
	if "--bench" in a:
		await bench(out)
	print("TOUR done, %d failed" % bad)
	get_tree().quit(1 if bad else 0)


func snap(file: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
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
	check("nothing stands in the middle of the plaza", b.x > 33.0, "x %.2f" % b.x)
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


## Every blow close to a wall and to a tree: nothing of him or of his weapon goes in, and he does not slide back after a blow.
func walls(out: String) -> void:
	var c := Camera3D.new()
	add_child(c)
	c.fov = 50.0
	var at := Vector3(37.0, 0.0, 30.0)
	var s: Skeleton3D = main.hero.skel
	var r: Reach = main.hero.reach
	for thing: String in ["open", "wall", "tree"]:
		var b := StaticBody3D.new()
		if thing != "open":
			var h := CollisionShape3D.new()
			h.shape = BoxShape3D.new() if thing == "wall" else CylinderShape3D.new()
			if thing == "wall":
				h.shape.size = Vector3(6, 4, 0.6)
			else:
				h.shape.radius = 0.3
				h.shape.height = 4.0
			b.add_child(h)
			var m := MeshInstance3D.new()
			m.mesh = BoxMesh.new() if thing == "wall" else CylinderMesh.new()
			if thing == "wall":
				m.mesh.size = h.shape.size
			else:
				m.mesh.top_radius = 0.3
				m.mesh.bottom_radius = 0.3
				m.mesh.height = 4.0
			b.add_child(m)
			b.position = at + (Vector3(0, 2, 1.1) if thing == "wall" else Vector3(0.25, 2, 1.15))
			add_child(b)
		for clip: String in ["attack1", "attack2", "attack3", "jab", "sweep", "slam", "raise"]:
			place(at.x, at.z, 0.0)
			await secs(0.5)
			main._play(clip, 0.5)
			var deep := 0.0
			var where := ""
			var least := 1.0
			var jump := 0.0
			var last := Vector3.INF
			var t := 0.0
			var gone := 0.0
			var shot := false
			while t < 1.7:
				await r.modification_processed
				t += get_process_delta_time()
				var g := s.get_global_transform_interpolated()
				var p := g * s.get_bone_global_pose(s.find_bone("pelvis")).origin
				if last != Vector3.INF:
					jump = maxf(jump, last.z - p.z)          # backwards, in one frame
				last = p
				gone = maxf(gone, main.me.position.z - at.z)
				if thing == "open":
					continue
				var spots := {}
				for n: String in Reach.LIMBS.keys().filter(func(k: String) -> bool: return s.find_bone(k) >= 0):
					spots[n] = g * s.get_bone_global_pose(s.find_bone(n)).origin
				for n: String in r.ends:
					var q := g * s.get_bone_global_pose(s.find_bone(n))
					for i in 21:
						spots["%s %d" % [n, i]] = q * Vector3(0, lerpf(r.ends[n][0], r.ends[n][1], i / 20.0), 0)
					least = minf(least, r.size.get(n, 1.0))
				for n: String in spots:
					var l: Vector3 = spots[n] - b.position
					var d := minf(0.3 - absf(l.z), 3.0 - absf(l.x)) if thing == "wall" else 0.3 - Vector2(l.x, l.z).length()
					if absf(l.y) < 2.0 and d > deep:
						deep = d
						where = n
				if not shot and least < 0.8 and t > 0.1:
					shot = true
					c.position = at + Vector3(-3.4, 1.9, -1.4)
					c.look_at(at + Vector3(0, 1.1, 0.5))
					c.make_current()
					await snap("%s/walls_%s_%s.png" % [out, thing, clip])
			if thing == "open":
				check("%s: no sliding back" % clip, jump < 0.06, "%.3f m in a frame, steps %.2f m" % [jump, main.me.position.z - at.z])
			else:
				check("%s at a %s: nothing goes in" % [clip, thing], deep < 0.06, "%.3f m %s, staff down to %.2f, steps %.2f" % [deep, where, least, gone])
		b.queue_free()
		await secs(0.2)
	main.cam.make_current()


## Both heroes in each level of what they wear, beside each other: levels_NAME.png. And that the levels are told apart.
func levels(out: String) -> void:
	var was: Dictionary = Net.own.gear
	Net.home = {"gear": was}                            # as in a match
	var names := {"weapon": ["pole_1", "pole_2", "pole_3"], "helmet": ["helmet_iron", "helmet_monkey_1", "helmet_monkey_2"], "armor": ["armor_padded", "armor_monkey_1", "armor_monkey_2"], "boots": ["boots_hide", "boots_monkey_1", "boots_monkey_2"]}
	for who: String in Hero.there():
		Hero.who = who
		var p := SubViewport.new()
		p.size = Vector2i(1600, 900)
		p.own_world_3d = true
		p.msaa_3d = Viewport.MSAA_4X
		p.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(p)
		var seen := []
		var heroes := []
		for k in 4:
			Net.own.gear = {"weapon": "pole_1"} if k == 0 else {"weapon": names.weapon[k - 1], "helmet": names.helmet[k - 1], "armor": names.armor[k - 1], "boots": names.boots[k - 1]}
			var h := Hero.new()
			p.add_child(h)
			h.position.x = (k - 1.5) * 1.75
			h.rotation.y = -0.35
			h.set_process(false)                         # each keeps what he was dressed in
			h.anim.play("idle")
			heroes.append(h)
			var m: ShaderMaterial = h.mats.get("heroarmor", h.mats.get("trojanarmor"))
			seen.append([m.get_shader_parameter("metal_tint"), m.get_shader_parameter("dye"), m.get_shader_parameter("dyed"), m.get_shader_parameter("living")])
			for slot: String in names:
				if k > 0 and Hero.level(slot) != k:
					check("the level of %s" % names[slot][k - 1], false, "said %d" % Hero.level(slot))
		check("%s: three levels, three looks" % who, seen[1] != seen[2] and seen[2] != seen[3] and seen[1] != seen[3])
		var c := Camera3D.new()
		c.fov = 30.0
		p.add_child(c)
		c.look_at_from_position(Vector3(0, 1.4, 5.9), Vector3(0, 1.25, 0))
		var e := Environment.new()
		e.background_mode = Environment.BG_COLOR
		e.background_color = Color("59626e")
		e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		e.ambient_light_color = Color(0.8, 0.82, 0.9)
		e.ambient_light_energy = 0.7
		e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		c.environment = e
		for q: Array in [[Vector3(-35, 30, 0), 1.8, Color(1, 0.95, 0.86)], [Vector3(-15, -140, 0), 1.2, Color(1.0, 0.8, 0.6)]]:
			var l := DirectionalLight3D.new()
			l.rotation_degrees = q[0]
			l.light_energy = q[1]
			l.light_color = q[2]
			p.add_child(l)
		await secs(1.2)
		for side in 2:
			await RenderingServer.frame_post_draw
			p.get_texture().get_image().save_png("%s/levels_%s_%d.png" % [out, who, side])
			for h: Hero in heroes:
				h.rotation.y = PI - 0.35
			await secs(0.6)
		p.queue_free()
	Hero.who = "monkey"
	Net.home = {}
	Net.own.gear = was


## The picture of every hero for the screen: face_NAME.png, the background left clear.
func faces(out: String) -> void:
	for v: Array in [["monkey", "monkey", {}], ["monkey_helmet", "monkey", {"helmet": "helmet_monkey_2", "armor": "armor_monkey_2"}], ["trojan", "trojan", {}]]:
		Hero.who = v[1]
		Net.own.gear = v[2]
		var p := SubViewport.new()
		p.size = Vector2i(512, 512)
		p.own_world_3d = true
		p.transparent_bg = true
		p.msaa_3d = Viewport.MSAA_8X
		p.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(p)
		var h := Hero.new()
		p.add_child(h)
		h.anim.play("idle")
		h.rotation.y = -0.30
		await secs(0.8)
		var at := (h.skel.global_transform * h.skel.get_bone_global_pose(h.skel.find_bone("head"))).origin + Vector3(0, 0.075, 0)
		var c := Camera3D.new()
		c.fov = 16.0
		p.add_child(c)
		c.position = at + Vector3(0.0, 0.03, 1.75)
		c.look_at(at)
		var e := Environment.new()
		e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		e.ambient_light_color = Color(0.80, 0.80, 0.9)
		e.ambient_light_energy = 0.8
		e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		c.environment = e
		for q: Array in [[Vector3(-30, 35, 0), 1.9, Color(1, 0.95, 0.86)], [Vector3(-15, -140, 0), 1.3, Color(1.0, 0.72, 0.4)]]:
			var l := DirectionalLight3D.new()
			l.rotation_degrees = q[0]
			l.light_energy = q[1]
			l.light_color = q[2]
			p.add_child(l)
		await secs(0.4)
		await RenderingServer.frame_post_draw
		p.get_texture().get_image().save_png("%s/face_%s.png" % [out, v[0]])
		p.queue_free()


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
	for v: Array in [["down1", 1, 0.7], ["down2", 2, 0.10], ["down3", 2, 0.06], ["up", 1, 0.1], ["stood", 0, 0.9]]:      # down on his belly and up again, near the ground
		main.set_stance(v[1])
		c.position = at + Vector3(4.2, 0.7, 1.6)
		c.look_at(at + Vector3(0, 0.5, 0.2))
		await get_tree().create_timer(v[2]).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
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
	var gear: Dictionary = Net.own.gear.duplicate()
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	for turn in 2:                                           # running with the cape, from behind and from the side
		place(24.0, 35.5, 1.57)
		main.fast = true
		main.steer = Vector3(1, 0, 0)
		await get_tree().create_timer(0.9).timeout
		at = main.me.position
		c.position = at + [Vector3(-4.6, 1.5, 1.2), Vector3(0.2, 1.3, 4.8)][turn]
		c.look_at(at + Vector3(0.3, 1.1, 0))
		await snap("%s/hero_caperun%d.png" % [out, turn])
		main.steer = Vector3.ZERO
		main.fast = false
		await get_tree().create_timer(0.5).timeout
	place(37.0, 30.0, 0.0)
	main.face = 0.0
	at = main.me.position
	for v: Array in [["capecrouch", 1], ["capeprone", 2]]:
		main.set_stance(v[1])
		c.position = at + Vector3(3.0, 1.9, -3.9)
		c.look_at(at + Vector3(0, 0.6, 0))
		await get_tree().create_timer(1.0).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
	main.set_stance(0)
	await get_tree().create_timer(0.6).timeout
	for v: Array in [["full", []], ["nocape", ["cape"]], ["plain", Hero.WEAR.keys()]]:
		for k: String in v[1]:
			Hero.dress(k, false)
		for s: Array in [["", 0.3], ["_back", 2.9]]:
			c.position = at + Vector3(sin(s[1]) * 6.2, 1.4, cos(s[1]) * 6.2)
			c.look_at(at + Vector3(0, 1.2, 0))
			await get_tree().create_timer(0.6).timeout
			await snap("%s/hero_%s%s.png" % [out, v[0], s[0]])
	for k: String in Hero.WEAR:
		Hero.dress(k, true)
	for v: Array in [["one", "helmet_iron", "armor_padded", "boots_hide"], ["two", "helmet_monkey_1", "armor_monkey_1", "boots_monkey_1"]]:
		Net.own.gear.merge({"helmet": v[1], "armor": v[2], "boots": v[3]}, true)
		c.position = at + Vector3(1.8, 1.4, 5.9)
		c.look_at(at + Vector3(0, 1.2, 0))
		await get_tree().create_timer(0.5).timeout
		await snap("%s/hero_%s.png" % [out, v[0]])
	Net.own.gear = gear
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
	check("a click on a square uses the skill", main._act == "thrust" and Net.mp < mp, main._act)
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
	check("F now casts it", main._act == "plant", main._act)
	await secs(1.4)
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
	var bottles: Dictionary = Net.own.bag[Net.session.find("potion_hp")].duplicate()
	var square: int = Net.session.find("potion_hp")
	Net.take(square, int(bottles.n))                 # he drinks the last one
	Net.bag_changed()
	await secs(0.3)
	check("an empty square holds nothing", Net.session.amount("potion_hp") == 0 and Net.session.amount("") == 0)
	Net.own.bag[square] = bottles
	Net.bag_changed()
	await secs(0.3)
	await snap("%s/ui_tailor.png" % out)
	while w.close_top():
		pass
	w.show_window("character")
	await secs(0.8)
	await snap("%s/ui_character.png" % out)
	var wrong := ""
	var wears: Dictionary = Net.own.gear.duplicate()
	var p: Dictionary = main.hero.parts
	Net.own.gear = {"weapon": "pole_1"}
	await secs(0.2)
	check("he begins in his plain cloth", p.b_head.visible and p.b_body.visible and p.b_boot.visible and p.b_tail.visible and not p.a_head.visible and not p.a_body.visible and not p.a_boot.visible and not p.a_cape.visible)
	for v: Array in [["helmet", "helmet_iron", "a_head", "b_head"], ["armor", "armor_padded", "a_body", "b_body"], ["boots", "boots_hide", "a_boot", "b_boot"]]:
		Net.own.gear[v[0]] = v[1]
		await secs(0.1)
		if not p[v[2]].visible or p[v[3]].visible:
			wrong += v[0] + " "
	if p.a_plume.visible or p.a_cape.visible:
		wrong += "feathers too early "
	check("each thing he puts on shows at once, and it alone", wrong == "", wrong)
	wrong = ""
	Net.own.gear = {"weapon": "pole_1", "helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}
	Net.bag_changed()
	await secs(0.3)
	check("the best brings feathers and a cape", p.a_plume.visible and p.a_cape.visible and p.a_tail.visible and not p.b_tail.visible)
	var shown := {"helmet": ["a_head", "b_head"], "plume": ["a_plume", ""], "armor": ["a_body", "b_body"], "cape": ["a_cape", "b_tail"], "boots": ["a_boot", "b_boot"]}
	for k: String in Hero.WEAR:                              # every piece alone, off and on again, by a real click
		for on in [false, true]:
			var knob: Control = null                              # the window draws itself anew when his numbers change
			for q: Node in w.find_children("Rack", "", true, false):
				if not q.is_queued_for_deletion() and q.has_node(k):
					knob = q.get_node(k)
			if knob == null:
				wrong += "no button %s " % k
				continue
			await click(center(knob))
			if p[shown[k][0]].visible != on or (shown[k][1] != "" and p[shown[k][1]].visible == on) or p.a_tail.visible == p.b_tail.visible:
				wrong += k + " "
	await snap("%s/ui_character_full.png" % out)
	Net.own.gear = wears
	Net.bag_changed()
	check("each piece comes off and goes on alone, the tail stays", wrong == "", wrong)
	# another hero, and back
	await secs(0.3)
	for who: String in Hero.there().filter(func(k: String) -> bool: return k != "monkey") + ["monkey"]:
		await click(center(w.find_child(who, true, false)))
		await secs(0.5)
		var old: int = main.me.find_children("*", "Skeleton3D", true, false).size()
		check("a click makes him the %s, and there is one of him" % who, main.hero.kind == who and old == 1 and main.anim.current_animation == "idle", "%s, %d" % [main.hero.kind, old])
		check("his own picture is in the corner", hud._face.texture.resource_path.get_file() == "face_%s.png" % Hero.picture() and hud._face.texture.resource_path.contains(who), hud._face.texture.resource_path)
		if who == "trojan":
			await snap("%s/ui_trojan.png" % out)
	check("name and level, nothing more", hud._title.text == "yayaa   Lv.%d" % int(Net.own.level) and Hud.brief("Ahmed Mandwoh") == "Ahmed", hud._title.text)
	var bare: Dictionary = Net.own.gear.duplicate()
	Net.own.gear.helmet = "helmet_monkey_2"
	Net.bag_changed()
	await secs(0.3)
	check("with a helmet his picture wears it", hud._face.texture.resource_path.ends_with("face_monkey_helmet.png"))
	await snap("%s/ui_face_helmet.png" % out)
	Net.own.gear = bare
	Net.bag_changed()
	await secs(0.3)
	check("and without it, not", hud._face.texture.resource_path.ends_with("face_monkey.png"))
	await snap("%s/ui_face.png" % out)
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
	check("a click on the map walks him across the plaza", main.world.me().tile.distance_to(Vector2(24.0, 24.5)) < 1.5, str(main.world.me().tile))
	# feet, cape and staff
	place(37.0, 31.0, 0.0)
	await secs(0.8)
	check("his boots touch the ground", absf(main.hero.steps.lift[0]) < 0.06 and absf(main.hero.steps.lift[1]) < 0.06, str(main.hero.steps.lift))
	main.me.position = Vector3(AWNING.x, 4.2, AWNING.y)
	await secs(1.4)
	check("and the cloth of a stall", main.me.position.y > 1.5 and absf(main.hero.steps.lift[0]) < 0.08 and absf(main.hero.steps.lift[1]) < 0.08, "height %.2f, %s" % [main.me.position.y, main.hero.steps.lift])
	bone("pole")                                     # starts the reading
	await secs(0.3)
	for v: Array in [["standing", 0.0], ["walking", 0.5], ["running", 1.0], ["blown the wrong way", 1.0]]:
		Hero.astray = v[0] == "blown the wrong way"
		place(24.0, 40.6, 1.57)
		main.fast = v[1] > 0.6
		main.steer = Vector3(1, 0, 0) if v[1] > 0.0 else Vector3.ZERO
		var near := 9.0
		var high := -90.0
		for i in 90:
			await get_tree().physics_frame
			near = minf(near, cape_gap())                # from the first step: that is when it flew
			high = maxf(high, cape_rise())
		if Hero.astray:
			main.steer = Vector3.ZERO
			var ahead := cape_behind()
			Hero.astray = false
			check("and the test notices a cape blown the wrong way", ahead < 0.0 or near < 0.05, "nearest %.2f m, trails %.2f m" % [near, ahead])
			continue
		var trail := cape_behind()
		main.steer = Vector3.ZERO
		check("the staff stays out of the cape, %s" % v[0], near > 0.05, "nearest %.2f m, %s" % [near, nearest])
		check("the cape hangs or streams, never stands out, %s" % v[0], high < 70.0, "%.0f degrees" % high)
		if v[1] > 0.0:
			check("the cape trails behind him, %s" % v[0], trail > 0.0, "%.2f m" % trail)
	main.fast = false


## Several settings of the running cape beside each other: how near it comes to the staff, and when.
func cape(out: String) -> void:
	var c := Camera3D.new()
	c.fov = 34.0
	c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	main.add_child(c)
	c.make_current()
	main.ui.visible = false
	for v: Array in [[0.0, 2.2], [1.0, 2.2]]:
		Hero.astray = v[0] > 0.0
		place(24.0, 40.6, 1.57)
		main.fast = true
		main.steer = Vector3(1, 0, 0)
		var near := 9.0
		var when := 0
		var late := 9.0
		var who := ""
		var shots := 0
		var last := -20
		var high := 0.0
		for i in 90:
			await get_tree().physics_frame
			var d := cape_gap()
			if d < near:
				near = d
				when = i
				who = nearest
			if i > 40:
				late = minf(late, d)
			high = maxf(high, cape_rise())
			if (d < 0.1 or i == 50) and shots < 3 and i > last + 12:          # stop the world at that very moment and look
				last = i
				shots += 1
				get_tree().paused = true
				var at: Vector3 = main.hero.global_position
				for side: Array in [["right", Vector3(-0.6, 1.3, 3.4)], ["behind", Vector3(-3.4, 1.3, 0.6)]]:
					c.global_position = at + side[1]
					c.look_at(at + Vector3(0, 0.95, 0))
					await snap("%s/gap_%s_%d_%s.png" % [out, v[0], shots, side[0]])
				print("  STOPPED at %d: %.2f then, %.2f now, %s" % [i, d, cape_gap(), nearest])
				get_tree().paused = false
		main.steer = Vector3.ZERO
		print("CAPE astray %.0f gust %.1f: nearest %.2f at frame %d, later %.2f, rise %.0f, behind %.2f, %s" % [v[0], v[1], near, when, late, high, cape_behind(), who])
	main.fast = false


## Out of the way of a blow: every move alone, three in a row, a blow broken off, the borrowed wind, the blow out of a roll,
## and the dummies that strike back.
func dodge(out: String) -> void:
	var d: Dodge = main.dodge
	var c := Camera3D.new()
	c.fov = 40.0
	c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	main.add_child(c)
	var sheet := "--pictures" in OS.get_cmdline_user_args()
	for v: Array in [["slipl", ["left"], 2.5, Vector3(1, 0, 0)], ["slipr", ["right"], 2.5, Vector3(-1, 0, 0)], ["roll", ["forward"], 3.6, Vector3(0, 0, 1)], ["rollback", ["back"], 3.1, Vector3(0, 0, -1)], ["rollback", [], 3.1, Vector3(0, 0, -1)], ["dive", ["forward", "run"], 5.0, Vector3(0, 0, 1)]]:
		place(39.5, 30.0, 0.0)
		await secs(0.5)
		for k: String in v[1]:
			await press(Keys.now[k])
		if "run" in v[1]:
			await secs(0.3)
		var from: Vector3 = main.me.position
		await press(Keys.now.dodge)
		await get_tree().physics_frame
		await get_tree().physics_frame
		var got := d.on
		var low := 9.0
		var deep := 0.0
		if sheet:
			main.ui.visible = false
			c.make_current()
		var n := 0
		while d.on != "":
			var h := seen("head").origin
			low = minf(low, h.y)
			for q: String in ["head", "pelvis", "foot_l", "foot_r", "hand_l", "hand_r", "spine_03"]:
				deep = minf(deep, seen(q).origin.y)
			if sheet and v[1] != []:
				var at: Vector3 = main.me.get_global_transform_interpolated().origin
				c.position = at + (Vector3(4.6, 1.5, 0) if not got.begins_with("slip") else Vector3(0.6, 1.6, 4.6))
				c.look_at(at + Vector3(0, 0.9, 0))
				await snap("%s/dodge_%s%d.png" % [out, got, n])
				n += 1
			await get_tree().process_frame
		await press(Keys.now.dodge, false)
		for k: String in v[1]:
			await press(Keys.now[k], false)
		var moved: Vector3 = main.me.position - from
		check("%s %s: he goes his way" % [v[0], v[1]], got == v[0] and absf(moved.dot(v[3]) - v[2]) < 0.7 and absf(moved.cross(v[3]).length()) < 0.4, "%s, %.2f m, aside %.2f" % [got, moved.dot(v[3]), moved.cross(v[3]).length()])
		if not got.begins_with("slip"):
			check("%s: he goes over his head, and not into the ground" % got, low < 0.75 and deep > -0.05, "head down to %.2f, lowest bone %.2f" % [low, deep])
		await secs(0.4)
		check("and he stands again", main._act == "" and main.anim.current_animation == "idle", main.anim.current_animation)
	if sheet:
		main.ui.visible = true
		main.cam.make_current()
	# three in a row, never four
	place(39.5, 24.0, 0.0)
	await secs(0.9)
	var most := 0
	var start: Vector3 = main.me.position
	var t := 0.0
	await press(Keys.now.forward)
	d.press(Vector2(0, 1), false)
	while d.on != "" and t < 4.0:
		await get_tree().physics_frame
		t += 1.0 / 60.0
		most = maxi(most, d.count)
		d.press(Vector2(0, 1), false)
	await press(Keys.now.forward, false)
	check("three rolls run into one another, and no fourth", most == 3 and t > 1.3 and t < 2.1, "%d in %.2f s, %.1f m" % [most, t, main.me.position.distance_to(start)])
	d.press(Vector2(0, 1), false)
	check("then he must catch his breath", d.on == "", "%.2f s" % d.tired)
	await secs(0.8)
	d.press(Vector2(1, 0), false)
	check("and can again", d.on == "slipr", d.on)
	await secs(0.7)
	# no blow reaches him meanwhile
	var hp: float = Net.hp
	d.press(Vector2(0, -1), false)
	await secs(0.3)
	check("no blow reaches him in the middle of it", not d.struck(20, Vector3.ZERO) and Net.hp == hp and d.wind == 0.0)
	await secs(0.6)
	check("but it does when he stands", d.struck(20, Vector3.ZERO) and Net.hp < hp, "%.0f of %.0f" % [Net.hp, hp])
	# the borrowed wind
	var q: Actor = main.world.actors[228]
	place(28.5, 24.3, PI)
	await secs(0.5)
	d.press(Vector2(0, -1), false)
	await secs(0.1)
	check("away at the last moment: the wind is his", not d.struck(20, Vector3.ZERO) and d.wind > 3.0)
	if sheet:
		await secs(0.15)
		await snap("%s/dodge_wind.png" % out)
	await secs(0.7)
	place(28.5, 24.3, PI)
	q.info.hp = q.info.max_hp
	main.strike()
	await secs(0.25)
	if sheet:
		await snap("%s/dodge_blow.png" % out)
	await secs(0.5)
	var strong: int = int(q.info.max_hp) - int(q.info.hp)
	check("his next blow lets it loose, once", strong > 0 and d.wind == 0.0, str(strong))
	# a blow broken off by a slip does not land
	await secs(1.5)
	place(28.5, 24.3, PI)
	q.info.hp = q.info.max_hp
	main.strike()
	await secs(0.06)
	d.press(Vector2(0, -1), false)
	check("he may break off a blow", d.on == "rollback", d.on)
	await secs(0.9)
	check("and then it does not land", q.info.hp == q.info.max_hp)
	# up from a roll with a sweep
	place(28.5, 27.9, PI)
	await secs(0.4)
	d.press(Vector2(0, 1), false)
	d.after = true
	await secs(1.4)
	check("he comes up striking all round", q.info.hp < q.info.max_hp, "%d, z %.1f" % [q.info.hp, main.me.position.z])
	# the dummy answers
	for slips in [false, true]:
		await secs(2.6)
		place(28.5, 24.3, PI)
		await secs(0.2)
		q.info.hp = q.info.max_hp
		Net.hp = float(Net.session.stats.max_hp)
		var was := [d.wounds, d.escaped]
		main.strike()
		t = 0.0
		while d.wounds == was[0] and d.escaped == was[1] and t < 3.0:
			await get_tree().physics_frame
			t += 1.0 / 60.0
			if slips and t > 1.40 and d.on == "" and d.tired <= 0.0:
				d.press(Vector2(1, 0), false)
			if sheet and not slips and is_equal_approx(t, 84.0 / 60.0):
				await snap("%s/dodge_dummy.png" % out)
		check("the dummy's answer %s" % ("misses him when he slips away" if slips else "hurts him when he stays"), (d.escaped > was[1]) if slips else (d.wounds > was[0]), "after %.2f s, wind %.1f" % [t, d.wind])
	await secs(1.0)
	check("and it stands straight again", q.node.basis.is_equal_approx(Basis()), str(q.node.basis))


func bone(n: String) -> Vector3:
	return seen(n).origin


## Where a bone really was when it was last drawn. The skeleton gives back the pose before the wind moved
## the cloth, so this is read at the moment the wind is done with it.
var moved := {}


func seen(n: String) -> Transform3D:
	var s: Skeleton3D = main.hero.skel
	if moved.is_empty():
		main.hero.springs.modification_processed.connect(func() -> void:
			for i in s.get_bone_count():
				moved[s.get_bone_name(i)] = s.get_bone_global_pose(i))
	return s.global_transform * (moved[n] if n in moved else s.get_bone_global_pose(s.find_bone(n)))


var nearest := ""             ## which joint of the cape that was


func cape_gap() -> float:
	var t := seen("pole")
	var up := t.basis.y.normalized()
	var best := 9.0
	for c in 6:
		for j in 7:
			var p := bone("cape%d_%d" % [c, j])
			var q := Geometry3D.get_closest_point_to_segment(p, t.origin - up * 1.1, t.origin + up * 1.55)
			if p.distance_to(q) < best:
				best = p.distance_to(q)
				nearest = "strip %d joint %d, staff %.2f, his own %s" % [c, j, (q - t.origin).dot(up), main.hero.global_basis.orthonormalized().inverse() * (p - main.hero.global_position)]
	return best


## Positive when the cape trails behind him, negative when it flies ahead.
func cape_behind() -> float:
	var d := (bone("cape2_6") + bone("cape5_6") - bone("cape2_1") - bone("cape5_1")) / 2.0
	return -d.dot(main.hero.global_basis.z.normalized())


func cape_rise() -> float:
	var d := bone("cape2_6") - bone("cape2_1")
	return rad_to_deg(Vector3.DOWN.angle_to(d))
