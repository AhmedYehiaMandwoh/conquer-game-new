extends RefCounted
## The weapon on his back: check.gd --stow. With a screen it also takes pictures sw_*.png.


func run(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var hero: Hero = main.hero
	var s := hero.skel
	var st: Stow = hero.stow
	var tree := c.get_tree()
	var pole := s.find_bone("pole")
	var see := DisplayServer.get_name() != "headless"
	c.check("T is the key", Keys.find(KEY_T) == "stow", "")
	c.place(37.0, 30.0, 0.0)
	await tree.create_timer(0.5).timeout
	# away and back again, watched in every picture
	for turn in 2:
		await c.tap(KEY_T)
		c.check("the key turns it", st.away == (turn == 0), "")
		var was := Vector3.INF
		var far := 0.0
		var miss := 0.0
		var t := 0.0
		while t < 1.0:
			await s.skeleton_updated
			t += c.get_process_delta_time()
			var p := s.get_bone_global_pose(pole).origin
			if was != Vector3.INF:
				far = maxf(far, p.distance_to(was) / maxf(0.008, c.get_process_delta_time()))
			was = p
			if absf(st.w - 0.5) < 0.1:
				miss = maxf(miss, maxf(st.short[0], st.short[1]))
			await tree.process_frame
		c.check("it moves, it does not jump", far < 12.0, "%.1f m/s at most, hand short by %.2f m" % [far, miss])
		c.check("%s" % ["on his back" if turn == 0 else "in his hand"], st.w == (1.0 if turn == 0 else 0.0), "")
		await s.skeleton_updated
		var chest := s.get_bone_global_pose(s.find_bone("spine_03")).origin
		var hand := s.get_bone_global_pose(s.find_bone("hand_r")).origin
		var at := s.get_bone_global_pose(pole)
		c.check("the weapon is where it should be", at.origin.z < chest.z - 0.1 if turn == 0 else at.origin.distance_to(hand) < 0.25, "%.2f m behind the chest, %.2f from the hand" % [chest.z - at.origin.z, at.origin.distance_to(hand)])
	st.away = true
	await tree.create_timer(0.8).timeout
	main.strike()
	await tree.create_timer(Blows.lands(hero.kind, "attack1")).timeout
	c.check("a blow draws it in time", st.w == 0.0 and not st.away, "%.2f" % st.w)
	await tree.create_timer(1.0).timeout
	if not see:
		return
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	var cam := Camera3D.new()
	c.add_child(cam)
	cam.fov = 40.0
	cam.make_current()
	for v: Array in [["move0", 0.12, 0], ["move1", 0.27, 0], ["move2", 0.42, 0], ["stand_b", 1.3, 1], ["stand_f", 1.3, 2], ["walk", 1.2, 1], ["run0", 1.2, 1], ["run1", 1.35, 2], ["crouch", 1.3, 1]]:
		st.away = false
		await tree.create_timer(0.8).timeout
		c.place(37.0, 30.0, 0.0)
		if String(v[0]).begins_with("run") or v[0] == "walk":
			c.place(24.0, 35.5, 1.57)
			main.steer = Vector3(1, 0, 0)
			main.fast = v[0] != "walk"
		if v[0] == "crouch":
			main.set_stance(1)
		st.away = true
		await tree.create_timer(v[1]).timeout
		Engine.time_scale = 0.02
		var at: Vector3 = main.me.position
		var f := Vector3(sin(main.face), 0, cos(main.face))
		var r := Vector3(-f.z, 0, f.x)
		cam.position = at + [f * 2.2 + r * 3.6, f * -3.6 + r * 2.0, f * 3.4 + r * 2.4][v[2]] + Vector3(0, 1.7, 0)
		cam.look_at(at + Vector3(0, 1.1, 0))
		await c.snap("%s/sw_%s.png" % [out, v[0]])
		Engine.time_scale = 1.0
		main.steer = Vector3.ZERO
		main.fast = false
		main.set_stance(0)
	main.cam.make_current()
