extends RefCounted
## The great blows, the crawl and the air: check.gd --feats. With a screen it also takes pictures ft_*.png.
const NAMES := ["staff_jab", "pillar_slam", "sweeping_staff", "heaven_pillar", "staff_grow"]


func run(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var hero: Hero = main.hero
	var s := hero.skel
	var tree := c.get_tree()
	var skills: Dictionary = Net.game.catalog.skills
	var pole := s.find_bone("pole")
	for name: String in ([] if hero.style() != "sword" else NAMES):      # with a sword, or two, he has other moves for the same places
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(0.4).timeout
		var broke := 0
		var t0 := Time.get_ticks_msec()
		main.perform(name, skills[name])
		await tree.process_frame
		var went: String = main._act
		while main._act != "" and Time.get_ticks_msec() - t0 < 5000:
			broke = maxi(broke, main.get_children().filter(func(q: Node) -> bool: return q is Quake).size())
			await tree.process_frame
		c.check("%s: a blow of the sword, to its end" % name, went != "" and main._act == "" and main.me.is_on_floor(), went)
		if went == "slam":
			c.check("%s breaks the ground" % name, broke > 0, "%d" % broke)
		await tree.create_timer(0.3).timeout
	for name: String in ([] if hero.style() == "sword" else NAMES):
		c.check("%s is drawn" % name, Feats.knows(hero, name), "")
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(0.4).timeout
		var clip: String = Feats.CLIP[name]
		var high := 0.0
		var long := 0.0
		var broken := 0
		var gone := 0.0
		main.perform(name, skills[name])
		while main._act == clip:
			await s.skeleton_updated
			high = maxf(high, s.get_bone_global_pose(s.find_bone("pelvis")).origin.y * 1.12)
			long = maxf(long, s.get_bone_global_pose(pole).basis.y.length())
			var crown: Vector3 = s.global_transform * s.get_bone_global_pose(s.find_bone("head")).origin + Vector3(0, 0.3, 0)
			if main._act != "" and not main.cam.is_position_in_frustum(crown):
				gone += c.get_process_delta_time()
			broken = maxi(broken, main.get_children().filter(func(q: Node) -> bool: return q is Quake).size())
			await tree.process_frame
		c.check("%s runs to its end" % name, main._act == "" and main.me.is_on_floor(), "hips to %.1f m, staff x%.1f, ground broken %d" % [high, long, broken])
		c.check("%s: he stays before the player's eye" % name, gone < 0.15, "out of the picture for %.2f s" % gone)
		if name == "pillar_slam":
			c.check("he stands high on the staff and the ground breaks", high > 4.5 and broken == 1, "")
		if name == "heaven_pillar":
			c.check("the staff grows to its height", long > 3.0 and broken == 3, "")
		await tree.create_timer(0.3).timeout
		if name != "staff_grow":
			c.check("%s: the staff is itself again" % name, absf(s.get_bone_global_pose(pole).basis.y.length() - 1.0) < 0.03, "%.2f" % s.get_bone_global_pose(pole).basis.y.length())
	# the crawl: what lies on the ground stays there
	c.place(24.0, 35.5, 1.57)
	main.set_stance(2)
	main.steer = Vector3(1, 0, 0)
	await tree.create_timer(1.5).timeout
	c.check("he crawls", hero.anim.current_animation == "crawl", "")
	var still := {"foot_l": 0.0, "foot_r": 0.0, "hand_l": 0.0, "hand_r": 0.0}
	var all := 0.0
	var was := {}
	var t := 0.0
	while t < 2.4:
		await s.skeleton_updated
		var dt := c.get_process_delta_time()
		t += dt
		all += dt
		for n: String in still:
			var p := s.get_global_transform_interpolated() * s.get_bone_global_pose(s.find_bone(n)).origin
			if was.has(n) and Vector2(p.x - was[n].x, p.z - was[n].z).length() / dt < 0.3:
				still[n] += dt
			was[n] = p
		await tree.process_frame
	for n: String in still:
		c.check("%s holds the ground while he goes over it" % n, still[n] / all > 0.3 and still[n] / all < 0.8, "%d%% of the time" % roundi(100.0 * still[n] / all))
	main.steer = Vector3.ZERO
	main.set_stance(0)
	if DisplayServer.get_name() == "headless" or hero.style() == "sword":
		return
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	var cam := Camera3D.new()
	c.add_child(cam)
	cam.fov = 55.0
	for v: Array in [["pillar_slam", [0.30, 0.55, 0.82, 1.02, 1.29, 1.7]], ["heaven_pillar", [0.5, 0.9, 1.2, 1.46, 1.6, 2.1]], ["staff_jab", [0.13, 0.22, 0.30, 0.38, 0.50, 0.64]], ["sweeping_staff", [0.2, 0.35, 0.45, 0.6, 0.75, 0.9]], ["staff_grow", [0.1, 0.25, 0.40, 0.5, 0.7, 0.9]]]:
		for i in 6:
			c.place(37.0, 30.0, 0.0)
			Net.own.gear.weapon = "pole_3"
			await tree.create_timer(0.7).timeout
			main.perform(v[0], skills[v[0]])
			while main._act != "" and main.anim.current_animation_position < v[1][i]:
				await tree.process_frame
			var far := 9.5 if v[0] in ["pillar_slam", "heaven_pillar"] else 5.6
			cam.position = main.me.position + Vector3(0.82, 0.22, 0.52) * far + Vector3(0, 0.6, 0)
			cam.look_at(main.me.position + Vector3(0, 2.7 if far > 9.0 else 1.1, 0.8))
			cam.make_current()
			Engine.time_scale = 0.02
			await c.snap("%s/ft_%s%d.png" % [out, v[0], i])
			if v[0] in ["pillar_slam", "heaven_pillar"]:      # and as he who plays it sees it
				main.cam.make_current()
				await c.snap("%s/ft_play_%s%d.png" % [out, v[0], i])
			Engine.time_scale = 1.0
			await tree.create_timer(1.6).timeout
			hero.grow(1.0)
	cam.make_current()
	cam.fov = 40.0
	c.place(24.0, 35.5, 1.57)
	main.set_stance(2)
	main.steer = Vector3(1, 0, 0)
	await tree.create_timer(1.2).timeout
	for i in 6:
		await tree.create_timer(0.2).timeout
		cam.position = main.me.position + Vector3(0.9, 1.5, 3.4)
		cam.look_at(main.me.position + Vector3(0, 0.25, 0))
		Engine.time_scale = 0.02
		await c.snap("%s/ft_crawl%d.png" % [out, i])
		Engine.time_scale = 1.0
	main.steer = Vector3.ZERO
	main.set_stance(0)
	main.cam.make_current()
