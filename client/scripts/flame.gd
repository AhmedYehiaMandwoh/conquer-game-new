class_name Flame
extends Node2D
## Fire on a glaive and the bright arc behind every blade. It follows the weapon's
## position in each picture, which the renderer wrote next to the sprites.

const LIFE := 0.5
const SPARKS := 90
const SWEEP := 0.2  ## seconds an arc stays visible

var source: AnimatedSprite2D
var fixed: Array = []  ## blades of a still picture, instead of a source
var strength := 1.0
var model := ""
var swinging := false
var burning := false
var tint := Color(1.0, 0.5, 0.12)

var _soft: Texture2D
var _parts: Array[Dictionary] = []
var _due := 0.0
var _time := 0.0
var _arc: Array = []  ## recent blade positions while swinging: [[root, tip, age], ...] per hand
var _blades: Array = []
var _last := Vector2.INF


static var _shared: Texture2D


static func soft() -> Texture2D:
	if _shared == null:
		var g := Gradient.new()
		g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
		g.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		t.width = 64
		t.height = 64
		_shared = t
	return _shared


func _init() -> void:
	material = CanvasItemMaterial.new()
	material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_soft = soft()


## Runs after the sprite chose its picture, because it is a later child.
func _process(delta: float) -> void:
	if not visible or source == null and fixed.is_empty():
		return
	_time += delta
	_blades.clear()
	var lift := source.position.y if source and source != get_parent() else 0.0
	for b: Array in fixed if source == null else Sprites.edges(model, source.animation, source.frame):
		_blades.append([Vector2(b[0], b[1] + lift), Vector2(b[2], b[3] + lift)])
	var here := global_position
	var moved := here - _last if _last != Vector2.INF else Vector2.ZERO
	_last = here
	for p in _parts:  # sparks stay in the world while their owner walks on
		p.at -= moved
	for hand: Array in _arc:
		for s: Array in hand:
			s[0] -= moved
			s[1] -= moved
			s[2] += delta
		while not hand.is_empty() and hand[0][2] > SWEEP:
			hand.pop_front()
	while _arc.size() < _blades.size():
		_arc.append([])
	if swinging:
		for i in _blades.size():
			var last: Array = _arc[i]
			var now: Array = _blades[i]
			if last.is_empty():
				last.append([now[0], now[1], 0.0])
			elif last[-1][1].distance_to(now[1]) > 3.0:
				# pictures are few, so the blade's turn between two of them is filled in
				var p: Array = last[-1]
				var a: Vector2 = p[1] - p[0]
				var b: Vector2 = now[1] - now[0]
				var turn := a.angle_to(b)
				for k in range(1, 13):
					var t := k / 12.0
					var root: Vector2 = p[0].lerp(now[0], t)
					last.append([root, root + a.rotated(turn * t).normalized() * lerpf(a.length(), b.length(), t), p[2] * (1.0 - t)])
	if burning and not _blades.is_empty():
		_burn(delta)
	var left: Array[Dictionary] = []
	for p in _parts:
		p.age += delta
		if p.age < p.life:
			p.at += p.go * delta
			p.go.y -= 60.0 * delta
			left.append(p)
	_parts = left
	queue_redraw()


func _burn(delta: float) -> void:
	var a: Vector2 = _blades[0][0]
	var b: Vector2 = _blades[0][1]
	_due += delta * (170.0 if swinging else 95.0)
	while _due > 0.0 and _parts.size() < SPARKS:
		_due -= 1.0
		var on_blade := randf() < 0.86
		var k := randf_range(0.6, 1.0) if on_blade else randf_range(0.0, 0.6)
		var small := randf() < 0.3 or not on_blade
		_parts.append({"at": a.lerp(b, k) + Vector2(randf_range(-7, 7), randf_range(-6, 6)), "go": Vector2(randf_range(-16, 16), randf_range(-75, -25)) * (1.5 if small else 1.0),
			"age": 0.0, "life": randf_range(0.22, LIFE) * (1.5 if small else 1.0), "size": randf_range(2.5, 4.5) if small else randf_range(11.0, 21.0)})
	_due = minf(_due, 4.0)


func _glow(at: Vector2, size: float, c: Color) -> void:
	draw_texture_rect(_soft, Rect2(at - Vector2.ONE * size, Vector2.ONE * size * 2.0), false, c)


func _draw() -> void:
	for hand: Array in _arc:
		for i in hand.size() - 1:
			var p: Array = hand[i]
			var q: Array = hand[i + 1]
			var k := 1.0 - float(p[2]) / SWEEP
			var m := 1.0 - float(q[2]) / SWEEP
			var hot := Color(tint, 0.95 * k)
			# a crescent: thick at the blade, thin at its tail
			var in_p := 1.0 - 0.42 * k * k
			var in_q := 1.0 - 0.42 * m * m
			draw_primitive(PackedVector2Array([p[0].lerp(p[1], in_p), p[1], q[1], q[0].lerp(q[1], in_q)]), PackedColorArray([Color(tint, 0.0), hot, Color(tint, 0.95 * m), Color(tint, 0.0)]), PackedVector2Array())
			draw_line(p[1], q[1], Color(1.0, 0.92, 0.7, 0.95 * k), 1.0 + 5.0 * k, true)
	if not burning or _blades.is_empty():
		return
	var a: Vector2 = _blades[0][0]
	var b: Vector2 = _blades[0][1]
	var flicker := 0.85 + 0.15 * sin(_time * 21.0) * sin(_time * 13.0)
	for i in 6:
		_glow(a.lerp(b, 0.64 + i * 0.066), 30.0 - i * 2.0, Color(1.0, 0.36, 0.06, 0.26 * flicker))
	_glow(a.lerp(b, 0.3), 30.0, Color(1.0, 0.4, 0.08, 0.22 * flicker))
	# two ribbons of fire climb the shaft from the ground
	var down := a + (a - b) * 0.42
	var side := (b - a).normalized().orthogonal()
	for s in 2:
		var last := Vector2.INF
		for i in 25:
			var t := i / 24.0
			var w := t * 11.0 - _time * 7.0 + s * PI
			var at := down.lerp(b, t * 0.72) + side * sin(w) * (22.0 - 13.0 * t) + Vector2(0, cos(w) * 5.0)
			if last != Vector2.INF:
				var front := 0.35 + 0.65 * (0.5 + 0.5 * cos(w))
				var c := Color(1.0, 0.45 + 0.25 * front, 0.12, 0.75 * front * sin(t * PI) * flicker)
				draw_line(last, at, Color(c, c.a * 0.4), 9.0)
				draw_line(last, at, c, 3.0, true)
			last = at
	for p in _parts:
		var k: float = p.age / p.life
		var c := Color(1.0, 0.86, 0.45).lerp(Color(1.0, 0.42, 0.08), minf(1.0, k * 1.8)).lerp(Color(0.8, 0.1, 0.02), maxf(0.0, k * 2.0 - 1.0))
		var r: float = p.size * (1.0 - k * 0.65)
		draw_texture_rect(_soft, Rect2(p.at - Vector2(r, r * 1.35), Vector2(r * 2.0, r * 2.7)), false, Color(c, 0.72 * (1.0 - k)))
