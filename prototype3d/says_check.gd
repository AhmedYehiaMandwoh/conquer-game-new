extends RefCounted
## How people speak, and that there is no music: check.gd --says. With a screen it also takes pictures sy_*.png.


func run(c: Node, out: String) -> void:
	var main: Node3D = c.main
	var tree := c.get_tree()
	var says: Says = main.ui.find_children("*", "Says", true, false)[0]
	c.place(38.0, 30.0, 0.5)
	await tree.create_timer(0.4).timeout
	c.check("the keys stand on their caps", says._keys.visible and says._keys.size.x < main._help.get_viewport_rect().size.x - 760.0, "%d wide" % says._keys.size.x)
	await c.snap("%s/sy_keys.png" % out)
	for v: Array in [["tailor", "shop"], ["guard_a", "talk"], ["elder", "talk"], ["smith", "shop"]]:
		var p: Dictionary = Net.game.npcs.filter(func(n: Dictionary) -> bool: return n.id == v[0])[0]
		var f := Vector2(p.face[0], p.face[1]).normalized()
		c.place(p.x + f.x * 1.8, p.y + f.y * 1.8, atan2(-f.x, -f.y), -0.2, 5.0)
		await tree.create_timer(0.8).timeout
		c.check("the line shows by %s" % p.name, says._row.visible and says._cap.visible and says._key.text == "E" and p.name in says._text.text, says._text.text)
		await c.snap("%s/sy_%s_line.png" % [out, v[0]])
		await c.tap(KEY_E)
		await tree.create_timer(2.2).timeout
		c.check("%s speaks in the %s window" % [p.name, v[1]], main.hud.windows.is_open(v[1]), "")
		await c.snap("%s/sy_%s.png" % [out, v[0]])
		while main.hud.windows.close_top():
			pass
		await tree.create_timer(0.3).timeout
	c.check("no music is in the game", not ("music" in Sound), "")
	var air := Air.over(main, false)
	c.place(50.5, 31.0, 1.57)
	await tree.create_timer(2.5).timeout
	c.check("by the canal he hears water and wind", air.loud.water > 0.2 and air.loud.wind > 0.2, str(air.loud))
	air.thunder()
	c.check("thunder can roll", air.heard == 1, "")
	air.queue_free()
