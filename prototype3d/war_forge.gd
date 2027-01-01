class_name WarForge
extends Node3D
## The three places in Bellfall where a weapon is made stronger: an anvil, a fire and a yellow flag. Star Iron goes in, the weapon
## comes out a step better. Steps and numbers are the server's own (forge in content.json); in a match no gold is asked.
## war.gd owns one of these. Until the server decides a match, temper() stands in for it.

const REACH := 2.5
const HOLD := 3.6                  ## seconds at the anvil: three blows
const BLOWS := 3
const LANDS := 0.69                ## so long after a blow begins does it land
const GOLD := Color("ffd97a")

var war: Node3D
var places := []                   ## {at, turn, top, light, fire}
var here := -1                     ## the place he can work at now, or -1
var working := -1
var worked := 0.0
var _struck := 0
var _blow := -1.0                  ## seconds since the blow began that has not landed yet
var _bar: TextureProgressBar
var _card: PanelContainer
var _rows: VBoxContainer
var _shown := ""
var _ring: AudioStreamPlayer3D
var _t := 0.0


class Mark extends Control:
	## The anvils on a map.
	var all: WarForge
	var view: MapView
	func _process(_dt: float) -> void:
		if is_visible_in_tree():
			queue_redraw()
	func _draw() -> void:
		if view.world == null or view.world.me() == null:
			return
		for p: Dictionary in all.places:
			var q := view.to_view(Vector2(p.at.x, p.at.z))
			if not Rect2(Vector2.ZERO, size).grow(12).has_point(q):
				continue
			var k := 1.25 if view.whole else 1.0
			var a := PackedVector2Array()
			for v: Vector2 in [Vector2(-7, -6), Vector2(6, -6), Vector2(13, -5), Vector2(8, -1), Vector2(3, 0), Vector2(3, 2), Vector2(7, 3), Vector2(7, 6), Vector2(-7, 6), Vector2(-7, 3), Vector2(-3, 2), Vector2(-3, 0), Vector2(-7, -1)]:
				a.append(q + v * k)
			var edge := a.duplicate()
			edge.append(a[0])
			draw_polyline(edge, Color(0.03, 0.02, 0.03, 0.95), 5.0, true)
			draw_colored_polygon(a, GOLD)
			if view.whole:
				var font := get_theme_default_font()
				draw_string_outline(font, q + Vector2(-60, 24), "Anvil", HORIZONTAL_ALIGNMENT_CENTER, 120, 13, 5, Color(0.04, 0.02, 0.03))
				draw_string(font, q + Vector2(-60, 24), "Anvil", HORIZONTAL_ALIGNMENT_CENTER, 120, 13, Color("ffe9b0"))


func build() -> void:
	for u: Array in war.war.upgrades:
		var t := Transform3D(Basis(Vector3.UP, u[3]), Vector3(u[0], u[1], u[2]))
		var p := {"at": t.origin, "turn": u[3], "top": t * Vector3(0, 1.1, 0), "flames": []}
		var l := OmniLight3D.new()
		l.position = t * Vector3(-1.85, 1.9, 0.25)
		l.light_color = Color(1.0, 0.52, 0.2)
		l.light_energy = 2.2
		l.omni_range = 8.0
		l.distance_fade_enabled = true
		l.distance_fade_begin = 60.0
		l.distance_fade_length = 15.0
		add_child(l)
		p.light = l
		var coals := ShaderMaterial.new()
		coals.shader = load("res://shaders/war_coals.gdshader")
		p.flames.append(_sheet(t.translated_local(Vector3(-1.85, 1.02, 0)), Vector2(1.14, 1.24), coals))
		var water := StandardMaterial3D.new()
		water.albedo_color = Color("16262b")
		water.roughness = 0.06
		water.metallic_specular = 0.9
		_sheet(t.translated_local(Vector3(1.95, 0.622, -0.2)), Vector2(0.72, 1.22), water)
		for i in 3:
			p.flames.append(_flame(t * Vector3(-2.1 + 0.27 * i, 0.98, -0.22 + 0.24 * (i % 2)), [0.95, 1.25, 0.85][i]))
		places.append(p)
	_ring = AudioStreamPlayer3D.new()
	_ring.stream = load("res://assets/war/anvil.wav")
	_ring.bus = "Effects"
	_ring.unit_size = 12.0
	_ring.max_distance = 70.0              ## whoever is near hears that someone is at work
	add_child(_ring)
	for m: MapView in [war.hud._mini, war.hud.windows._map]:
		var o := Mark.new()
		o.all = self
		o.view = m
		o.set_anchors_preset(Control.PRESET_FULL_RECT)
		o.mouse_filter = Control.MOUSE_FILTER_IGNORE
		m.add_child(o)
	_bar = UiSkin.bar("gold", 10)
	_bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_bar.offset_left = -150
	_bar.offset_right = 150
	_bar.offset_top = -330
	_bar.offset_bottom = -306
	_bar.visible = false
	war.ui.add_child(_bar)
	_card = PanelContainer.new()
	_card.theme = UiSkin.build()
	_card.add_theme_stylebox_override("panel", UiSkin.box(Color(0.06, 0.045, 0.05, 0.82), Color("8a6428"), 1, 6, 10))
	_card.set_anchors_preset(Control.PRESET_CENTER)
	_card.offset_left = 250
	_card.offset_right = 590
	_card.offset_top = -190
	_card.offset_bottom = -190
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.visible = false
	war.ui.add_child(_card)
	_rows = VBoxContainer.new()
	_rows.add_theme_constant_override("separation", 5)
	_card.add_child(_rows)


func _sheet(at: Transform3D, size_: Vector2, m: Material) -> MeshInstance3D:
	var q := PlaneMesh.new()
	q.size = size_
	q.material = m
	var o := MeshInstance3D.new()
	o.mesh = q
	o.transform = at
	o.visibility_range_end = 120.0
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)
	return o


func _flame(at: Vector3, high: float) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = Vector2(0.75, 1.0)
	q.center_offset = Vector3(0, 0.5, 0)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/war_flame.gdshader")
	m.set_shader_parameter("noise_tex", war.noise)
	q.material = m
	var o := MeshInstance3D.new()
	o.mesh = q
	o.position = at
	o.scale = Vector3(1, high, 1)
	o.visibility_range_end = 120.0
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)
	return o


# ---------------------------------------------------------------- the rules
func _steps() -> Array:
	return Net.game.catalog.forge.steps


func level() -> int:
	return int(Net.own.forge)


## How much Star Iron the next step takes; 0 when there is none left.
func cost() -> int:
	return int(_steps()[level()].n) if level() < _steps().size() else 0


func have() -> int:
	return Net.session.amount(Net.game.catalog.forge.item)


func can() -> bool:
	return Net.own.gear.has("weapon") and cost() > 0 and have() >= cost()


## The iron goes in and the weapon is a step better. False if he may not.
func temper() -> bool:
	if not can():
		return false
	var need := cost()
	while need > 0:
		var at: int = Net.session.find(Net.game.catalog.forge.item)
		var k := mini(need, int(Net.own.bag[at].n))
		Net.take(at, k)
		need -= k
	Net.own.forge = level() + 1
	Net.bag_changed()
	return true


# ---------------------------------------------------------------- at the anvil
func _process(dt: float) -> void:
	if war.me == null:
		return
	_t += dt
	for i in places.size():
		var p: Dictionary = places[i]
		var hot := 1.5 if i == working else 1.0
		p.light.light_energy = (2.2 + sin(_t * 11.0 + i) * 0.35 + sin(_t * 17.3) * 0.25) * hot
		for f: MeshInstance3D in p.flames:
			f.set_instance_shader_parameter("heat", hot)
	here = _near()
	if working >= 0:
		_work(dt)
	_bar.visible = working >= 0
	if working >= 0:
		UiSkin.fill(_bar, worked, HOLD, "Tempering")
	_show()


func _near() -> int:
	var he: Vector3 = war.me.position
	for i in places.size():
		var d: Vector3 = places[i].at - he
		if Vector2(d.x, d.z).length() < REACH and absf(d.y) < 1.5:
			return i
	return -1


## Is the key for the anvil? Not if he looks at a thing that lies there, or at a coffer.
func first() -> bool:
	if here < 0:
		return false
	var l: WarLoot = war.loot
	if l.picked == 0 and l.box == 0:
		return true
	var thing: Vector3 = l.boxes[l.box].at + Vector3(0, 0.3, 0) if l.box else l._find(l.picked).get("at", Vector3.INF)
	return l._aim(places[here].top) < l._aim(thing)


func says() -> String:
	if working >= 0:
		return ""
	if not Net.own.gear.has("weapon"):
		return "You have no weapon to temper"
	if cost() == 0:
		return "Your weapon cannot be tempered any further"
	if have() < cost():
		return "You need %d Star Iron, you have %d" % [cost(), have()]
	return "%s   Temper your weapon to +%d" % [Keys.long("talk"), level() + 1]


func use() -> void:
	if working >= 0 or here < 0 or war.busy() or not war.me.is_on_floor():
		return
	if not can():
		Sound.play("error", 0.0, -6.0)
		war.hud.say("system", says() + ".")
		return
	working = here
	worked = 0.0
	_struck = 0
	_blow = -1.0


func stop() -> void:
	working = -1
	_blow = -1.0
	if war._act == "slam":
		war._act = ""


## A step, a leap or another blow breaks it off, and nothing is lost by it.
func _work(dt: float) -> void:
	if here != working or not war.me.is_on_floor() or ["forward", "back", "left", "right", "jump"].any(func(k: String) -> bool: return war._held(k) > 0.0) or (war.busy() and war._act != "slam"):
		stop()
		return
	worked += dt
	var p: Dictionary = places[working]
	var to: Vector3 = p.at - war.me.position
	war.face = lerp_angle(war.face, atan2(to.x, to.z), 1.0 - exp(-dt * 12.0))
	if _struck < BLOWS and worked >= 0.15 + _struck * HOLD / BLOWS and not war.busy():
		_struck += 1
		_blow = 0.0
		if war.hero:
			war.hero.fight = 1.6
			war._play("slam", 0.55)
	if _blow >= 0.0:
		_blow += dt
		if _blow >= LANDS:
			_blow = -1.0
			_ring.position = p.top
			_ring.pitch_scale = [1.0, 1.04, 0.97][_struck - 1]
			_ring.play()
			_sparks(p.top, 40)
	if worked >= HOLD:
		working = -1
		if temper():
			_sparks(p.top, 110)
			Sound.play("level_up", 0.0, -5.0)
			war.hud.say("system", "Your weapon is tempered to +%d." % level())


func _sparks(at: Vector3, n: int) -> void:
	var s := GPUParticles3D.new()
	s.amount = n
	s.lifetime = 0.8
	s.one_shot = true
	s.explosiveness = 0.95
	s.position = at
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	s.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var m := ParticleProcessMaterial.new()
	m.direction = Vector3.UP
	m.spread = 75.0
	m.initial_velocity_min = 2.0
	m.initial_velocity_max = 6.5
	m.gravity = Vector3(0, -9.0, 0)
	m.scale_min = 0.5
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 0.85, 0.5))
	g.set_color(1, Color(0.8, 0.12, 0.0))
	var t := GradientTexture1D.new()
	t.gradient = g
	m.color_ramp = t
	s.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.022, 0.15)
	var w := StandardMaterial3D.new()
	w.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	w.vertex_color_use_as_albedo = true
	w.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	w.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	w.albedo_color = Color(3, 3, 3)
	w.cull_mode = BaseMaterial3D.CULL_DISABLED
	q.material = w
	s.draw_pass_1 = q
	add_child(s)
	s.emitting = true
	get_tree().create_timer(1.2).timeout.connect(s.queue_free)


# ---------------------------------------------------------------- what it would give him
func _show() -> void:
	var on: bool = here >= 0 and not war.loot._panel.visible and Net.own.gear.has("weapon") and not war.hud.windows.any_open()
	_card.visible = on
	if not on:
		return
	var w: String = Net.own.gear.weapon
	var key := "%s/%d/%d/%d" % [w, level(), have(), int(Net.session.stats.attack)]
	if key == _shown:
		return
	_shown = key
	for c in _rows.get_children():
		_rows.remove_child(c)
		c.queue_free()
	_rows.add_child(UiSkin.label("Anvil", 11, GOLD))
	var i: Dictionary = Net.game.catalog.items[w]
	var now := " +%d" % level() if level() else ""
	_rows.add_child(_line("res://assets/ui/items/%s.png" % w, i.name + now, "Attack %d" % int(Net.session.stats.attack), UiSkin.PALE))
	if cost() == 0:
		_rows.add_child(UiSkin.label("As strong as it can be made", 10, Color("9be07a")))
	else:
		Net.own.forge = level() + 1
		var then := int(Net._stats().attack)
		Net.own.forge = level() - 1
		_rows.add_child(_line("res://assets/ui/items/%s.png" % w, "%s +%d" % [i.name, level() + 1], "Attack %d" % then, Color("9be07a")))
		_rows.add_child(_line("res://assets/ui/items/star_iron.png", "Star Iron", "%d needed, you have %d" % [cost(), have()], Color("9be07a") if have() >= cost() else Color("ff7a5a")))
	_card.reset_size()


func _line(icon: String, name_: String, more: String, c: Color) -> Control:
	var line := HBoxContainer.new()
	line.custom_minimum_size.x = 320
	line.add_theme_constant_override("separation", 10)
	line.add_child(UiSkin.picture(Slot.picture(icon), Vector2(46, 46)))
	var two := VBoxContainer.new()
	two.alignment = BoxContainer.ALIGNMENT_CENTER
	two.add_child(UiSkin.label(name_, 11.5))
	two.add_child(UiSkin.label(more, 9.5, c))
	line.add_child(two)
	return line
