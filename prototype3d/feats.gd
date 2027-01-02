class_name Feats
extends RefCounted
## The great blows of the bar, for a hero who has them drawn (blows.glb): he stands on his staff and breaks the ground, and the like.
## main.gd's perform() gives them over: if Feats.knows(hero, name): await Feats.run(self, name, s).

const CLIP := {"staff_jab": "thrust", "sweeping_staff": "whirl", "pillar_slam": "pillar", "heaven_pillar": "heaven", "staff_grow": "plant", "clone_call": "plant"}
const HIGH := ["slam", "pillar", "heaven"]       ## his feet leave the ground in these: nothing may pull them back to it


static func knows(hero: Hero, name: String) -> bool:
	return CLIP.has(name) and (hero.style() == "sword" or hero.anim.has_animation(CLIP[name]))


## Waits for this moment of the clip itself, so a blow that hangs in what it hit stays in step. False when he was broken off.
static func _at(main: Node3D, mine: int, t: float) -> bool:
	while main._blow == mine and main._act != "" and main.anim.current_animation_position < t:
		await main.get_tree().process_frame
	return main._blow == mine and main._act != ""


## How high a blow has carried him, for the eye that follows him.
static func rise(main: Node3D) -> float:
	if main._act == "" or main.anim.current_animation not in ["pillar", "heaven"]:
		return 0.0
	var s: Skeleton3D = main.hero.skel
	return clampf((s.global_transform * s.get_bone_global_pose(s.find_bone("pelvis"))).origin.y - main.me.position.y - 1.1, 0.0, 6.0)


static func _front(main: Node3D, far: float) -> Vector3:
	return main.me.position + Vector3(sin(main.face), 0, cos(main.face)) * far


static func run(main: Node3D, name: String, s: Dictionary) -> void:
	var hero: Hero = main.hero
	if hero.style() == "sword":
		await _sword(main, name, s)
		return
	main._play(CLIP[name], 0.5)
	var mine: int = main._blow
	Sound.any("swing")
	match name:
		"staff_jab":
			for i in 3:
				if not await _at(main, mine, [0.22, 0.38, 0.62][i]):
					return
				if i:
					Sound.any("swing", 0.0, [0.0, -3.0, 2.0][i])
				main._hit(Net.reach + 0.8 + [0.0, 0.0, 0.6][i], 50.0, float(s.power) / 3.0)
			main.shake(1.0)
		"sweeping_staff":
			for i in 2:
				if not await _at(main, mine, [0.42, 0.80][i]):
					return
				Sound.any("swing", 0.0, 2.0)
				main._ring(s.radius, Color(1.0, 0.8, 0.4))
				main._hit(s.radius, 360.0, float(s.power) / 2.0)
				main.shake(0.8 + i)
		"pillar_slam":
			if not await _at(main, mine, 0.24):
				return
			Sound.any("wood")
			if not await _at(main, mine, 0.95):
				return
			Sound.play("leap")
			if not await _at(main, mine, Blows.lands(hero.style(), "pillar")):
				return
			Quake.strike(main, _front(main, 1.9), float(s.radius))
			main._ring(s.radius, Color(1.0, 0.75, 0.3))
			main.shake(4.0)
			main._hit(s.radius, 360.0, s.power)
		"heaven_pillar":
			if not await _at(main, mine, 0.3):
				return
			Sound.play("leap")
			Sound.play("buff")
			if not await _at(main, mine, Blows.lands(hero.style(), "heaven")):
				return
			for i in 3:                                # the whole length of it comes down
				Quake.strike(main, _front(main, 1.2 + 2.0 * i), float(s.radius) * [0.55, 0.75, 1.0][i], i == 2)
			main._ring(s.radius, Color(1.0, 0.75, 0.3))
			main.shake(6.0)
			main._hit(s.radius, 360.0, s.power)
		_:
			if not await _at(main, mine, Blows.lands(hero.style(), "plant")):
				return
			Sound.play("buff")
			Quake.strike(main, _front(main, 0.5), 1.4, false)
			main._ring(1.6, Color(1.0, 0.9, 0.55))
			main.shake(1.0)
			if name == "staff_grow":
				hero.grow(1.45)
				await main.get_tree().create_timer(float(s.duration_s)).timeout
				if is_instance_valid(hero) and not Net.buffs.has("staff_grow"):
					hero.grow(1.0)
			else:
				main.hud.say("system", "The copies themselves are not in this 3D trial yet.")
			return
	while is_instance_valid(main) and main._blow == mine and main._act != "":
		await main.get_tree().process_frame
	if is_instance_valid(hero) and Net.buffs.has("staff_grow"):
		hero.grow(1.45)                                # the clip carried the staff's size itself


## The same places of the bar with a sword in his fist: he cannot stand on it, so he leaps, and the ground breaks under the blade.
static func _sword(main: Node3D, name: String, s: Dictionary) -> void:
	var hero: Hero = main.hero
	var clip: String = {"staff_jab": "jab", "sweeping_staff": "sweep", "pillar_slam": "slam", "heaven_pillar": "slam"}.get(name, "raise")
	main._play(clip, 0.5)
	var mine: int = main._blow
	Sound.any("swing")
	if clip == "slam":
		Sound.play("leap")
		hero.grow(2.6 if name == "heaven_pillar" else 1.5)
	if await _at(main, mine, Blows.lands("sword", clip)):
		match clip:
			"jab":
				main._hit(Net.reach + 1.0, 50.0, s.power)
				main.shake(1.0)
			"sweep":
				main._ring(s.radius, Color(1.0, 0.8, 0.4))
				main._hit(s.radius, 360.0, s.power)
				main.shake(1.2)
			"slam":
				var big := name == "heaven_pillar"
				for i in (2 if big else 1):
					Quake.strike(main, _front(main, 1.4 + 1.9 * i), float(s.radius) * (0.7 + 0.3 * i), i == 0)
				main._ring(s.radius, Color(1.0, 0.75, 0.3))
				main.shake(5.0 if big else 3.5)
				main._hit(s.radius, 360.0, s.power)
			_:
				Sound.play("buff")
				main._ring(1.6, Color(1.0, 0.9, 0.55))
				if name == "clone_call":
					main.hud.say("system", "The copies themselves are not in this 3D trial yet.")
	while is_instance_valid(main) and main._blow == mine and main._act != "":
		await main.get_tree().process_frame
	if is_instance_valid(hero):
		hero.grow(1.45 if Net.buffs.has("staff_grow") else 1.0)
	if name == "staff_grow":
		await main.get_tree().create_timer(float(s.duration_s)).timeout
		if is_instance_valid(hero) and not Net.buffs.has("staff_grow"):
			hero.grow(1.0)
