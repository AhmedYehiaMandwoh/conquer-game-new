class_name Actor
extends RefCounted
## Someone in the trial's city, as the interface wants to know them.

var info := {}
var tile := Vector2.ZERO
var node: Node3D
var yaw := 0.0


func is_alive() -> bool:
	return int(info.get("hp", 1)) > 0


func is_player() -> bool:
	return info.kind == "player"


func is_npc() -> bool:
	return info.kind == "npc"


func is_monster() -> bool:
	return info.kind == "monster"


func model() -> String:
	return info.model


func heading_on_screen() -> float:
	return Iso.to_screen(Vector2(sin(yaw), cos(yaw))).angle()


func face(at: Vector2) -> void:
	var d := at - tile
	if node and d.length() > 0.1:
		var to := node.rotation.y + wrapf(atan2(d.x, d.y) - node.rotation.y, -PI, PI)
		node.create_tween().tween_property(node, "rotation:y", to, 0.35)
