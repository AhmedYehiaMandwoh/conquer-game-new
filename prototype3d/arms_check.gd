extends RefCounted
## A sword in his fist: check.gd --arms. With a screen it also takes pictures ar_*.png.


func run(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var tree := c.get_tree()
	var hero: Hero = main.hero
	var s := hero.skel
	var gear: Dictionary = Net.own.gear.duplicate()
	for k: String in WarLoot.SWORDS:
		Net.game.catalog.items[k] = WarLoot.SWORDS[k].duplicate()
	c.place(37.0, 30.0, 0.0)
	await tree.create_timer(0.4).timeout
	c.check("with a staff he is as he was", hero.arm == "" and hero.parts.staff.visible and hero.reach.ends.pole[1] > 1.3)
	for item: String in ["sword_2", "sword_3"]:
		Net.own.gear.weapon = item
		await tree.create_timer(0.4).timeout
		c.check("%s is in his hand, the staff is not" % item, hero.arm == "sword" and hero.parts.sword.visible and not hero.parts.staff.visible and hero.reach.ends.pole[1] < 1.1)
		c.check("%s burns only when it is strong" % item, hero.fire.visible == (item == "sword_3"))
	# the leap: his legs are drawn up at the top, and his speed leads the way through it
	var knee := 0.0
	var went := [9.0, 0.0]
	main.hop = true
	await tree.create_timer(0.1).timeout
	for i in 120:
		await s.skeleton_updated
		if main.anim.current_animation == "jump":
			var at := func(n: String) -> Vector3: return s.get_bone_global_pose(s.find_bone(n)).origin
			knee = maxf(knee, rad_to_deg((at.call("calf_l") - at.call("thigh_l")).angle_to(at.call("foot_l") - at.call("calf_l"))))
			went = [minf(went[0], main.anim.current_animation_position), maxf(went[1], main.anim.current_animation_position)]
		elif knee > 0.0:
			break
	c.check("he draws his legs up in the air and reaches for the ground", knee > 80.0 and went[0] < 0.25 and went[1] > 0.8, "knee %d, from %.2f to %.2f" % [roundi(knee), went[0], went[1]])
	var pole := s.find_bone("pole")
	var fist := s.find_bone("middle_01_r")
	for clip: String in ["attack1", "attack2", "attack3", "jab", "sweep", "slam", "raise"]:
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(0.5).timeout
		var land := Blows.lands(hero.style(), clip)
		main._play(clip, 0.5)
		var loose := 0.0
		var top := 0.0
		var low := 9.0
		var was := Vector3.ZERO
		while main._act == clip:
			await s.skeleton_updated
			var p := s.global_transform * s.get_bone_global_pose(pole)
			var tip := p * Vector3(0, hero.reach.ends.pole[1], 0)
			loose = maxf(loose, (s.global_transform * s.get_bone_global_pose(fist)).origin.distance_to(p.origin))
			if was != Vector3.ZERO:
				top = maxf(top, tip.distance_to(was) / maxf(c.get_process_delta_time(), 0.005))
			was = tip
			low = minf(low, tip.y)
			await tree.process_frame
		c.check("%s: the sword stays in the fist and out of the ground" % clip, loose < 0.10 and low > -0.05 and land < hero.anim.get_animation(clip).length - 0.1, "%.2f m from the knuckles, tip %.0f m/s, lowest %.2f m" % [loose, top, low])
	for q: Array in [[0, "idle"], [1, "crouch"]]:
		main.set_stance(q[0])
		await tree.create_timer(0.8).timeout
		c.check("%s with the sword" % q[1], hero.anim.current_animation == q[1])
	main.set_stance(0)
	await tree.create_timer(0.8).timeout
	hero.stow.toggle()
	await tree.create_timer(0.9).timeout
	await s.skeleton_updated
	var chest := (s.global_transform * s.get_bone_global_pose(s.find_bone("spine_03"))).origin
	var p := s.global_transform * s.get_bone_global_pose(pole)
	c.check("on his back the point is down", hero.stow.w == 1.0 and p.origin.y > chest.y and (p * Vector3(0, 0.9, 0)).y < chest.y - 0.3, "hilt %.2f, point %.2f" % [p.origin.y, (p * Vector3(0, 0.9, 0)).y])
	await load("res://stow_check.gd").new().cloth(c)
	main.strike()
	await tree.create_timer(0.35).timeout
	c.check("a blow draws it", hero.stow.w == 0.0)
	await tree.create_timer(1.0).timeout
	var broken := 0
	for name: String in ["staff_jab", "sweeping_staff", "pillar_slam", "heaven_pillar", "reaping_arc", "clone_call"]:
		main.perform(name, Net.game.catalog.skills[name])
		await tree.create_timer(0.3).timeout
		c.check("%s has a move for the sword" % name, main._act != "", main._act)
		while main._act != "":
			broken = maxi(broken, main.get_children().filter(func(n: Node) -> bool: return n is Quake).size())
			await tree.process_frame
		await tree.create_timer(0.5).timeout
	c.check("the great ones break the ground", broken > 0)
	c.check("and the sword is its own size again", absf(s.get_bone_global_pose(pole).basis.y.length() - 1.0) < 0.03)
	if DisplayServer.get_name() != "headless":
		await _pictures(c, out)
	Net.own.gear = gear
	await tree.create_timer(0.4).timeout
	c.check("the staff comes back", hero.arm == "" and hero.parts.staff.visible and not hero.parts.sword.visible and hero.anim.has_animation("pillar"))


## The won cape over his plain clothes, and over his best.
func _prize(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var tree := c.get_tree()
	var own: Dictionary = Net.own.duplicate(true)
	Prize.give()
	var cam := Camera3D.new()
	c.add_child(cam)
	cam.fov = 40.0
	for i in 6:
		if i == 3:
			Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
		else:
			if i < 3:
				Net.own.gear = {"weapon": "pole_1"}
		main.hero.drape()
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(0.9).timeout
		cam.position = main.me.position + [Vector3(1.6, 1.7, -2.9), Vector3(-1.8, 1.6, 2.8), Vector3(0.5, 2.0, -1.5)][i % 3]
		cam.look_at(main.me.position + Vector3(0, 1.45 if i % 3 == 2 else 1.1, 0))
		cam.make_current()
		await c.snap("%s/ar_prize%d.png" % [out, i])
	main.cam.make_current()
	cam.queue_free()
	Net.own = own
	main.hero.drape()


func _pictures(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var tree := c.get_tree()
	await _prize(c, out)
	if "--prize" in OS.get_cmdline_user_args():
		return
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	var cam := Camera3D.new()
	c.add_child(cam)
	cam.fov = 42.0
	for item: String in ["sword_2", "sword_3"]:
		Net.own.gear.weapon = item
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(1.0).timeout
		var hold: Node3D = main.hero.parts.sword
		for i in 3:
			var at := hold.global_transform * Vector3(0, [0.35, 0.0, 0.75][i], 0)
			cam.position = [main.me.position + Vector3(-1.9, 1.5, 2.9), at + Vector3(-0.55, 0.25, 0.35), at + Vector3(-0.7, 0.3, 0.3)][i]
			cam.look_at(main.me.position + Vector3(-0.1, 1.05, 0.2) if i == 0 else at)
			cam.make_current()
			await c.snap("%s/ar_%s_%d.png" % [out, item, i])
	cam.fov = 45.0
	for clip: String in ["walk", "run", "back", "attack1", "attack2", "attack3", "jab", "sweep", "slam"]:
		for i in 4:
			c.place(37.0, 28.0, 0.0)
			main.steer = Vector3.ZERO
			main.fast = clip == "run"
			await tree.create_timer(0.7).timeout
			if clip in ["walk", "run"]:
				main.steer = Vector3(0, 0, 1)
				await tree.create_timer(0.8 + i * 0.17).timeout
			elif clip == "back":
				main.hero.stow.toggle()
				await tree.create_timer([0.2, 0.3, 0.9, 0.9][i]).timeout
			else:
				var land := Blows.lands("sword", clip)
				main._play(clip, 0.5)
				while main._act != "" and main.anim.current_animation_position < land * [0.55, 0.85, 1.0, 1.0][i] + [0.0, 0.0, 0.02, 0.09][i]:
					await tree.process_frame
			cam.position = main.me.position + (Vector3(-2.0, 1.8, -3.0) if clip == "back" and i != 3 else Vector3(-3.3, 1.7, 3.3))
			cam.look_at(main.me.position + Vector3(0, 1.15, 0.3))
			cam.make_current()
			Engine.time_scale = 0.02
			await c.snap("%s/ar_%s%d.png" % [out, clip, i])
			Engine.time_scale = 1.0
			main.steer = Vector3.ZERO
			if clip == "back":
				main.hero.stow.toggle()
			await tree.create_timer(0.6).timeout
	main.cam.make_current()
	cam.queue_free()
