extends CanvasLayer
## The way between the city and the war map: the screen darkens, the scenes change places, and it clears again.

const SCENES := {"city": "res://main.tscn", "war": "res://war.tscn"}

var busy := false
var by_gate := false         ## he is coming home: he stands before the gate, not where a new day starts
var _dark: ColorRect
var _name: Label
var _below: Label


func _ready() -> void:
	layer = 50
	_dark = ColorRect.new()
	_dark.color = Color("0b0a0c")
	_dark.theme = UiSkin.build()
	_dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_dark)
	var two := VBoxContainer.new()
	two.set_anchors_preset(Control.PRESET_FULL_RECT)
	two.alignment = BoxContainer.ALIGNMENT_CENTER
	_dark.add_child(two)
	_name = UiSkin.label("", 34, UiSkin.GOLD)
	_below = UiSkin.label("", 12)
	for l: Label in [_name, _below]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		two.add_child(l)
	visible = false


func go(where: String) -> void:
	if busy:
		return
	busy = true
	by_gate = where == "city"
	_name.text = "Bellfall" if where == "war" else "Twin City"
	_below.text = "You start with a bamboo pole. Your own things stay in the city." if where == "war" else "Your own things are as you left them."
	_dark.modulate.a = 0.0
	visible = true
	Sound.play("buff")
	var tw := create_tween()
	tw.tween_property(_dark, "modulate:a", 1.0, 0.3)
	await tw.finished
	await get_tree().process_frame
	Net.hud = null
	Net.world = null
	var was := get_tree().current_scene
	get_tree().change_scene_to_file(SCENES[where])
	while get_tree().current_scene == null or get_tree().current_scene == was or not get_tree().current_scene.is_node_ready():
		await get_tree().process_frame
	for i in 12:                                    # the first pictures are slow: they pass in the dark
		await get_tree().process_frame
	tw = create_tween()
	tw.tween_property(_dark, "modulate:a", 0.0, 0.5)
	await tw.finished
	visible = false
	busy = false
