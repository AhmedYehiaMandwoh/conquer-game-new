class_name WarDrop
extends Node3D
## The supply drops: a mark on the map and a pillar of light, a chest let down under a paper lantern, red smoke over it,
## and the strong things in it. war.gd owns one of these. Until the server decides a match, this clock and this place stand in
## for it: fall() is what it will call.

const TIMES := [120.0, 240.0]      ## seconds into the match when a drop begins to come down
const BEFORE := 20.0               ## so long before, its place is shown
const HIGH := 70.0                 ## from so high
const SINK := 3.2                  ## metres a second
const HOLD := 4.0                  ## seconds to open it
const RED := Color("ff4a38")

var war: Node3D
var clock := 0.0
var drops := []                    ## {at, state, node, lantern, light, smoke, box, left}; state: shown, falling, landed
var _due := TIMES.duplicate()
var _marks := []
var _note: Label
var _bar: TextureProgressBar
var _r := RandomNumberGenerator.new()


class Mark extends Control:
	## Lies over a map and draws the drops; on the small map one out of sight is held at the edge.
	var all: WarDrop
	var view: MapView
	func _process(_dt: float) -> void:
		if is_visible_in_tree() and not all.drops.is_empty():
			queue_redraw()
	func _draw() -> void:
		if view.world == null or view.world.me() == null:
			return
		for d: Dictionary in all.drops:
			var p := view.to_view(Vector2(d.at.x, d.at.z))
			var q := p.clamp(Vector2(11, 11), size - Vector2(11, 11))
			var t := fmod(Time.get_ticks_msec() * 0.0009, 1.0)
			if d.state != "landed":
				draw_arc(q, 6.0 + 12.0 * t, 0, TAU, 28, Color(RED, 1.0 - t), 2.5, true)
			var box := Rect2(q - Vector2(6, 4), Vector2(12, 9))
			draw_rect(box.grow(2), Color(0.03, 0.02, 0.03, 0.9))
			draw_rect(box, RED if not d.opened else Color("8a5a50"))
			draw_rect(Rect2(q - Vector2(6, 1), Vector2(12, 2)), Color("ffd97a"))
			if p != q:                                    # which way it lies
				var w := (p - q).normalized()
				draw_colored_polygon(PackedVector2Array([q + w * 11.0, q + w.orthogonal() * 5.0 + w * 5.0, q - w.orthogonal() * 5.0 + w * 5.0]), Color("ffd97a"))


func build() -> void:
	if OS.get_cmdline_user_args().is_empty():
		_r.randomize()
	else:
		_r.seed = 5
	for m: MapView in [war.hud._mini, war.hud.windows._map]:
		var o := Mark.new()
		o.all = self
		o.view = m
		o.set_anchors_preset(Control.PRESET_FULL_RECT)
		o.mouse_filter = Control.MOUSE_FILTER_IGNORE
		m.add_child(o)
		_marks.append(o)
	_note = UiSkin.label("", 17, Color("ffd9a0"))
	_note.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_note.offset_left = -500
	_note.offset_right = 500
	_note.offset_top = 150
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.add_theme_constant_override("outline_size", 8)
	_note.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	war.ui.add_child(_note)
	_bar = UiSkin.bar("gold", 10) if ResourceLoader.exists("res://assets/ui/skin/fill_gold.png") else UiSkin.bar("xp", 10)
	_bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_bar.offset_left = -150
	_bar.offset_right = 150
	_bar.offset_top = -330
	_bar.offset_bottom = -306
	_bar.visible = false
	war.ui.add_child(_bar)


func tell(text: String) -> void:
	_note.text = text
	_note.modulate.a = 1.0
	var tw := _note.create_tween()
	tw.tween_interval(5.0)
	tw.tween_property(_note, "modulate:a", 0.0, 1.0)
	war.hud.say("system", text)


## The name of the land a place lies in.
func region(at: Vector3) -> String:
	var best := ""
	var least := 1e9
	for n: Array in war.war.names:
		var d := Vector2(at.x - n[1], at.z - n[2]).length()
		if d < least:
			least = d
			best = n[0]
	return best


## Open, level, dry ground, with nothing over it that the lantern could catch on.
func open_ground(x: float, z: float) -> bool:
	if x < 20.0 or z < 20.0 or x > war.wide - 20.0 or z > war.breadth - 20.0 or war.houses.inside(x, z):
		return false
	var space := get_world_3d().direct_space_state
	var high: float = war.high_at(x, z)
	for i in 9:
		var e := Vector2.ZERO if i == 0 else Vector2.from_angle(i * TAU / 8.0) * 2.2
		var h: float = war.high_at(x + e.x, z + e.y)
		if absf(h - high) > 0.45 or war.wet_at(x + e.x, z + e.y) > h:
			return false
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x + e.x, h + 60.0, z + e.y), Vector3(x + e.x, h - 1.0, z + e.y), 1))
		if hit.is_empty() or hit.position.y > h + 0.15:
			return false
	for t: Array in war.war.trees:                        # a trunk is thin: the crown is not
		if Vector2(t[1] - x, t[3] - z).length() < 4.5:
			return false
	return true


func place() -> Vector3:
	for i in 400:
		var x := _r.randf_range(25.0, 225.0)
		var z := _r.randf_range(25.0, 225.0)
		if war.ring.on and war.ring.small > 1.0:             # where the fighters will be
			var w: Vector2 = war.ring.to + Vector2.from_angle(_r.randf() * TAU) * war.ring.small * sqrt(_r.randf())
			x = w.x
			z = w.y
		if open_ground(x, z):
			return Vector3(x, war.high_at(x, z), z)
	return Vector3(190.0, war.high_at(190.0, 131.0), 131.0)


## Shows the place, and after so many seconds lets the drop come down on it.
func fall(at: Vector3, things: Array, after := BEFORE) -> Dictionary:
	var d := {"at": at, "state": "shown", "left": after, "things": things, "opened": false, "box": 0, "node": null, "smoke": null}
	d.light = _pillar(at)
	drops.append(d)
	tell("A supply drop is coming to %s" % region(at))
	Sound.play("quest", 0.0, -4.0)
	return d


## The match is over: nothing more is told.
func hush() -> void:
	_note.visible = false


func contents() -> Array:
	var weapon := WarLoot.arm(2 if _r.randf() < 0.6 else 1, _r)
	return [weapon, {"item": "star_iron", "n": _r.randi_range(8, 12), "look": ""}, {"item": "gourd_fury", "n": 2, "look": ""}]


func _process(dt: float) -> void:
	if war.me == null or not war.loot.done:
		return
	clock += dt
	while not _due.is_empty() and clock >= _due[0] - BEFORE:
		_due.pop_front()
		fall(place(), contents())
	for d: Dictionary in drops:
		if d.state == "shown":
			d.left -= dt
			if d.left <= 0.0:
				_let_down(d)
		elif d.state == "falling":
			_sink(d, dt)
		elif d.smoke and d.opened and d.smoke.emitting:
			d.smoke.emitting = false                     # opened: the smoke dies away
	_opening()


func _pillar(at: Vector3) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = 1.5
	c.bottom_radius = 1.5
	c.height = 160.0
	c.cap_top = false
	c.cap_bottom = false
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/war_beam.gdshader")
	c.material = m
	var o := MeshInstance3D.new()
	o.mesh = c
	o.position = at + Vector3(0, 80, 0)
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)
	return o


func _let_down(d: Dictionary) -> void:
	d.state = "falling"
	var o := Node3D.new()
	o.position = d.at + Vector3(0, HIGH, 0)
	o.rotation.y = _r.randf() * TAU
	o.scale = Vector3.ONE * 1.12
	add_child(o)
	d.node = o
	war.loot._build("drop", o, 400.0)
	d.lid = Node3D.new()
	d.lid.position = Vector3(0, 0.74, -0.5)
	o.add_child(d.lid)
	war.loot._build("drop_lid", d.lid, 400.0)
	d.lantern = Node3D.new()
	o.add_child(d.lantern)
	war.loot._build("drop_lantern", d.lantern, 0.0)
	d.smoke = _smoke()
	o.add_child(d.smoke)
	d.smoke.position = Vector3(0, 0.8, 0)


func _sink(d: Dictionary, dt: float) -> void:
	var o: Node3D = d.node
	var high: float = o.position.y - d.at.y
	o.position.y -= dt * (SINK if high > 6.0 else lerpf(0.9, SINK, high / 6.0))
	var k := clampf(high / 10.0, 0.0, 1.0)               # it sways, and hangs still at the last
	o.rotation.x = sin(clock * 0.9) * 0.05 * k
	o.rotation.z = cos(clock * 0.7) * 0.06 * k
	if o.position.y <= d.at.y:
		_land(d)


func _land(d: Dictionary) -> void:
	d.state = "landed"
	var o: Node3D = d.node
	o.position = d.at
	o.rotation.x = 0.0
	o.rotation.z = 0.0
	d.lantern.queue_free()
	var spent := Node3D.new()
	o.add_child(spent)
	war.loot._build("drop_spent", spent, 120.0)
	spent.scale = Vector3(1, 2.4, 1)                     # the paper sinks together
	create_tween().tween_property(spent, "scale", Vector3.ONE, 1.6).set_trans(Tween.TRANS_SINE)
	var tw := create_tween()
	tw.tween_property(d.light, "instance_shader_parameters/strength", 0.0, 2.0).from(1.0)
	tw.tween_callback(d.light.queue_free)
	var away: Vector3 = war.me.position - d.at           # whoever stood right under it is put aside
	if absf(away.y) < 2.5 and Vector2(away.x, away.z).length() < 1.5:
		var w := Vector3(away.x, 0, away.z).normalized() if Vector2(away.x, away.z).length() > 0.05 else Vector3.RIGHT
		var to: Vector3 = d.at + w * 1.75
		war.me.position = Vector3(to.x, war.high_at(to.x, to.z) + 0.1, to.z)
		war.me.reset_physics_interpolation()
	var body := StaticBody3D.new()
	body.collision_layer = 3
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(1.5, 0.95, 1.06) * 1.12
	c.position.y = 0.53
	body.add_child(c)
	body.transform = Transform3D(Basis(Vector3.UP, o.rotation.y), d.at)
	add_child(body)
	d.box = war.loot.chest("the supply drop", d.things, d.at, o, d.lid, body, HOLD)
	Sound.play("land", war.me.position.distance_to(d.at), 2.0)
	tell("The supply drop has landed in %s" % region(d.at))


## Puffs out of the four censers, growing as they climb and lean with the wind.
func _smoke() -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = 190
	p.lifetime = 13.0
	p.local_coords = false
	p.fixed_fps = 30
	p.visibility_aabb = AABB(Vector3(-14, -2, -14), Vector3(34, 60, 34))
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(0.75, 0.05, 0.5)
	m.direction = Vector3.UP
	m.spread = 7.0
	m.initial_velocity_min = 2.6
	m.initial_velocity_max = 3.6
	m.gravity = Vector3(0.10, 0.02, 0.05)
	m.scale_min = 0.8
	m.scale_max = 1.15
	var big := Curve.new()
	big.max_value = 10.0
	big.add_point(Vector2(0.0, 1.2))
	big.add_point(Vector2(0.25, 4.0))
	big.add_point(Vector2(1.0, 9.0))
	var bt := CurveTexture.new()
	bt.curve = big
	m.scale_curve = bt
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.04, 0.45, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.8), Color(1, 1, 1, 0.42), Color(1, 1, 1, 0.0)])
	var gt := GradientTexture1D.new()
	gt.gradient = g
	m.color_ramp = gt
	p.process_material = m
	var q := QuadMesh.new()
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/war_smoke.gdshader")
	s.set_shader_parameter("noise_tex", war.noise)
	q.material = s
	p.draw_pass_1 = q
	return p


# ---------------------------------------------------------------- opening takes its time
func _opening() -> void:
	var l: WarLoot = war.loot
	_bar.visible = l.working > 0
	if l.working > 0:
		UiSkin.fill(_bar, l.worked, HOLD, "Opening")
	for d: Dictionary in drops:
		if d.box and l.boxes[d.box].open and not d.opened:
			d.opened = true
