extends Node
## Screen flow: connect -> sign in -> characters -> world, with automatic reconnection.

const RETRY := 2.0

var _token := ""
var _character := 0  ## re-entered automatically after a connection loss
var _final_notice := ""  ## set when the server closed us on purpose
var _world: World
var _hud: Hud
var _login: LoginScreen
var _characters: CharacterScreen
var _ui := CanvasLayer.new()
var _root := Control.new()
var _backdrop := TextureRect.new()
var _notice := UiSkin.label("", 14, Color("ffd97a"))


func _ready() -> void:
	add_child(_ui)
	_root.theme = UiSkin.build()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(_root)
	_backdrop.texture = load("res://assets/ui/title.png")
	_backdrop.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_backdrop.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_backdrop.modulate = Color(0.92, 0.92, 0.94)
	_full(_backdrop)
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
	_world = null


func _raise_notice(text: String) -> void:
	_notice.text = text
	_root.move_child(_notice, -1)


func _show_login(status := "") -> void:
	_clear()
	_token = ""
	_character = 0
	_backdrop.visible = true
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
			for c: Dictionary in data.characters:
				if int(c.id) == _character:  # we were in the world when the link dropped
					Net.send("enter", {"character_id": _character})
					return
			if _characters == null:
				_clear()
				_backdrop.visible = true
				_characters = CharacterScreen.new()
				_full(_characters)
				_characters.chosen.connect(func(id: int) -> void: Net.send("enter", {"character_id": id}))
				_characters.created.connect(func(n: String, k: String, a: int) -> void:
					Net.send("char_create", {"name": n, "class": k, "appearance": a}))
				_characters.signed_out.connect(func() -> void: Net.send("logout"))
			_characters.show_characters(data.characters)
		"world_enter":
			_clear()
			_character = int(data.self_id)
			_backdrop.visible = false
			_world = World.new()
			add_child(_world)
			_world.setup(data)
			_hud = Hud.new()
			_full(_hud)
			_hud.setup(_world, data)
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
				if int(data.id) == _world.self_id:
					_hud.fallen()
		"health":
			if _world:
				_world.health(data)
		"level_up":
			if _world:
				_world.level_up(data)
		"stats":
			if _hud:
				_hud.show_stats(data)
		"xp":
			if _world:
				_world.float_text(_world.me().position + Vector2(0, -230), "+%d XP" % int(data.amount), Color("9fe0a0"), 16)
		"kicked":
			_final_notice = data.message
		"error":
			_on_error(data)


func _on_error(e: Dictionary) -> void:
	if e.code == "session_expired":
		_show_login(e.message)
	elif e.code == "version":
		_final_notice = e.message
	elif _login:
		_login.show_status(e.message)
	elif _characters:
		_characters.show_status(e.message)
	else:
		push_warning("Server: %s" % e.message)
