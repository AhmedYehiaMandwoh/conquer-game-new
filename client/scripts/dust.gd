class_name Dust
extends Node2D
## A soft ring of dust where someone lands.

const LIFE := 0.6

var _age := 0.0
var _puffs: Array[Vector3] = []  ## direction, reach, size


func _init(strength := 1.0) -> void:
	for i in 16:
		_puffs.append(Vector3(i / 16.0 * TAU + randf() * 0.3, randf_range(34.0, 62.0) * strength, randf_range(11.0, 20.0) * strength))


func _process(delta: float) -> void:
	_age += delta
	if _age >= LIFE:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var t := _age / LIFE
	var out := 1.0 - pow(1.0 - t, 3.0)
	for p in _puffs:
		var at := Vector2(cos(p.x), sin(p.x) * 0.5) * p.y * out + Vector2(0, -10.0 * t)
		var big := p.z * (0.7 + 0.8 * out)
		draw_texture_rect(Flame.soft(), Rect2(at - Vector2(big, big * 0.7), Vector2(big, big * 0.7) * 2.0), false, Color(0.78, 0.71, 0.6, 0.5 * (1.0 - t)))
