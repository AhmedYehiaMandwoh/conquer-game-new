extends Node
## Which key does what. The player changes them in the Keys window, and they are remembered.

signal changed

const PATH := "user://keys.cfg"
const FIRST := {"slot_1": KEY_1, "slot_2": KEY_2, "slot_3": KEY_3, "slot_4": KEY_4, "slot_5": KEY_5, "slot_6": KEY_6, "slot_7": KEY_7, "slot_8": KEY_8, "slot_9": KEY_9, "slot_10": KEY_0,
	"potion_1": KEY_F1, "potion_2": KEY_F2,
	"forward": KEY_W, "back": KEY_S, "left": KEY_A, "right": KEY_D, "run": KEY_SHIFT, "jump": KEY_SPACE, "crouch": KEY_C, "dodge": KEY_F, "stow": KEY_T, "talk": KEY_E, "mouse": KEY_CTRL, "camera": KEY_V,
	"character": KEY_U, "skills": KEY_K, "inventory": KEY_I, "quest": KEY_Q, "guild": KEY_G, "party": KEY_P, "map": KEY_M, "chat": KEY_ENTER, "hide": KEY_H}
const FIGHT := ["slot_1", "slot_2", "slot_3", "slot_4", "slot_5", "slot_6", "slot_7", "slot_8", "slot_9", "slot_10", "potion_1", "potion_2", "talk", "mouse", "camera"]
const REST := ["forward", "back", "left", "right", "run", "jump", "crouch", "dodge", "stow", "character", "skills", "inventory", "quest", "guild", "party", "map", "chat", "hide"]
const NAMES := {"slot_1": "Square 1", "slot_2": "Square 2", "slot_3": "Square 3", "slot_4": "Square 4", "slot_5": "Square 5", "slot_6": "Square 6", "slot_7": "Square 7", "slot_8": "Square 8", "slot_9": "Square 9", "slot_10": "Square 10",
	"potion_1": "Red elixir", "potion_2": "Blue elixir", "forward": "Forward", "back": "Back", "left": "Left", "right": "Right", "run": "Run (hold)", "jump": "Jump", "crouch": "Crouch, twice: lie down", "dodge": "Dodge, roll", "stow": "Weapon on the back",
	"talk": "Talk, trade", "mouse": "Show the mouse", "camera": "High camera", "character": "Character", "skills": "Skills", "inventory": "Inventory", "quest": "Quests", "guild": "Guild", "party": "Party", "map": "Map", "chat": "Chat", "hide": "Hide the screen"}

var now := {}  ## action -> physical key, or minus a mouse button


func _ready() -> void:
	now = FIRST.duplicate()
	if OS.get_cmdline_user_args().size() > 0:
		return  # the checks use the first keys and leave the player's alone
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		for a: String in FIRST:
			now[a] = int(cfg.get_value("keys", a, FIRST[a]))


func _store() -> void:
	if OS.get_cmdline_user_args().size() == 0:
		var cfg := ConfigFile.new()
		for a: String in now:
			cfg.set_value("keys", a, now[a])
		cfg.save(PATH)
	changed.emit()


## Gives an action a key. Whoever had that key gets the old one; returns that action.
func assign(action: String, code: int) -> String:
	var other := find(code)
	if other == action:
		return ""
	if other != "":
		now[other] = now[action]
	now[action] = code
	_store()
	return other


func reset() -> void:
	now = FIRST.duplicate()
	_store()


func find(code: int) -> String:
	for a: String in now:
		if int(now[a]) == code:
			return a
	return ""


func held(action: String) -> bool:
	var c := int(now[action])
	return Input.is_mouse_button_pressed(-c as MouseButton) if c < 0 else Input.is_physical_key_pressed(c as Key)


func long(action: String) -> String:
	var c := int(now[action])
	if c < 0:
		return {2: "Right mouse", 3: "Middle mouse", 8: "Mouse 4", 9: "Mouse 5"}.get(-c, "Mouse %d" % -c)
	return OS.get_keycode_string(c)


## As it fits in the corner of a square.
func short(action: String) -> String:
	var t := long(action)
	return {"Space": "Spc", "Shift": "Shf", "Escape": "Esc", "Right mouse": "RMB", "Middle mouse": "MMB", "Mouse 4": "M4", "Mouse 5": "M5", "CapsLock": "Cap", "Backspace": "Bsp", "QuoteLeft": "`"}.get(t, t)
