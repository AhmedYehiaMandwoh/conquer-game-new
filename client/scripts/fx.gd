class_name Fx
extends Node2D
## Drawn skill effects. Each one lives a moment and removes itself.

const TIME := {"slash": 0.45, "fire": 0.9, "leap": 0.7, "whirl": 0.55, "shield": 1.0, "aura": 1.0, "wind": 0.9, "frost": 0.9, "heal": 1.1, "star": 1.1, "rain": 0.9, "arrow": 0.35, "bolt": 0.4}

var _kind := ""
var _age := 0.0
var _life := 1.0
var _radius := 100.0  ## pixels along the screen's x axis
var _aim := Vector2.RIGHT
var _follow: Node2D
var _seed: Array[Vector3] = []


## radius is in tiles.
static func make(kind: String, at: Vector2, radius: float, aim := Vector2.RIGHT, follow: Node2D = null) -> Fx:
	var f := Fx.new()
	f._kind = kind
	f._life = TIME.get(kind, 0.6)
	f.position = at
	f._radius = maxf(radius, 0.9) * 90.0
	f._aim = aim.normalized()
	f._follow = follow
	for i in 46:
		f._seed.append(Vector3(randf(), randf(), randf()))
	f.material = CanvasItemMaterial.new()
	f.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return f


func _process(delta: float) -> void:
	_age += delta
	if _age >= _life:
		queue_free()
		return
	if is_instance_valid(_follow):
		position = _follow.position
	queue_redraw()


func _glow(at: Vector2, size: Vector2, c: Color) -> void:
	draw_texture_rect(Flame.soft(), Rect2(at - size, size * 2.0), false, c)


func _flat(on := true) -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5) if on else Vector2.ONE)


func _wave(t: float, c: Color, width := 26.0) -> void:
	_flat()
	var r := _radius * sqrt(t)
	draw_arc(Vector2.ZERO, r, 0, TAU, 56, Color(c, 0.5 * (1.0 - t)), width * (1.0 - t * 0.6))
	draw_arc(Vector2.ZERO, r, 0, TAU, 56, Color(c.lightened(0.6), 0.9 * (1.0 - t)), 4.0, true)
	_flat(false)


func _draw() -> void:
	var t := _age / _life
	var fade := 1.0 - t
	match _kind:
		"slash", "leap", "whirl":
			var hot := Color(1.0, 0.5, 0.12)
			var full := _kind == "whirl"
			var turn := _aim.angle() + (t - 0.4) * (9.0 if full else 3.4)
			var up := Vector2.ZERO if full else Vector2(0, -80)
			if _kind == "leap":
				_wave(t, hot, 34.0)
			for i in 22:
				var k := i / 22.0
				var a := turn - k * (4.6 if full else 2.4)
				var r := _radius * (0.95 if full else 0.8)
				var p := up + Vector2(cos(a) * r, sin(a) * r * (0.5 if full else 0.62)) + (Vector2(0, -50) if full else Vector2.ZERO)
				_glow(p, Vector2.ONE * (34.0 * (1.0 - k) + 5.0), Color(hot, 0.5 * fade * (1.0 - k)))
				_glow(p, Vector2.ONE * (13.0 * (1.0 - k) + 2.0), Color(1.0, 0.9, 0.6, 0.9 * fade * (1.0 - k)))
		"fire", "star":
			var star := _kind == "star"
			var hot := Color(1.0, 0.45, 0.1) if not star else Color(0.55, 0.7, 1.0)
			_wave(minf(1.0, t * 1.4), hot, 40.0)
			for s in _seed:
				var a := s.x * TAU
				var d := sqrt(s.y) * _radius * minf(1.0, t * 3.0 + 0.3)
				var p := Vector2(cos(a) * d, sin(a) * d * 0.5)
				if star:  # falls from the sky
					var drop := clampf(t * 2.2 - s.z * 0.9, 0.0, 1.0)
					if drop <= 0.0:
						continue
					var at := p + Vector2(-1, -2.4) * 260.0 * (1.0 - drop)
					if drop < 1.0:
						draw_line(at, at + Vector2(-1, -2.4) * 34.0, Color(hot, 0.7), 5.0)
						_glow(at, Vector2.ONE * 16.0, Color(1, 1, 1, 0.9))
					else:
						_glow(p, Vector2(40, 24), Color(hot, 0.8 * fade))
				else:
					var h := (40.0 + 110.0 * s.z) * sin(minf(1.0, t * 1.7) * PI * 0.62)
					_glow(p + Vector2(0, -h * 0.5), Vector2(20.0, 26.0 + h * 0.55) * (1.0 - t * 0.5), Color(hot, 0.42 * fade))
					_glow(p + Vector2(0, -h * 0.35), Vector2(9.0, 12.0 + h * 0.3), Color(1.0, 0.85, 0.45, 0.6 * fade))
		"frost":
			_wave(minf(1.0, t * 1.5), Color(0.4, 0.75, 1.0), 40.0)
			for s in _seed:
				var a := s.x * TAU
				var d := (0.25 + 0.75 * s.y) * _radius * minf(1.0, t * 3.5)
				var p := Vector2(cos(a) * d, sin(a) * d * 0.5)
				var h := (24.0 + 46.0 * s.z) * minf(1.0, t * 5.0)
				var ice := Color(0.6, 0.85, 1.0, 0.75 * fade)
				draw_primitive(PackedVector2Array([p + Vector2(-11, 0), p + Vector2(0, -h - 1.0), p + Vector2(11, 0), p + Vector2(0, 5)]), PackedColorArray([ice, ice, ice, ice]), PackedVector2Array())
		"shield", "aura", "heal":
			var c: Color = {"shield": Color(1.0, 0.8, 0.35), "aura": Color(1.0, 0.45, 0.15), "heal": Color(0.4, 1.0, 0.45)}[_kind]
			_wave(minf(1.0, t * 1.6), c, 18.0)
			_glow(Vector2(0, -90), Vector2(80, 130) * (0.8 + 0.3 * t), Color(c, 0.4 * fade))
			for s in _seed:
				var a := s.x * TAU + t * 5.0
				var y := -((s.y + t * 0.9) * 210.0)
				_glow(Vector2(cos(a) * 58.0, sin(a) * 26.0 + y), Vector2.ONE * (4.0 + 5.0 * s.z), Color(c.lightened(0.4), 0.8 * fade))
		"wind":
			for i in 5:
				var y := -20.0 - i * 38.0
				var a := t * 13.0 + i * 1.3
				draw_set_transform(Vector2(0, y), 0.0, Vector2(1.0, 0.42))
				draw_arc(Vector2.ZERO, 62.0 - i * 4.0, a, a + 3.6, 28, Color(0.7, 1.0, 0.9, 0.65 * fade), 5.0, true)
			_flat(false)
		"rain":
			for s in _seed:
				var a := s.x * TAU
				var d := sqrt(s.y) * _radius
				var p := Vector2(cos(a) * d, sin(a) * d * 0.5)
				var drop := clampf(t * 2.4 - s.z * 1.1, 0.0, 1.0)
				if drop <= 0.0:
					continue
				var at := p + Vector2(-0.35, -1.0) * 420.0 * (1.0 - drop)
				var shine := 0.9 if drop < 1.0 else fade
				draw_line(at, at + Vector2(-0.35, -1.0) * 44.0, Color(0.95, 0.85, 0.6, shine), 3.0, true)
				if drop >= 1.0:
					_glow(p, Vector2(16, 9), Color(1.0, 0.8, 0.4, 0.5 * fade))
		_:
			_glow(Vector2(0, -80), Vector2.ONE * 60.0 * (0.5 + t), Color(0.5, 0.75, 1.0, 0.7 * fade))
