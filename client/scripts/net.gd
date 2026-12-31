extends Node
## WebSocket link to the game server. Frames are {"t": type, "d": payload}.

signal message(kind: String, data: Variant)
signal ready_to_auth
signal lost

const VERSION := 6
const PING_EVERY := 10.0
const TIMEOUT := 8.0

var url := "ws://127.0.0.1:7777/ws"
var online := false  ## the server accepted our protocol version

var _socket: WebSocketPeer
var _ping := 0.0
var _age := 0.0
var _greeted := false


func _ready() -> void:
	# server.cfg next to the executable decides which server to use
	var cfg := ConfigFile.new()
	for path in [OS.get_executable_path().get_base_dir().path_join("server.cfg"), "res://server.cfg"]:
		if cfg.load(path) == OK:
			url = cfg.get_value("server", "url", url)
			break
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--server="):
			url = arg.trim_prefix("--server=")


func open() -> void:
	close()
	_socket = WebSocketPeer.new()
	_socket.inbound_buffer_size = 1 << 20  # map data arrives in one frame
	_age = 0.0
	_greeted = false
	if _socket.connect_to_url(url) != OK:
		_drop()


func close() -> void:
	if _socket:
		_socket.close()
	_socket = null
	online = false


func send(kind: String, data: Variant = {}) -> void:
	if _socket and _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_socket.send_text(JSON.stringify({"t": kind, "d": data}))


func _drop() -> void:
	close()
	lost.emit.call_deferred()


func _process(delta: float) -> void:
	if _socket == null:
		return
	_socket.poll()
	_age += delta
	match _socket.get_ready_state():
		WebSocketPeer.STATE_OPEN:
			if not _greeted:
				_greeted = true
				send("hello", {"version": VERSION})
			_ping += delta
			if _ping > PING_EVERY:
				_ping = 0.0
				send("ping", 0)
			while _socket and _socket.get_available_packet_count() > 0:
				_receive(_socket.get_packet().get_string_from_utf8())
		WebSocketPeer.STATE_CLOSED:
			_drop()
			return
	if not online and _age > TIMEOUT:
		_drop()


func _receive(text: String) -> void:
	var m: Variant = JSON.parse_string(text)
	if not (m is Dictionary and m.has("t")):
		push_warning("Malformed frame from server")
		return
	if m.t == "welcome":
		online = true
		ready_to_auth.emit()
	else:
		message.emit(m.t, m.get("d"))
