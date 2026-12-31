extends Node
## Screen flow: connect -> sign in -> characters -> world, with automatic reconnection.

const RETRY := 2.0

var _token := ""
var _character := 0  ## re-entered automatically after a connection loss
var _final_notice := ""  ## set when the server closed us on purpose
var _stopped := false  ## the server refused this client for good: stop reconnecting
var _world: World
var _hud: Hud
var _session: Session
var _login: LoginScreen
var _characters: CharacterScreen
var _ui := CanvasLayer.new()
var _root := Control.new()
var _trial := Trial.new()
var _notice := UiSkin.label("", 14, Color("ffd97a"))


func _ready() -> void:
	add_child(_ui)
	add_child(_trial)
	_root.theme = UiSkin.build()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(_root)
	_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_notice.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_notice.offset_top = 70
	_root.add_child(_notice)
	Net.message.connect(_on_message)
	Net.ready_to_auth.connect(_on_ready_to_auth)
	Net.lost.connect(_on_lost)
	_show_login()
	if OS.is_debug_build():
		var bot := Autopilot.new()
		bot.main = self
		add_child(bot)
	Net.open()


func _full(c: Control) -> void:
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(c)


func _clear() -> void:
	for n: Node in [_login, _characters, _hud, _world]:
		if n:
			n.queue_free()
	_login = null
	_characters = null
	_hud = null
	_session = null
	_world = null


func _raise_notice(text: String) -> void:
	_notice.text = text
	_root.move_child(_notice, -1)


func _show_login(status := "") -> void:
	Sound.music("field")
	_clear()
	_token = ""
	_character = 0
	_login = LoginScreen.new()
	_full(_login)
	_login.submitted.connect(func(kind: String, user: String, password: String) -> void:
		_login.show_status("")
		Net.send(kind, {"username": user, "password": password}))
	_login.set_enabled(Net.online)
	_login.show_status(status)


func _on_ready_to_auth() -> void:
	_raise_notice("")
	if _token != "":
		Net.send("resume", {"token": _token})
	elif _login:
		_login.set_enabled(true)


func _on_lost() -> void:
	if _stopped:
		return
	if _final_notice != "":
		_show_login(_final_notice)
		_final_notice = ""
	elif _login:
		_login.set_enabled(false)
	_raise_notice("Connecting to the server...")
	await get_tree().create_timer(RETRY).timeout
	Net.open()


func _on_message(kind: String, data: Variant) -> void:
	match kind:
		"auth_ok":
			_token = data.token
			Sprites.looks = data.get("looks", {})
			Sprites.flames = data.get("flames", {})
			for c: Dictionary in data.characters:
				if int(c.id) == _character:  # we were in the world when the link dropped
					Net.send("enter", {"character_id": _character})
					return
			if _characters == null:
				_clear()
				_characters = CharacterScreen.new()
				_full(_characters)
				_characters.chosen.connect(func(id: int) -> void: Net.send("enter", {"character_id": id}))
				_characters.created.connect(func(n: String, k: String, a: int) -> void:
					Net.send("char_create", {"name": n, "class": k, "appearance": a}))
				_characters.signed_out.connect(func() -> void: Net.send("logout"))
			_characters.show_characters(data.characters)
		"world_enter":
			var lines: Array[Dictionary] = []
			if _hud:
				lines = _hud._lines  # the way into an arena keeps the talk
			_clear()
			_character = int(data.self_id)
			_world = World.new()
			add_child(_world)
			for e: Dictionary in data.entities:
				if int(e.id) == _character:
					_session = Session.new(data, e)
			_world.session = _session
			_world.setup(data)
			_hud = Hud.new()
			_full(_hud)
			_hud._lines = lines
			_hud.setup(_world, _session)
			_trial.attach(_world, _hud)
			Net.send("guild", {"action": "info"})
			Net.send("party", {"action": "info"})
			_hud.leave_requested.connect(func() -> void:
				_character = 0
				Net.send("leave_world"))
		"spawn":
			if _world:
				_world.spawn(data)
				if int(data.id) == _world.self_id:
					_hud.risen()
		"despawn":
			if _world:
				_world.despawn(int(data.id))
		"move":
			if _world:
				_world.move(data)
		"attack":
			if _world:
				_world.attack(data)
		"die":
			if _world:
				_world.die(int(data.id))
				if int(data.id) == _world.self_id and not _trial.inside():
					_hud.fallen()
		"health":
			if _world:
				_world.health(data)
		"level_up":
			if _world:
				_world.level_up(data)
		"stats", "bag", "quests", "guild_info", "party", "cooldown", "buffs":
			if _session:
				_session.receive(kind, data)
		"stamina":
			if _hud:
				_hud.breath(data)
		"xp":
			if _world:
				_world.float_text(_world.me().position + Vector2(randf_range(-20, 20), -120), "+%d EXP" % int(data.amount), Color("ffe58a"), 15)
		"jump":
			if _world:
				_world.jump(data)
		"skill":
			if _world:
				_world.skill(data)
		"stance":
			if _world:
				_world.stance(data)
		"clones":
			if _world:
				_world.clones(data)
		"copy":
			if _world:
				_world.copy(data)
		"strike":
			if _world:
				_world.strike(data)
		"mark":
			if _world:
				_world.mark(data)
		"look":
			if _world:
				_world.look(data)
		"drop":
			if _world:
				_world.drop(data)
				Sound.any("coin" if data.has("gold") else "wood", Vector2(data.x, data.y).distance_to(_world.me().tile), -10.0)
		"drop_gone":
			if _world:
				_world.drop_gone(int(data.id))
		"got":
			if _hud:
				if data.has("gold"):
					Sound.any("coin")
					_world.float_text(_world.me().position + Vector2(0, -150), "+%d Gold" % int(data.gold), Color("ffd24a"), 14)
				else:
					Sound.play("pick")
					_hud.say("system", "You picked up %s." % _session.item(data.item).name)
		"traded":
			if _hud:
				Sound.any("coin")
				_hud.say("system", "%s %d %s for %d gold." % ["Bought" if int(data.n) > 0 else "Sold", absi(int(data.n)), _session.item(data.item).name, absi(int(data.gold))])
		"dialog":
			if _hud and not _trial.greeted(data):
				_hud.windows.dialog(data)
		"quest_done":
			if _hud:
				Sound.play("level_up", 0.0, -6.0)
				_hud.say("system", "Quest finished.")
		"chat":
			if _hud:
				_hud.say(data.channel, data.text, data.get("from", ""))
		"guild_invite":
			if _hud:
				_hud.windows.invited(data)
		"party_invite":
			if _hud:
				_hud.windows.party_invited(data)
		"tempered":
			if _hud:
				Sound.any("clash", 0.0, -3.0)
				_world.effect("aura", _world.me().position, 1.5, _world.me())
				_hud.say("system", "Your weapon is now tempered +%d." % int(data.level))
		"trial", "trial_board", "trial_mark", "trial_blow", "trial_calm", "trial_roar", "trial_over":
			_trial.receive(kind, data)
		"kicked":
			_final_notice = data.message
		"error":
			_on_error(data)


func _on_error(e: Dictionary) -> void:
	if e.code == "session_expired":
		_show_login(e.message)
	elif e.code == "version":
		# an older server: retrying cannot help, so say why and stay
		_stopped = true
		_final_notice = ""
		Net.close()
		_show_login(e.message)
	elif _login:
		_login.show_status(e.message)
	elif _characters:
		_characters.show_status(e.message)
	elif _hud:
		_hud.say("system", e.message)  # a refused action in the world must not pass unseen
	else:
		push_warning("Server: %s" % e.message)
