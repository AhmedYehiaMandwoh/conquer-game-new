class_name Iso
## Tile coordinates <-> isometric pixels. One tile is 128x64 pixels.


static func to_screen(p: Vector2) -> Vector2:
	return Vector2((p.x - p.y) * 64.0, (p.x + p.y) * 32.0)


static func to_tile(s: Vector2) -> Vector2:
	return Vector2(s.x / 128.0 + s.y / 64.0, s.y / 64.0 - s.x / 128.0)


## Screen angle of a direction in tile space: 0 faces the camera, then clockwise.
static func angle(dir: Vector2) -> float:
	var s := to_screen(dir)
	return atan2(-s.x, s.y * 2.0)


## Sprite row (0..7) for an angle.
static func row(a: float) -> int:
	return posmod(roundi(a / (PI / 4.0)), 8)
