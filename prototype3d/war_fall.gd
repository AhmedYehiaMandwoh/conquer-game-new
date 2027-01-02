class_name WarFall
extends Node
## A fall hurts by the speed he lands with: up to three metres nothing, out of an upper window a little, off a roof a quarter of
## his life, from fourteen metres all of it. Deep water catches him. war.gd owns one of these and tells it every step.
## Until the server decides a match, share() stands in for it.

const FREE := 3.0              ## metres
const ALL := 14.0
const BEND := 1.3
const CATCH := 1.2             ## so deep water takes the whole blow
const KNEEL := 2.9             ## from so high he lands on bent knees

var war: Node3D
var fell := 0.0                ## how high the last landing was, for the check
var took := 0.0                ## and what it cost him
var highest := 0.0             ## of all landings since it was last set to nothing
var _speed := 0.0
var _was := Vector3.ZERO
var _air := false
var _down := 0.0


## The part of his full life that a fall from so high takes.
static func share(high: float) -> float:
	return pow(clampf((high - FREE) / (ALL - FREE), 0.0, 1.0), BEND)


## After every step he took by himself; `deep` is how far his soles are under the water.
func step(dt: float, deep: float) -> void:
	var me: CharacterBody3D = war.me
	var moved := (_was.y - me.position.y) / dt
	var carried: bool = absf(_was.y - me.position.y) > 1.5     # set down elsewhere, not fallen
	_was = me.position
	if _down > 0.0:
		_down -= dt
		if _down <= 0.0 and war._act == "land":
			war._act = ""
	if carried or war.swims:
		_speed = 0.0
		_air = false
		return
	if not me.is_on_floor():
		_air = true
		_speed = maxf(moved, 0.0)
		return
	if _air:
		_air = false
		_land(_speed * _speed / (2.0 * war.GRAVITY), deep)
	_speed = 0.0


## He holds a rope, or leaps through a window: what he fell before no longer counts.
func rest() -> void:
	_speed = 0.0
	_air = false
	_was = war.me.position


func _land(high: float, deep: float) -> void:
	fell = high
	highest = maxf(highest, high)
	took = 0.0
	if high < 1.6:
		return
	Sound.play("land", 0.0, clampf(-14.0 + high * 2.0, -12.0, 2.0))
	war._eye -= clampf(high * 0.07, 0.0, 0.6)         # the sight sinks with his knees
	if high >= KNEEL and war._act == "" and war.stance == 0 and deep < 0.3:
		war.path.clear()
		war._act = "land"
		war.anim.speed_scale = 1.0
		war.anim.play("crouch", 0.07)
		_down = clampf(0.16 + high * 0.03, 0.2, 0.5)
	took = share(high) * (1.0 - clampf(deep / CATCH, 0.0, 1.0))
	if took > 0.002:
		war.ring.hurt(float(Net.session.stats.max_hp) * took)
