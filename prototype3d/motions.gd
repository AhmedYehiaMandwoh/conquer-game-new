class_name Motions
extends RefCounted
## Every motion of every hero in eight steps, seen from the side, one strip each: main.gd --motions -> motion_HERO_NN_CLIP.png. For the eye only.

const STEPS := 8
const WIDE := 2.3


static func pictures(under: Node, out: String) -> void:
	for who: String in Hero.there():
		Hero.who = who
		var p := SubViewport.new()
		p.size = Vector2i(1840, 400)
		p.own_world_3d = true
		p.msaa_3d = Viewport.MSAA_4X
		p.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		under.add_child(p)
		var row: Array[Hero] = []
		for k in STEPS:
			var h := Hero.new()
			p.add_child(h)
			h.position.x = (k - (STEPS - 1) / 2.0) * WIDE
			h.rotation.y = 1.1
			row.append(h)
		var c := Camera3D.new()
		c.projection = Camera3D.PROJECTION_ORTHOGONAL
		c.size = 4.1
		p.add_child(c)
		c.look_at_from_position(Vector3(0, 3.2, 14), Vector3(0, 1.45, 0))
		var e := Environment.new()
		e.background_mode = Environment.BG_COLOR
		e.background_color = Color("59626e")
		e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		e.ambient_light_color = Color(0.8, 0.82, 0.9)
		e.ambient_light_energy = 0.6
		c.environment = e
		var l := DirectionalLight3D.new()
		l.rotation_degrees = Vector3(-40, 30, 0)
		l.light_energy = 1.2
		p.add_child(l)
		var f := MeshInstance3D.new()
		f.mesh = PlaneMesh.new()
		(f.mesh as PlaneMesh).size = Vector2(40, 12)
		var m := StandardMaterial3D.new()
		m.albedo_color = Color("6d6a62")
		f.material_override = m
		p.add_child(f)
		var label := Label.new()
		label.add_theme_font_size_override("font_size", 26)
		label.position = Vector2(8, 4)
		p.add_child(label)
		var n := 0
		for clip: String in row[0].anim.get_animation_list():
			var long := row[0].anim.get_animation(clip).length
			label.text = "%s  %s  %.2f s" % [who, clip, long]
			for k in STEPS:
				row[k].anim.stop()
				row[k].anim.play(clip, 0.0)           # nothing of the last one may stay in it
				row[k].anim.seek(long * k / STEPS if row[k].anim.get_animation(clip).loop_mode else long * 0.999 * k / (STEPS - 1), true)
				row[k].anim.pause()
			await under.get_tree().create_timer(0.3).timeout
			await RenderingServer.frame_post_draw
			p.get_texture().get_image().save_png("%s/motion_%s_%02d_%s.png" % [out, who, n, clip])
			n += 1
		p.queue_free()
	Hero.who = "monkey"
