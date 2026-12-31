class_name World
extends Node2D
## Draws the map the server sent and every actor on it, and turns clicks into requests.

const STRIP := 64.0
const HOLD_REPEAT := 0.2
const CENTER := Vector2(0, -70)  ## the camera looks at the chest, not the feet
const ZOOM_MIN := 0.7
const ZOOM_MAX := 1.6
const ZOOM_STEP := 1.1  ## ten percent a notch, from the wheel and from the keys
const ZOOM_GLIDE := 0.15  ## seconds the view takes to settle
const BLOOD_MAX := 30  ## the ground keeps this many marks; the oldest goes first
const SETTINGS := "user://settings.cfg"

var map := {}
var actors := {}  ## id -> Actor
var self_id := 0
var ground := {}  ## painted ground of this map

var _camera := Camera2D.new()
var _sorted := Node2D.new()
var _marker := Node2D.new()
var _hold := 0.0
var _air := Node2D.new()  ## numbers and projectiles, above everything
var _chunks := {}  ## path -> {"rect", "sprite"}
var target_id := 0  ## monster this player is fighting
const CURSORS := {"arrow": Input.CURSOR_ARROW, "cross": Input.CURSOR_CROSS, "pointer": Input.CURSOR_POINTING_HAND}
var _over_enemy: int = CURSORS.get(String(ProjectSettings.get_setting("ui/cursor_over_enemy", "arrow")), Input.CURSOR_ARROW)  ## the arrow everywhere by default
var _hover: Actor
var _tall: Array[Sprite2D] = []  ## pieces that can hide someone
var _holes: Array = []
var _window := ShaderMaterial.new()
var drops := {}  ## id -> Drop
var session: Session
var _hover_drop: Drop
var _stalls: Array[Rect2] = []
var _objects := {}  ## objects.json: what stands where, for the ground a body can stand on
var _calm := 0.0
var _marks := {}  ## id -> SlamMark, the warnings the server has not taken back
var _ghosts := {}  ## player id -> the copies of him on the field
var running := false  ## what the server was told about the running key
var zoom := 1.0  ## the view's magnification, remembered between sessions
var _zoom_tween: Tween
var _blood: Array[Node2D] = []
var _marker_red := false  ## the last marker names a place nobody can land
var _marker_hold := false  ## a jump's marker waits on the ground until he lands

signal defeated(actor: Actor)


func setup(data: Dictionary) -> void:
	map = data.map
	self_id = int(data.self_id)
	_build_ground()
	_marker.modulate.a = 0.0
	_marker.draw.connect(_draw_marker)
	add_child(_marker)
	_sorted.y_sort_enabled = true
	add_child(_sorted)
	_build_objects()
	for e: Dictionary in data.entities:
		spawn(e)
	if data.drops:
		for d: Dictionary in data.drops:
			drop(d)
	refresh_marks()
	add_child(_air)
	add_child(_camera)
	_camera.position = me().position + CENTER
	_camera.zoom = Vector2(zoom, zoom)
	_camera.make_current()
	_read_zoom()
	Sprites.warm(true)


func me() -> Actor:
	return actors.get(self_id)


func spawn(entity: Dictionary) -> void:
	var id := int(entity.id)
	despawn(id)
	var actor := Actor.new()
	actor.world = self
	actor.setup(entity, id == self_id)
	actors[id] = actor
	_sorted.add_child(actor)
	actor.stepped.connect(_step.bind(actor))
	actor.landed.connect(_touch_down.bind(actor))


func _touch_down(a: Actor) -> void:
	Sound.play("land", _far(a), -6.0)
	if a == me():
		_marker_hold = false  # he is down: the marker may fade
	var d := Dust.new()
	d.position = a.position - Vector2(0, 1)
	_sorted.add_child(d)


## A blow that has not landed yet: a flat circle that closes as the time comes.
class SlamMark extends Node2D:
	var radius := 4.5  ## tiles
	var left := 1.2
	var total := 1.2

	func _process(delta: float) -> void:
		left -= delta
		if left <= 0.0:
			queue_free()
			return
		queue_redraw()

	func _draw() -> void:
		var t := 1.0 - clampf(left / maxf(total, 0.01), 0.0, 1.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
		var r := radius * 90.0
		draw_circle(Vector2.ZERO, r * t, Color(1.0, 0.62, 0.22, 0.12))
		draw_arc(Vector2.ZERO, r, 0, TAU, 64, Color(1.0, 0.74, 0.3, 0.5), 4.0, true)
		draw_arc(Vector2.ZERO, r * (0.3 + 0.7 * t), 0, TAU, 64, Color(1.0, 0.92, 0.6, 0.9), 3.0, true)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## A creature fell: the sound of it, and the credit when the blow was his. Called from the fall
## itself, so every way a death can arrive sounds and counts the same.
func died(a: Actor) -> void:
	if not a.is_monster():
		return
	Sound.play("wood_1" if a.info.monster == "training_dummy" else "beast_die", _far(a))
	if a.last_hit_by == self_id:
		defeated.emit(a)


## Something with blood in it is falling: the ground is marked six tenths through the fall. The timer
## belongs to the world, so the mark is laid even when the body is taken away before the animation ends.
func bleed_soon(a: Actor) -> void:
	if not a.is_monster() or String(a.info.get("monster", "")) == "training_dummy":
		return  # only what bleeds, and the dummies are straw
	var at := a.position
	var full := Sprites.half(a._model) / 80.0  # scaled with the creature, as its manifest measures it
	var body: WeakRef = weakref(a)
	var after := 0.6 * a.death_seconds()
	get_tree().create_timer(maxf(after, 0.05)).timeout.connect(func() -> void: _lay_blood(at, full, body))


func _lay_blood(at: Vector2, full: float, body: WeakRef) -> void:
	if not is_inside_tree():
		return  # the map was left while the fall was still playing
	var s := Sprite2D.new()
	s.texture = load("res://assets/world/blood_%d.png" % randi_range(1, 4))
	s.flip_h = randf() < 0.5  # the same mark twice looks like a copy
	s.position = at + Vector2(0, -4)
	s.scale = Vector2(full, full) * 0.55
	add_below(s)
	_blood.append(s)
	while _blood.size() > BLOOD_MAX:
		var old: Node2D = _blood.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	var t := create_tween()
	t.tween_property(s, "scale", Vector2(full, full), 0.5)
	_keep_blood(s, body)


func _keep_blood(s: Sprite2D, body: WeakRef) -> void:
	while body.get_ref() != null:  # until the body is gone, however long the server keeps it
		await get_tree().process_frame
	await get_tree().create_timer(12.0).timeout
	_blood.erase(s)
	if not is_instance_valid(s):
		return
	var f := create_tween()
	f.tween_property(s, "modulate", Color(1, 1, 1, 0), 3.0)
	f.tween_callback(s.queue_free)


## Places something on the ground, under everyone's feet.
func add_below(n: Node2D) -> void:
	add_child(n)
	move_child(n, _sorted.get_index())


## The view's magnification: ten percent a notch, between ZOOM_MIN and ZOOM_MAX, gliding there.
func set_zoom(z: float) -> void:
	var to := clampf(z, ZOOM_MIN, ZOOM_MAX)
	if is_equal_approx(to, zoom):
		return
	zoom = to
	if _zoom_tween:
		_zoom_tween.kill()
	_zoom_tween = create_tween()
	_zoom_tween.tween_property(_camera, "zoom", Vector2(zoom, zoom), ZOOM_GLIDE)
	_stream(true)  # the ground a wider view needs is fetched now, not after the black edges show
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS)
	cfg.set_value("view", "zoom", zoom)
	cfg.save(SETTINGS)


func _read_zoom() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS) == OK:
		zoom = clampf(float(cfg.get_value("view", "zoom", 1.0)), ZOOM_MIN, ZOOM_MAX)
		_camera.zoom = Vector2(zoom, zoom)


func add_sorted(n: Node2D) -> void:
	_sorted.add_child(n)


func effect(kind: String, at: Vector2, radius: float, follow: Node2D = null) -> void:
	_air.add_child(Fx.make(kind, at, radius, Vector2.RIGHT, follow))


func despawn(id: int) -> void:
	clear_copies(id)
	if id == target_id:
		target_id = 0
	if actors.has(id):
		if _hover == actors[id]:
			_hover = null
		actors[id].queue_free()
		actors.erase(id)


func move(data: Dictionary) -> void:
	var actor: Actor = actors.get(int(data.id))
	if actor:
		actor.follow(data.path, data.speed, data.get("gait", "walk"))


func jump(data: Dictionary) -> void:
	var a: Actor = actors.get(int(data.id))
	if a:
		a.leap(Vector2(data.from[0], data.from[1]), Vector2(data.to[0], data.to[1]), float(data.ms) / 1000.0, float(data.get("height", 0)))
		Sound.play("leap", _far(a), -3.0)
		if a == me():
			_place_marker(Vector2(data.to[0], data.to[1]), true)  # the place he is really going to


## How far that player's weapon reaches now: the staff has grown, or shrunk back.
func stance(data: Dictionary) -> void:
	var a: Actor = actors.get(int(data.id))
	if a:
		a.set_reach(float(data.reach))


## The least a copy's place may be from another copy's, or from him, in tiles. It glides up to its place
## without quite touching it, so this is a little over the 1.5 tiles that are promised.
const COPY_GAP := 1.65

## The least room two of them must have on screen as well: 80 px across, or 150 px down. Tiles alone
## are not enough, because a tile behind him lands on his back on screen.
const SCREEN_X := 84.0
const SCREEN_Y := 156.0

## How far from the fight a copy looks for its place.
const COPY_R_MIN := 2.0
const COPY_R_MAX := 3.5

## Where a copy starts looking for its place: uneven angles and radii, so no two begin the same way.
const COPY_ANGLES := [0.35, 2.15, 3.55, 4.75, 5.60, 1.35]

## The blows a copy chooses between, in turn, so the same swing never comes twice running.
const COPY_BLOWS := ["attack", "attack2", "sweep", "attack3"]


## Copies of the Monkey King are on the field, or gone. They live in the same sorted layer as every
## actor, so the ground never covers them and they pass in front of and behind people like anyone else.
func clones(data: Dictionary) -> void:
	var id := int(data.id)
	clear_copies(id)
	var a: Actor = actors.get(id)
	if not is_instance_valid(a) or int(data.n) <= 0:
		return
	var home := Vector2(float(data.get("x", a.tile.x)), float(data.get("y", a.tile.y)))
	var spots := _copy_spots(home, a.tile, mini(int(data.n), COPY_ANGLES.size()))
	var made: Array[AnimatedSprite2D] = []
	for i in spots.size():
		var g := AnimatedSprite2D.new()
		g.centered = false
		g.sprite_frames = a._sprite.sprite_frames
		g.offset = a._sprite.offset
		g.modulate = Color(1.0, 0.86, 0.5, 0.8)
		g.set_meta("turn", i)                        # which blow it starts on
		g.set_meta("busy", 0.0)                      # seconds left of its own swing
		g.set_meta("idle_at", float(i) * 0.23)       # each one's idle starts somewhere else
		g.set_meta("row", Iso.row(a._angle))
		g.position = Iso.to_screen(spots[i])
		_sorted.add_child(g)
		made.append(g)
	_ghosts[id] = made


func clear_copies(id: int) -> void:
	for g: AnimatedSprite2D in _ghosts.get(id, []):
		g.queue_free()
	_ghosts.erase(id)


## The copies stand around the fight, not around his feet: around the beast he is fighting when he
## has one, and around him when he has not. Each one faces the fight from where it stands, follows
## at its own pace, and plays its own animation.
func _follow_copies(delta: float) -> void:
	var gone: Array[int] = []
	for id: int in _ghosts.keys():
		var a: Actor = actors.get(id)
		if not is_instance_valid(a):  # he left the map or died: his copies go with him
			gone.append(id)
			continue
		var home := _copies_home(a)
		var ghosts: Array = _ghosts[id]
		var taken: Array[Vector2] = []
		for i in ghosts.size():
			var g: AnimatedSprite2D = ghosts[i]
			if not is_instance_valid(g):
				continue
			# it keeps the place it has while that place is still a good one: no flip-flopping
			var spot: Vector2 = g.get_meta("spot", Vector2(INF, INF))
			if spot.x == INF or spot.distance_to(home) > 4.2 or not _copy_spot_free(spot, taken, a.tile):
				spot = _next_spot(home, a.tile, taken, i, Iso.to_tile(g.position))
				g.set_meta("spot", spot)
			var want := Iso.to_screen(spot)
			var next: Vector2 = g.position.lerp(want, clampf(delta * (3.0 + 1.2 * i), 0.0, 1.0))
			# it walks straight to its place, and the place itself keeps every gap: being pushed off the
			# others on the way left it stuck between two of them, never reaching the free place
			var at := Iso.to_tile(next)
			g.position = Iso.to_screen(at)
			taken.append(spot)
			var here := at
			var dir := home - here
			if dir.length() < 0.05:
				dir = Vector2.RIGHT.rotated(float(i))
			var row := Iso.row(Iso.angle(dir))
			g.set_meta("row", row)
			var busy := float(g.get_meta("busy", 0.0)) - delta
			if busy > 0.0:
				g.set_meta("busy", busy)
				continue
			g.set_meta("busy", 0.0)
			var anim := "idle_%d" % row
			if a.is_walking():
				anim = "walk_%d" % row if g.sprite_frames.has_animation("walk_%d" % row) else anim
			elif i == 1 and int(Time.get_ticks_msec() / 1000) % 7 == 0 and g.sprite_frames.has_animation("look_%d" % row):
				anim = "look_%d" % row  # one of them looks about now and then
			if not g.sprite_frames.has_animation(anim):
				continue
			if g.animation != anim:
				g.play(anim)
				g.speed_scale = 1.0
				g.frame = int(g.get_meta("idle_at", 0.0) * g.sprite_frames.get_animation_speed(anim)) % maxi(1, g.sprite_frames.get_frame_count(anim))
	for id: int in gone:
		clear_copies(id)


## The roomiest place on screen for this copy: 24 angles at 5 radii from 2.0 to 3.5 around the fight.
## A place that keeps every gap wins; if none does, the least crowded one is taken rather than an
## unchecked default, so two copies are never left stuck together.
func _next_spot(home: Vector2, player: Vector2, taken: Array[Vector2], i: int, from: Vector2) -> Vector2:
	var best := home + Vector2(cos(COPY_ANGLES[i % COPY_ANGLES.size()]), sin(COPY_ANGLES[i % COPY_ANGLES.size()])) * COPY_R_MAX
	var best_room := -1.0
	var best_free := best
	var best_free_room := -1.0
	for step in 24:
		var a: float = TAU * float(step) / 24.0
		for k in 5:
			var r := COPY_R_MIN + (COPY_R_MAX - COPY_R_MIN) * float(k) / 4.0
			var spot := home + Vector2(cos(a), sin(a)) * r
			var room := _screen_room(spot, taken, player)
			if room > best_room + 0.001 or (absf(room - best_room) <= 0.001 and spot.distance_to(from) < best.distance_to(from)):
				best_room = room
				best = spot
			if room >= 1.0 and spot.distance_to(player) >= COPY_GAP and _tiles_clear(spot, taken):
				if room > best_free_room:
					best_free_room = room
					best_free = spot
	if best_free_room >= 0.0:
		return best_free
	return best


## Whether a place keeps the tile gap from the copies already placed.
func _tiles_clear(spot: Vector2, taken: Array[Vector2]) -> bool:
	for t: Vector2 in taken:
		if spot.distance_to(t) < COPY_GAP:
			return false
	return true


## The tightest room a place has on screen from him and the copies placed: 1.0 is exactly clear.
func _screen_room(spot: Vector2, taken: Array[Vector2], player: Vector2) -> float:
	var here := Iso.to_screen(spot)
	var room := maxf(absf(here.x - Iso.to_screen(player).x) / SCREEN_X, absf(here.y - Iso.to_screen(player).y) / SCREEN_Y)
	for t: Vector2 in taken:
		var there := Iso.to_screen(t)
		room = minf(room, maxf(absf(here.x - there.x) / SCREEN_X, absf(here.y - there.y) / SCREEN_Y))
	return room


## Where each copy stands: around the fight, at least COPY_GAP from every other copy and from him.
## An angle that crowds someone is given up for the next one rather than accepted.
func _copy_spots(home: Vector2, player: Vector2, n: int) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for i in n:
		var a: float = COPY_ANGLES[i % COPY_ANGLES.size()]
		var r := 2.05 + 0.18 * float(i % 3)
		var spot := home + Vector2(cos(a), sin(a)) * r
		var tries := 0
		while tries < 40 and not _copy_spot_free(spot, out, player):
			tries += 1
			a += 0.37
			r = 2.05 + 0.15 * float(tries % 5)
			spot = home + Vector2(cos(a), sin(a)) * r
		out.append(spot)
	return out


## Whether a spot keeps its distance from the copies already placed and from him.
func _copy_spot_free(spot: Vector2, taken: Array[Vector2], player: Vector2) -> bool:
	if not _room_free(spot, player):
		return false
	for t in taken:
		if not _room_free(spot, t):
			return false
	return true


## Whether one place keeps both gaps from one other: 1.5 tiles, and room on screen.
func _room_free(spot: Vector2, other: Vector2) -> bool:
	return spot.distance_to(other) >= COPY_GAP and screen_clear(spot, other)


## Two places are clear on screen when they are 80 px apart across, or 150 px apart down.
static func screen_clear(a: Vector2, b: Vector2) -> bool:
	var sa := Iso.to_screen(a)
	var sb := Iso.to_screen(b)
	return absf(sa.x - sb.x) >= SCREEN_X or absf(sa.y - sb.y) >= SCREEN_Y


## Where the copies gather: the beast he is fighting, or him when there is none.
func _copies_home(a: Actor) -> Vector2:
	var best: Actor
	var far := 6.0
	for m: Actor in actors.values():
		if not m.is_monster() or not m.is_alive():
			continue
		var d := m.tile.distance_to(a.tile)
		if d < far:
			best = m
			far = d
	return best.tile if best else a.tile


## One copy starts its own swing early enough that the blow lands when its copy message arrives.
func _copy_swing(g: AnimatedSprite2D, after: float, model: String) -> void:
	if not is_instance_valid(g) or g.sprite_frames == null:
		return
	var anim: String = COPY_BLOWS[int(g.get_meta("turn", 0)) % COPY_BLOWS.size()]
	g.set_meta("turn", int(g.get_meta("turn", 0)) + 1)
	var first := "%s_0" % anim
	var dur := 0.4
	if g.sprite_frames.has_animation(first):
		var frames := g.sprite_frames.get_frame_count(first)
		dur = float(frames) / maxf(1.0, g.sprite_frames.get_animation_speed(first))
	var lead := Sprites.hit(model, anim) * dur
	var wait := maxf(0.0, after - lead)
	get_tree().create_timer(wait).timeout.connect(func() -> void:
		if not is_instance_valid(g):
			return
		var row := int(g.get_meta("row", 0))
		var name := "%s_%d" % [anim, row]
		if not g.sprite_frames.has_animation(name):
			name = first
		if not g.sprite_frames.has_animation(name):
			return
		g.play(name)
		g.speed_scale = 1.0
		g.set_meta("busy", dur)
	)


## A blow is coming: draw where it will land, or take the warning away when it is cancelled.
func mark(data: Dictionary) -> void:
	var id := int(data.id)
	if _marks.has(id):
		_marks[id].queue_free()
		_marks.erase(id)
	if int(data.ms) <= 0:
		return
	var m := SlamMark.new()
	m.radius = float(data.get("radius", 1.0))
	m.total = maxf(float(data.ms) / 1000.0, 0.05)
	m.left = m.total
	m.position = Iso.to_screen(Vector2(data.at[0], data.at[1]))
	_marks[id] = m
	add_below(m)
	var by: Actor = actors.get(int(data.by))
	if by and by.info.get("class", "") == "monkey_king":
		by.slam(m.total, m.total)  # the warning is the wind-up; the blow lands when it ends


func look(data: Dictionary) -> void:
	var a: Actor = actors.get(int(data.id))
	if a:
		a.dress(data.helm)
		a.set_guild(data.guild)


## The sign over quest givers follows what the player can do there.
func refresh_marks() -> void:
	for a: Actor in actors.values():
		if a.is_npc() and a.info.npc.role == "quest":
			a.mark(session.quest_mark())


func drop(data: Dictionary) -> void:
	var d := Drop.new()
	var title := "%d Gold" % int(data.gold) if data.has("gold") else String(session.item(data.item).get("name", data.item)) + (" x%d" % int(data.n) if int(data.get("n", 1)) > 1 else "")
	d.setup(data, title)
	drops[int(data.id)] = d
	_sorted.add_child(d)


func drop_gone(id: int) -> void:
	if drops.has(id):
		if _hover_drop == drops[id]:
			_hover_drop = null
		drops[id].queue_free()
		drops.erase(id)


func _far(a: Actor) -> float:
	return a.tile.distance_to(me().tile) if me() else 0.0


func _step(a: Actor) -> void:
	if not a.is_player():
		return
	var row: String = map.tiles[clampi(int(a.tile.y), 0, int(map.height) - 1)]
	var ground_: String = map.legend[row[clampi(int(a.tile.x), 0, int(map.width) - 1)]].tile
	var kind := "wood" if ground_ == "deck" else "grass" if ground_ == "grass" else "stone"
	Sound.play("step_" + kind, _far(a), -15.0 if a == me() else -20.0, 0.12)


## The voice of a beast.
func _growl(a: Actor, gain := -4.0) -> void:
	if a.is_monster():
		Sound.any({"moon_fox": "fox", "shadow_panther": "panther", "grey_wolf": "wolf", "sand_scorpion": "scorpion", "ember_tiger": "tiger", "dusk_bear": "bear"}.get(a.info.monster, "wood"), _far(a), gain)


func skill(data: Dictionary) -> void:
	var from: Actor = actors.get(int(data.id))
	if from == null:
		return
	var s := session.skill(data.skill)
	var to: Actor = actors.get(int(data.get("target", 0)))
	var at := Iso.to_screen(Vector2(data.at[0], data.at[1]))
	var aim := at - from.position if at.distance_to(from.position) > 4.0 else Vector2.RIGHT.rotated(randf() * TAU)
	var delay := 0.0
	var fx: String = s.fx
	if data.has("leap"):
		var end := Vector2(data.leap[0], data.leap[1])
		delay = clampf(from.tile.distance_to(end) / 22.0, 0.08, 0.35)
		from.leap(from.tile, end, delay)
		Sound.play("leap", _far(from))
		var swing_in := func() -> void:
			if is_instance_valid(from):
				from.swing(to if is_instance_valid(to) else from, 420.0)
		get_tree().create_timer(delay).timeout.connect(swing_in)
	elif s.kind in ["buff", "heal"]:
		pass
	else:
		if s.kind == "sweep":
			from.spin(0.65)
			delay = 0.2
		elif s.kind == "cleave":
			delay = from.cleave(minf(float(data.ms), 700.0) / 1000.0)
		else:
			delay = from.swing(to if to else from, minf(float(data.ms), 700.0))
	var show := func() -> void:
		if not is_instance_valid(from):
			return
		var own: bool = s.kind in ["buff", "heal", "sweep"]
		var hit := func() -> void:
			_air.add_child(Fx.make(fx, from.position if own else at, float(s.get("radius", 1.2)), aim, from if s.kind in ["buff", "heal"] else null))
			_skill_sound(s, _far(from))
			for h: Dictionary in data.hits:
				var v: Actor = actors.get(int(h.id))
				if v:
					_land(v, {"target": h.id, "damage": h.damage, "hp": h.hp, "crit": h.crit} if h.has("crit") else {"target": h.id, "damage": h.damage, "hp": h.hp}, from)
		if s.kind in ["strike", "blast"] and s["class"] in ["mage", "archer"] and is_instance_valid(to):
			var b := Bolt.new()
			_air.add_child(b)
			b.fly(from.chest() + Vector2(0, -50), to, hit, s["class"] == "archer", Color(1.0, 0.45, 0.1) if fx == "fire" else Color(0.2, 0.45, 1.0), 1.5)
			Sound.play("bow" if s["class"] == "archer" else "bolt", _far(from))
		else:
			hit.call()
	if delay > 0.0:
		get_tree().create_timer(delay).timeout.connect(show)
	else:
		show.call()
	# the copies strike with him, each a stagger after the last: their swings start early enough
	# that the blow lands as their own copy message arrives
	var ghosts: Array = _ghosts.get(int(data.id), [])
	if not ghosts.is_empty() and s.kind in ["strike", "blast", "sweep", "cleave"]:
		var gap := float(s.get("stagger_s", 0.09))
		var model: String = from.model()
		for i in ghosts.size():
			_copy_swing(ghosts[i], gap * float(i + 1), model)


func _skill_sound(s: Dictionary, far: float) -> void:
	match s.fx:
		"fire": Sound.any("fire", far)
		"slash", "whirl", "leap": Sound.any("clash", far)
		"frost": Sound.play("frost", far)
		"heal": Sound.play("heal", far)
		"shield", "aura", "wind": Sound.play("buff", far)
		"star": Sound.play("cast", far)
		"rain", "arrow": Sound.play("arrow_hit", far)
		_: Sound.play("bolt", far)


func attack(data: Dictionary) -> void:
	var from: Actor = actors.get(int(data.id))
	var to: Actor = actors.get(int(data.target))
	if from == null or to == null:
		return
	var delay := from.swing(to, float(data.ms))
	if from.is_monster():
		if randf() < 0.45:
			_growl(from)
	else:
		Sound.any("swing", _far(from), -6.0)
	var ranged: bool = from.info["class"] in ["mage", "archer"]
	get_tree().create_timer(delay).timeout.connect(func() -> void:
		if not is_instance_valid(from) or not is_instance_valid(to):
			return
		if ranged:
			_bolt(from, to, data)
		else:
			_land(to, data, from))


func _bolt(from: Actor, to: Actor, data: Dictionary) -> void:
	var orb := Bolt.new()
	_air.add_child(orb)
	var archer: bool = from.info["class"] == "archer"
	orb.fly(from.chest() + Vector2(0, 0 if archer else -60), to, _land.bind(to, data, from), archer)
	Sound.play("bow" if archer else "bolt", _far(from), -5.0)


func _land(to: Actor, data: Dictionary, from: Actor = null) -> void:
	if not is_instance_valid(to):
		return
	if to.is_alive():
		if is_instance_valid(from):
			to.last_hit_by = int(from.info.id)
		if int(data.hp) <= 0:
			to.set_health(0)  # he falls, and the sound, the credit and the mark come with it
		else:
			to.set_health(int(data.hp))
			to.struck()
	var mine: bool = int(data.target) == self_id
	var crit: bool = data.has("crit")
	Sound.any("wood" if to.is_monster() and to.info.monster == "training_dummy" else "hit", _far(to), -1.0 if crit else -5.0)
	if mine:
		Sound.any("hurt", 0.0, -7.0)
	elif randf() < 0.25:
		_growl(to, -8.0)
	var text := ("CRIT -%d" if crit else "-%d") % int(data.damage)
	float_text(to.position + Vector2(randf_range(-26, 26), -190), text, Color("ff6a5a") if mine else Color("ff7a4a") if crit else Color.WHITE, 21 if crit else 17)
## One copy's blow, one after another after his own: its own number, in the copies' colour, on the
## target he struck, with the health the server says is left.
func copy(data: Dictionary) -> void:
	var to: Actor = actors.get(int(data.target))
	if not is_instance_valid(to) or not to.is_alive():  # the blow outlives the thing it hit
		return
	to.last_hit_by = int(data.get("id", 0))  # the player the copy belongs to
	to.set_health(int(data.hp))
	to.struck()
	float_text(to.position + Vector2(randf_range(-34, 34), -150), "-%d" % int(data.damage), Color(1.0, 0.86, 0.5), 13)


## The rest of a run of blows: each round its own numbers, a step above the last so the eye can
## count them, in the skill's colour.
func strike(data: Dictionary) -> void:
	var round := int(data.get("round", 1))
	for h: Dictionary in data.get("hits", []):
		var to: Actor = actors.get(int(h.id))
		if to == null or not to.is_alive():
			continue
		to.last_hit_by = int(data.get("id", 0))  # the player the run of blows belongs to
		to.set_health(int(h.hp))
		to.struck()
		var crit: bool = h.get("crit", false)
		float_text(to.position + Vector2(randf_range(-30, 30), -196 + round * 7),
			("CRIT -%d" if crit else "-%d") % int(h.damage),
			Color("ffb347") if crit else Color("ffd76a"), 15 if not crit else 18)


func float_text(at: Vector2, text: String, color: Color, size := 18) -> void:
	var l := UiSkin.label(text, size, color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 9)
	l.add_theme_color_override("font_outline_color", Color(0.08, 0.02, 0.02, 0.95))
	l.size = Vector2(400, 60)
	l.position = at - Vector2(200, 30)
	l.pivot_offset = Vector2(200, 30)
	l.scale = Vector2.ONE * 1.5
	_air.add_child(l)
	var t := l.create_tween()
	t.tween_property(l, "scale", Vector2.ONE, 0.14)
	t.parallel().tween_property(l, "position:y", l.position.y - 90, 1.0).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.parallel().tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.6)
	t.tween_callback(l.queue_free)


## The death notice arrives with the killing blow; the fall waits for the blow to land.
func die(id: int) -> void:
	if id == target_id:
		target_id = 0
	get_tree().create_timer(1.2).timeout.connect(func() -> void:
		var a: Actor = actors.get(id)
		if a and a.get_meta("dead", false):
			a.fall())  # already down is fine: the fall happens once
	if actors.has(id):
		actors[id].set_meta("dead", true)


func health(data: Dictionary) -> void:
	var a: Actor = actors.get(int(data.id))
	if a:
		a.set_health(int(data.hp), int(data.max_hp), int(data.level))


func level_up(data: Dictionary) -> void:
	health(data)
	var a: Actor = actors.get(int(data.id))
	if a:
		Sound.play("level_up", _far(a))
		float_text(a.position + Vector2(0, -250), "LEVEL UP!", Color("ffe07a"), 28)
		var ring := Bolt.new()
		_air.add_child(ring)
		ring.burst(a)


func actor_at(point: Vector2) -> Actor:
	var best: Actor
	for a: Actor in actors.values():
		if a.is_monster() and a.is_alive() and not a.has_meta("dead") and a.contains(point) and (best == null or a.position.y > best.position.y):
			best = a
	return best


func request_attack(actor: Actor) -> void:
	target_id = int(actor.info.id)
	Net.send("attack", {"id": target_id})


## The person under a point. Two of them can stand so close that their boxes overlap, so the one
## drawn in front wins, as it does for the beasts in actor_at, and an exact tie goes to the lower id:
## the same person is picked every time, not whoever the dictionary happens to hand out first.
func npc_at(point: Vector2) -> Actor:
	var best: Actor
	for a: Actor in actors.values():
		if not a.is_npc() or not a.contains(point):
			continue
		if best == null or a.position.y > best.position.y or (is_equal_approx(a.position.y, best.position.y) and int(a.info.id) < int(best.info.id)):
			best = a
	if best:
		return best
	# a market stall answers for its keeper
	for r in _stalls:
		if r.has_point(point):
			var keeper: Actor
			for a: Actor in actors.values():
				if not a.is_npc() or a.info.npc.role != "shop":
					continue
				var far := a.position.distance_to(r.get_center())
				if keeper == null or far < keeper.position.distance_to(r.get_center()) or (is_equal_approx(far, keeper.position.distance_to(r.get_center())) and int(a.info.id) < int(keeper.info.id)):
					keeper = a
			return keeper
	return null


func drop_at(point: Vector2) -> Drop:
	for d: Drop in drops.values():
		if d.contains(point):
			return d
	return null


## Closest thing on the ground that this player may take.
func pick_nearest() -> bool:
	var best: Drop
	for d: Drop in drops.values():
		if int(d.info.get("owner", 0)) not in [0, self_id]:
			continue
		var far := Vector2(d.info.x, d.info.y).distance_to(me().tile)
		if far < 9.0 and (best == null or far < Vector2(best.info.x, best.info.y).distance_to(me().tile)):
			best = d
	if best:
		target_id = 0
		Net.send("pickup", {"id": int(best.info.id)})
	return best != null


func talk(npc: Actor) -> void:
	target_id = 0
	Net.send("talk", {"id": int(npc.info.id)})


## Casts at the current target, or lets the server pick the closest enemy.
func cast(name: String) -> void:
	var s := session.skill(name)
	if s.kind in ["strike", "blast", "leap"]:
		var a: Actor = actors.get(target_id)
		if a == null or not a.is_alive() or a.has_meta("dead"):
			target_id = 0
			for b: Actor in actors.values():
				if b.is_monster() and b.is_alive() and not b.has_meta("dead") and b.tile.distance_to(me().tile) < 10.0 and (target_id == 0 or b.tile.distance_to(me().tile) < actors[target_id].tile.distance_to(me().tile)):
					target_id = int(b.info.id)
	Net.send("cast", {"skill": name, "target": target_id})


func _build_ground() -> void:
	ground = Sprites.read_json("res://assets/world/%s.json" % map.id)
	var origin := Vector2(ground.origin[0], ground.origin[1])
	for c: Array in ground.chunks:
		var s := Sprite2D.new()
		s.centered = false
		s.position = Vector2(c[0], c[1]) * float(ground.chunk) - origin
		add_child(s)
		_chunks["res://assets/world/%s/%d_%d.webp" % [map.id, c[0], c[1]]] = s
	_stream(true)


## Keeps only the ground near the camera in memory.
func _stream(now := false) -> void:
	var middle := me().position if me() else Iso.to_screen(Vector2(map.spawn.x, map.spawn.y))
	var size := Vector2.ONE * float(ground.chunk)
	var near := get_viewport_rect().size / (2.0 * zoom)  # a zoomed-out view needs more ground
	for path: String in _chunks:
		var s: Sprite2D = _chunks[path]
		var gap := ((s.position + size / 2.0 - middle).abs() - size / 2.0 - near)
		var far := maxf(gap.x, gap.y)
		if s.texture:
			if far > 1400.0:
				s.texture = null
		elif far <= 0.0 or now and far < 100.0:
			s.texture = load(path)  # visible already: do not wait
		elif far < 700.0:
			match ResourceLoader.load_threaded_get_status(path):
				ResourceLoader.THREAD_LOAD_LOADED: s.texture = ResourceLoader.load_threaded_get(path)
				ResourceLoader.THREAD_LOAD_INVALID_RESOURCE: ResourceLoader.load_threaded_request(path)


func _build_objects() -> void:
	_window.shader = preload("res://assets/shaders/window.gdshader")
	var meta := Sprites.read_json("res://assets/world/objects.json")
	_objects = meta
	for o: Dictionary in map.objects + ground.scenery:
		var info: Dictionary = meta[o.type]
		var tex: Texture2D = load("res://assets/world/%s.png" % o.type)
		var anchor := Vector2(info.anchor[0], info.anchor[1])
		var at := Iso.to_screen(Vector2(o.x, o.y))
		if o.type.begins_with("stall") or o.type == "trade_table":
			_stalls.append(Rect2(at - anchor, tex.get_size()).grow(-20))
		if maxf(info.footprint[0], info.footprint[1]) <= 1.0:
			var s := _piece(tex, Rect2(Vector2.ZERO, tex.get_size()), at, anchor, 0.0)
			if tex.get_height() > 300:
				s.material = _window
				_tall.append(s)
			continue
		# wide things are cut into strips, each sorted by the ground line below it,
		# so people pass correctly in front of and behind long or large shapes
		var x := 0.0
		while x < tex.get_width():
			var w := minf(STRIP, tex.get_width() - x)
			var strip := _piece(tex, Rect2(x, 0, w, tex.get_height()), at, anchor, _ground_line(x + w / 2.0 - anchor.x, info.footprint))
			if o.type.begins_with("stall") or o.type.begins_with("hall") or o.type.begins_with("wall"):
				strip.material = _window
				_tall.append(strip)
			x += w


## Middle of a footprint (in pixels below its centre) at a horizontal offset.
func _ground_line(x: float, foot: Array) -> float:
	var w := float(foot[0])
	var h := float(foot[1])
	var reach := (w + h) * 32.0
	x = clampf(x, -reach, reach)
	var left := (h - w) * 16.0
	var front := minf(left + (x + reach) / 2.0, -left + (reach - x) / 2.0)
	var back := maxf(left - (x + reach) / 2.0, -left - (reach - x) / 2.0)
	return (front + back) / 2.0


func _piece(tex: Texture2D, region: Rect2, at: Vector2, anchor: Vector2, line: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.region_enabled = true
	s.region_rect = region
	s.position = at + Vector2(0, line)
	s.offset = Vector2(region.position.x - anchor.x, -anchor.y - line)
	_sorted.add_child(s)
	return s


## Tall things open a round window where they cover this player or someone close by.
func _part_trees(delta: float) -> void:
	var hidden: Array[Actor] = []
	for a: Actor in actors.values():
		if hidden.size() == 4 or not (a == me() or (a.is_alive() and a.tile.distance_to(me().tile) < 9.0)):
			continue
		for s in _tall:
			if s.position.y > a.position.y and Rect2(s.position + s.offset, s.region_rect.size).has_point(a.chest()):
				hidden.append(a)
				break
	for h: Array in _holes:  # [actor, chest, strength, ground line]
		h[2] = move_toward(h[2], 1.0 if is_instance_valid(h[0]) and h[0] in hidden else 0.0, delta * 4.0)
		if is_instance_valid(h[0]):
			h[1] = h[0].chest()
			h[3] = h[0].position.y
			hidden.erase(h[0])
	_holes = _holes.filter(func(h: Array) -> bool: return h[2] > 0.0)
	for a in hidden:
		if _holes.size() < 4:
			_holes.append([a, a.chest(), 0.01, a.position.y])
	var data: Array[Vector4] = []
	for i in 4:
		data.append(Vector4(_holes[i][1].x, _holes[i][1].y, _holes[i][2], _holes[i][3]) if i < _holes.size() else Vector4(0, 0, 0, 1e9))
	_window.set_shader_parameter("holes", data)


func _draw_marker() -> void:
	var t := 1.0 - _marker.modulate.a
	var ring := Color("ff6a5a") if _marker_red else Color("ffe08a")
	var tick := Color("ffb9a8") if _marker_red else Color("fff4c8")
	_marker.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	for k: float in [1.0, 0.55]:
		_marker.draw_arc(Vector2.ZERO, (34.0 - 16.0 * t) * k, 0, TAU, 40, ring, 3.0, true)
	for i in 4:
		var d := Vector2.from_angle(i * PI / 2.0 + t * 1.5)
		_marker.draw_line(d * (46.0 - 18.0 * t), d * (34.0 - 16.0 * t), tick, 4.0, true)


func request_move(tile: Vector2) -> void:
	target_id = 0
	Net.send("move", {"x": tile.x, "y": tile.y})
	_place_marker(tile, false)
	_marker_hold = false  # a walk's marker fades as it always did


## Puts the marker on a tile, red when nobody could stand there.
func _place_marker(tile: Vector2, hold: bool) -> void:
	_marker.position = Iso.to_screen(tile)
	_marker_red = not can_land(tile)
	_marker_hold = hold
	_marker.modulate.a = 1.0


## Whether a body could stand on this tile: on the map, on ground that holds one, clear of what is solid.
func can_land(tile: Vector2) -> bool:
	if tile.x < 0.0 or tile.y < 0.0:
		return false
	var rows: Array = map.get("tiles", [])
	if int(tile.y) >= rows.size() or int(tile.x) >= String(rows[int(tile.y)]).length():
		return false
	if map.legend[String(rows[int(tile.y)])[int(tile.x)]].get("blocked", false):
		return false
	for o: Dictionary in map.get("objects", []):
		var f: Array = _objects.get(o.type, {}).get("footprint", [1, 1])
		if absf(tile.x - float(o.x)) < float(f[0]) / 2.0 and absf(tile.y - float(o.y)) < float(f[1]) / 2.0:
			return false
	return true


## Shift runs, unless it is only a capital letter in a text field.
func _run_key() -> void:
	var on := Input.is_key_pressed(KEY_SHIFT) and not get_viewport().gui_get_focus_owner() is LineEdit
	if on != running:
		running = on
		Net.send("run", {"on": on})


func request_jump(tile: Vector2) -> void:
	target_id = 0
	Net.send("jump", {"x": tile.x, "y": tile.y})
	_place_marker(tile, true)  # drawn at once, and it waits on the ground until he lands


func _alive_actor(id: int) -> bool:
	var a: Actor = actors.get(id)
	return a != null and a.is_alive() and not a.has_meta("dead")


## The foe a held button may keep fighting: the one under the cursor when it is within the
## weapon's reach, or else the nearest one already in reach. Nil when there is none, so a
## held button never sends the character off towards a distant monster on its own.
func next_foe(hover: Actor) -> Actor:
	var me_ := me()
	if me_ == null:
		return null
	var best: Actor = null
	var best_far := INF
	for a: Actor in actors.values():
		if not a.is_monster() or not _alive_actor(int(a.info.id)):
			continue
		var far := a.tile.distance_to(me_.tile)
		if a == hover and far <= me_.reach + 0.6:
			return a
		if far <= me_.reach and far < best_far:
			best = a
			best_far = far
	return best


func _unhandled_input(event: InputEvent) -> void:
	if me() == null:
		return
	if event is InputEventMouseButton and event.pressed:
		var wheel: int = event.button_index
		if wheel == MOUSE_BUTTON_WHEEL_UP or wheel == MOUSE_BUTTON_WHEEL_DOWN:
			if get_viewport().gui_get_hovered_control() == null:  # a window or the chat scrolls itself
				set_zoom(zoom * (ZOOM_STEP if wheel == MOUSE_BUTTON_WHEEL_UP else 1.0 / ZOOM_STEP))
			return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_EQUAL, KEY_KP_ADD:
				set_zoom(zoom * ZOOM_STEP)
			KEY_MINUS, KEY_KP_SUBTRACT:
				set_zoom(zoom / ZOOM_STEP)
			KEY_HOME:
				set_zoom(1.0)
		return
	if not (event is InputEventMouseButton and event.pressed):
		return
	var button: int = event.button_index
	if button != MOUSE_BUTTON_LEFT and button != MOUSE_BUTTON_RIGHT:
		return
	get_viewport().gui_release_focus()  # clicking the world ends typing
	var at: Vector2 = make_input_local(event).position
	if button == MOUSE_BUTTON_LEFT and event.ctrl_pressed:
		request_jump(Iso.to_tile(at))  # Ctrl always jumps, also over a foe
		return
	var foe := actor_at(at)
	if foe and foe.is_monster():
		request_attack(foe)  # either button swings at the foe under the cursor
		return
	if button == MOUSE_BUTTON_RIGHT:
		return  # the right button fights and does nothing else
	var found := drop_at(at)
	if found:
		target_id = 0
		Net.send("pickup", {"id": int(found.info.id)})
		return
	var npc := npc_at(at)
	if npc:
		talk(npc)
		return
	_hold = HOLD_REPEAT
	request_move(Iso.to_tile(at))


func _process(delta: float) -> void:
	_follow_copies(delta)
	if me():
		_run_key()
	# keep walking toward the cursor while the button is held
	if _hold > 0.0:
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and not Input.is_key_pressed(KEY_CTRL):
			_hold -= delta
			if _hold <= 0.0:
				_hold = HOLD_REPEAT
				if get_viewport().gui_get_hovered_control() == null:
					request_move(Iso.to_tile(get_global_mouse_position()))
		else:
			_hold = 0.0
	# holding either button keeps the fight going, but only on a foe already at hand
	if not Input.is_key_pressed(KEY_CTRL):
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
			var next := next_foe(_hover)
			if next != null:
				if target_id != int(next.info.id):
					request_attack(next)
			elif not _alive_actor(target_id):
				target_id = 0  # nothing left to fight in reach: wait for the player
	if not _marker_hold:
		_marker.modulate.a = move_toward(_marker.modulate.a, 0.0, delta * 1.6)
	_marker.queue_redraw()
	var mouse := get_global_mouse_position()
	var on_ui := get_viewport().gui_get_hovered_control() != null
	var found: Drop = null if on_ui else drop_at(mouse)
	var over: Actor = null if on_ui else actor_at(mouse)
	if over == null and found == null and not on_ui:
		over = npc_at(mouse)
	if over != _hover:
		if _hover:
			_hover.hovered = false
		_hover = over
		if _hover:
			_hover.hovered = true
			if _hover.is_monster() and _hover.is_alive():
				target_id = int(_hover.info.id)  # hovering picks the target; a click is not needed
	if found != _hover_drop:
		if _hover_drop:
			_hover_drop.hovered = false
		_hover_drop = found
		if found:
			found.hovered = true
	if not on_ui:
		Input.set_default_cursor_shape(_over_enemy if over and over.is_monster() else Input.CURSOR_ARROW)
	_mood(delta)
	_stream()
	Sprites.warm()
	if me():
		_part_trees(delta)
		_camera.position = me().position + CENTER - Vector2(0, me().height() * 0.35)


## Music follows the place and the danger.
func _mood(delta: float) -> void:
	if me() == null:
		return
	var foe: Actor = actors.get(target_id)
	if foe and foe.info.get("boss", false):
		_calm = 8.0
	_calm = maxf(0.0, _calm - delta)
	var t := me().tile
	var city := t.x < 52.0 and t.y < 52.0
	Sound.music("battle" if _calm > 0.0 or map.get("instance", false) else "city" if city else "field", true)
