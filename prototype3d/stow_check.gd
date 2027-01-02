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
	await tree.create_timer(Blows.lands(hero.style(), "attack1")).timeout
	c.check("a blow draws it in time", st.w == 0.0 and not st.away, "%.2f" % st.w)
	await tree.create_timer(1.0).timeout
	await cloth(c)
	if not see:
		return
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	var cam := Camera3D.new()
	c.add_child(cam)
	cam.fov = 40.0
	cam.make_current()
	for v: Array in [["move0", 0.12, 0], ["move1", 0.27, 0], ["move2", 0.42, 0], ["stand_b", 1.3, 1], ["stand_f", 1.3, 2], ["walk", 1.2, 1], ["run0", 1.2, 1], ["run1", 1.35, 2], ["crouch", 1.3, 1], ["crouch_hand", 1.3, 1]]:
		st.away = false
		await tree.create_timer(0.8).timeout
		c.place(37.0, 30.0, 0.0)
		if String(v[0]).begins_with("run") or v[0] == "walk":
			c.place(24.0, 35.5, 1.57)
			main.steer = Vector3(1, 0, 0)
			main.fast = v[0] != "walk"
		if String(v[0]).begins_with("crouch"):
			main.set_stance(1)
		st.away = v[0] != "crouch_hand"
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


## The cape and the weapon on his back: in no picture may the cloth pass through it, standing, walking, running, turning or leaping.
func cloth(c: Node) -> void:
	var main: Node3D = c.main
	var s: Skeleton3D = main.hero.skel
	main.hero.stow.away = true
	for v: Array in [["standing", 0.0, false, 0.0], ["walking", 1.0, false, 0.0], ["running", 1.0, true, 0.0], ["running in turns", 1.0, true, 3.0], ["leaping", 1.0, true, 0.0]]:
		c.place(24.0, 35.5, 1.57)
		main.fast = v[2]
		var t := 0.0
		var n := 0
		var bad := 0
		var deep := 0.0
		var flown := 0.0
		var shake := 0.0
		var old := []
		while t < 2.4:
			var way := 1.57 + sin(t * float(v[3])) * 1.2 if v[3] else 1.57
			main.steer = Vector3(sin(way), 0, cos(way)) * float(v[1])
			if v[0] == "leaping" and main.me.is_on_floor():
				main.me.velocity.y = 6.0
			await s.skeleton_updated
			t += c.get_process_delta_time()
			if t > 0.8:
				n += 1
				var k := through(s, main.hero)
				bad += 1 if k > 0.0 else 0
				deep = maxf(deep, k)
				var tip := s.get_bone_global_pose(s.find_bone("cape3_6")).origin
				flown = maxf(flown, -tip.z)
				old.append(tip)
				if old.size() > 2:                        # a cloth held between two things must not tremble
					shake = maxf(shake, (old[-1] - 2.0 * old[-2] + old[-3]).length())
			await c.get_tree().process_frame
		c.check("the cape stays off the weapon: %s" % v[0], bad == 0, "%d of %d pictures, %.2f m at most; the hem %.2f m behind him, trembles %.3f" % [bad, n, deep, flown, shake])
	main.steer = Vector3.ZERO
	main.fast = false
	main.hero.stow.away = false
	await c.get_tree().create_timer(0.8).timeout


## How much of a weapon sticks out of the far side of the cape, 0 when it does not pass through.
func through(s: Skeleton3D, hero: Hero) -> float:
	var net := []
	for strip: int in [5, 4, 3, 0, 1, 2]:                # from his right to his left
		var line := []
		for j in 7:
			line.append(s.get_bone_global_pose(s.find_bone("cape%d_%d" % [strip, j])).origin)
		net.append(line)
	for side: Array in [[0, 1], [-1, -2]]:               # the cloth is wider than its bones
		var edge := []
		for j in 7:
			edge.append(net[side[0]][j] + (net[side[0]][j] - net[side[1]][j]) * 0.4)
		if side[0] == 0:
			net.push_front(edge)
		else:
			net.push_back(edge)
	var most := 0.0
	for n: String in hero.reach.ends:
		var at := s.get_bone_global_pose(s.find_bone(n))
		var a := at * Vector3(0, hero.reach.ends[n][0], 0)
		var b := at * Vector3(0, hero.reach.ends[n][1], 0)
		for i in net.size() - 1:
			for j in 6:
				for q: Array in [[net[i][j], net[i + 1][j], net[i][j + 1]], [net[i + 1][j], net[i + 1][j + 1], net[i][j + 1]]]:
					var hit: Variant = Geometry3D.segment_intersects_triangle(a, b, q[0], q[1], q[2])
					if hit != null:
						most = maxf(most, minf((hit as Vector3).distance_to(a), (hit as Vector3).distance_to(b)))
	return most
