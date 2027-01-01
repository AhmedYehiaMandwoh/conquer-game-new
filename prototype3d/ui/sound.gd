extends Node
## Music and effects. Volumes are remembered between sessions.

const PATH := "user://settings.cfg"
const VOICES := 20

var levels := {"Master": 0.8, "Music": 0.55, "Effects": 0.9}
var muted := false
var played := {}  ## how often each sound was used, for tests

var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _music := AudioStreamPlayer.new()
var _birds := AudioStreamPlayer.new()
var _track := ""
var _cache := {}
var _recent := {}
var _fade: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for bus: String in ["Music", "Effects"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
		AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		for k: String in levels:
			levels[k] = clampf(cfg.get_value("sound", k, levels[k]), 0.0, 1.0)
		muted = cfg.get_value("sound", "muted", false)
	_apply()
	# read in the background, so the first use of a sound never holds up the picture
	for dir: String in ["music", "sfx"]:
		for f in ResourceLoader.list_directory("res://assets/audio/" + dir):
			ResourceLoader.load_threaded_request("res://assets/audio/%s/%s" % [dir, f])
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = "Effects"
		add_child(p)
		_voices.append(p)
	for p: AudioStreamPlayer in [_music, _birds]:
		p.bus = "Music"
		add_child(p)
		p.finished.connect(p.play)


func _apply() -> void:
	for k: String in levels:
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index(k), linear_to_db(maxf(levels[k], 0.0001)))
	AudioServer.set_bus_mute(0, muted)


func change(bus: String, value: float) -> void:
	levels[bus] = value
	_apply()
	_store()


func toggle() -> void:
	muted = not muted
	_apply()
	_store()


func _store() -> void:
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	for k: String in levels:
		cfg.set_value("sound", k, levels[k])
	cfg.set_value("sound", "muted", muted)
	cfg.save(PATH)


func _stream(path: String) -> AudioStream:
	if not _cache.has(path):
		if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			_cache[path] = ResourceLoader.load_threaded_get(path)
		else:
			_cache[path] = load(path) if ResourceLoader.exists(path) else null
		if _cache[path] == null:
			push_error("Missing sound " + path)
	return _cache[path]


## distance in tiles from the listener makes a sound quieter; far ones are skipped.
func play(what: String, distance := 0.0, gain := 0.0, spread := 0.06) -> void:
	if distance > 16.0:
		return
	var now := Time.get_ticks_msec()
	if now - int(_recent.get(what, -1000)) < 45:  # the same sound twice at once is only loud
		return
	_recent[what] = now
	var s := _stream("res://assets/audio/sfx/%s.ogg" % what)
	if s == null:
		return
	var p := _voices[_next]
	_next = (_next + 1) % VOICES
	p.stream = s
	p.volume_db = gain - distance * 1.5
	p.pitch_scale = randf_range(1.0 - spread, 1.0 + spread)
	p.play()
	played[what] = int(played.get(what, 0)) + 1


## One of name_1, name_2, name_3.
func any(what: String, distance := 0.0, gain := 0.0) -> void:
	play("%s_%d" % [what, randi_range(1, 3)], distance, gain)


func music(track: String, birds := false) -> void:
	if birds != _birds.playing:
		if birds:
			_birds.stream = _stream("res://assets/audio/music/birds.ogg")
			_birds.volume_db = -14.0
			_birds.play()
		else:
			_birds.stop()
	if track == _track:
		return
	_track = track
	if _fade:
		_fade.kill()
	_fade = create_tween()
	if _music.playing:
		_fade.tween_property(_music, "volume_db", -50.0, 1.2)
	_fade.tween_callback(func() -> void:
		_music.stream = _stream("res://assets/audio/music/%s.ogg" % track)
		_music.volume_db = -20.0
		_music.play())
	_fade.tween_property(_music, "volume_db", 0.0, 1.5)


## The music fades away; the birds may stay.
func hush(birds := true) -> void:
	music(_track, birds)
	_track = ""
	if _fade:
		_fade.kill()
	_fade = create_tween()
	_fade.tween_property(_music, "volume_db", -50.0, 1.2)
	_fade.tween_callback(_music.stop)


## A short click for every button below a node.
func dress(b: BaseButton) -> void:
	b.pressed.connect(play.bind("click", 0.0, -6.0))
