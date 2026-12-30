class_name Iso
## Tile coordinates <-> isometric pixels. One tile is 64x32 pixels.


static func to_screen(p: Vector2) -> Vector2:
	return Vector2((p.x - p.y) * 32.0, (p.x + p.y) * 16.0)


static func to_tile(s: Vector2) -> Vector2:
	return Vector2(s.x / 64.0 + s.y / 32.0, s.y / 32.0 - s.x / 64.0)


## Sprite row for a direction in tile space: 0 faces the camera, then clockwise.
static func facing(dir: Vector2) -> int:
	var s := Vector2((dir.x - dir.y), (dir.x + dir.y))
	return posmod(roundi(atan2(-s.x, s.y) / (PI / 4.0)), 8)
