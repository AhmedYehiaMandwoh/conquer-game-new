class_name TrialBoard
extends Win
## The keeper's window: what the trial is, alone or together, and the groups that wait.

var trial: Trial
var _offer := {}  ## what is on show, empty after a defeat
var _next := 0.0


## Groups come and go while the window is open.
func _process(delta: float) -> void:
	if not visible or _offer.is_empty():
		return
	_next -= delta
	if _next <= 0.0:
		_next = 2.0
		trial.ask("board")


static func create(owner_: Trial) -> TrialBoard:
	var b := TrialBoard.new()
	b.trial = owner_
	b.dress("Co-Solo Trial", 660)
	b.position = Vector2(600, 150)
	return b


func _line(left: String, right: String, tone := Color.WHITE) -> void:
	var row := HBoxContainer.new()
	var l := UiSkin.label(left, 10.5)
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(l)
	row.add_child(UiSkin.label(right, 10.5, tone))
	body.add_child(row)


func _prizes(items: Variant, gold: int, xp: int) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.add_child(UiSkin.picture(load("res://assets/ui/items/gold.png"), Vector2(40, 40)))
	row.add_child(UiSkin.label("%d Gold" % gold, 11, UiSkin.GOLD))
	row.add_child(UiSkin.label("   %d EXP   " % xp, 11, Color("cbe0a0")))
	for i: Dictionary in items if items else []:
		var s := Slot.make(trial.hud, "show", 0, 56)
		s.show_item(i.item, int(i.n))
		row.add_child(s)
		row.add_child(UiSkin.label(trial.hud.session.item(i.item).name, 10, Color("ffb070")))
	body.add_child(row)


func _buttons(list: Array) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	for b: Array in list:
		var button := UiSkin.button(b[0], b[1])
		button.size_flags_horizontal = SIZE_EXPAND_FILL
		button.focus_mode = FOCUS_NONE
		row.add_child(button)
	body.add_child(row)


func show_offer(d: Dictionary) -> void:
	if visible and d == _offer:
		return  # nothing new: leave the buttons under the mouse alone
	_offer = d
	_next = 2.0
	clear()
	retitle("Co-Solo Trial")
	body.add_child(UiSkin.wrapped("Two waves and a beast wait in the court beyond the portal. Red marks on the ground warn of heavy blows: step out, or jump with Ctrl + click.", 10.5, 600))
	_line("Duration", "%d to %d minutes" % [int(d.minutes[0]), int(d.minutes[1])])
	_line("Difficulty", "Matches level %d and grows with every companion" % int(d.level), Color("ffb070"))
	body.add_child(UiSkin.label("Rewards when nobody falls", 11, UiSkin.GOLD))
	_prizes(d.items, int(d.gold), int(d.xp))
	body.add_child(UiSkin.wrapped("Mentor bonus: extra EXP and Star Iron for helping a player up to level %d who is %d levels below you." % [int(d.mentor_novice), int(d.mentor_gap)], 9.5, 600, Color("cbb98f")))
	var mine: Dictionary = {}
	for g: Dictionary in d.groups:
		if g.id == d.get("mine", ""):
			mine = g
	if mine.is_empty():
		_buttons([["Solo", func() -> void: trial.ask("solo")], ["Co-op (2-%d players)" % int(d.party), func() -> void: trial.ask("create")]])
		for g: Dictionary in d.groups:
			var row := HBoxContainer.new()
			var names := ", ".join(g.members.map(func(m: Dictionary) -> String: return "%s Lv.%d" % [m.name, int(m.level)]))
			var l := UiSkin.label(names + "   %d/%d" % [g.members.size(), int(d.party)], 10.5)
			l.size_flags_horizontal = SIZE_EXPAND_FILL
			row.add_child(l)
			var join := UiSkin.button("Join", func() -> void: trial.ask("join", g.id))
			join.disabled = g.members.size() >= int(d.party)
			join.focus_mode = FOCUS_NONE
			row.add_child(join)
			body.add_child(row)
	else:
		body.add_child(UiSkin.label("Your group   %d/%d" % [mine.members.size(), int(d.party)], 11.5, UiSkin.GOLD))
		for m: Dictionary in mine.members:
			_line("%s   Lv.%d" % [m.name, int(m.level)], "Leader" if m == mine.members[0] else "Ready", Color("9fe8a0"))
		var leave := ["Leave group", func() -> void: trial.ask("leave")]
		if int(mine.members[0].id) != trial.hud.session.id:
			body.add_child(UiSkin.label("Waiting for the leader to start.", 10, Color("cbb98f")))
			_buttons([leave])
		elif mine.members.size() < 2:
			body.add_child(UiSkin.label("Waiting for companions. They join here, at the Warden.", 10, Color("cbb98f")))
			_buttons([leave])
		else:
			_buttons([["Start", func() -> void: trial.ask("start")], leave])
	open()


## After a defeat, back in the city.
func show_result(d: Dictionary) -> void:
	_offer = {}
	clear()
	retitle("Defeat")
	body.add_child(UiSkin.wrapped(d.text, 12, 600, Color("ff9a80")))
	body.add_child(UiSkin.wrapped("Elixirs help (F1). Keep moving when the ground turns red.", 10, 600, Color("cbb98f")))
	_buttons([["Try again", func() -> void: trial.ask("solo" if d.solo else "retry")], ["Close", shut]])
	open()
