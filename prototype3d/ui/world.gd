class_name World
extends Node
## Stands between the game's interface and the 3D city of this trial.

signal defeated(actor: Actor)

var map := {}
var ground := {}
var actors := {}
var target_id := 0
var scene: Node3D  ## main.gd
var _grid: AStarGrid2D


func me() -> Actor:
	return actors.get(1)


func refresh_marks() -> void:
	pass


func cast(name: String) -> void:
	Net.send("cast", {"skill": name})


func near_npc(reach: float) -> Actor:
	var best: Actor
	var least := 99.0
	for a: Actor in actors.values():
		var d := a.tile.distance_to(me().tile)
		if not a.is_npc() or d > reach:
			continue
		if a.info.npc.role == "shop":
			d -= 3.0                           # across a counter a trader comes before a passer-by
		if d < least:
			least = d
			best = a
	return best


## A way round the buildings to a tile, from what stands in the scene.
func request_move(to: Vector2) -> void:
	if _grid == null:
		_grid = AStarGrid2D.new()
		_grid.region = Rect2i(0, 0, int(map.width), int(map.height))
		_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
		_grid.update()
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = Vector3(1.3, 1.0, 1.3)
		q.collision_mask = 1
		for x in int(map.width):
			for y in int(map.height):
				q.transform.origin = Vector3(x + 0.5, 0.9, y + 0.5)
				_grid.set_point_solid(Vector2i(x, y), not scene.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty())
	var a := Vector2i(me().tile)
	var b := Vector2i(to).clamp(Vector2i.ZERO, Vector2i(int(map.width) - 1, int(map.height) - 1))
	_grid.set_point_solid(a, false)
	scene.path.clear()
	for p in _grid.get_id_path(a, b, true).slice(1):
		scene.path.append(Vector2(p) + Vector2(0.5, 0.5))


## The Character window shows the man himself.
func doll(size: Vector2i) -> Control:
	var box := SubViewportContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := SubViewport.new()
	v.size = size
	v.own_world_3d = true
	v.transparent_bg = true
	v.msaa_3d = Viewport.MSAA_4X
	box.add_child(v)
	var h := Hero.new()
	v.add_child(h)
	h.anim.play("idle")
	h.rotation.y = -0.25
	var c := Camera3D.new()
	c.fov = 30.0
	c.position = Vector3(0.1, 1.05, 4.9)
	v.add_child(c)
	var e := Environment.new()
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.75, 0.85)
	e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	c.environment = e
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-35, 30, 0)
	l.light_energy = 1.7
	v.add_child(l)
	return box
