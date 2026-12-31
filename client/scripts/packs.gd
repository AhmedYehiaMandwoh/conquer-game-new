extends Node
## The art travels in packs of its own beside the executable, so an update can replace one class or
## one screen instead of the whole game. Code, scenes and settings stay in TwinRealms.pck, which the
## engine loads by itself. This is the first autoload, so the packs are mounted before Sound lists
## the sounds and before any scene asks for a picture: what is loaded before a pack is mounted keeps
## its old version, and nothing may preload art.

const FOLDER := "data"
const PACKS: Array[String] = ["characters", "world", "ui", "audio"]

var mounted: Array[String] = []
var missing: Array[String] = []


func _ready() -> void:
	var dir := install_dir()
	if dir == "":
		return  # started from the editor, where the art is in res:// already
	for pack: String in PACKS:
		var path: String = dir.path_join(FOLDER).path_join(pack + ".pck")
		if not FileAccess.file_exists(path):
			missing.append(pack)
			continue
		if ProjectSettings.load_resource_pack(path, true):
			mounted.append(pack)
		else:
			missing.append(pack)
			push_error("pack %s would not mount: %s" % [pack, path])
	if not missing.is_empty() and mounted.size() > 0:
		push_error("packs missing beside the executable: %s" % ", ".join(missing))


## The folder the game was started from: the folder of the code pack when the engine was handed one,
## otherwise the folder of the executable. Empty when neither holds a data folder.
func install_dir() -> String:
	for dir: String in _candidates():
		if DirAccess.dir_exists_absolute(dir.path_join(FOLDER)):
			return dir
	return ""


func _candidates() -> Array[String]:
	var out: Array[String] = []
	var args := OS.get_cmdline_args()
	for i in args.size():
		var a: String = args[i]
		if a.begins_with("--main-pack="):
			out.append(a.trim_prefix("--main-pack=").get_base_dir())
		elif a == "--main-pack" and i + 1 < args.size():
			out.append(args[i + 1].get_base_dir())
	out.append(OS.get_executable_path().get_base_dir())
	return out
