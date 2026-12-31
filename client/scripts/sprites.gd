class_name Sprites
## Builds and caches SpriteFrames from the rendered character atlases.

const CLASSES: Array[String] = ["warrior", "archer", "mage", "assassin", "monkey_king"]
const LONG_REACH := 4.5  ## from this reach up the staff is drawn at its grown length

static var _cache := {}
static var looks := {}  ## class -> the appearances it may be played with, when not both
static var flames := {}  ## class -> rrggbb of the fire on its weapon, when it burns


static func read_json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


## The colour of the fire on a class's weapon, or null when it does not burn.
static func flame(kind: String) -> Variant:
	if flames.has(kind):
		return Color(flames[kind])
	if flames.is_empty():
		return Color(1.0, 0.5, 0.12) if kind == "warrior" else null  # an older server
	return null


## The appearances a class may be played with, as the server listed them.
static func allowed(kind: String) -> Array:
	return looks.get(kind, [0, 1])


## Even appearances are men, odd ones are women. A staff that has grown is a different drawing.
## A class whose atlas has not been rendered yet wears the warrior's body, so it can be played first.
static func model(kind: String, appearance: int, helm := false, reach := 0.0) -> String:
	var k: String = kind if kind in CLASSES else CLASSES[0]
	var look := appearance
	var can := allowed(k)
	if not can.is_empty() and not can.has(look):
		look = can[0]  # a look the class no longer has never resolves to a drawing
	var name := "%s_%s%s" % [k, "f" if look % 2 else "m", "_helm" if helm and k == "warrior" else ""]
	if kind == "monkey_king" and reach >= LONG_REACH:
		name += "_long"
	if not FileAccess.file_exists("res://assets/characters/%s.json" % name):
		return "warrior_f" if appearance % 2 else "warrior_m"
	return name


## A round picture of someone, cut from their standing sprite.
static func portrait(name: String, size: float) -> TextureRect:
	character(name)
	var rect := TextureRect.new()
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.custom_minimum_size = Vector2.ONE * size
	rect.size = Vector2.ONE * size
	rect.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	rect.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var look := ShaderMaterial.new()
	look.shader = preload("res://assets/shaders/portrait.gdshader")
	rect.material = look
	var face := "res://assets/ui/face_%s.png" % name.trim_suffix("_helm")
	if ResourceLoader.exists(face):
		rect.texture = load(face)
		return rect
	var frame: AtlasTexture = _cache[name].frames.get_frame_texture("idle_1" if tall(name) > 0 else "idle_0", 0)
	rect.texture = frame.atlas
	var sheet := frame.atlas.get_size()
	var top := frame.region
	var side := top.size.y * 0.34 if tall(name) == 0 and name != "training_dummy" else maxf(top.size.x, top.size.y)
	var corner := Vector2(top.position.x + (top.size.x - side) / 2.0, top.position.y - side * 0.08 if tall(name) == 0 else top.get_center().y - side / 2.0)
	look.set_shader_parameter("region", Vector4(corner.x / sheet.x, corner.y / sheet.y, side / sheet.x, side / sheet.y))
	look.set_shader_parameter("cell", Vector4(top.position.x / sheet.x, top.position.y / sheet.y, top.size.x / sheet.x, top.size.y / sheet.y))
	return rect


## Height of a beast's back in metres; 0 for people.
static func tall(name: String) -> float:
	character(name)
	return _cache[name].tall


static func _hits(meta: Dictionary) -> Dictionary:
	var out := {}
	for k: String in meta.anims:
		out[k] = meta.anims[k].get("hit", 0.45)
	return out


## Tiles per second at which the feet of a moving animation stay planted. 0 when it was not measured.
static func stride(name: String, anim: String) -> float:
	return _cache[name].strides.get(anim, 0.0)


static func _strides(meta: Dictionary) -> Dictionary:
	var out := {}
	for k: String in meta.anims:
		if meta.anims[k].has("metres"):
			out[k] = meta.anims[k].metres / meta.anims[k].seconds / 0.808  # a tile is that many metres wide
	return out


## Part of an attack that passes before the blow lands.
static func hit(name: String, anim: String) -> float:
	return _cache[name].hits.get(anim, 0.45)


static func half(name: String) -> float:
	character(name)
	return _cache[name].half


## Where the weapon is in one picture: a list of [root x, y, tip x, y].
static func edges(name: String, anim: String, frame: int) -> Array:
	var all: Dictionary = _cache[name].edges
	var list: Array = all.get(anim, [])
	return list[frame] if frame < list.size() else []


static func scale_of(name: String) -> float:
	character(name)
	return _cache[name].scale


static func anchor(name: String) -> Vector2:
	character(name)
	var a: Array = _cache[name].anchor
	return Vector2(a[0], a[1])


static var _queue: Array[String] = []


## Reads every kind of player in the background, one per call when it is ready, so that
## someone new walking into view does not freeze the picture. Call it once per frame.
static func warm(start := false) -> void:
	if start:
		_queue.clear()
		for c in CLASSES:
			for look in 2:
				for helm in [false, true]:
					var m := model(c, look, helm)
					if not _cache.has(m) and m not in _queue:
						_queue.append(m)
	if _queue.is_empty():
		return
	var path := "res://assets/characters/%s.webp" % _queue[0]
	match ResourceLoader.load_threaded_get_status(path):
		ResourceLoader.THREAD_LOAD_INVALID_RESOURCE: ResourceLoader.load_threaded_request(path)
		ResourceLoader.THREAD_LOAD_LOADED, ResourceLoader.THREAD_LOAD_FAILED: character(_queue.pop_front())


static func character(name: String) -> SpriteFrames:
	if _cache.has(name):
		return _cache[name].frames
	if not ResourceLoader.exists("res://assets/characters/%s.json" % name):
		# no manifest: a grown staff falls back to the plain drawing, a class without art
		# to the first class that has one, so a missing manifest never stops the game
		var plain := name.trim_suffix("_long")
		if plain != name and ResourceLoader.exists("res://assets/characters/%s.json" % plain):
			push_warning("no manifest for %s, showing %s" % [name, plain])
			var frames := character(plain)
			_cache[name] = _cache[plain]  # said once, not on every dress
			return frames
		var fallback := model(CLASSES[0], 0)
		if fallback == name:
			push_error("no manifest for %s and nothing to fall back to" % name)
			return SpriteFrames.new()
		push_error("no manifest for %s, showing %s" % [name, fallback])
		return character(fallback)
	var meta := read_json("res://assets/characters/%s.json" % name)
	var path := "res://assets/characters/%s.webp" % name
	var reading := ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE
	var sheet: Texture2D = ResourceLoader.load_threaded_get(path) if reading else load(path)
	var size := Vector2(meta.size, meta.size)
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for kind: String in meta.anims:
		var a: Dictionary = meta.anims[kind]
		# the atlas says how many frames there are; the json only sets the pace. Counting
		# the json's frames here made a mismatch silently change how long the animation lasts.
		var count: int = (a.cells[0] as Array).size() if a.get("cells") and not a.cells.is_empty() else int(a.frames)
		if int(a.frames) != count:
			push_error("%s %s: %d frames in the atlas, %d in its manifest" % [name, kind, count, a.frames])
		var speed: float = float(count) / float(a.seconds) if float(a.get("seconds", 0.0)) > 0.0 else 1.0
		for dir in 8:
			var anim := "%s_%d" % [kind, dir]
			frames.add_animation(anim)
			frames.set_animation_loop(anim, a.loop)
			frames.set_animation_speed(anim, speed)
			for c: Array in a.cells[dir]:
				var tex := AtlasTexture.new()
				tex.atlas = sheet
				tex.filter_clip = true
				tex.region = Rect2(c[0], c[1], c[2], c[3])
				tex.margin = Rect2(Vector2(c[4], c[5]), size - Vector2(c[2], c[3]))
				frames.add_frame(anim, tex)
	_cache[name] = {"frames": frames, "anchor": meta.anchor, "scale": meta.get("scale", 1.0), "tall": meta.get("tall", 0.0), "half": meta.get("half", 46.0), "edges": meta.get("edges", {}), "hits": _hits(meta), "strides": _strides(meta)}
	return frames
