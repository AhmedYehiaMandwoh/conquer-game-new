extends RefCounted
## The blows and the level 3 fire: check.gd --strikes. Without a screen it only tests; with one it also takes pictures st_*.png.
const CLIPS := ["attack1", "attack2", "attack3", "jab", "sweep", "slam"]


func run(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var hero: Hero = main.hero
	var fire: Blaze = hero.find_children("*", "Blaze", true, false)[0]
	var tree := c.get_tree()
	var own: bool = Blows.FILE.has(hero.kind)
	for clip: String in CLIPS:
		var a := hero.anim.get_animation(clip)
		c.check("%s lands inside its clip" % clip, Blows.lands(hero.style(), clip) < a.length - 0.1, "%.2f of %.2f s" % [Blows.lands(hero.style(), clip), a.length])
		c.check("%s moves the bones of %s" % [clip, hero.kind], range(a.get_track_count()).all(func(i: int) -> bool: return hero.skel.find_bone(a.track_get_path(i).get_subname(0)) >= 0 and hero.anim.get_node(hero.anim.root_node).get_node_or_null(NodePath(a.track_get_path(i).get_concatenated_names())) == hero.skel), "%d tracks" % a.get_track_count())
	var gear: Dictionary = Net.own.gear.duplicate()
	c.place(37.0, 30.0, 0.0)
	for v: Array in [["pole_1", false], ["pole_2", false], ["pole_3", true]]:
		Net.own.gear.weapon = v[0]
		await tree.create_timer(0.7).timeout
		c.check("%s: fire %s" % [v[0], "on" if v[1] else "off"], fire.visible == v[1] and (fire.burn == 1.0) == v[1], "")
	# the picture's blow is as fast as the clip says: where the weapon's end is, and how fast, when it lands
	var bone := hero.skel.find_bone("pole")
	for clip: String in CLIPS:
		c.place(37.0, 30.0, 0.0)
		await tree.create_timer(0.5).timeout
		var was := Vector3.INF
		var top := 0.0
		var when := 0.0
		var trail := 0
		var land := Blows.lands(hero.style(), clip)
		main._play(clip, 0.5)
		while main._act == clip:
			await hero.skel.skeleton_updated
			var at: float = hero.anim.current_animation_position
			var tip := hero.skel.get_bone_global_pose(bone) * Vector3(0, float(hero.reach.ends.pole[1]), 0) * 1.12
			if was != Vector3.INF and at > when and tip.distance_to(was) / maxf(c.get_process_delta_time(), 0.001) > top and at <= land + 0.1:
				top = tip.distance_to(was) / maxf(c.get_process_delta_time(), 0.001)
				when = at
			was = tip
			for n in fire._ends:
				trail = maxi(trail, n.ribbon.mesh.get_surface_count())
			await tree.process_frame
		c.check("%s: a fast blow with a ribbon of fire" % clip, trail > 0 and top > 8.0, "%.0f m/s at %.2f s, lands at %.2f" % [top, when, land])
	if DisplayServer.get_name() != "headless":
		Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
		var cam := Camera3D.new()
		c.add_child(cam)
		cam.fov = 45.0
		cam.make_current()
		for clip: String in ["idle"] + CLIPS:
			var land := Blows.lands(hero.style(), clip)
			for i in 3:
				c.place(37.0, 30.0, 0.0)
				cam.position = main.me.position + [Vector3(4.6, 1.7, 3.4), Vector3(4.6, 1.7, 3.4), Vector3(0.6, 2.3, -5.2)][i] if clip == "idle" else main.me.position + Vector3(4.9, 1.9, 2.9)
				cam.look_at(main.me.position + Vector3(0, 1.15, 0.5))
				await tree.create_timer(0.9).timeout
				if clip != "idle":
					main._play(clip, 0.5)
					await tree.create_timer([land * 0.6, land - 0.02, land + 0.07][i] - 0.012).timeout
				Engine.time_scale = 0.02
				await c.snap("%s/st_%s%d.png" % [out, clip, i])
				Engine.time_scale = 1.0
				await tree.create_timer(0.5).timeout
		main.cam.make_current()
	Net.own.gear = gear
