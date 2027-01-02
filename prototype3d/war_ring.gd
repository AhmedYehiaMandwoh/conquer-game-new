class_name WarRing
extends Node3D
## The circle that closes: a curtain of light about the ground that is still safe, the next circle on both maps, a clock, and the
## life it takes outside. The Fallen Bell tolls before every closing. The numbers are those of docs/BATTLE_ROYALE.md.
## war.gd owns one of these. Until the server decides a match, this clock and these places stand in for it: circle() is what it
## will call at each stage, and hurt() at each blow.

const FIRST := 85.0                ## the first circle's radius; the land is 370 m by 250
const STAGES := [[90.0, 50.0, 57.5, 0.01], [60.0, 44.0, 36.0, 0.02], [50.0, 36.0, 20.0, 0.04], [40.0, 30.0, 9.5, 0.07], [30.0, 30.0, 0.0, 0.12]]
									## seconds it waits, seconds it closes, radius after, part of his full life a second
const WARN := 15.0                 ## the bell tolls so long before it closes
const TOLLS := 3
const LOW := -12.0
const TALL := 90.0
const GOLD := Color("ffb84a")
const WHITE := Color(1, 1, 1, 0.95)

var war: Node3D
var on := false                    ## it counts and hurts
var stage := 0
var closing := false
var left := 0.0                    ## seconds until it closes, or until it has closed
var at := Vector2(125, 125)        ## the circle now
var r := FIRST
var from := Vector2.ZERO           ## the circle when this closing began
var wide := FIRST
var to := Vector2.ZERO             ## the next one
var small := 0.0
var down := false                  ## he is out of the fight: fallen, or
var won := false                   ## the only one left
var victory: WarWin
var lasted := 0.0                  ## s since the circle was drawn
var tolled := 0                    ## how often the bell has rung, for the check
var _last := 0.0                   ## his life a moment ago
var _tick := 0.0                   ## Net's clock a moment ago
var _beat := 0.0
var _sore := 0.0               ## seconds until his wounds begin to close again
var _out := 0.0
var _pain := 0.0
var _rings := []                   ## seconds to each toll still to come
var _wall: MeshInstance3D
var _look: ShaderMaterial
var _veil: ColorRect
var _bell: AudioStreamPlayer3D
var _card: Panel
var _line: Label
var _below: Label
var _bar: ColorRect
var _shade: ArrayMesh
var _r := RandomNumberGenerator.new()


class Mark extends Control:
	## Lies over a map: what is outside is darkened, the circle is gold, the next one white, and a line leads him to it.
	var ring: WarRing
	var view: MapView
	func _process(_dt: float) -> void:
		if is_visible_in_tree():
			queue_redraw()
	func _round(c: Vector2, far: float, color: Color, thick: float) -> void:
		var p := PackedVector2Array()
		for i in 97:
			p.append(view.to_view(c + Vector2.from_angle(TAU * i / 96.0) * far))
		draw_polyline(p, Color(0.02, 0.01, 0.02, 0.6), thick + 2.5, true)
		draw_polyline(p, color, thick, true)
	func _draw() -> void:
		if not ring.on or view.world == null or view.world.me() == null:
			return
		var o := view.to_view(ring.at)
		var far := maxf(ring.r, 0.1)
		draw_set_transform_matrix(Transform2D((view.to_view(ring.at + Vector2(1, 0)) - o) * far, (view.to_view(ring.at + Vector2(0, 1)) - o) * far, o))
		draw_mesh(ring._shade, null, Transform2D.IDENTITY, Color(0.42, 0.10, 0.02, 0.42))
		draw_set_transform_matrix(Transform2D.IDENTITY)
		var w := float(ring.war.wide)
		var d := float(ring.war.breadth)
		var mid := view.to_view(Vector2(w, d) / 2.0)
		for i in 4:                                    # nothing is coloured beyond the land
			var a := view.to_view([Vector2(0, 0), Vector2(w, 0), Vector2(w, d), Vector2(0, d)][i])
			var b := view.to_view([Vector2(w, 0), Vector2(w, d), Vector2(0, d), Vector2(0, 0)][i])
			draw_colored_polygon(PackedVector2Array([a, b, mid + (b - mid) * 4.0, mid + (a - mid) * 4.0]), Color("141a12"))
		if ring.r > 0.3:
			_round(ring.at, ring.r, WarRing.GOLD, 2.5)
		if ring.small > 0.3:
			_round(ring.to, ring.small, WarRing.WHITE, 2.0)
		var me: Vector2 = view.world.me().tile
		if me.distance_to(ring.to) > ring.small + 1.0:
			var goal := ring.to + (me - ring.to).normalized() * ring.small
			draw_dashed_line(view.to_view(me), view.to_view(goal), Color(1, 1, 1, 0.85), 2.0, 6.0)


func build() -> void:
	if OS.get_cmdline_user_args().is_empty():
		_r.randomize()
	else:
		_r.seed = 11
	var c := CylinderMesh.new()
	c.top_radius = 1.0
	c.bottom_radius = 1.0
	c.height = 1.0
	c.radial_segments = 160
	c.rings = 1
	c.cap_top = false
	c.cap_bottom = false
	_look = ShaderMaterial.new()
	_look.shader = load("res://shaders/war_ring.gdshader")
	_look.set_shader_parameter("noise_tex", war.noise)
	_look.render_priority = 1                         # over the water, whose middle may be nearer than its own
	c.material = _look
	_wall = MeshInstance3D.new()
	_wall.mesh = c
	_wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_wall.visible = false
	add_child(_wall)
	_bell = AudioStreamPlayer3D.new()                  # heard over the whole land, louder near it
	_bell.stream = load("res://assets/war/toll.wav")
	_bell.bus = "Effects"
	_bell.unit_size = 70.0
	_bell.max_polyphony = 4
	_bell.attenuation_filter_cutoff_hz = 20500.0
	_bell.position = Vector3(108, 6, 122)
	add_child(_bell)
	var v := PackedVector2Array()                      # all that lies outside a circle one wide
	for i in 96:
		var a := Vector2.from_angle(TAU * i / 96.0)
		var b := Vector2.from_angle(TAU * (i + 1) / 96.0)
		v.append_array(PackedVector2Array([a, a * 4000.0, b * 4000.0, a, b * 4000.0, b]))
	var s := []
	s.resize(Mesh.ARRAY_MAX)
	s[Mesh.ARRAY_VERTEX] = v
	_shade = ArrayMesh.new()
	_shade.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s)
	for m: MapView in [war.hud._mini, war.hud.windows._map]:
		var o := Mark.new()
		o.ring = self
		o.view = m
		o.set_anchors_preset(Control.PRESET_FULL_RECT)
		o.mouse_filter = Control.MOUSE_FILTER_IGNORE
		o.clip_contents = true
		m.add_child(o)
		m.move_child(o, 0)                            # under the marks of the drops and the anvils
	_veil = ColorRect.new()
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.material = ShaderMaterial.new()
	_veil.material.shader = load("res://shaders/war_outside.gdshader")
	_veil.visible = false
	war.ui.add_child(_veil)
	war.ui.move_child(_veil, 0)
	_clock_card()
	if OS.get_cmdline_user_args().is_empty():
		begin()


## Under the small map: what the circle does next, and how far he is from safe ground.
func _clock_card() -> void:
	_card = Panel.new()
	_card.add_theme_stylebox_override("panel", UiSkin.nine("panel", 34))
	_card.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_card.offset_left = -292
	_card.offset_right = -12
	_card.offset_top = 258
	_card.offset_bottom = 336
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.visible = false
	war.hud.add_child(_card)
	war.hud.move_child(_card, 0)
	_line = UiSkin.label("", 12.5, UiSkin.GOLD)
	_below = UiSkin.label("", 10.5)
	for q: Array in [[_line, 11.0], [_below, 35.0]]:
		q[0].position = Vector2(16, q[1])
		q[0].size = Vector2(248, 22)
		q[0].horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_card.add_child(q[0])
	_bar = ColorRect.new()
	_bar.position = Vector2(24, 61)
	_bar.size = Vector2(232, 4)
	_bar.color = GOLD
	_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.add_child(_bar)


func begin() -> void:
	r = FIRST
	for i in 200:                                     # anywhere, but wholly on the land
		at = Vector2(_r.randf_range(r + 6.0, war.wide - 6.0 - r), _r.randf_range(r + 6.0, war.breadth - 6.0 - r))
		if dry(at, r) > 0.7:
			break
	on = true
	lasted = 0.0
	_last = Net.hp
	_tick = Net._tick
	_start(0)
	war.drops.tell("The circle is drawn about %s" % war.drops.region(Vector3(at.x, 0, at.y)))


func _start(k: int) -> void:
	circle(k, at, r, next(at, r, STAGES[k][2]), STAGES[k][2], STAGES[k][0])


## One stage: the circle now, the next one, and the seconds until it begins to close.
func circle(k: int, at_: Vector2, r_: float, to_: Vector2, small_: float, wait: float) -> void:
	stage = k
	at = at_
	r = r_
	from = at_
	wide = r_
	to = to_
	small = small_
	left = wait
	closing = false
	_rings.clear()


## The part of a circle where a man can stand.
func dry(c: Vector2, far: float) -> float:
	var n := 0
	for i in 40:
		var p := c + Vector2.from_angle(i * 2.4) * far * sqrt((i + 0.5) / 40.0)
		n += int(war.wet_at(p.x, p.y) - war.high_at(p.x, p.y) < 1.0)
	return n / 40.0


## The next circle lies wholly in this one; the last of them close on dry, open ground.
func next(c: Vector2, far: float, little: float) -> Vector2:
	var best := c
	var most := -1.0
	for i in 60:
		var p := c + Vector2.from_angle(_r.randf() * TAU) * (far - little) * sqrt(_r.randf())
		if p.x < 12.0 or p.y < 12.0 or p.x > war.wide - 12.0 or p.y > war.breadth - 12.0:
			continue
		var d := dry(p, maxf(little, 3.0))
		if little < 1.0 and war.houses.inside(p.x, p.y):
			d = 0.0
		if d > most:
			most = d
			best = p
		if d >= (0.95 if little < 20.0 else 0.8):
			break
	return best


func holds(x: float, z: float) -> bool:
	return at.distance_to(Vector2(x, z)) <= r


## Metres to the safe side of the curtain; nothing within it.
func outside() -> float:
	return maxf(0.0, at.distance_to(Vector2(war.me.position.x, war.me.position.z)) - r) if on else 0.0


## It takes life from the closing of the first circle on: until then whoever came down outside has time to walk in.
func bites() -> bool:
	return on and (stage > 0 or closing)


func _process(dt: float) -> void:
	_ringing(dt)
	if war.me == null or not war.loot.done:
		return
	_bite(dt)
	if not on:
		return
	lasted += 0.0 if down else dt
	_count(dt)
	if won:
		return
	_wall.visible = r > 0.05
	_wall.transform = Transform3D(Basis.from_scale(Vector3(maxf(r, 0.05), TALL, maxf(r, 0.05))), Vector3(at.x, LOW + TALL / 2.0, at.y))
	_look.set_shader_parameter("wide", maxf(r, 0.05))
	_look.set_shader_parameter("haste", move_toward(float(_look.get_shader_parameter("haste") if _look.get_shader_parameter("haste") != null else 0.0), 1.0 if closing else 0.0, dt * 0.7))
	_show(dt)


func _count(dt: float) -> void:
	if stage >= STAGES.size():
		return
	var was := left
	left -= dt
	if not closing:
		if was > WARN and left <= WARN:
			for i in TOLLS:
				_rings.append(i * 2.7)
			war.drops.tell("The bell tolls. The circle closes in %d seconds" % roundi(WARN))
		if left <= 0.0:
			closing = true
			left += STAGES[stage][1]
			war.drops.tell("The circle is closing")
		return
	var k := clampf(1.0 - left / STAGES[stage][1], 0.0, 1.0)
	at = from.lerp(to, k)
	r = lerpf(wide, small, k)
	if left <= 0.0:
		if stage + 1 < STAGES.size():
			_start(stage + 1)
		else:
			stage += 1
			left = 0.0
			if not down:                              # the trial has no other fighters: who outlives the last circle has won
				win()


func _ringing(dt: float) -> void:
	for i in _rings.size():
		_rings[i] -= dt
	while not _rings.is_empty() and _rings[0] <= 0.0:
		_rings.pop_front()
		tolled += 1
		_bell.pitch_scale = 1.0
		_bell.play()


## Outside, and for five seconds after any wound, his life does not come back by itself; once a second the circle takes its part.
func _bite(dt: float) -> void:
	if down:
		if Net.hp > 0.0 and not won:                               # Net heals whoever is hurt: not the fallen
			Net.hp = 0.0
			Net.refit()
		return
	var full := float(Net.session.stats.max_hp)
	_sore = maxf(0.0, _sore - dt)
	var burns := outside() > 0.0 and bites()
	if (burns or _sore > 0.0) and (Net._tick < _tick or dt > 0.4) and Net.hp > _last:      # Net has just healed him: that much is taken back
		Net.hp -= minf(Net.hp - _last, full * 0.02)
	if burns:
		_beat += dt
		if _beat >= 1.0:
			_beat -= 1.0
			hurt(full * STAGES[mini(stage, STAGES.size() - 1)][3])
	else:
		_beat = 0.0
	_last = Net.hp
	_tick = Net._tick


func hurt(n: float) -> void:
	if down:
		return
	Net.hp = maxf(0.0, Net.hp - n)
	_last = Net.hp
	_pain = 1.0
	_sore = float(Net.game.combat.regen_delay_s)
	war._number(war.me.position + Vector3(randf_range(-0.3, 0.3), 2.3, 0), str(maxi(1, roundi(n))), false)
	Sound.any("hurt", 0.0, -6.0)
	Net.refit()
	if Net.hp < 1.0:
		fall()


## How many others still stand, told by the server when a match has others in it. None: he has won.
func others(n: int) -> void:
	if n <= 0 and on and not down:
		win()


## He is the only one left. Nothing hurts him any more, the curtain goes, and he gets his gift.
func win() -> void:
	if down:
		return
	down = true
	won = true
	on = false
	_rings.clear()
	_wall.visible = false
	_veil.visible = false
	_card.visible = false
	if not war.climb.on.is_empty():
		war.climb.leave()
	war.steer = Vector3.ZERO
	war.path.clear()
	while war.hud.windows.close_top():
		pass
	war.set_stance(0)
	var hand: String = Net.own.gear.get("weapon", "")
	victory = WarWin.new()
	victory.start(war, [["Time", "%d:%02d" % [int(lasted) / 60, int(lasted) % 60]], ["Health left", "%d%%" % ceili(Net.hp / float(Net.session.stats.max_hp) * 100.0)],
		["Weapon in hand", war.loot.named(hand) if hand else "None"]])


## He lies down for good; what he had is left in a box beside him.
func fall() -> void:
	down = true
	Net.hp = 0.0
	Net.refit()
	if not war.climb.on.is_empty():
		war.climb.leave()
	war.steer = Vector3.ZERO
	war.path.clear()
	while war.hud.windows.close_top():
		pass
	war.set_stance(2)
	var things := []
	for k: String in Net.own.gear:
		if Net.own.gear[k]:
			things.append({"item": Net.own.gear[k], "n": 1, "look": (Net.own.get("look", "") if Net.own.get("look", "") else "pole") if k == "weapon" else ""})
	for q: Dictionary in Net.own.bag:
		if int(q.get("n", 0)) > 0:
			things.append({"item": q.item, "n": int(q.n), "look": ""})
	var side: Vector3 = war.me.position + Vector3(cos(war.face), 0, -sin(war.face)) * 1.3
	war.loot.fell(war.world.me().info.name, things, side, war.face)
	await get_tree().create_timer(1.6).timeout
	var screen := Control.new()
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	war.hud.add_child(screen)
	var column := UiSkin.dialog(screen, 420)
	var l := UiSkin.label("You have fallen", 20, Color("ff8a70"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(l)
	column.add_child(UiSkin.button("Return to the city", func() -> void: Trip.go("city")))
	war.set("free", true)                                    # the mouse comes out for the button


func _show(dt: float) -> void:
	var far := outside()
	_card.visible = true
	var last := stage >= STAGES.size()
	_line.text = "The circle has closed" if last else "%s %d:%02d" % ["Closing" if closing else "Circle closes in", ceili(left) / 60, ceili(left) % 60]
	var whole: float = 1.0 if last else STAGES[stage][1 if closing else 0]
	_bar.size.x = 232.0 * clampf(left / whole, 0.0, 1.0)
	var soon := not last and not closing and left <= WARN
	var c := Color("ff7a50") if closing or soon or last else UiSkin.GOLD
	_line.add_theme_color_override("font_color", c)
	_bar.color = c
	var ahead: float = war.world.me().tile.distance_to(to) - small
	if far > 0.0:
		_below.text = "Outside: %d m to safety" % ceili(far) if r > 0.3 else "No ground is safe"
	elif ahead > 0.5 and not last:
		_below.text = "%d m to the next circle" % ceili(ahead)
	else:
		_below.text = "You are in the next circle"
	_below.add_theme_color_override("font_color", Color("ff8a70") if far > 0.0 else Color("e8dcc0"))
	var e: Vector3 = war.cam.global_position            # the colour of things is that of the side the eye is on
	_out = move_toward(_out, 1.0 if at.distance_to(Vector2(e.x, e.z)) > r else 0.0, dt * 3.0)
	_pain = move_toward(_pain, 0.0, dt * 1.6)
	_veil.visible = _out > 0.0 or _pain > 0.0
	_veil.material.set_shader_parameter("amount", _out)
	_veil.material.set_shader_parameter("pain", _pain)
