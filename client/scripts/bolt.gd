class_name Bolt
extends Node2D
## Drawn effects: a homing spirit bolt with a trail, and a rising ring of light.

const SPEED := 1100.0

var _to: Actor
var _done: Callable
var _trail: Array[Vector2] = []
var _ring := -1.0
var _follow: Actor


func _init() -> void:
	material = CanvasItemMaterial.new()
	material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD


func fly(from: Vector2, to: Actor, done: Callable) -> void:
	position = from
	_to = to
	_done = done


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
	_trail.push_front(global_position)
	if _trail.size() > 12:
		_trail.pop_back()
	position = position.move_toward(_to.chest(), SPEED * delta)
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
	for i in _trail.size():
		var k := 1.0 - float(i) / _trail.size()
		draw_circle(to_local(_trail[i]), 15.0 * k, Color(0.25, 0.5, 1.0, 0.28 * k))
	draw_circle(Vector2.ZERO, 22.0, Color(0.2, 0.45, 1.0, 0.35))
	draw_circle(Vector2.ZERO, 13.0, Color(0.5, 0.8, 1.0, 0.8))
	draw_circle(Vector2.ZERO, 7.0, Color.WHITE)
