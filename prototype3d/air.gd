class_name Air
extends Node
## What is heard of the place itself: wind, the sea beyond the land, water near him, a storm and thunder far off. There is no music in this game.
## It asks the scene only where he is: Air.over(main, storm) once.

const DIR := "res://assets/air/"

var main: Node3D
var storm := false             ## Bellfall lies under bad weather; the city does not
var heard := 0                 ## thunder so far, for the check
var loud := {}                 ## what each sound is at now, 0..1
var _on := {}
var _next := 12.0
var _near := 99.0
var _ring := 0                 ## the water is looked for a little in every picture
var _best := 99.0
var _sky: AudioStreamPlayer
var _rolls: Array[AudioStream] = []


static func over(scene: Node3D, bad: bool) -> Air:
	var a := Air.new()
	a.main = scene
	a.storm = bad
	scene.add_child(a)
	return a


func _ready() -> void:
	for k: String in (["wind", "storm", "sea", "water"] if storm else ["wind", "water"]):
		var s := (load(DIR + k + ".wav") as AudioStreamWAV).duplicate() as AudioStreamWAV
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = int(s.get_length() * s.mix_rate)
		var p := AudioStreamPlayer.new()
		p.stream = s
		p.bus = "Music"                               # the bus keeps its old name, so the player's own volume stays
		p.volume_db = -60.0
		add_child(p)
		p.play(randf() * s.get_length())
		_on[k] = p
		loud[k] = 0.0
	_sky = AudioStreamPlayer.new()                    # all is read before it is needed: nothing may hold up a picture
	_sky.bus = "Music"
	_sky.max_polyphony = 3
	add_child(_sky)
	for i in 3:
		_rolls.append(load(DIR + "thunder_%d.wav" % (i + 1)))


func _process(dt: float) -> void:
	if main.me == null:
		return
	var at: Vector3 = main.me.position
	_water(at)
	var want := {"wind": 0.5 if storm else 0.3, "water": 0.8 * clampf(1.0 - _near / 12.0, 0.0, 1.0)}
	if storm:
		var rim := minf(minf(at.x, main.wide - at.x), minf(at.z, main.breadth - at.z))      # the sea is beyond the edges of the land
		want["sea"] = lerpf(0.12, 0.85, clampf(1.0 - rim / 70.0, 0.0, 1.0))
		want["storm"] = 0.35 + 0.25 * clampf(at.y / 15.0, 0.0, 1.0)
		_next -= dt
		if _next <= 0.0:
			_next = randf_range(18.0, 50.0)
			thunder()
	for k: String in want:
		loud[k] = move_toward(loud[k], want[k], dt * 0.5)
		_on[k].volume_db = linear_to_db(maxf(loud[k], 0.001))


func thunder() -> void:
	heard += 1
	_sky.stream = _rolls.pick_random()
	_sky.volume_db = randf_range(-11.0, -2.0)
	_sky.pitch_scale = randf_range(0.85, 1.1)
	_sky.play()


## Metres to the nearest water, as far as 12: two places in each picture, all round him in less than a second.
func _water(at: Vector3) -> void:
	for n in 2:
		var far: float = [0.5, 2.5, 5.0, 8.0, 12.0][_ring / 10]
		var q := at + Vector3(cos(TAU * _ring / 10.0), 0, sin(TAU * _ring / 10.0)) * far
		if far < _best and (main.wet_at(q.x, q.z) - main.high_at(q.x, q.z) > 0.15 if storm else main.tile(int(q.x), int(q.z)) == "w"):
			_best = far
		_ring += 1
		if _ring == 50:
			_ring = 0
			_near = _best
			_best = 99.0
