class_name Win
extends PanelContainer
## A movable window with a title and a close button.

var body := VBoxContainer.new()
var _title: Label
var _drag := false


static func make(title: String, width: float) -> Win:
	var w := Win.new()
	w.custom_minimum_size.x = width
	w.visible = false
	w.mouse_filter = Control.MOUSE_FILTER_STOP
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	w.add_child(column)
	var top := HBoxContainer.new()
	column.add_child(top)
	w._title = UiSkin.label(title, 14, UiSkin.GOLD)
	w._title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(w._title)
	top.add_child(UiSkin.icon("close", "Close", w.shut))
	w.body.add_theme_constant_override("separation", 10)
	column.add_child(w.body)
	return w


func retitle(text: String) -> void:
	_title.text = text


func open() -> void:
	if not visible:
		Sound.play("open", 0.0, -6.0)
	visible = true
	move_to_front()
	reset_size.call_deferred()
	keep_inside.call_deferred()


func shut() -> void:
	if visible:
		visible = false
		Sound.play("close", 0.0, -8.0)


func keep_inside() -> void:
	var room := get_parent_area_size()
	position = position.clamp(Vector2.ZERO, (room - size).max(Vector2.ZERO))


func clear() -> void:
	for c in body.get_children():
		body.remove_child(c)
		c.queue_free()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_drag = event.pressed
		move_to_front()
	elif event is InputEventMouseMotion and _drag:
		position += event.relative
		keep_inside()
