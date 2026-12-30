class_name Sprites
## Builds and caches SpriteFrames from the generated character sheets.

const CLASSES: Array[String] = ["warrior", "archer", "mage", "assassin"]
const LOOPED := ["idle", "walk"]
const FPS := {"idle": 4.0, "walk": 11.0, "attack": 12.0, "hit": 8.0, "death": 8.0}

static var _cache := {}
static var _meta := {}


static func anchor() -> Vector2:
	_load_meta()
	return Vector2(_meta.anchor[0], _meta.anchor[1])


static func _load_meta() -> void:
	if _meta.is_empty():
		_meta = read_json("res://assets/characters/sheet.json")


static func read_json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


static func character(kind: String, appearance: int) -> SpriteFrames:
	var key := "%s_%d" % [kind, appearance]
	if _cache.has(key):
		return _cache[key]
	_load_meta()
	var size := int(_meta.size)
	var sheet: Texture2D = load("res://assets/characters/%s.png" % key)
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for dir in 8:
		var col := 0
		for entry: Array in _meta.anims:
			var anim := "%s_%d" % [entry[0], dir]
			frames.add_animation(anim)
			frames.set_animation_loop(anim, entry[0] in LOOPED)
			frames.set_animation_speed(anim, FPS[entry[0]])
			for i in int(entry[1]):
				var tex := AtlasTexture.new()
				tex.atlas = sheet
				tex.region = Rect2(col * size, dir * size, size, size)
				frames.add_frame(anim, tex)
				col += 1
	_cache[key] = frames
	return frames
