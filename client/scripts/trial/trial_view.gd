class_name TrialView
extends Control
## What is shown inside the arena: progress, companions, the boss, big announcements and the result.

var trial: Trial

var _state := {}
var _limit := 0.0  ## seconds, counted down here between messages
var _wait := 0.0
var _title := UiSkin.label("", 13, UiSkin.GOLD)
var _left := UiSkin.label("", 10.5)
var _time := UiSkin.label("", 10.5)
var _hint: Label
var _party := VBoxContainer.new()
var _bars := {}  ## player -> bar
var _boss: Control
var _boss_name := UiSkin.label("", 12)
var _boss_hp: TextureProgressBar
var _banner := UiSkin.label("", 30, UiSkin.GOLD)
var _count := UiSkin.label("", 44, Color.WHITE)
var _down := UiSkin.label("", 14, Color("ff9a80"))
var _shown := ""
var _result: Control


func setup(t: Trial) -> void:
	trial = t
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(PRESET_TOP_RIGHT)
	panel.offset_left = -292
	panel.offset_right = -12
	panel.offset_top = 262
	add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	panel.add_child(column)
	_hint = UiSkin.wrapped("", 8.5, 220, Color("cbb98f"))
	for c: Control in [_title, _left, _time, _hint, _party]:
		column.add_child(c)
	var out := UiSkin.button("Leave trial", func() -> void: trial.ask("home"))
	out.focus_mode = FOCUS_NONE
	out.name = "Leave"
	out.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS  # never lost when the panel changes during a click
	column.add_child(out)
	_boss = Control.new()
	_boss.mouse_filter = MOUSE_FILTER_IGNORE
	_boss.set_anchors_preset(PRESET_CENTER_TOP)
	_boss.offset_left = -300
	_boss.offset_right = 300
	_boss.offset_top = 112
	_boss.offset_bottom = 170
	add_child(_boss)
	_boss_name.set_anchors_preset(PRESET_TOP_WIDE)
	_boss_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_boss.add_child(_boss_name)
	_boss_hp = UiSkin.bar("red", 10)
	_boss_hp.position = Vector2(0, 28)
	_boss_hp.size = Vector2(600, 26)
	_boss.add_child(_boss_hp)
	_boss.visible = false
	for l: Array in [[_banner, 210], [_count, 262], [_down, 340]]:
		l[0].set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
		l[0].offset_top = l[1]
		l[0].horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l[0].add_theme_constant_override("outline_size", 14)
		add_child(l[0])
	_banner.modulate.a = 0.0


func banner(text: String, tone := UiSkin.GOLD) -> void:
	_banner.text = text
	_banner.add_theme_color_override("font_color", tone)
	_banner.modulate.a = 1.0
	var t := _banner.create_tween()
	t.tween_interval(1.8)
	t.tween_property(_banner, "modulate:a", 0.0, 0.7)


func show_state(d: Dictionary) -> void:
	_state = d
	if d.has("limit_ms"):
		_limit = float(d.limit_ms) / 1000.0
	_wait = float(d.get("wait_ms", 0)) / 1000.0
	var stage := "%s %s" % [d.state, d.get("resting", false)]
	if stage != _shown:
		_shown = stage
		if d.state != "return":
			banner(d.title, Color("9fe8a0") if d.get("resting", false) or d.state == "rewards" else Color("ff8a70") if d.state == "failed" else UiSkin.GOLD)
			Sound.play("quest" if d.get("resting", false) or d.state in ["lobby", "rewards"] else "howl", 0.0, -5.0)
	_title.text = d.title
	_hint.text = d.get("hint", "")
	_hint.visible = _hint.text != ""
	_left.visible = int(d.total) > 0 and d.state in ["wave1", "wave2", "miniboss"]
	_left.text = "Foes left   %d / %d" % [int(d.left), int(d.total)]
	for c in _party.get_children():
		c.queue_free()
	_bars.clear()
	if not d.solo:
		for m: Dictionary in d.party if d.party else []:
			_party.add_child(UiSkin.label("%s   Lv.%d" % [m.name, int(m.level)], 9, Color("9a8c7c") if m.get("down", false) else UiSkin.PALE))
			var b := UiSkin.bar("red", 7.5)
			b.custom_minimum_size = Vector2(220, 16)
			_party.add_child(b)
			_bars[int(m.id)] = b
	_boss.visible = d.has("boss")


func _clock(s: float) -> String:
	return "%d:%02d" % [int(s) / 60, int(s) % 60]


func _process(delta: float) -> void:
	if _state.is_empty() or not is_instance_valid(trial.world) or trial.world.me() == null:
		return
	var fighting: bool = _state.state in ["wave1", "wave2", "miniboss"]
	if fighting:
		_limit = maxf(0.0, _limit - delta)
	_wait = maxf(0.0, _wait - delta)
	_time.visible = fighting or _wait > 0.0
	_time.text = "Time left   " + _clock(_limit if fighting else _wait)
	_count.text = str(ceili(_wait)) if _wait > 0.0 and (_state.state == "lobby" or _state.get("resting", false)) else ""
	for id: int in _bars:
		var a: Actor = trial.world.actors.get(id)
		if a:
			UiSkin.fill(_bars[id], float(a.info.hp), float(a.info.max_hp), "%d / %d" % [int(a.info.hp), int(a.info.max_hp)])
	# one bar is enough for a boss that is also the target
	trial.hud._target.modulate.a = 0.0 if _boss.visible and trial.world.target_id == int(_state.boss) else 1.0
	if _boss.visible:
		var a: Actor = trial.world.actors.get(int(_state.boss))
		if a:
			_boss_name.text = "%s   Lv.%d   Phase %d" % [a.info.name, int(a.info.level), int(_state.get("phase", 1))]
			UiSkin.fill(_boss_hp, float(a.info.hp), float(a.info.max_hp), "%d / %d" % [int(a.info.hp), int(a.info.max_hp)])
	_down.text = "You have fallen. You rise again when your companions clear this wave." if not trial.world.me().is_alive() and fighting and not _state.solo else ""


func show_result(d: Dictionary) -> void:
	if _result:
		_result.queue_free()
	_result = Control.new()
	_result.mouse_filter = MOUSE_FILTER_IGNORE
	_result.set_anchors_preset(PRESET_FULL_RECT)
	_result.name = "Result"
	add_child(_result)
	var column := UiSkin.dialog(_result, 560)
	column.get_parent().get_parent().mouse_filter = MOUSE_FILTER_IGNORE
	var head := UiSkin.label("Victory" if d.won else "Defeat", 22, UiSkin.GOLD if d.won else Color("ff8a70"))
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(head)
	if not d.won:
		column.add_child(UiSkin.wrapped(d.text, 11, 500))
		column.add_child(UiSkin.label("Returning to Twin City...", 10, Color("cbb98f")))
		return
	Sound.play("level_up", 0.0, -4.0)
	var line := func(left: String, right: String, tone: Color) -> void:
		var row := HBoxContainer.new()
		var l := UiSkin.label(left, 11.5)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(l)
		row.add_child(UiSkin.label(right, 11.5, tone))
		column.add_child(row)
	line.call("Time", _clock(float(d.seconds)), Color.WHITE)
	line.call("Falls", "None, flawless" if d.get("flawless", false) else str(int(d.get("falls", 0))), Color("9fe8a0") if d.get("flawless", false) else Color.WHITE)
	line.call("Gold", "+%d" % int(d.gold), UiSkin.GOLD)
	line.call("EXP", "+%d" % int(d.xp), Color("cbe0a0"))
	for i: Dictionary in d.items if d.get("items") else []:
		line.call(trial.hud.session.item(i.item).name, "+%d" % int(i.n), Color("ffb070"))
	if d.has("mentor"):
		var extra := "+%d EXP" % int(d.mentor.xp)
		for i: Dictionary in d.mentor.items if d.mentor.get("items") else []:
			extra += "   +%d %s" % [int(i.n), trial.hud.session.item(i.item).name]
		line.call("Mentor bonus", extra, Color("8fd8ff"))
	var back := UiSkin.button("Return to Twin City", func() -> void: trial.ask("home"))
	back.name = "Home"
	column.add_child(back)
