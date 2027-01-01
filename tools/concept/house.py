"""Concept picture of a house to fight in, for Last Banner: rooms, a corridor, stairs and a roof to watch from.
blender -b --python house.py -- OUT_DIR SAMPLES VIEW   VIEW: in (someone is on the ground floor) | top (someone is on the roof)"""
inn = open("/work/tools/concept/inn.py").read()
exec(inn.split("# ---------------------------------------------------------------- ground storey\n")[0])
W, D = 14, 10
TOP = views == ["top"]
CUT = 1.1                                                                  # inner walls are cut this low for whoever is inside
stone = slabs("slab", "large_sandstone_blocks_01", 1.5, "a59e92")


def part(b, x0, y0, x1, y1, doors=()):
    """An inner wall, cut open so the rooms behind it can be read; doors are offsets."""
    alongx = y0 == y1
    L = (x1 - x0) if alongx else (y1 - y0)
    for a0, a1 in split(0, L, [(d, d + 1.8) for d in doors]):
        q = (x0 + a0, y0 - .13, x0 + a1, y0 + .13) if alongx else (x0 - .13, y0 + a0, x0 + .13, y0 + a1)
        B(b, "stone", *q, 0, .3)
        B(b, "plaster", *q, .3, CUT)
        B(b, "dark", *q, CUT, CUT + (.06 if alongx else .064))
    for d in doors:
        for a in (d, d + 1.8):
            x, y = (x0 + a, y0) if alongx else (x0, y0 + a)
            B(b, "red", x - .17, y - .17, x + .17, y + .17, 0, CUT + .12)
            B(b, "gold", x - .19, y - .19, x + .19, y + .19, CUT + .12, CUT + .18)


def door_leaf(b, x, y, a):
    """A door left open, hinged at x, y."""
    d = V((math.cos(a), -math.sin(a)))
    n = V((-d.y, d.x)) * .05
    p = V((x, -y))
    vs = [(*(p + n), .05), (*(p + d * 1.6 + n), .05), (*(p + d * 1.6 - n), .05), (*(p - n), .05)]
    vs += [(v[0], v[1], CUT + .05) for v in vs]
    mesh("leaf", vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], M["wood"])


def carpet(x0, y0, x1, y1, z=.04):
    flat("rug", x0, y0, x1, y1, z, M["rug"])
    for g in (.15, .32):
        for q in ((x0 + g, y0 + g, x1 - g, y0 + g + .06), (x0 + g, y1 - g - .06, x1 - g, y1 - g), (x0 + g, y0 + g, x0 + g + .06, y1 - g), (x1 - g - .06, y0 + g, x1 - g, y1 - g)):
            flat("trim", *q, z + .006, M["gold"])
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for i in range(3):
        for j in (-1, 1):
            mesh("diamond", [(cx + (i - 1) * 1.0 + math.cos(t * math.pi / 2) * .3, -(cy + j * .45) + math.sin(t * math.pi / 2) * .3, z + .008) for t in range(4)], [(0, 1, 2, 3)], M["gold" if (i + j) % 2 else "slate"])


def bed(b, x, y):
    B(b, "wood", x, y, x + 1.9, y + 1.0, .25, .38)
    for a in (x, x + 1.8):
        B(b, "dark", a, y, a + .1, y + 1.0, 0, .7 if a == x else .5)
    B(b, "rug", x + .5, y + .04, x + 1.8, y + .96, .38, .52)
    B(b, "plaster", x + .12, y + .15, x + .48, y + .85, .38, .54)


def cabinet(b, x, y, w=1.0):
    B(b, "wood", x, y, x + w, y + .55, .05, 1.15)
    B(b, "dark", x - .05, y - .03, x + w + .05, y + .6, 1.15, 1.23)
    for q in (0, .5):
        B(b, "dark", x + w * q + .06, y + .55, x + w * (q + .5) - .06, y + .58, .15, 1.05)
        B(b, "gold", x + w * .5 + (-.1 if q == 0 else .06), y + .58, x + w * .5 + (-.06 if q == 0 else .1), y + .62, .55, .7)


def cottage(w, d, glaze, porch):
    s = kit.Boxes()
    pierced(s, w, 0, w, d, (d / 2 - .65,))
    pierced(s, 0, d, w, d, (.8,), w - 2.6)
    pierced(s, 0, 0, w, 0)
    pierced(s, 0, 0, 0, d)
    flat("floor", 0, 0, w, d, .03, M["floor"])
    if porch:                                                              # a raised porch with a rail and steps
        s.box("stone", 0, -d, 0, w, -d - 2.0, .5)
        s.box("stone2", -.05, -d, .48, w + .05, -d - 2.05, .56)
        for i in range(3):
            s.box("stone2", w - 2.4, -d - 2.0 - .3 * (i + 1), 0, w - .8, -d - 2.0, .42 - i * .14)
        kit.rail(s, .1, -d - 1.95, w - 2.5, -d - 1.95, .56, .55)
        kit.rail(s, w - .05, -d, w - .05, -d - 1.95, .56, .55)
    s.done()
    kit.roof(w / 2, -d / 2, w / 2 + .8, d / 2 + .8, H + .1, 1.8, glaze, .5)
    lamp(w / 2, d / 2, 2.0, 50, (1, .72, .4))


# ---------------------------------------------------------------- the house
flat("floor", 0, 0, W, D, .02, M["floor"])
flat("tiles", 0, 4, W, 6, .03, slabs("hall", "granite_tile_03", .8, "7a7f86", .025))
if TOP:
    pierced(b, 0, 0, W, 0)
    pierced(b, 0, 0, 0, D)
    pierced(b, W, 0, W, D, (1.0, 7.5), 4.0)
    pierced(b, 0, D, W, D, (1.4, 4.6, 8.0, 11.2))
    lamp(7, 8, 2.2, 90, (1, .72, .4))
    before = set(col.objects)
    q = kit.Boxes()
    pierced(q, 0, 0, W, 0)
    pierced(q, 0, 0, 0, D)
    pierced(q, W, 0, W, D, (1.0, 4.3, 7.5))
    pierced(q, 0, D, W, D, (1.4, 4.6, 8.0, 11.2))
    lamp(8, 6, 2.2, 160, (1, .72, .4))
    q.done()
    lift(before, H)
    before = set(col.objects)
    q = kit.Boxes()
    B(q, "stone", -.3, -.3, W + .3, D + .3, -.05, .08)
    flat("deck", 0, 0, W, D, .09, slabs("deck", "large_sandstone_blocks_01", 1.1, "a8937a"))
    for x0, y0, x1, y1 in ((-.3, -.3, W + .3, .1), (-.3, D - .1, W + .3, D + .3), (-.3, -.3, .1, D + .3), (W - .1, -.3, W + .3, D + .3)):
        B(q, "plaster", x0, y0, x1, y1, .08, .8)
        B(q, "stone2", x0 - .07, y0 - .07, x1 + .07, y1 + .07, .8, .94)
    for i in range(8):                                                     # taller merlons to stand behind
        for x, y in ((i * 2, D + .1), (i * 2, -.1)) + (((-.1, i * 1.4), (W + .1, i * 1.4)) if i else ()):
            B(q, "stone2", x - .3, y - .3, x + .3, y + .3, .08, 1.15)
    for x in (0, W):
        for y in (0, D):
            B(q, "stone2", x - .42, y - .42, x + .42, y + .42, .08, 1.2)
    # the hut over the stairs
    X, Y = 9.6, .5
    for a in ((X, Y, X + 3.6, Y + .2), (X, Y, X + .2, Y + 2.8), (X + 3.4, Y, X + 3.6, Y + 2.8), (X, Y + 2.6, X + .7, Y + 2.8), (X + 2.5, Y + 2.6, X + 3.6, Y + 2.8)):
        B(q, "stone", *a, .08, .4)
        B(q, "plaster", *a, .4, 2.6)
    B(q, "plaster", X + .7, Y + 2.6, X + 2.5, Y + 2.8, 2.3, 2.6)
    B(q, "dark", X + .3, Y + .3, X + 3.3, Y + 2.5, .08, .12)
    for x in (X + .7, X + 2.5):
        B(q, "red", x - .12, Y + 2.5, x + .12, Y + 2.95, .08, 2.4)
    B(q, "red", X + .5, Y + 2.5, X + 2.7, Y + 2.95, 2.3, 2.5)
    chest(q, 2.0, 1.9, 1.0)
    for x, y, k in ((6.4, 1.2, .9), (7.2, 1.5, .75), (4.2, 6.4, .95), (5.1, 6.7, .8), (1.2, 8.8, .8)):
        kit.crate(q, x, -y, .09, k)
    for x, y in ((12.9, 8.9), (12.0, 9.1)):
        kit.barrel(x, -y, .9)
    B(q, "rug", 8.4, 6.8, 10.6, 7.8, .1, .16)                              # a bedroll
    B(q, "plaster", 8.45, 6.9, 8.8, 7.7, .16, .28)
    lamp(X + 1.6, Y + 1.6, 1.6, 40, (1, .7, .4))
    q.done()
    kit.roof(X + 1.8, -(Y + 1.4), 2.4, 2.0, 2.7, 1.1, "jade", .4)
    lift(before, H * 2)
else:
    pierced(b, 0, 0, W, 0, (1.8, 6.8))
    pierced(b, 0, 0, 0, D, (1.4, 7.4), 4.0)
    cap(0, 0, W, 0, H + .02)
    cap(0, 0, 0, D, H + .02)
    for a0, a1 in split(0, D, [(4, 6)]):
        sunk(b, W, a0, W, a1)
    for a0, a1 in split(0, W, [(5.8, 6.9)]):
        sunk(b, 0, D, a1 if a0 == 0 else W, D) if a0 == 0 else sunk(b, a0, D, a1, D)
    B(b, "red", W - .26, D - .26, W + .26, D + .26, 0, .62)
    part(b, 0, 4, 10, 4, (1.6, 6.6))
    part(b, 0, 6, W, 6, (3.0, 9.6))
    part(b, 5, 0, 5, 4)
    part(b, 10, 0, 10, 4)
    part(b, 7, 6, 7, D, (1.2,))
    door_leaf(b, 1.75, 3.85, -1.9)
    door_leaf(b, 8.25, 3.85, -1.2)
    door_leaf(b, 3.15, 6.15, 1.9)
    door_leaf(b, 11.25, 6.15, 1.1)
    # stairs up along the back wall
    for i in range(11):
        B(b, "wood", 13.7 - (i + 1) * .3, .3, 13.7 - i * .3, 1.9, 0, (i + 1) * .27)
        B(b, "dark", 13.7 - i * .3 - .03, .3, 13.7 - i * .3 + .01, 1.9, i * .27, (i + 1) * .27)
    for i in range(0, 11, 2):
        x = 13.55 - i * .3
        B(b, "red", x - .05, 1.86, x + .05, 1.96, (i + 1) * .27, (i + 1) * .27 + .85)
    tube("hand", [V((13.6, -1.91, 1.12)), V((10.5, -1.91, 3.85))], .06, M["red"])
    # room by room
    chest(b, 1.5, 1.6, 1.0)
    shelf(b, 3.0, .35, 4.6, .78, 4)
    kit.crate(b, 4.3, -3.2, 0, .8)
    carpet(5.7, 1.2, 9.3, 3.1)
    cabinet(b, 8.6, .35)
    B(b, "wood", 5.4, .4, 6.4, .9, .55, .64)
    for x in (5.45, 6.25):
        B(b, "dark", x, .45, x + .1, .85, 0, .55)
    carpet(1.9, 7.1, 5.6, 9.2)
    bed(b, .4, 6.4)
    bed(b, .4, 8.6)
    cabinet(b, 5.6, 6.3, 1.1)
    for x, y, k in ((12.9, 6.9, 1.1), (13.0, 8.0, .85), (12.0, 6.8, .8)):
        kit.crate(b, x, -y, 0, k)
    kit.crate(b, 12.9, -6.9, 1.1, .75)
    for x, y in ((7.7, 9.3), (8.5, 9.4)):
        kit.barrel(x, -y, .95)
    for x, y, a in ((3.4, 8.3, .5), (8.0, 2.2, 2.3), (10.6, 8.7, 1.0)):
        blade(x, y, .1, a)
    for x, y in ((3, 5), (11, 5), (2.5, 2), (7.5, 2), (3.5, 8), (10.5, 8)):
        lamp(x, y, 2.6, 34, (1, .76, .46))
    kit.hang(.6, -5, 2.4, .18)

# ---------------------------------------------------------------- the village round it
flat("grass", -60, -60, 90, 90, -.03, M["soil"])
flat("yard", -1.5, -1.5, W + 3.5, D + 3.5, -.012, stone)
ROADS = [[(17, 5), (24, 5), (34, 12), (60, 14)], [(24, 5), (20, 17), (12, 30), (8, 60)], [(24, 5), (24, -30)]]
path(ROADS[0], 1.7)
path(ROADS[1], 1.5)
path(ROADS[2], 1.4)
SITES = [(27, 12.5, 6, 5, "jade", True), (13.5, 18.5, 6, 5, "slate", True), (28, -8, 5, 5, "slate", False), (22.5, 24, 5, 5, "jade", False), (1, 19, 5, 5, "jade", False), (36, 3, 6, 5, "slate", True), (-12, 6, 5, 5, "slate", False), (3, -13, 6, 5, "jade", False), (36, 21, 6, 5, "slate", False), (3, 31, 6, 5, "slate", False)]
for x, y, w, d, g, p in SITES:
    before = set(col.objects)
    cottage(w, d, g, p)
    for o in col.objects:
        if o not in before:
            o.location.x += x
            o.location.y -= y
br = random.Random(21)
exec(inn[inn.index("def ruin("):inn.index("ruin(-1.5, 17")])
ruin(19, 9.0, 19, 15, [(11, 12)])
ruin(19, -6, 19, 2.2, [(-3, -2)])
ruin(-3, 15.5, 12, 15.5, [(4, 5.5)])
ruin(25.5, 20, 34, 20, [(29, 30.4)])
b.done()
busy = lambda x, y, m=0: any(sx - m < x < sx + w + m and sy - m < y < sy + d + (2.4 if p else 0) + m for sx, sy, w, d, g, p in SITES)
put(kit.barrel, [(15.2, 1.0, 1, 0), (15.4, 1.9, .9, 0), (20.2, 14.4, 1, 0)])
put(kit.single_crate, [(16.6, 11.9, 1.5, .1), (15.6, 12.4, 1.2, .5), (23.0, 9.4, 1.3, .3), (26, 18.7, 1.3, .2), (15.6, 8.3, 1.2, 0)])
put(kit.OBJECTS["bush"], [(20.3, 10, 1.1, 0), (20.2, 12.8, 1, 1), (8.4, 16.8, 1.1, 2), (1, 16.8, 1, 0), (20.4, -1.5, 1, 1), (24, 19, 1, 1), (32, 20.9, 1, 1)])
src2 = src_all
exec(src2[src2.index("def on_road"):src2.index("def anywhere")])
pine, t = random.Random(5), []
while len(t) < 46:
    x, y = pine.uniform(-16, 48), pine.uniform(-20, 44)
    if (-5 < x < 21.5 and -5 < y < 17.5) or busy(x, y, 2.6) or on_road(x, y, 3) or any(math.hypot(x - q[0], y - q[1]) < 4.2 for q in t) or (TOP and 17 < x < 27 and 0 < y < 22):
        continue
    t.append((x, y, pine.uniform(.75, 1.05), pine.uniform(0, 6.28)))
for i, n in enumerate(("tree_green", "tree_blossom", "tree_green2")):
    put(kit.OBJECTS[n], t[i::3])
r = random.Random(3)
blades = [kit.leafy("blade%d" % i, k) for i, k in enumerate((["2c5a18", "4c8424", "86ae40"], ["3a6a1e", "5c8c2a", "98b84c"]))]
anywhere = lambda r: (r.uniform(-14, 44), r.uniform(-20, 38))
grass = src2[src2.index("for k in range(8):\n    vs, fs = [], []\n    for _ in range(26):"):src2.index("# ---------------------------------------------------------------- the plaza")]
grass = grass.replace("(-.3 < x < N + .3 and -.3 < y < N + .3)", "(-1.5 < x < W + 3.6 and -1.5 < y < D + 3.6) or busy(x, y)").replace("range(9000)", "range(6000)")
assert "busy(x, y)" in grass and "6000" in grass
exec(grass)

for o in col.objects:
    if o not in fixed and o.parent is None:
        o.parent = root
cam, e = sc.camera, scene.chars.ELEV
up = V((0, math.sin(e), math.cos(e)))
tx, ty = (9.25, 2.25) if TOP else (7.6, 4.2)
cam.data.ortho_scale *= 1 / .7
cam.data.clip_end = 600
cam.location = cam.location + V((1, 0, 0)) * ((tx - ty) * 64 / scene.PX) - up * ((tx + ty) * 32 / scene.PX)
sc.render.film_transparent = False
sc.render.filepath = f"{out}/house_{views[0]}.png"
bpy.ops.render.render(write_still=True)
print("DONE", views[0], flush=True)
