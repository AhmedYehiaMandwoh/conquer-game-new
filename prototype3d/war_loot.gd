class_name WarLoot
extends Node3D
## What lies on the ground of Bellfall at its true size, the list of what is within reach, and taking it.
## war.gd owns one of these. Places come from assets/war/server.json, the shapes from tools/export_loot.py.
## Until the server decides a match, roll() stands in for it; lay() and take() are what it will call then.

const A := "res://assets/war/loot/"
const REACH := 2.3
const ROWS := 7
const SIZE := 1.12           ## he is that much larger than life, and so are his things
const TINTS := [Color("d8d2c4"), Color("e6e0d2"), Color("6fb4ff"), Color("ffc24a")]   ## by level: plain, rare, legendary
const CHANCE := {1: [70, 27, 3], 2: [55, 35, 10], 3: [30, 45, 25]}                       ## a place's strength: how often each level, percent
const KINDS := [["weapon", 16], ["helmet", 13], ["armor", 13], ["boots", 10], ["potion_hp", 20], ["potion_mp", 10], ["gourd", 8], ["star_iron", 10]]
const GEAR := {"weapon": ["pole_1", "pole_2", "pole_3"], "helmet": ["helmet_iron", "helmet_monkey_1", "helmet_monkey_2"],
	"armor": ["armor_padded", "armor_monkey_1", "armor_monkey_2"], "boots": ["boots_hide", "boots_monkey_1", "boots_monkey_2"]}
## What each level gives in a match: 1 weak, 2 middling, 3 strong. The city's own numbers are in content.json and stay as they are.
const GIVES := {"weapon": [{"attack": 4}, {"attack": 16, "crit": 0.03}, {"attack": 32, "crit": 0.06}],
	"helmet": [{"defense": 6, "hp": 20, "attack": 1}, {"defense": 13, "hp": 50, "attack": 5}, {"defense": 22, "hp": 90, "attack": 10}],
	"armor": [{"defense": 9, "hp": 30, "attack": 1}, {"defense": 19, "hp": 75, "attack": 5}, {"defense": 32, "hp": 130, "attack": 10}],
	"boots": [{"defense": 3, "speed": 0.03}, {"defense": 7, "speed": 0.06, "attack": 2}, {"defense": 12, "speed": 0.12, "attack": 5}]}
## The swords: quicker than a staff and surer, but he has to come nearer.
const SWORDS := {"sword_2": {"name": "Bellguard Sword", "slot": "weapon", "price": 420, "level": 2, "text": "Straight steel from the watch of Bellfall.", "classes": ["monkey_king"], "attack": 15, "crit": 0.08, "reach": 0.7},
	"sword_3": {"name": "Cloudrift Sword", "slot": "weapon", "price": 1900, "level": 3, "text": "Dark steel, with clouds of gold let into it.", "classes": ["monkey_king"], "attack": 30, "crit": 0.14, "reach": 1.1}}
const LAID := Transform3D(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(-0.35, 0.035, 0))      ## a sword flat on the ground
const GOURDS := ["gourd_tiger", "gourd_stone", "gourd_wind", "gourd_hawk", "gourd_fury"]
const WORN := ["weapon", "helmet", "armor", "boots"]
## what each level of armour is made of, in place of steel and gold
const MADE := {1: {"steel": "old", "gold": "leather", "plume": "sack", "red": "sack", "cloth_r": "sack"}, 2: {"gold": "steel", "red": "blued", "cloth_r": "blued", "dark": "blued"}, 3: {"steel": "gold", "gold": "red"}}

var war: Node3D
var lying := {}              ## id -> {id, item, n, look, node, at}
var near := []               ## what he can reach now, best things first
var picked := 0              ## the id he looks at
var done := false
var boxes := {}              ## what beaten fighters left: id -> {id, name, at, node, lid, open, things}
var box := 0                 ## the coffer he looks at, or 0
var working := 0             ## the chest being opened now: a supply drop takes its time
var worked := 0.0
var chosen := 0              ## which of the things in it, by id
var _next := 1
var _parts := {}
var _mats := {}
var _halo := {}
var _wait := 0.0
var _panel: PanelContainer
var _rows: VBoxContainer
var _shown := ""
var _worn := []              ## the squares over the bag that show what he wears


func build() -> void:
	war.spec.merge(JSON.parse_string(FileAccess.get_file_as_string(A + "materials.json")))
	for k: String in ["helmet", "plume", "bow", "quiver", "pole", "flask", "gourd", "plate", "boots", "pouch", "coffer", "coffer_lid", "drop", "drop_lid", "drop_lantern", "drop_spent"]:
		var root: Node = load(A + k + ".glb").instantiate()
		_parts[k] = []
		for q: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			_parts[k].append([q.mesh, q.mesh.surface_get_material(0).resource_name.trim_prefix("x_")])
		root.free()
	for k: String in SWORDS:
		_parts[k] = [[Arms.shape(k)[0], k]]
	war.spec["old"] = {"type": "plain", "color": "8a7460", "rough": 0.5, "metal": 0.3}   # the first level: boiled leather and old iron
	war.spec["blued"] = {"type": "plain", "color": "1f3f86", "rough": 0.45}                  # the second: clean steel and blue
	war.spec["leather"] = {"type": "plain", "color": "7d4b2a", "rough": 0.6}
	_screen()
	_wardrobe()
	for i in 2:                                    # the floors must stand before things are laid on them
		await get_tree().physics_frame
	var file: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/war/server.json"))
	var r := RandomNumberGenerator.new()
	if OS.get_cmdline_user_args().is_empty():
		r.randomize()
	else:
		r.seed = 7                                 # the checks find the same things every time
	for p: Dictionary in file.loot:
		var got := roll(r, int(p.strength))
		var at := Vector3(p.at[0], p.at[2], p.at[1])
		var turn := r.randf() * TAU
		if _firm(at):
			lay(got[0], got[1], at, got[2], turn)
	for f: Array in [[Vector3(war.spot(104, 68.3).x, 4.9, war.spot(104, 68.3).y), 2.6], [Vector3(216.2, 7.3, 161.2), 0.5]]:
		var had := []                              # nobody falls yet: two coffers stand where the drawing has them
		for kind: String in WORN:
			var level := r.randi_range(1, 2)
			had.append({"item": GEAR[kind][level], "n": 1, "look": ""} if kind != "weapon" else arm(level, r))
		had.append_array([{"item": "potion_hp", "n": r.randi_range(2, 5), "look": ""}, {"item": "potion_mp", "n": r.randi_range(1, 3), "look": ""}, {"item": "star_iron", "n": r.randi_range(3, 8), "look": ""}])
		fell("Fallen Fighter", had, f[0], f[1])
	done = true
	print("WAR things on the ground %d" % lying.size())


## Everyone begins with nothing but a bamboo pole. It stays in the match: main game's own bag is not read here.
func begin() -> void:
	for slot: String in GEAR:
		for k in 3:
			var i: Dictionary = Net.game.catalog.items[GEAR[slot][k]]
			for what: String in ["attack", "defense", "hp", "crit"]:
				i.erase(what)
			i.merge(GIVES[slot][k], true)
			i.level = k + 1
	for k: String in SWORDS:
		Net.game.catalog.items[k] = SWORDS[k].duplicate()
	Net.own.gear = {"weapon": "pole_1"}
	Net.own.forge = 0
	Net.own["look"] = ""
	Net.own.gold = 0
	for i in Net.own.bag.size():
		Net.own.bag[i] = {"n": 0}                 # not {}: Session.amount("") reads n of an empty square
	Net.session.receive("bag", Net._bag())
	Net.refit()


## What a place holds: [item, how many, its shape]
func roll(r: RandomNumberGenerator, strength: int) -> Array:
	var k := r.randi() % 100
	var kind := ""
	for q: Array in KINDS:
		k -= int(q[1])
		if k < 0:
			kind = q[0]
			break
	if GEAR.has(kind):
		var c: Array = CHANCE[strength]
		var d := r.randi() % 100
		var level := 0 if d < c[0] else 1 if d < c[0] + c[1] else 2
		if kind == "weapon":                       # a bare pole he has: a weapon found is always a better one
			level = maxi(level, 1)
		if kind == "weapon":
			var a := arm(level, r)
			return [a.item, 1, a.look]
		return [GEAR[kind][level], 1, ""]
	match kind:
		"gourd": return [GOURDS[r.randi() % GOURDS.size()], 1, ""]
		"star_iron": return [kind, r.randi_range(2, 5), ""]
	return [kind, r.randi_range(1, 3), ""]


## A weapon of this level (1 or 2, the middling and the strong): a sword, or a staff, which may look like a bow.
static func arm(level: int, r: RandomNumberGenerator) -> Dictionary:
	var what: String = ["sword", "bow", "pole"][r.randi() % 3]
	return {"item": "sword_%d" % (level + 1) if what == "sword" else GEAR.weapon[level], "n": 1, "look": "" if what == "sword" else what}


func level_of(item: String) -> int:
	if SWORDS.has(item):
		return int(SWORDS[item].level)
	for k: String in GEAR:
		if item in GEAR[k]:
			return GEAR[k].find(item) + 1
	return 0


# ---------------------------------------------------------------- on the ground
func _mat(name_: String) -> Material:
	if SWORDS.has(name_):
		return Arms.shape(name_)[1]
	if name_ in ["potion_hp", "potion_mp"]:
		if not _mats.has(name_):
			var m := StandardMaterial3D.new()
			m.albedo_color = Color("c0201c") if name_ == "potion_hp" else Color("1f56c8")
			m.roughness = 0.1
			m.metallic_specular = 0.8
			m.emission_enabled = true
			m.emission = m.albedo_color
			m.emission_energy_multiplier = 0.25
			_mats[name_] = m
		return _mats[name_]
	return war.houses.mat(name_)


func _shape(item: String, n: int, look: String) -> Node3D:
	var o := Node3D.new()
	var level := level_of(item)
	var put := func(k: String, at: Transform3D) -> void:
		for p: Array in _parts[k]:
			var m := MeshInstance3D.new()
			m.mesh = p[0]
			var made: String = MADE[level].get(p[1], p[1]) if level and k not in ["quiver", "plume"] else p[1]
			m.material_override = _mat(item if made == "potion" else made)
			m.transform = at
			m.visibility_range_end = 48.0
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k in ["helmet", "plate", "boots", "pouch"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.add_child(m)
	var at := Transform3D()
	var slot: String = Net.game.catalog.items[item].slot
	match slot:
		"weapon":
			put.call(item if SWORDS.has(item) else look if look != "" else "pole", LAID if SWORDS.has(item) else at)
			if look == "bow":
				put.call("quiver", Transform3D(Basis(Vector3.UP, 0.3), Vector3(-0.3, 0, 0.28)))
		"helmet":
			put.call("helmet", Transform3D(Basis(), Vector3(0, 0.10, 0)))
			if level == 3:
				put.call("plume", Transform3D(Basis(), Vector3(0, 0.10, 0)))
		"armor": put.call("plate", at)
		"boots": put.call("boots", at)
		"gourd": put.call("gourd", Transform3D(Basis(Vector3.RIGHT, 1.45), Vector3(0, 0.07, 0)))
		"material": put.call("pouch", at)
		_:
			for i in mini(n, 3):
				put.call("flask", Transform3D(Basis(), [Vector3.ZERO, Vector3(0.15, 0, 0.05), Vector3(0.05, 0, 0.16)][i]))
	var h := MeshInstance3D.new()                  # a faint light under it, coloured by its level, seen only from near
	var wide := 0.45 if slot in ["potion", "gourd"] else 1.2 if slot == "weapon" else 0.75
	h.mesh = _light(level)
	h.scale = Vector3(wide, 1, wide)
	h.position.y = 0.03
	h.visibility_range_end = 20.0
	h.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.add_child(h)
	return o


func _light(level: int) -> Mesh:
	if not _halo.has(level):
		var g := Gradient.new()
		var c: Color = TINTS[level]
		g.set_color(0, Color(c, 0.42))
		g.set_color(1, Color(c, 0.0))
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_texture = t
		m.albedo_color = Color(1, 1, 1, 0.42 if level > 1 else 0.25)
		var q := PlaneMesh.new()
		q.size = Vector2.ONE
		q.material = m
		_halo[level] = q
	return _halo[level]


## Is there floor all round this place? Nothing is left hanging over the edge of a hole.
func _firm(at: Vector3) -> bool:
	for e: Vector3 in [Vector3.ZERO, Vector3(0.14, 0, 0), Vector3(-0.14, 0, 0), Vector3(0, 0, 0.14), Vector3(0, 0, -0.14)]:
		var ray := PhysicsRayQueryParameters3D.create(at + e + Vector3(0, 0.4, 0), at + e - Vector3(0, 0.25, 0), 1)
		if get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
			return false
	return true


## Lays a thing on whatever floor is under this place, along its slope. Returns its id.
func lay(item: String, n: int, at: Vector3, look := "", turn := 0.0) -> int:
	at.y = maxf(at.y, war.high_at(at.x, at.z))
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3(0, 0.6, 0), at - Vector3(0, 2.5, 0), 1, [war.me.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	var up := Vector3.UP
	if hit:
		at = hit.position
		up = hit.normal if hit.normal.y > 0.5 else Vector3.UP
	var o := _shape(item, n, look)
	o.transform = Transform3D(Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, turn) * Basis.from_scale(Vector3.ONE * SIZE), at)
	add_child(o)
	var id := _next
	_next += 1
	lying[id] = {"id": id, "item": item, "n": n, "look": look, "node": o, "at": at}
	return id


func gone(id: int) -> void:
	if lying.has(id):
		lying[id].node.queue_free()
		lying.erase(id)
		_wait = 0.0


# ---------------------------------------------------------------- what the beaten leave
## Somebody fell here: all he had goes into his coffer, and his weapon stands in the ground by it. Returns its id.
## things: [{item, n, look}]
func fell(name_: String, things: Array, at: Vector3, turn := 0.0) -> int:
	at.y = maxf(at.y, war.high_at(at.x, at.z))         # never under the land
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3(0, 0.6, 0), at - Vector3(0, 6.0, 0), 1, [war.me.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	var up := Vector3.UP
	if hit:
		at = hit.position
		up = hit.normal if hit.normal.y > 0.5 else Vector3.UP
	var o := Node3D.new()
	o.transform = Transform3D(Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, turn) * Basis.from_scale(Vector3.ONE * SIZE), at)
	add_child(o)
	_build("coffer", o, 70.0)
	var lid := Node3D.new()
	lid.position = Vector3(0, 0.36, -0.26)
	o.add_child(lid)
	_build("coffer_lid", lid, 70.0)
	var b := {"id": _next, "name": name_, "at": at, "node": o, "lid": lid, "open": false, "things": [], "says": "Open what %s left" % name_, "title": "Left by " + name_, "hold": 0.0, "skip": []}
	_next += 1
	for t: Dictionary in things:
		_into(b, t)
		if Net.game.catalog.items[t.item].slot == "weapon":
			var w := Node3D.new()                      # point down; a bow stands on its tip, leaning
			var look: String = t.item if SWORDS.has(t.item) else t.look if t.get("look", "") != "" else "pole"
			var down := Basis(Vector3.BACK, -PI / 2)   # its length along the height
			var stuck := Transform3D(Basis(Vector3.BACK, 0.10) * Basis(Vector3.BACK, PI), Vector3(0.62, 0.84, 0.05))
			w.transform = {"sword_2": stuck, "sword_3": stuck, "pole": Transform3D(Basis(Vector3.BACK, 0.07) * down, Vector3(0.62, 0.72, 0.05)),
				"bow": Transform3D(Basis(Vector3.RIGHT, -0.45) * down, Vector3(0.58, 0.66, 0.12))}[look]
			o.add_child(w)
			_build(look, w, 70.0)
			b["stuck"] = [b.things[-1].id, w]
	boxes[b.id] = b
	return b.id


## A chest of another's making (a supply drop): its own node, lid and body, and the seconds it takes to open.
func chest(name_: String, things: Array, at: Vector3, node: Node3D, lid: Node3D, body: StaticBody3D, hold: float) -> int:
	var b := {"id": _next, "name": name_, "at": at, "node": node, "lid": lid, "open": false, "things": [], "says": "Open " + name_, "title": "In " + name_, "hold": hold, "skip": [body.get_rid()]}
	_next += 1
	for t: Dictionary in things:
		_into(b, t)
	boxes[b.id] = b
	return b.id


func _into(b: Dictionary, t: Dictionary) -> void:
	b.things.append({"id": _next, "item": t.item, "n": int(t.n), "look": t.get("look", ""), "at": b.at, "box": b.id})
	_next += 1


func _build(k: String, under: Node3D, far: float) -> void:
	for p: Array in _parts[k]:
		var m := MeshInstance3D.new()
		m.mesh = p[0]
		m.material_override = _mat(p[1])
		m.visibility_range_end = far
		under.add_child(m)


func open(id: int) -> void:
	var b: Dictionary = boxes[id]
	if b.open:
		return
	b.open = true
	var tw := create_tween()
	tw.tween_property(b.lid, "rotation:x", -1.95, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Sound.play("open", 0.0, -4.0)
	_wait = 0.0


## The wheel goes through what is in the open coffer before him. True if it was for that.
func wheel(by: int) -> bool:
	if box == 0 or not boxes[box].open or boxes[box].things.size() < 2:
		return false
	var l: Array = boxes[box].things
	var i := 0
	for j in l.size():
		if l[j].id == chosen:
			i = j
	chosen = l[posmod(i + by, l.size())].id
	look_about()
	return true


## The talk key: opens the coffer he looks at, or takes the thing.
func use() -> void:
	if box and not boxes[box].open and boxes[box].hold > 0.0:
		if working != box:
			working = box
			worked = 0.0
			Sound.play("click", 0.0, -4.0)
	elif box and not boxes[box].open:
		open(box)
		look_about()
	elif picked:
		take(picked)


func says() -> String:
	if box and not boxes[box].open:
		return boxes[box].says if working != box else ""
	return "Take " + named(_find(picked).item) if picked else ""


func _find(id: int) -> Dictionary:
	for t: Dictionary in near:
		if t.id == id:
			return t
	return {}


func _reached(at: Vector3, space: PhysicsDirectSpaceState3D, skip: Array[RID] = []) -> bool:
	var he: Vector3 = war.me.position
	var q: Vector3 = at - he
	if absf(q.y) > 1.3 or q.x * q.x + q.z * q.z > REACH * REACH:
		return false
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(he + Vector3(0, 1.2, 0), at + Vector3(0, 0.25, 0), 1, skip)).is_empty()   # not through a wall, nor through the floor


# ---------------------------------------------------------------- within reach
func _process(dt: float) -> void:
	if working:                                    # a blow, a leap or a step away breaks it off
		var he: Vector3 = war.me.position
		if Vector2(boxes[working].at.x - he.x, boxes[working].at.z - he.z).length() > REACH or war.busy() or not war.me.is_on_floor():
			working = 0
		else:
			worked += dt
			if worked >= boxes[working].hold:
				open(working)
				working = 0
	_wait -= dt
	if not done or _wait > 0.0 or war.me == null:
		return
	_wait = 0.08
	look_about()


func look_about() -> void:
	near = []
	var space := get_world_3d().direct_space_state
	for t: Dictionary in lying.values():
		if (war.ring == null or not war.ring.down) and _reached(t.at, space):
			near.append(t)
	near.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var x := level_of(a.item)
		var y := level_of(b.item)
		return x > y if x != y else a.id < b.id)
	# of these the one in the middle of his sight, and of two alike the nearer
	picked = 0
	var least := 1e9
	for t: Dictionary in near:
		var score := _aim(t.at)
		if score < least:
			least = score
			picked = t.id
	box = 0
	for b: Dictionary in boxes.values():
		if b.things.is_empty() or not _reached(b.at, space, Array(b.skip, TYPE_RID, "", null)):
			continue
		var score := _aim(b.at + Vector3(0, 0.3, 0))
		if score < least:
			least = score
			box = b.id
	if box:
		picked = 0
		if boxes[box].open:
			var l: Array = boxes[box].things
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
				return _worth(a.item) > _worth(b.item) if _worth(a.item) != _worth(b.item) else a.id < b.id)
			if not l.any(func(t: Dictionary) -> bool: return t.id == chosen):
				chosen = l[0].id                       # the best for him comes first
			picked = chosen
			near = l.duplicate() + near
	_list()


## The less the better: how far a place is from the middle of his sight, and from him.
func _aim(at: Vector3) -> float:
	var c: Camera3D = war.cam
	return (1.0 - (at - c.global_position).normalized().dot(-c.global_basis.z)) * 6.0 + war.me.position.distance_to(at) * 0.35


## Is a thing to be taken before this door is worked? Whichever of the two he looks at.
func first(door: Dictionary) -> bool:
	if picked == 0 and box == 0:
		return false
	if door.is_empty():
		return true
	return _aim(boxes[box].at + Vector3(0, 0.3, 0) if box else _find(picked).get("at", Vector3.INF)) < minf(_aim(door.at + Vector3(0, 1.2, 0)), _aim(door.at + Vector3(0, 0.5, 0)))


## What is better than what he wears comes before the rest, then what is worn no better goes last.
func _worth(item: String) -> int:
	var slot: String = Net.game.catalog.items[item].slot
	if not slot in WORN:
		return 10
	var more := level_of(item) - level_of(Net.own.gear.get(slot, ""))
	return 20 + more if more > 0 else more


func named(item: String) -> String:
	return Net.game.catalog.items[item].name


## Takes one thing off the ground: what is worn goes on, and what he wore lies there instead.
func take(id: int) -> bool:
	var t := _find(id)
	if t.is_empty():
		return false
	var from: Dictionary = boxes.get(t.get("box", 0), {})
	var slot: String = Net.game.catalog.items[t.item].slot
	if slot in WORN:
		var old: String = Net.own.gear.get(slot, "")
		if old != "" and level_of(t.item) <= level_of(old):      # no better than his own: it is kept in the bag
			if not _stow(t.item, t.look):
				return false
			_took(t, id, from, "%s is in your bag." % named(t.item), "pick")
			return true
		Net.own.gear[slot] = t.item
		var look: String = Net.own.get("look", "") if slot == "weapon" else ""
		if old == "" or _stow(old, look):                 # the old one goes into the bag; there is none to spare: it is left here
			pass
		elif not from.is_empty():
			_into(from, {"item": old, "n": 1, "look": look})
		else:
			lay(old, 1, t.at, look, t.node.rotation.y)
		if slot == "weapon":
			Net.own["look"] = t.look
		Net.bag_changed()
	else:
		if not Net.add(t.item, t.n):
			war.hud.say("system", "Your bag is full.")
			return false
	_took(t, id, from, "You put on %s, level %d." % [named(t.item), level_of(t.item)] if slot in WORN else "You took %s%s." % [named(t.item), " x%d" % t.n if t.n > 1 else ""], "equip" if slot in WORN else "pick")
	return true


## One piece of armour or a weapon into the bag.
func _stow(item: String, look: String) -> bool:
	if not Net.add(item, 1):
		war.hud.say("system", "Your bag is full.")
		return false
	if look != "":
		for b: Dictionary in Net.own.bag:
			if b.get("item", "") == item and not b.has("look"):
				b["look"] = look
				break
	return true


func _took(t: Dictionary, id: int, from: Dictionary, text: String, sound: String) -> void:
	Net.bag_changed()
	Sound.play(sound, 0.0, -4.0)
	war.hud.say("system", text)
	if from.is_empty():
		gone(id)
	else:
		from.things.erase(t)
		if from.has("stuck") and from.stuck[0] == t.id:   # the weapon that stood by it is his now
			from.stuck[1].queue_free()
			from.erase("stuck")
	look_about()


## Over the squares of the bag: what he wears, and on every piece its level.
func _wardrobe() -> void:
	var body: Control = war.hud.windows._win.inventory.body
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 5)
	for slot: String in WORN:
		var s := Slot.make(war.hud, "gear", ["helmet", "armor", "boots", "weapon"].find(slot), 66)
		s.gear = slot
		s.hint = slot.capitalize()
		row.add_child(s)
		_worn.append(s)
	var said := VBoxContainer.new()
	said.alignment = BoxContainer.ALIGNMENT_CENTER
	said.name = "Said"
	for c: Color in [Color("ffb070"), Color("9fd0ff")]:
		said.add_child(UiSkin.label("", 10.5, c))
	row.add_child(said)
	body.add_child(row)
	body.move_child(row, 0)
	Net.session.changed.connect(func(what: String) -> void:
		if what in ["bag", "stats"]:
			_wear())
	_wear()


func _wear() -> void:
	for s: Slot in _worn:
		var item: String = Net.own.gear.get(s.gear, "")
		s.show_item(item)
		s.caption = "Lv.%d" % level_of(item) if item != "" else ""
		s.queue_redraw()
	var bag: Array = war.hud.windows._bag
	for i in bag.size():
		var level := level_of(Net.own.bag[i].get("item", "")) if int(Net.own.bag[i].get("n", 0)) > 0 else 0
		bag[i].caption = "Lv.%d" % level if level else ""
		bag[i].queue_redraw()
	var said: Node = _worn[0].get_parent().get_node("Said")
	said.get_child(0).text = " Attack %d" % int(Net.session.stats.attack)
	said.get_child(1).text = " Defense %d" % int(Net.session.stats.defense)


# ---------------------------------------------------------------- the list
func _screen() -> void:
	_panel = PanelContainer.new()
	_panel.theme = UiSkin.build()
	_panel.add_theme_stylebox_override("panel", UiSkin.box(Color(0.06, 0.045, 0.05, 0.82), Color("8a6428"), 1, 6, 10))
	_panel.set_anchors_preset(Control.PRESET_CENTER)
	_panel.offset_left = 250
	_panel.offset_right = 590
	_panel.offset_top = -190
	_panel.offset_bottom = -190
	_panel.visible = false
	war.ui.add_child(_panel)
	_rows = VBoxContainer.new()
	_rows.add_theme_constant_override("separation", 4)
	_panel.add_child(_rows)


func note(t: Dictionary) -> Array:
	var i: Dictionary = Net.game.catalog.items[t.item]
	if not i.slot in WORN:
		return ["", UiSkin.PALE]
	var mine := level_of(Net.own.gear.get(i.slot, ""))
	var his := level_of(t.item)
	var gives := "Level %d" % his
	for q: Array in [["defense", "defense"], ["attack", "attack"]]:
		if i.has(q[0]):
			gives += "   +%d %s" % [i[q[0]], q[1]]
	return [gives if his > mine else gives + "   to the bag", Color("9be07a") if his > mine else Color("b8ab98")]


func _list() -> void:
	var left: bool = war.hud.windows._win.inventory.visible      # never over the open bag
	_panel.offset_left = -590 if left else 250
	_panel.offset_right = -250 if left else 590
	var key := ",".join(near.map(func(t: Dictionary) -> String: return str(t.id))) + "/%d/%d/%s" % [picked, box, str(Net.own.gear)]
	if key == _shown:
		return
	_shown = key
	_panel.visible = not near.is_empty()
	for c in _rows.get_children():
		_rows.remove_child(c)
		c.queue_free()
	if near.is_empty():
		return
	if near[0].has("box"):
		_rows.add_child(UiSkin.label(boxes[box].title, 11, UiSkin.GOLD))
	var from := 0                                  # the one he looks at is always among the rows shown
	for i in near.size():
		if near[i].id == picked:
			from = clampi(i - ROWS + 1, 0, maxi(0, near.size() - ROWS))
	var ground := false
	for t: Dictionary in near.slice(from, from + ROWS):
		if not t.has("box") and not ground:
			ground = true
			_rows.add_child(UiSkin.label("On the ground", 11, UiSkin.GOLD))
		_rows.add_child(_row(t))
	if near.size() > ROWS:
		_rows.add_child(UiSkin.label("and %d more" % (near.size() - ROWS), 9))
	_panel.reset_size()


func _row(t: Dictionary) -> Control:
	var on: bool = t.id == picked
	var r := PanelContainer.new()
	r.custom_minimum_size.x = 320
	r.mouse_filter = Control.MOUSE_FILTER_STOP
	r.add_theme_stylebox_override("panel", UiSkin.box(Color(0.42, 0.29, 0.10, 0.75) if on else Color(0.12, 0.09, 0.09, 0.6), Color("ffd97a") if on else Color(0, 0, 0, 0), 1, 4, 5))
	r.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			take(t.id))
	var line := HBoxContainer.new()
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.add_theme_constant_override("separation", 10)
	r.add_child(line)
	line.add_child(UiSkin.picture(Slot.picture("res://assets/ui/items/%s.png" % t.item), Vector2(46, 46)))
	var two := VBoxContainer.new()
	two.mouse_filter = Control.MOUSE_FILTER_IGNORE
	two.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	two.alignment = BoxContainer.ALIGNMENT_CENTER
	two.add_theme_constant_override("separation", -2)
	line.add_child(two)
	var i: Dictionary = Net.game.catalog.items[t.item]
	two.add_child(UiSkin.label(i.name + (" x%d" % t.n if t.n > 1 else ""), 11, TINTS[level_of(t.item)]))
	if i.slot in WORN:
		var n := note(t)
		two.add_child(UiSkin.label(n[0], 8.5, n[1]))
	if on:
		line.add_child(UiSkin.label(Keys.long("talk"), 13, UiSkin.GOLD))
	return r
