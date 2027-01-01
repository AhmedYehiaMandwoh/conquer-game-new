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
const GOURDS := ["gourd_tiger", "gourd_stone", "gourd_wind", "gourd_hawk", "gourd_fury"]
const WORN := ["weapon", "helmet", "armor", "boots"]
## what each level of armour is made of, in place of steel and gold
const MADE := {1: {"steel": "old", "gold": "leather", "plume": "sack"}, 2: {}, 3: {"steel": "gold", "gold": "red"}}

var war: Node3D
var lying := {}              ## id -> {id, item, n, look, node, at}
var near := []               ## what he can reach now, best things first
var picked := 0              ## the id he looks at
var done := false
var _next := 1
var _parts := {}
var _mats := {}
var _halo := {}
var _wait := 0.0
var _panel: PanelContainer
var _rows: VBoxContainer
var _shown := ""


func build() -> void:
	war.spec.merge(JSON.parse_string(FileAccess.get_file_as_string(A + "materials.json")))
	for k: String in ["helmet", "plume", "sword", "bow", "quiver", "pole", "flask", "gourd", "plate", "boots", "pouch"]:
		var root: Node = load(A + k + ".glb").instantiate()
		_parts[k] = []
		for q: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			_parts[k].append([q.mesh, q.mesh.surface_get_material(0).resource_name.trim_prefix("x_")])
		root.free()
	war.spec["old"] = {"type": "plain", "color": "8a7460", "rough": 0.5, "metal": 0.3}   # the first level: boiled leather and old iron
	war.spec["leather"] = {"type": "plain", "color": "7d4b2a", "rough": 0.6}
	_screen()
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
	done = true
	print("WAR things on the ground %d" % lying.size())


## Everyone begins with nothing but a bamboo pole. It stays in the match: main game's own bag is not read here.
func begin() -> void:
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
		return [GEAR[kind][level], 1, ["sword", "bow", "pole"][r.randi() % 3] if kind == "weapon" else ""]
	match kind:
		"gourd": return [GOURDS[r.randi() % GOURDS.size()], 1, ""]
		"star_iron": return [kind, r.randi_range(2, 5), ""]
	return [kind, r.randi_range(1, 3), ""]


func level_of(item: String) -> int:
	for k: String in GEAR:
		if item in GEAR[k]:
			return GEAR[k].find(item) + 1
	return 0


# ---------------------------------------------------------------- on the ground
func _mat(name_: String) -> Material:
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
			var made: String = MADE[level].get(p[1], p[1]) if level and k in ["helmet", "plate", "boots"] else p[1]
			m.material_override = _mat(item if made == "potion" else made)
			m.transform = at
			m.visibility_range_end = 48.0
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k in ["helmet", "plate", "boots", "pouch"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.add_child(m)
	var at := Transform3D()
	var slot: String = Net.game.catalog.items[item].slot
	match slot:
		"weapon":
			put.call(look if look != "" else "pole", at)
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


# ---------------------------------------------------------------- within reach
func _process(dt: float) -> void:
	_wait -= dt
	if not done or _wait > 0.0 or war.me == null:
		return
	_wait = 0.08
	look_about()


func look_about() -> void:
	var he: Vector3 = war.me.position
	near = []
	var space := get_world_3d().direct_space_state
	for t: Dictionary in lying.values():
		var q: Vector3 = t.at - he
		if absf(q.y) > 1.3 or q.x * q.x + q.z * q.z > REACH * REACH:
			continue
		var ray := PhysicsRayQueryParameters3D.create(he + Vector3(0, 1.2, 0), t.at + Vector3(0, 0.25, 0), 1)
		if space.intersect_ray(ray).is_empty():    # not through a wall, nor through the floor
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
	_list()


## The less the better: how far a place is from the middle of his sight, and from him.
func _aim(at: Vector3) -> float:
	var c: Camera3D = war.cam
	return (1.0 - (at - c.global_position).normalized().dot(-c.global_basis.z)) * 6.0 + war.me.position.distance_to(at) * 0.35


## Is a thing to be taken before this door is worked? Whichever of the two he looks at.
func first(door: Dictionary) -> bool:
	if picked == 0 or not lying.has(picked):
		return false
	if door.is_empty():
		return true
	return _aim(lying[picked].at) < minf(_aim(door.at + Vector3(0, 1.2, 0)), _aim(door.at + Vector3(0, 0.5, 0)))


func named(item: String) -> String:
	return Net.game.catalog.items[item].name


## Takes one thing off the ground: what is worn goes on, and what he wore lies there instead.
func take(id: int) -> bool:
	if not near.any(func(t: Dictionary) -> bool: return t.id == id) or not lying.has(id):
		return false
	var t: Dictionary = lying[id]
	var slot: String = Net.game.catalog.items[t.item].slot
	if slot in WORN:
		var old: String = Net.own.gear.get(slot, "")
		Net.own.gear[slot] = t.item
		if old != "":
			lay(old, 1, t.at, Net.own.get("look", "") if slot == "weapon" else "", t.node.rotation.y)
		if slot == "weapon":
			Net.own["look"] = t.look
		Net.bag_changed()
	else:
		if not Net.add(t.item, t.n):
			war.hud.say("system", "Your bag is full.")
			return false
		Net.bag_changed()
	Sound.play("equip" if slot in WORN else "pick", 0.0, -4.0)
	war.hud.say("system", "You took %s%s." % [named(t.item), " x%d" % t.n if t.n > 1 else ""])
	gone(id)
	look_about()
	return true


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
	return ["Level %d" % his + ("   better than yours" if his > mine else "   like yours" if his == mine else "   worse than yours"), Color("9be07a") if his > mine else Color("b8ab98")]


func _list() -> void:
	var key := ",".join(near.map(func(t: Dictionary) -> String: return str(t.id))) + "/%d/%s" % [picked, str(Net.own.gear)]
	if key == _shown:
		return
	_shown = key
	_panel.visible = not near.is_empty()
	for c in _rows.get_children():
		_rows.remove_child(c)
		c.queue_free()
	if near.is_empty():
		return
	_rows.add_child(UiSkin.label("On the ground", 11, UiSkin.GOLD))
	var from := 0                                  # the one he looks at is always among the rows shown
	for i in near.size():
		if near[i].id == picked:
			from = clampi(i - ROWS + 1, 0, maxi(0, near.size() - ROWS))
	for t: Dictionary in near.slice(from, from + ROWS):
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
