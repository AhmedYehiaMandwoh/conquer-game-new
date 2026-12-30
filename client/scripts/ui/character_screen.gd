class_name CharacterScreen
extends Control
## Pick a character or create one, with a live preview.

signal chosen(id: int)
signal created(name: String, kind: String, appearance: int)
signal signed_out

const ABOUT := {
	"warrior": "Heavy armour, with a glaive or a longsword.",
	"archer": "Quick on their feet and deadly from afar.",
	"mage": "Commands powerful magic. Fragile, with deep mana.",
	"assassin": "Twin blades and the fastest stride in the realm.",
}

var _list: Array = []
var _creating := false
var _selected := 0
var _kind := "warrior"
var _look := 0
var _spin := 0.0
var _body: VBoxContainer
var _preview: AnimatedSprite2D
var _status: Label


func show_characters(list: Array) -> void:
	_list = list
	_creating = list.is_empty()
	_selected = maxi(0, list.size() - 1)
	_rebuild()


func show_status(text: String) -> void:
	if _status:
		_status.text = text


func _rebuild() -> void:
	for c in get_children():
		c.queue_free()
	_body = UiSkin.dialog(self, 860)
	var title := UiSkin.label("Create a character" if _creating else "Choose a character", 18, Color("ffd97a"))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_body.add_child(title)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	_body.add_child(row)
	var stage := Panel.new()
	stage.custom_minimum_size = Vector2(400, 470)
	row.add_child(stage)
	_preview = AnimatedSprite2D.new()
	_preview.centered = false
	_preview.position = Vector2(200, 400)
	_preview.scale = Vector2(1.7, 1.7)
	stage.add_child(_preview)
	var side := VBoxContainer.new()
	side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(side)
	if _creating:
		_build_form(side)
	else:
		_build_list(side)
	_status = UiSkin.label("", 11, Color("ff9a86"))
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_body.add_child(_status)
	_body.add_child(UiSkin.button("Sign out", signed_out.emit))
	_refresh()


func _build_list(side: VBoxContainer) -> void:
	for i in _list.size():
		var c: Dictionary = _list[i]
		var b := UiSkin.button("%s   Lv.%d %s" % [c.name, int(c.level), String(c["class"]).capitalize()], func() -> void:
			_selected = i
			_refresh())
		side.add_child(b)
	side.add_child(UiSkin.button("+ New character", func() -> void:
		_creating = true
		_rebuild()))
	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	side.add_child(gap)
	side.add_child(UiSkin.button("Enter world", func() -> void: chosen.emit(int(_list[_selected].id))))


func _build_form(side: VBoxContainer) -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	side.add_child(grid)
	var about := UiSkin.label("", 11)
	for k: String in ABOUT:
		var b := UiSkin.button(k.capitalize(), func() -> void:
			_kind = k
			about.text = ABOUT[k]
			_refresh())
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		if k not in Sprites.CLASSES:
			b.disabled = true
			b.tooltip_text = "Coming soon"
		grid.add_child(b)
	about.text = ABOUT[_kind]
	about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	about.custom_minimum_size = Vector2(360, 60)
	side.add_child(about)
	var looks := HBoxContainer.new()
	looks.add_theme_constant_override("separation", 10)
	side.add_child(looks)
	for i in 2:
		var b := UiSkin.button(["Man", "Woman"][i], func() -> void:
			_look = i
			_refresh())
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		looks.add_child(b)
	var field := LineEdit.new()
	field.placeholder_text = "Character name"
	field.max_length = 16
	side.add_child(field)
	side.add_child(UiSkin.button("Create", func() -> void: created.emit(field.text.strip_edges(), _kind, _look)))
	if not _list.is_empty():
		side.add_child(UiSkin.button("Back", func() -> void:
			_creating = false
			_rebuild()))


func _refresh() -> void:
	var c: Dictionary = {"class": _kind, "appearance": _look} if _creating else _list[_selected]
	var model := Sprites.model(c["class"], int(c.appearance))
	_preview.sprite_frames = Sprites.character(model)
	_preview.offset = -Sprites.anchor(model)
	_preview.play("idle_0")


func _process(delta: float) -> void:
	_spin += delta
	if _preview and _preview.sprite_frames:
		var name_ := "idle_%d" % (int(_spin / 1.2) % 8)
		if _preview.animation != name_:
			var at := _preview.frame
			_preview.play(name_)
			_preview.frame = at
