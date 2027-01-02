class_name Blows
extends RefCounted
## The six blows of each hero and the moment each one lands. The Monkey King's are our own, made for a long staff in two hands (tools/blows).
## A hero without blows of his own keeps those in his model.

const FILE := {"monkey": "res://assets/hero3/blows.glb"}
## s from the start of the clip to the blow
const LANDS := {
	"monkey": {"attack1": 0.31, "attack2": 0.29, "attack3": 0.60, "jab": 0.28, "sweep": 0.36, "slam": 0.69, "pillar": 1.25, "whirl": 0.42, "thrust": 0.62, "heaven": 1.55, "plant": 0.38},
	"sword": {"attack1": 0.31, "attack2": 0.25, "attack3": 0.56, "jab": 0.26, "sweep": 0.34, "slam": 0.67, "raise": 0.30},
	"": {"attack1": 0.30, "attack2": 0.30, "attack3": 0.44, "jab": 0.19, "sweep": 0.36, "slam": 0.69}}

const MORE := ["pillar", "whirl", "thrust", "heaven", "plant"]      ## played once, like a blow


static func lands(who: String, clip: String) -> float:
	return LANDS[who if LANDS.has(who) else ""].get(clip, 0.3)


## Puts his own blows in the place of those his model came with. Call it once, before the clips are looped or played.
static func give(anim: AnimationPlayer, who: String) -> void:
	if not FILE.has(who):
		return
	var n: Node = load(FILE[who]).instantiate()
	var from: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false)[0]
	var all := anim.get_animation_library("").duplicate() as AnimationLibrary      # his own list: the model's is shared
	for clip: String in from.get_animation_list():
		if clip in LANDS[who] or clip == "crawl":
			if all.has_animation(clip):
				all.remove_animation(clip)
			all.add_animation(clip, from.get_animation(clip))
	anim.remove_animation_library("")
	anim.add_animation_library("", all)
	n.free()


## The same moves, with those for a sword in the place of those for the staff (tools/arms).
static func sword(base: AnimationLibrary, file: String, only := []) -> AnimationLibrary:
	var n: Node = load(file).instantiate()
	var from: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false)[0]
	var all := base.duplicate() as AnimationLibrary
	for clip: String in from.get_animation_list():
		if only and clip not in only:
			continue
		var a := from.get_animation(clip)
		a.loop_mode = base.get_animation(clip).loop_mode if base.has_animation(clip) else Animation.LOOP_NONE
		if all.has_animation(clip):
			all.remove_animation(clip)
		all.add_animation(clip, a)
	n.free()
	return all
