class_name TrialMark
extends Node2D
## A danger painted on the ground: it fills up until the blow lands. Jump or step out of it.

const RIM := Color("ff5a30")
const FILL := Color(0.95, 0.2, 0.08, 0.2)
const FULL := Color(1.0, 0.36, 0.1, 0.38)

var info := {}
var fading := false
var _age := 0.0
var _life := 1.0
var _left := 1.0  ## opacity once it is over


func setup(data: Dictionary) -> void:
	info = data
	_life = maxf(0.05, float(data.ms) / 1000.0)
	position = Iso.to_screen(Vector2(data.at[0], data.at[1]))


## The blow landed: a flash, then gone.
func strike() -> void:
	_age = _life
	fade()


func fade() -> void:
	fading = true


func _process(delta: float) -> void:
	_age += delta
	if fading or _age > _life + 0.4:  # a lost message must not leave paint behind
		_left -= delta * 4.0
		if _left <= 0.0:
			queue_free()
	queue_redraw()


## The outline of the danger, grown to a part of its size, in pixels around its origin.
func shape(part: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	var r := float(info.radius)
	var dir := Vector2(info.dir[0], info.dir[1])
	match info.kind:
		"circle":
			for i in 48:
				out.append(Iso.to_screen(Vector2.from_angle(i / 48.0 * TAU) * r * part))
		"cone":
			var half := deg_to_rad(float(info.angle)) / 2.0
			out.append(Vector2.ZERO)
			for i in 25:
				out.append(Iso.to_screen(dir.rotated(lerpf(-half, half, i / 24.0)) * r * part))
		"rush":
			var side := dir.orthogonal() * float(info.width) / 2.0
			for p: Vector2 in [side, side + dir * r * part, dir * r * part - side, -side]:
				out.append(Iso.to_screen(p))
	return out


func _draw() -> void:
	var t := clampf(_age / _life, 0.0, 1.0)
	var rim := shape(1.0)
	draw_colored_polygon(rim, Color(FILL, FILL.a * _left))
	if t > 0.03:
		draw_colored_polygon(shape(t), Color(FULL, FULL.a * _left))
	rim.append(rim[0])
	var beat := 0.75 + 0.25 * sin(_age * 18.0)
	draw_polyline(rim, Color(RIM, 0.35 * _left), 9.0, true)
	draw_polyline(rim, Color(RIM.lightened(0.35), beat * _left), 3.0, true)
