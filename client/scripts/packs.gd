extends Node
## The art travels in packs of its own beside the executable, so an update can replace one class or
## one screen instead of the whole game. Code, scenes and settings stay in TwinRealms.pck, which the
## engine loads by itself. This is the first autoload, so the packs are mounted before Sound lists
## the sounds and before any scene asks for a picture: what is loaded before a pack is mounted keeps
## its old version, and nothing may preload art.

const FOLDER := "data"
const PACKS: Array[String] = ["char_warrior", "char_archer", "char_mage", "char_assassin",
	"char_monkey_king", "beasts", "world", "ui", "audio"]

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
	if not missing.is_empty() and not mounted.is_empty():
		push_error("packs missing beside the executable: %s" % ", ".join(missing))


## The folder the game was started from: the folder of the executable, or the folder a test run names
## with --packs=<folder> when the engine was handed the code pack instead of an executable.
func install_dir() -> String:
	for dir: String in _candidates():
		if not dir.is_empty() and DirAccess.open(dir.path_join(FOLDER)) != null:
			return dir
	return ""


func _candidates() -> Array[String]:
	var out: Array[String] = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--packs="):
			out.append(a.trim_prefix("--packs="))
	out.append(OS.get_executable_path().get_base_dir())
	return out
