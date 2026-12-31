class_name CharacterScreen
extends Stage
## Pick a character or create one. The heroes stand in the square and can be clicked.

signal chosen(id: int)
signal created(name: String, kind: String, appearance: int)
signal signed_out

const ABOUT := {
	"warrior": "Heavy armour and a burning glaive, or a longsword.",
	"archer": "Quick on their feet and deadly from afar.",
	"mage": "Commands powerful magic. Fragile, with deep mana.",
	"assassin": "Twin blades and the fastest stride in the realm.",
	"monkey_king": "A staff that reaches as far as he grows it, and copies of himself to swing it.",
}
const LEFT := 816.0
const WIDE := 414.0

var _list: Array = []
var _creating := false
var _selected := 0
var _kind := "warrior"
var _look := 0
var _typed := ""
var _status: Label
var _side: Array = [null, null]  ## who stands left and right: {"kind", "look", "index"} or null
var _heroes: Array[Control] = []
var _names: Array[Button] = []
var _rows: Array[Control] = []
var _y := 0.0


func show_characters(list: Array) -> void:
	if list.size() != _list.size():
		_typed = ""
	_list = list
	_creating = list.is_empty()
	_selected = maxi(0, list.size() - 1)
	_rebuild()


func show_status(text_: String) -> void:
	if _status:
		_status.text = text_


func _rebuild() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	for d in resized.get_connections():
		resized.disconnect(d.callable)
	board = Control.new()
	_wind = Control.new()
	_petals.clear()
	_heroes.clear()
	build("square.jpg")
	var behind := Control.new()  # heroes stand behind the panel
	behind.name = "Heroes"
	behind.mouse_filter = MOUSE_FILTER_IGNORE
	put(behind, Rect2(Vector2.ZERO, size_in))
	put(UiSkin.picture(Stage.art("panel.png"), part("panel").size), part("panel"))
	_names.clear()
	for i in 2:
		var b := Stage.button("", "red", _pick_side.bind(i))
		put(b, Rect2(505 if i == 0 else 1275, 1012, 330, 49))
		_names.append(b)
	_y = 396.0
	var title := Stage.text("Create a Character" if _creating else "Choose a Character", 22, Color("ffd98a"))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_row(title, 32)
	if _creating:
		_build_form()
	else:
		_build_list()
	_status = Stage.text("", 18, Color("ff9a86"))
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var plate := PanelContainer.new()
	plate.add_theme_stylebox_override("panel", UiSkin.box(Color(0.10, 0.05, 0.05, 0.9), Color("b98a3c"), 2, 6, 8))
	plate.mouse_filter = MOUSE_FILTER_IGNORE
	plate.add_child(_status)
	put(plate, Rect2(850, 822, 346, 40))
	plate.visible = false
	finish()
	_refresh()


func _process(delta: float) -> void:
	super(delta)
	if _status:
		_status.get_parent().visible = _status.text != ""


func _row(c: Control, high: float, gap := 7.0) -> void:
	put(c, Rect2(LEFT, _y, WIDE, high))
	_y += high + gap


func _build_list() -> void:
	_rows.clear()
	for i in _list.size():
		var c: Dictionary = _list[i]
		var b := Stage.button("%s   Lv.%d %s" % [c.name, int(c.level), String(c["class"]).capitalize()], "red", func() -> void:
			_selected = i
			_refresh())
		_row(b, 47)
		_rows.append(b)
	_row(Stage.button("+ New Character", "red", func() -> void:
		_creating = true
		_rebuild()), 47)
	_y = 688.0
	var go := Stage.button("Enter World", "gold", func() -> void: chosen.emit(int(_list[_selected].id)))
	_row(go, 50)
	_row(Stage.button("Sign Out", "red", signed_out.emit), 47)


func _build_form() -> void:
	_rows.clear()
	var i := 0
	for k: String in ABOUT:
		var b := Stage.button(k.capitalize(), "red", func() -> void:
			_kind = k
			_refresh())
		put(b, Rect2(LEFT + (i % 2) * 209.0, _y + (i / 2) * 53.0, 205, 47))
		b.set_meta("kind", k)
		_rows.append(b)
		i += 1
	_y += 163.0  # three rows of classes now, not two
	var about := Stage.text("", 18)
	about.name = "About"
	about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	about.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_row(about, 50)
	var field_ := Stage.field("Character Name", "field_user")
	field_.max_length = 16
	field_.text = _typed
	field_.text_changed.connect(func(t: String) -> void: _typed = t)
	var make := func() -> void: created.emit(_typed.strip_edges(), _kind, _look)
	field_.text_submitted.connect(func(_t: String) -> void: make.call())
	_row(field_, 48, 9)
	_row(Stage.button("Create", "gold", make), 50)
	if _list.is_empty():
		_row(Stage.button("Sign Out", "red", signed_out.emit), 47)
	else:
		_row(Stage.button("Back", "red", func() -> void:
			_creating = false
			_rebuild()), 47)


## Man on the left and woman on the right, as in the picture.
func _pick_side(i: int) -> void:
	var who: Variant = _side[i]
	if who == null:
		return
	if _creating:
		_look = i
	else:
		_selected = who.index
	_refresh()


func _refresh() -> void:
	_side = [null, null]
	if _creating:
		var can: Array = Sprites.allowed(_kind)
		for i in 2:
			_side[i] = {"kind": _kind, "look": i, "index": 0, "name": ["Man", "Woman"][i]} if can.has(i) else null
		if not can.has(_look):
			_look = can[0] if not can.is_empty() else 0
		board.get_node("About").text = ABOUT[_kind]
	else:
		var order := range(_list.size())
		order.erase(_selected)
		for i: int in [_selected] + order:
			var c: Dictionary = _list[i]
			var at := int(c.appearance) % 2
			if _side[at] == null:
				_side[at] = {"kind": c["class"], "look": at, "index": i, "name": c.name}
	for n in _heroes:
		n.queue_free()
	_heroes.clear()
	for f in board.get_children():
		if f is Flame:
			f.queue_free()
	for i in 2:
		var who: Variant = _side[i]
		_names[i].visible = who != null
		if who == null:
			continue
		var on: bool = _look == i if _creating else who.index == _selected
		_names[i].text = who.name
		Stage.paint(_names[i], "gold" if on else "red")
		var model := Sprites.model(who.kind, who.look)
		var h: Dictionary = Stage.layout().heroes[model]
		var pic := UiSkin.picture(Stage.art(model + ".png"), Vector2(h.at[2], h.at[3]))
		pic.position = Vector2(h.at[0], h.at[1])
		pic.mouse_filter = MOUSE_FILTER_STOP
		pic.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		pic.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				Sound.play("click", 0.0, -6.0)
				_pick_side(i))
		board.get_node("Heroes").add_child(pic)
		_heroes.append(pic)
		if model == "warrior_m":
			burn(h.blades, 0.5)
	for i in _rows.size():
		var on: bool = _rows[i].get_meta("kind") == _kind if _creating else i == _selected
		Stage.paint(_rows[i], "gold" if on else "red")
	board.move_child(_wind, -1)
