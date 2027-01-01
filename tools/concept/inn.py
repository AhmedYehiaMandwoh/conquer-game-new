"""Concept picture of a two-storey house to hide in, for Last Banner. Shares its parts with dragon_plaza.py.
blender -b --python inn.py -- OUT_DIR SAMPLES VIEW   VIEW: out (roof on) | up (someone is on the upper floor)"""
src_all = open("/work/tools/concept/dragon_plaza.py").read()
exec(src_all.split("# ---------------------------------------------------------------- the ground\n")[0])
road = random.Random(9)
exec(src_all[src_all.index("LAYER = ["):src_all.index("ROADS = [[")])
UP = views == ["up"]
W, D, H = 10, 8, 3.0         # the house: tiles east, tiles south, height of a storey
b = kit.Boxes()


def lift(before, z):
    for o in col.objects:
        if o not in before:
            o.location.z += z


def pierced(b, x0, y0, x1, y1, windows=(), door=None, high=H):
    """An outer wall with real openings: windows and a door are offsets along it."""
    alongx = y0 == y1
    L = (x1 - x0) if alongx else (y1 - y0)
    s = 1 if (y0 > 0 if alongx else x0 > 0) else -1                       # outward

    def bx(mat, a0, a1, z0, z1, d0=-.18, d1=.18):
        d0, d1 = (d0, d1) if s > 0 else (-d1, -d0)
        if alongx:
            B(b, mat, x0 + a0, y0 + d0, x0 + a1, y0 + d1, z0, z1)
        else:
            B(b, mat, x0 + d0, y0 + a0, x0 + d1, y0 + a1, z0, z1)
    holes = [(w, w + 1.3) for w in windows] + ([(door, door + 2)] if door is not None else [])
    for a0, a1 in split(0, L, holes):
        bx("stone", a0, a1, 0, .4, -.22, .24)
        bx("plaster", a0, a1, .4, high)
    for w in windows:
        bx("stone", w, w + 1.3, 0, .4, -.22, .24)
        bx("plaster", w, w + 1.3, .4, .95)
        bx("plaster", w, w + 1.3, 2.25, high)
        for a0, a1, z0, z1 in ((w - .08, w + .05, .9, 2.3), (w + 1.25, w + 1.38, .9, 2.3), (w - .08, w + 1.38, .88, 1.0), (w - .08, w + 1.38, 2.2, 2.32)):
            bx("red", a0, a1, z0, z1, -.22, .26)
        for a0 in (w - .68, w + 1.4):                                      # shutters thrown open
            bx("dark", a0, a0 + .58, 1.0, 2.2, .2, .26)
            for q in range(1, 4):
                bx("red", a0 + q * .145 - .02, a0 + q * .145 + .02, 1.0, 2.2, .25, .29)
            for z in (1.3, 1.6, 1.9):
                bx("red", a0, a0 + .58, z - .02, z + .02, .25, .29)
    if door is not None:
        bx("plaster", door, door + 2, 2.5, high)
        for a0, a1, z0, z1 in ((door - .14, door + .1, 0, 2.6), (door + 1.9, door + 2.14, 0, 2.6), (door - .14, door + 2.14, 2.45, 2.7)):
            bx("red", a0, a1, z0, z1, -.24, .3)
        bx("gold", door - .14, door + 2.14, 2.7, 2.76, -.24, .32)
    n = round(L / 2)
    for i in range(n + 1):
        a = L * i / n
        if not any(h0 - .1 < a < h1 + .1 for h0, h1 in holes) and not any(w - .7 < a < w + 2.0 for w in windows):
            bx("red", a - .12, a + .12, 0, high, -.2, .26)
    bx("dark", 0, L, high - .2, high, -.22, .28)
    bx("gold", 0, L, high - .24, high - .2, -.2, .27)


def sunk(b, x0, y0, x1, y1):
    B(b, "red", x0 - .2, y0 - .2, x1 + .2, y1 + .2, 0, .5)
    B(b, "gold", x0 - .23, y0 - .23, x1 + .23, y1 + .23, .5, .56)


def skirt(z):
    """The little tiled eave between the storeys, on the two sides that are seen."""
    for side in "es":
        L = D if side == "e" else W
        f = (lambda u, v: V((W + .2 + v * .95, -(u * (L + 1.15 * v)), z - v * .5))) if side == "e" else (lambda u, v: V((u * (L + 1.15 * v), -(D + .2 + v * .95), z - v * .5)))
        grid("skirt", f, 12, 4, M["slate"], thick=.06)
        n, parts = round(L / .21), []
        ac = V((0, 1, 0)) if side == "e" else V((1, 0, 0))
        for i in range(n + 5):
            u = (i + .5) / n
            if u > 1.13:
                break
            pts = [f(u, v / 5) if u < 1 else f(1, 0) + (f(1, 1) - f(1, 0)) * (v / 5) for v in range(6)]
            if u >= 1:
                continue
            vs = [tuple(p + ac * math.cos(math.pi * a / 5) * .058 + V((0, 0, math.sin(math.pi * a / 5) * .07 + .03))) for p in pts for a in range(6)]
            parts.append((vs, [(j * 6 + a, j * 6 + a + 1, j * 6 + a + 7, j * 6 + a + 6) for j in range(5) for a in range(5)] + [tuple(range(6))]))
        kit.merge("ribs", parts, M["slate"])
        tube("eave", [f(0, 1) - V((0, 0, .06)), f(1, 1) - V((0, 0, .06))], .05, M["gold"])
        tube("eave", [f(0, 1) - V((0, 0, .17)), f(1, 1) - V((0, 0, .17))], .06, M["red"])
    tube("hip", [V((W + .2, -D - .2, z + .06)), V((W + 1.15, -D - 1.15, z - .42))], .1, M["ridge"])


# ---------------------------------------------------------------- ground storey
flat("floor", 0, 0, W, D, .03, M["floor"])
pierced(b, 0, 0, W, 0)
pierced(b, 0, 0, 0, D)
pierced(b, W, 0, W, D, (1.0, 5.7), 3.0)
pierced(b, 0, D, W, D, (1.2, 7.2), 4.0)
B(b, "stone2", W + .25, 2.8, W + 1.2, 5.2, 0, .12)
B(b, "stone2", 3.8, D + .25, 6.2, D + 1.2, 0, .12)
lamp(5, 4, 2.2, 130, (1, .72, .4))
skirt(H + .02)

# ---------------------------------------------------------------- upper storey, built on the ground and lifted
before = set(col.objects)
u = kit.Boxes()
hole = (.7, 3.6, 2.1, 7.2)                                                 # the stairs come up here
for x0, y0, x1, y1 in ((0, 0, W, hole[1]), (0, hole[3], W, D), (0, hole[1], hole[0], hole[3]), (hole[2], hole[1], W, hole[3])):
    B(u, "dark", x0, y0, x1, y1, -.12, 0)
    flat("floor", x0, y0, x1, y1, .02, M["floor"])
pierced(u, 0, 0, W, 0, (2.2, 6.4))
pierced(u, 0, 0, 0, D, (1.2,))
if UP:
    sunk(u, W, 0, W, D)
    sunk(u, 0, D, W, D)
    B(u, 'red', W - .26, D - .26, W + .26, D + .26, 0, .62)
    cap(0, 0, W, 0, H + .02)
    cap(0, 0, 0, D, H + .02)
    for i in range(9):
        B(u, "wood", hole[0] + .05, hole[1] + .1 + i * .38, hole[2] - .05, hole[1] + .5 + i * .38, -.3 - i * .3, -.18 - i * .3)
    for y in (hole[1], hole[3] - .1):
        B(u, "red", hole[2], y, hole[2] + .12, y + .12, 0, 1.0)
    B(u, "red", hole[2], hole[1], hole[2] + .1, hole[3], .9, 1.0)
    B(u, "red", hole[2] + .02, hole[1], hole[2] + .08, hole[3], .45, .52)
    chest(u, 5.0, 2.0, 1.1)
    shelf(u, .35, .4, .8, 1.1, 3)
    shelf(u, 4.0, .35, 6.1, .78, 4)
    for x, y in ((9.2, .8), (8.4, .7)):
        kit.barrel(x, -y, .95)
    kit.crate(u, 9.2, -1.8, 0, .8)
    B(u, "wood", 3.2, 6.3, 5.0, 7.3, .3, .42)                              # a bed and its roll
    B(u, "rug", 3.25, 6.35, 5.0, 7.25, .42, .54)
    B(u, "plaster", 3.25, 6.45, 3.65, 7.15, .54, .68)
    flat("rug", 5.6, 3.2, 8.4, 5.6, .035, M["rug"])
    blade(6.6, 1.3, .08, 2.4)
    lamp(5, 4, 3.2, 110, (1, .8, .52))
else:
    pierced(u, W, 0, W, D, (.9, 3.4, 5.9))
    pierced(u, 0, D, W, D, (1.0, 4.3, 7.6))
    lamp(6, 5, 2.2, 190, (1, .72, .4))
u.done()
if not UP:
    kit.roof(W / 2, -D / 2, W / 2 + 1.1, D / 2 + 1.1, H + .12, 2.5, "slate", .7)
    for x, y in ((W + .7, D + .5), (W + .5, .3), (.6, D + .6)):
        kit.hang(x, -y, H - .35)
lift(before, H + .12)

# ---------------------------------------------------------------- the yard: a wall broken by the war
flat("grass", -40, -40, 60, 60, -.03, M["soil"])
flat("yard", -1.2, -1.2, 19.5, 16.5, -.012, slabs("slab", "large_sandstone_blocks_01", 1.5, "a59e92"))
path([(20, 9), (26, 9), (44, 12)], 1.6)
path([(26, 9), (24, 24), (20, 44)], 1.4)
br = random.Random(21)


def ruin(x0, y0, x1, y1, gaps):
    """A stone wall whose top was knocked off; the gaps are where one steps through."""
    L, t, high = max(x1 - x0, y1 - y0), 0, 1.7
    while t < L - .01:
        w = min(br.uniform(.35, .6), L - t)
        high = max(.55, min(2.25, high + br.uniform(-.55, .55)))
        if any(a < t + w / 2 < c for a, c in gaps):
            z = br.choice((0, 0, .25))
        elif any(a - .9 < t + w / 2 < c + .9 for a, c in gaps):
            z = min(high, br.uniform(.6, 1.0))
        else:
            z = high
        X, Y = (x0 + t, y0) if y0 == y1 else (x0, y0 + t)
        e = br.uniform(.24, .3)
        if z:
            B(b, "wall", *((X, Y - e, X + w, Y + e) if y0 == y1 else (X - e, Y, X + e, Y + w)), 0, z)
            if z > 1.9:
                B(b, "stone2", *((X, Y - e - .06, X + w, Y + e + .06) if y0 == y1 else (X - e - .06, Y, X + e + .06, Y + w)), z, z + .1)
        elif br.random() < .8:
            for _ in range(3):
                kit.rock((X + br.uniform(-.7, .9), -(Y + br.uniform(-.7, .9)), .06), br.uniform(.1, .26), br.randint(0, 99))
        t += w


ruin(-1.5, 17, 20, 17, [(4.5, 6.2), (14, 15.2)])
ruin(20, -8, 20, 6.4, [(4.6, 6.0)])
ruin(20, 11.6, 20, 17, [])
for y in (6.8, 11.2):                                                      # the gate still stands
    B(b, "stone", 19.5, y - .5, 20.5, y + .5, 0, .6)
    B(b, "red", 19.75, y - .25, 20.25, y + .25, .6, 3.0)
B(b, "red", 19.85, 6.3, 20.15, 11.7, 3.0, 3.3)
B(b, "gold", 19.8, 6.2, 20.2, 11.8, 3.3, 3.38)
cap(20, 6, 20, 12, 3.4)

# a small house with a porch across the yard
hx, hy = 13.4, -6.4
for z0 in (0,):
    before = set(col.objects)
    s = kit.Boxes()
    B(s, "stone", 0, 0, 5, 5, 0, .1)
    pierced(s, 5, 0, 5, 5, (1.8,))
    pierced(s, 0, 5, 5, 5, (.9,), 2.6)
    pierced(s, 0, 0, 5, 0)
    pierced(s, 0, 0, 0, 5)
    for x in (.3, 4.7):
        B(s, "red", x - .1, 6.7, x + .1, 6.9, 0, 2.3)
    B(s, "red", .1, 6.65, 4.9, 6.95, 2.3, 2.45)
    s.done()
    grid("awning", lambda a, v: V((-.2 + a * 5.4, -(5.1 + v * 2.1), 2.85 - v * .45)), 10, 4, M["jade"], thick=.07)
    kit.roof(2.5, -2.5, 3.3, 3.3, H + .1, 1.9, "jade", .55)
    lamp(2.5, 2.5, 2.2, 60, (1, .72, .4))
    lift(before, 0)
    for o in col.objects:
        if o not in before:
            o.location.x += hx
            o.location.y -= hy
b.done()
put(kit.barrel, [(11.2, 1.2, 1, 0), (11.3, 2.1, .9, 0), (18.9, 14.6, 1, 0), (1.0, 9.4, 1, 0)])
put(kit.single_crate, [(18.8, 13.4, 1.4, .1), (17.8, 14.4, 1.2, .5), (18.7, 12.3, 1.0, .2), (2.2, 9.5, 1.2, .2), (12.6, 13.4, 1.3, .3), (13.5, 13.9, 1.1, 0), (18.6, 2.0, 1.3, .2)])
put(kit.post, [(12.6, 9.4, 1, 0)])
put(kit.OBJECTS["tree_green"], [(16.6, 3.4, .85, 0), (24.5, -1, 1, 1), (30, 3, 1, 2), (28.5, 16, 1, 0), (10, 23, 1, 2), (-5, 14, 1, 1), (33, -4, 1, 0), (2, 26, 1, 1), (-10, 8, 1, 0)])
put(kit.OBJECTS["tree_blossom"], [(-4.5, 3, 1, 0), (24.5, 4.6, .9, 1), (-2, 21, .95, 2), (17, 22.5, 1, 0), (29, -8, 1, 1), (-3, -9, 1, 0)])
put(kit.OBJECTS["bush"], [(21.6, 13, 1.1, 0), (21.8, 15.6, 1, 1), (8.4, 18.4, 1.1, 2), (1, 18.6, 1, 0), (22, 1.5, 1, 1), (11.6, 18.5, .8, 1)])
put(kit.OBJECTS["bush_flowers"], [(11.6, 6.8, .8, 0), (-.6, 15.6, .9, 0)])

r = random.Random(3)
blades = [kit.leafy("blade%d" % i, k) for i, k in enumerate((["2c5a18", "4c8424", "86ae40"], ["3a6a1e", "5c8c2a", "98b84c"]))]
grass = src_all[src_all.index("for k in range(8):\n    vs, fs = [], []\n    for _ in range(26):"):src_all.index("# ---------------------------------------------------------------- the plaza")]
ROADS = [[(20, 9), (26, 9), (44, 12)], [(26, 9), (24, 24), (20, 44)]]
exec(src_all[src_all.index("def on_road"):src_all.index("def anywhere")])
anywhere = lambda r: (r.uniform(-14, 40), r.uniform(-20, 34))
grass = grass.replace("(-.3 < x < N + .3 and -.3 < y < N + .3)", "(-1.2 < x < 19.6 and -1.2 < y < 16.6) or (hx < x < hx + 5 and hy < y < hy + 5)").replace("range(9000)", "range(5200)")
assert "19.6" in grass and "5200" in grass
exec(grass)

for o in col.objects:
    if o not in fixed and o.parent is None:
        o.parent = root
cam, e = sc.camera, scene.chars.ELEV
up = V((0, math.sin(e), math.cos(e)))
tx, ty = 6.8, 3.6
cam.data.ortho_scale *= 1 / .7
cam.data.clip_end = 600
cam.location = cam.location + V((1, 0, 0)) * ((tx - ty) * 64 / scene.PX) - up * ((tx + ty) * 32 / scene.PX)
sc.render.film_transparent = False
sc.render.filepath = f"{out}/inn_{views[0]}.png"
bpy.ops.render.render(write_still=True)
print("DONE", views[0], flush=True)
