class_name Drop
extends Node2D
## Something lying on the ground.

var info := {}
var hovered := false
var _tex: Texture2D
var _time := randf() * TAU
var _born := 0.0


func setup(data: Dictionary, title: String) -> void:
	info = data
	position = Iso.to_screen(Vector2(data.x, data.y))
	_tex = Slot.picture("res://assets/ui/items/%s.png" % data.get("item", "gold"))
	var l := UiSkin.label(title, 9, Color("ffd97a") if data.has("gold") else Color("bfe6ff"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(240, 24)
	l.position = Vector2(-120, -66)
	add_child(l)


func contains(point: Vector2) -> bool:
	return Rect2(position + Vector2(-34, -62), Vector2(68, 78)).has_point(point)


func _process(delta: float) -> void:
	_time += delta * 3.0
	_born = minf(1.0, _born + delta * 3.5)
	queue_redraw()


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, 22.0, Color(0.02, 0.02, 0.05, 0.4))
	draw_arc(Vector2.ZERO, 26.0 + sin(_time) * 2.0, 0, TAU, 32, Color(1.0, 0.85, 0.4, 0.9 if hovered else 0.35), 3.0, true)
	var hop := -sin(_born * PI) * 46.0
	draw_set_transform(Vector2(0, hop))
	draw_texture_rect(_tex, Rect2(-24, -38, 48, 48), false, Color(1.25, 1.25, 1.25) if hovered else Color.WHITE)
