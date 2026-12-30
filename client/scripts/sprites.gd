class_name Sprites
## Builds and caches SpriteFrames from the rendered character atlases.

## Classes that already have finished models. The others follow in the same style.
const CLASSES: Array[String] = ["warrior", "mage"]

static var _cache := {}


static func read_json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


## Even appearances are men, odd ones are women.
static func model(kind: String, appearance: int) -> String:
	return "%s_%s" % [kind if kind in CLASSES else CLASSES[0], "f" if appearance % 2 else "m"]


static func scale_of(name: String) -> float:
	character(name)
	return _cache[name].scale


static func anchor(name: String) -> Vector2:
	character(name)
	var a: Array = _cache[name].anchor
	return Vector2(a[0], a[1])


static func character(name: String) -> SpriteFrames:
	if _cache.has(name):
		return _cache[name].frames
	var meta := read_json("res://assets/characters/%s.json" % name)
	var sheet: Texture2D = load("res://assets/characters/%s.webp" % name)
	var size := Vector2(meta.size, meta.size)
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for kind: String in meta.anims:
		var a: Dictionary = meta.anims[kind]
		for dir in 8:
			var anim := "%s_%d" % [kind, dir]
			frames.add_animation(anim)
			frames.set_animation_loop(anim, a.loop)
			frames.set_animation_speed(anim, a.frames / a.seconds)
			for c: Array in a.cells[dir]:
				var tex := AtlasTexture.new()
				tex.atlas = sheet
				tex.filter_clip = true
				tex.region = Rect2(c[0], c[1], c[2], c[3])
				tex.margin = Rect2(Vector2(c[4], c[5]), size - Vector2(c[2], c[3]))
				frames.add_frame(anim, tex)
	_cache[name] = {"frames": frames, "anchor": meta.anchor, "scale": meta.scale if meta.has("scale") else 1.0}
	return frames
