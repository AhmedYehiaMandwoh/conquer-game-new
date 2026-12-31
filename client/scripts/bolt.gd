class_name Bolt
extends Node2D
## Things that fly to a target: spirit bolts and arrows. Also the ring of light on level up.

var _speed := 1100.0
var _to: Actor
var _done: Callable
var _trail: Array[Vector2] = []
var _ring := -1.0
var _follow: Actor
var _arrow := false
var _color := Color(0.2, 0.45, 1.0)
var _big := 1.0


func _init() -> void:
	material = CanvasItemMaterial.new()
	material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD


func fly(from: Vector2, to: Actor, done: Callable, arrow := false, color := Color(0.2, 0.45, 1.0), big := 1.0) -> void:
	position = from
	_to = to
	_done = done
	_arrow = arrow
	_color = color
	_big = big
	if arrow:
		_speed = 1900.0
		material = null


func burst(at: Actor) -> void:
	_follow = at
	_ring = 0.0


func _process(delta: float) -> void:
	queue_redraw()
	if _ring >= 0.0:
		_ring += delta
		if _ring > 1.1 or not is_instance_valid(_follow):
			queue_free()
			return
		position = _follow.position
		return
	if not is_instance_valid(_to):
		queue_free()
		return
	_trail.push_front(position)
	if _trail.size() > 12:
		_trail.pop_back()
	if _arrow:
		rotation = (_to.chest() - position).angle()
	position = position.move_toward(_to.chest(), _speed * delta)
	if position.distance_to(_to.chest()) < 4.0:
		_done.call()
		queue_free()


func _draw() -> void:
	if _ring >= 0.0:
		var fade := 1.0 - _ring / 1.1
		for i in 5:
			var up := -_ring * 150.0 - i * 26.0
			draw_set_transform(Vector2(0, up), 0.0, Vector2(1.0, 0.45))
			draw_arc(Vector2.ZERO, 60.0 - i * 4.0, 0, TAU, 48, Color(1.0, 0.8, 0.35, fade * (0.8 - i * 0.14)), 7.0, true)
		return
	if _arrow:
		draw_line(Vector2(-62, 0), Vector2(-4, 0), Color("6d5230"), 3.0, true)
		draw_colored_polygon(PackedVector2Array([Vector2(6, 0), Vector2(-8, -4.5), Vector2(-8, 4.5)]), Color("dfe6ee"))
		for s: float in [-1.0, 1.0]:
			draw_line(Vector2(-60, 0), Vector2(-70, 6 * s), Color("e8e2d4"), 3.0, true)
		draw_line(Vector2(-150, 0), Vector2(-62, 0), Color(1, 1, 1, 0.16), 4.0)
		return
	for i in _trail.size():
		var k := 1.0 - float(i) / _trail.size()
		draw_circle(_trail[i] - position, 15.0 * k * _big, Color(_color, 0.28 * k))
	draw_circle(Vector2.ZERO, 22.0 * _big, Color(_color, 0.35))
	draw_circle(Vector2.ZERO, 13.0 * _big, Color(_color.lightened(0.45), 0.8))
	draw_circle(Vector2.ZERO, 7.0 * _big, Color.WHITE)
