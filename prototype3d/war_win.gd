class_name WarWin
extends CanvasLayer
## The end of a match for the one who is left: time slows, the great bell rings for him, the eye goes round him, and he gets his gift.
## war_ring.gd starts it.

var war: Node3D
var gift := {}
var ready_ := false                ## the button is there
var _cam := Camera3D.new()
var _t := 0.0
var _far := 3.9
var _about := Vector3.ZERO
var _dust: GPUParticles3D
var _lamp := OmniLight3D.new()
var _all := Control.new()
var _bell := AudioStreamPlayer.new()
var _gold: Label


func start(w: Node3D, facts: Array) -> void:
	war = w
	war.add_child(self)
	layer = 20
	gift = Prize.give()
	war.hud.visible = false
	war.ui.visible = false
	war.drops.visible = false
	war.drops.hush()
	_bell.stream = load("res://assets/war/toll.wav")
	_bell.bus = "Effects"
	add_child(_bell)
	_bell.play()
	# the match is over: he is shown in the best there is, whatever he found
	Net.own.gear.merge({"helmet": "helmet_monkey_2", "armor": "armor_monkey_2", "boots": "boots_monkey_2"}, true)
	war.hero.show_wear()
	war.hero.drape()
	if war.hero.cape_cloth:
		create_tween().tween_method(func(x: float) -> void: war.hero.cape_cloth.set_shader_parameter("fresh", x), 2.5, 0.0, 5.0)
	_about = war.me.position
	_light()
	_cam.fov = 40.0
	_cam.far = 900.0
	war.add_child(_cam)
	_eye(0.0)
	_cam.make_current()
	_lift()
	var usual := Engine.time_scale
	Engine.time_scale = usual * 0.35
	await get_tree().create_timer(0.9, true, false, true).timeout
	Engine.time_scale = usual
	_page(facts)


## He holds his weapon up for a while, if his feet are on the ground.
func _lift() -> void:
	if war.swims or not war.climb.on.is_empty():
		return
	war._play("raise", 0.5)
	await get_tree().create_timer(Blows.lands(war.hero.style(), "raise") + 0.1).timeout
	war.anim.speed_scale = 0.03
	await get_tree().create_timer(0.9).timeout
	war.anim.speed_scale = 1.0


func _light() -> void:
	_lamp.light_color = Color(1.0, 0.72, 0.36)
	_lamp.light_energy = 2.2
	_lamp.omni_range = 7.0
	_lamp.position = _about + Vector3(0, 2.6, 0) + Vector3(sin(war.face), 0, cos(war.face)) * 2.0
	war.add_child(_lamp)
	_dust = GPUParticles3D.new()                  # sparks of gold that rise about him
	_dust.amount = 90
	_dust.lifetime = 3.6
	_dust.preprocess = 1.0
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = 2.6
	p.emission_ring_inner_radius = 0.7
	p.emission_ring_height = 0.1
	p.direction = Vector3.UP
	p.spread = 12.0
	p.initial_velocity_min = 0.5
	p.initial_velocity_max = 1.3
	p.gravity = Vector3(0, 0.12, 0)
	p.turbulence_enabled = true
	p.turbulence_noise_strength = 0.6
	p.scale_min = 0.5
	p.scale_max = 1.4
	var fade := Gradient.new()
	fade.colors = [Color(1, 0.75, 0.3, 0), Color(1, 0.78, 0.36, 1), Color(1, 0.6, 0.2, 0)]
	fade.offsets = [0.0, 0.2, 1.0]
	var g := GradientTexture1D.new()
	g.gradient = fade
	p.color_ramp = g
	_dust.process_material = p
	var q := QuadMesh.new()
	q.size = Vector2(0.035, 0.035)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(2.0, 1.6, 1.1)
	var r := GradientTexture2D.new()
	r.fill = GradientTexture2D.FILL_RADIAL
	r.fill_from = Vector2(0.5, 0.5)
	r.fill_to = Vector2(0.5, 0.0)
	r.gradient = Gradient.new()
	r.gradient.colors = [Color.WHITE, Color(1, 1, 1, 0)]
	m.albedo_texture = r
	q.material = m
	_dust.draw_pass_1 = q
	_dust.position = _about
	war.add_child(_dust)


func _process(dt: float) -> void:
	_t += dt / maxf(Engine.time_scale, 0.01)
	_eye(_t)


## From before him, slowly round to his back, where the cape is, and on. Walls and trees do not come between.
func _eye(t: float) -> void:
	var turn: float = war.face - 0.5 + t * 0.16 + 2.2 * smoothstep(3.5, 9.0, t)
	var at: Vector3 = war.me.position + Vector3(0, 1.15, 0)
	var want := lerpf(3.9, 4.1, smoothstep(0.0, 3.0, t))
	var way := Vector3(sin(turn), lerpf(-0.12, 0.22, smoothstep(0.0, 4.0, t)), cos(turn)).normalized()
	var ray := PhysicsRayQueryParameters3D.create(at, at + way * (want + 0.3), 1, [war.me.get_rid()])
	var hit := war.get_world_3d().direct_space_state.intersect_ray(ray)
	var free := maxf(1.3, at.distance_to(hit.position) - 0.3) if hit else want
	_far = minf(free, move_toward(_far, want, 0.03))
	var eye := at + way * _far
	eye.y = maxf(eye.y, maxf(war.floor_at(eye.x, eye.z), war.wet_at(eye.x, eye.z)) + 0.3)
	_cam.global_position = eye
	_cam.look_at(at + Vector3(0, 0.45 * (1.0 - smoothstep(1.5, 3.5, t)), 0))
	_cam.h_offset = -0.28 * _far * smoothstep(1.0, 2.6, t)        # he stands on the right, the words on the left


func _page(facts: Array) -> void:
	_all.theme = UiSkin.build()
	_all.set_anchors_preset(Control.PRESET_FULL_RECT)
	_all.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_all)
	var dim := TextureRect.new()                  # dark on the left, for the words
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = [Color(0.03, 0.02, 0.03, 0.86), Color(0.03, 0.02, 0.03, 0.62), Color(0.03, 0.02, 0.03, 0.0)]
	g.gradient.offsets = [0.0, 0.34, 0.62]
	dim.texture = g
	dim.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_all.add_child(dim)
	var c := VBoxContainer.new()
	c.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	c.offset_left = 64
	c.offset_right = 470
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_theme_constant_override("separation", 10)
	_all.add_child(c)
	var rows: Array[Control] = []
	var add := func(n: Control) -> void:
		c.add_child(n)
		rows.append(n)
	add.call(UiSkin.label("Victory", 46, UiSkin.GOLD))
	add.call(UiSkin.label("You are the last one standing in %s" % war.map.name, 14))
	add.call(_rule())
	for f: Array in facts:
		var line := HBoxContainer.new()
		var l := UiSkin.label(f[0], 12, Color("cbb98f"))
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(l)
		line.add_child(UiSkin.label(f[1], 12, Color.WHITE))
		add.call(line)
	add.call(_rule())
	add.call(UiSkin.label("Your gift", 13, UiSkin.GOLD))
	_gold = UiSkin.label("0 gold", 15, Color.WHITE)
	add.call(_card("res://assets/ui/items/gold.png", _gold, "For the shops of the city"))
	if gift.cape:
		add.call(_card("res://assets/ui/items/%s.png" % Prize.ITEM, UiSkin.label(Prize.NAME, 15, Color("9fc0ff")), "A look only. It is on your back now"))
	var gap := Control.new()
	gap.custom_minimum_size.y = 6
	add.call(gap)
	var b := UiSkin.button("Return to the city", func() -> void: Trip.go("city"))
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.custom_minimum_size = Vector2(220, 40)
	add.call(b)
	for n in rows:
		n.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_interval(0.4)
	for n in rows:
		tw.tween_property(n, "modulate:a", 1.0, 0.5 if n == rows[0] else 0.16)
		if n == rows[0]:
			tw.tween_callback(func() -> void: Sound.play("level_up"))
	tw.tween_callback(func() -> void:
		ready_ = true
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE)
	tw.tween_method(func(x: float) -> void: _gold.text = "%d gold" % roundi(x), 0.0, float(gift.gold), 0.9)
	tw.tween_callback(func() -> void: Sound.any("coin"))
	war.set("free", true)


func _rule() -> Control:
	var r := ColorRect.new()
	r.color = Color(UiSkin.GOLD, 0.35)
	r.custom_minimum_size.y = 1
	return r


func _card(art: String, name_: Label, below: String) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiSkin.box(Color(0.09, 0.07, 0.06, 0.85), Color(UiSkin.GOLD, 0.5), 1, 6, 10))
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 14)
	p.add_child(line)
	line.add_child(UiSkin.picture(load(art), Vector2(54, 54)))
	var two := VBoxContainer.new()
	two.alignment = BoxContainer.ALIGNMENT_CENTER
	two.add_child(name_)
	two.add_child(UiSkin.label(below, 11, Color("cbb98f")))
	line.add_child(two)
	return p
