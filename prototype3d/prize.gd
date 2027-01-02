class_name Prize
extends RefCounted
## What a won match gives: gold for the city and, the first time, the Bellwarden's Cape. Looks and coin only, never strength: everyone
## starts the next match equal. Until the server decides matches, the trial writes the gift itself; then give() is the server's to call.

const GOLD := 500
const NAME := "Bellwarden's Cape"
const ITEM := "look_bellwarden"
static var _cut := {}                     ## the cape of each hero with a second set of places on it


## What he owns in the city, also while a match is on.
static func _own() -> Dictionary:
	return Net.home if Net.match_on and not Net.home.is_empty() else Net.own


static func has() -> bool:
	return ITEM in _own().get("looks", [])


static func worn() -> bool:
	return has() and _own().get("cape", "") == ITEM


## Gives the winner his due and says what was new.
static func give() -> Dictionary:
	var o := _own()
	var first := not has()
	o["wins"] = int(o.get("wins", 0)) + 1
	o["gold"] = int(o.get("gold", 0)) + GOLD
	if first:
		o["looks"] = o.get("looks", []) + [ITEM]
		o["cape"] = ITEM
	_write(o)
	return {"gold": GOLD, "cape": first, "wins": o.wins}


static func wear(on: bool) -> void:
	_own()["cape"] = ITEM if on and has() else ""
	_write(_own())
	(Engine.get_main_loop() as SceneTree).call_group("hero", "drape")


## At once, so that it is his even if he shuts the game before he is home.
static func _write(o: Dictionary) -> void:
	if Net.keep:
		FileAccess.open(Net.file, FileAccess.WRITE).store_string(JSON.stringify(o))


## The same cape, with where each point lies on it seen from behind: across in x, from the collar down in y.
static func cut(mesh: ArrayMesh, who: String) -> ArrayMesh:
	if _cut.has(who):
		return _cut[who]
	var a := mesh.surface_get_arrays(0)
	var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var box := mesh.get_aabb()
	const ROWS := 24
	var least := []
	var most := []
	for i in ROWS + 1:
		least.append(INF)
		most.append(-INF)
	for v in p:
		var k := clampi(roundi((box.end.y - v.y) / box.size.y * ROWS), 0, ROWS)
		for j in [k - 1, k, k + 1]:
			if j >= 0 and j <= ROWS:
				least[j] = minf(least[j], v.x)
				most[j] = maxf(most[j], v.x)
	var uv := PackedVector2Array()
	for v in p:
		var d := clampf((box.end.y - v.y) / box.size.y, 0.0, 1.0)
		var k := mini(int(d * ROWS), ROWS - 1)
		var l := lerpf(least[k], least[k + 1], d * ROWS - k)
		var m := lerpf(most[k], most[k + 1], d * ROWS - k)
		uv.append(Vector2((m - v.x) / maxf(m - l, 0.01), d))
	a[Mesh.ARRAY_TEX_UV2] = uv
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mesh.surface_get_format(0) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	out.surface_set_material(0, mesh.surface_get_material(0))
	_cut[who] = out
	return out


static func cloth(like: ShaderMaterial) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/cape.gdshader")
	for t: String in ["albedo", "normal", "rmg"]:
		m.set_shader_parameter(t, like.get_shader_parameter(t))
	m.set_shader_parameter("thread", load("res://assets/win/cape.png"))
	return m
