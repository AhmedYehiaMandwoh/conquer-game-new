"""Bellfall, the first war map, of our own invention (docs/WAR_MAP.md). Drawing for Ahmed's word, nothing built yet.
	blender -b --python war_map2.py -- SCALE% SAMPLES over bell street inside height hide yard cloth drop jump
Map units are tiles of a metre, x to the east and y to the south, 250 by 250.
The building kit, the people and the sky are borrowed from war_map.py and ship.py; neither is changed."""
TOOLS = "/work/prototype3d/tools/"
ship_src, war_src = (open(TOOLS + n, encoding="utf8").read() for n in ("ship.py", "war_map.py"))


def part(s, a, b=None):
    i = s.index(a)
    return s[i:s.index(b, i)] if b else s[i:]


exec(ship_src[:ship_src.index("# the hull, in strakes\n")])
exec(part(ship_src, "# things out of the city itself", "hall = city("))
exec(part(ship_src, "# people\ndef pose(", "CROWD = []"))
import mathutils.noise as mn  # noqa: E402
SHIP.name = "map"
random.seed(23)
W = lambda x, y, z=0.0: V((x - 125, 125 - y, z))
inside = lambda x, y, r, g=0: r[0] - g <= x <= r[2] + g and r[1] - g <= y <= r[3] + g

# ------------------------------------------------------------------ the shape of the land
CX, CY = 108, 122                                            # where the bell came to rest
ARM = [(45, 126), (58, 113), (72, 106), (90, 101), (115, 98), (140, 96), (165, 88), (190, 83), (225, 80), (270, 73), (315, 65), (360, 57), (395, 50), (420, 43), (440, 34)]
HILL, CLAY, CAST = (216, 32), (202, 205), (209, 122)         # the spring, the clay pit, the casting pit
LAKE, ISLE = 32, 17


def pol(a, r):
    return CX + r * math.cos(math.radians(a)), CY - r * math.sin(math.radians(a))


def arm(a):
    for (a0, r0), (a1, r1) in zip(ARM, ARM[1:]):
        if a0 <= a <= a1:
            return r0 + (r1 - r0) * (a - a0) / (a1 - a0)


where = lambda x, y: (math.degrees(math.atan2(CY - y, x - CX)) % 360, math.hypot(x - CX, y - CY))


def base(x, y):
    r = math.hypot(x - CX, y - CY)
    d = math.hypot(x - HILL[0], y - HILL[1])
    return .13 * max(0, min(r, 165) - 34) + 15 * ease((50 - d) / 34) - .13 * max(0, r - 34) * .0


LEVEL = {}
low = 99
for a in range(45, 441):
    low = min(low, base(*pol(a, arm(a))) - 1.2)
    LEVEL[a] = low
for a in range(45, 441):                                     # down the hill it falls in steps
    if a < 66:
        LEVEL[a] = LEVEL[45 + (a - 45) // 5 * 5]
    LEVEL[a] = max(LEVEL[a], -1.05)


def stream(x, y):
    """How far the nearest arm of the stream is, and its level there."""
    a, r = where(x, y)
    best = (99, 0)
    for q in (a, a + 360):
        if 45 <= q <= 440:
            d = abs(r - arm(q)) * .985
            if d < best[0]:
                best = (d, LEVEL[int(q)])
    for q in (45, 440):
        d = math.dist((x, y), pol(q, arm(q)))
        if d < best[0]:
            best = (d, LEVEL[q])
    return best


STREET, SR = 4.8, 70                                         # the town's street: its height and its bend
MARSH = lambda a, r: ease((r - 27) / 6) * ease((66 - r) / 7) * ease((a - 184) / 12) * ease((262 - a) / 12)
PADS = []                                                    # level ground under each house: x, y, radius, height
YARD = (182, 96, 242, 150)


def pad(x, y, r=7.5, z=None):
    PADS.append((x, y, r, base(x, y) if z is None else z))


def height(x, y):
    a, r = where(x, y)
    z = base(x, y) + .45 * mn.noise(V((x * .05, y * .05, 3)))
    out = max(0, -x, x - 250, -y, y - 250)
    if out:
        z += 60 * ease(out / 420) * (1 + mn.noise(V((x * .006, y * .006, 7)))) + 150 * ease((out - 350) / 900) * abs(mn.noise(V((x * .0016, y * .0016, 2)))) * 2
    if 22 < a < 146:
        z += (STREET - z) * ease((21 - abs(r - SR)) / 6) * ease((a - 22) / 6) * ease((146 - a) / 5)
    if inside(x, y, YARD, 6):
        z += (7.2 - z) * ease((6 - max(YARD[0] - x, x - YARD[2], YARD[1] - y, y - YARD[3], 0)) / 6)
    d = math.hypot(x - HILL[0], y - HILL[1])
    z += (base(*HILL) - z) * ease((22 - d) / 5)
    d, lv = stream(x, y)
    z += (lv + 1.1 - z) * ease((15 - d) / 9)
    for px, py, pr, pz in PADS:
        q = math.hypot(x - px, y - py)
        if q < pr + 4:
            z += (pz - z) * ease((pr + 4 - q) / 4)
    m = MARSH(a, r)
    if m:
        z += (-1.0 + 1.1 * mn.noise(V((x * .13, y * .13, 9))) - z) * m
    z -= 2.7 * ease((7.2 - d) / 3.2)
    if r < LAKE + 4:
        bed = -5 + 6.1 * ease((ISLE + 3.5 - r) / 6)
        z += (bed - z) * ease((LAKE + 2 - r) / 5)
    d = math.hypot(x - CAST[0], y - CAST[1])
    z -= 4.6 * ease((10.9 - d) / 1.1)
    d = math.hypot(x - CLAY[0], y - CLAY[1]) + 2.2 * mn.noise(V((x * .09, y * .09, 4)))
    if d < 42:
        cut = 2.9 * (ease((36 - d) / 1.8) + ease((26 - d) / 1.8) + ease((15 - d) / 1.8))
        u, v = x - CLAY[0], y - CLAY[1]                      # the cart ramp, cut from the north west
        t, s = (-u - v) * .7071, abs(u - v) * .7071
        if t > 0:
            cut += (8.7 * ease((38 - t) / 30) - cut) * ease((4.6 - s) / 1.6)
        z -= cut
    return z


# roads: the middle line and half the width
arc = lambda a0, a1, r, n=24: [pol(a0 + (a1 - a0) * i / n, r) for i in range(n + 1)]
ROADS = [(arc(26, 140, SR, 40), 3.0), ([pol(140, SR), (50, 84), (54, 112), (56, 138), (70, 160)], 1.9), ([pol(150, 68), pol(150, 92), pol(149, 112)], 1.7),
         ([pol(118, SR), pol(118, 46), pol(118, 35)], 2.4), ([pol(100, SR), pol(100, 101), pol(98, 116)], 1.7), ([pol(46, SR), (172, 62), (188, 54), (203, 45)], 2.2),
         ([pol(26, SR), (182, 106), (200, 108)], 2.4), ([(190, 122), (165, 124), (146, 122), (140, 121)], 2.1), ([(214, 146), (214, 166), (196, 176), (176, 184)], 2.1),
         ([(176, 184), (160, 206), (140, 222), (100, 224), (66, 214)], 2.0), ([(70, 160), pol(236, 68), pol(236, 80), (62, 196), (66, 214)], 1.8), ([pol(300, 90), pol(300, 67), pol(300, 46)], 1.8)]


def seg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


# the houses: kind, x, y, turn
HOMES = []
kinds, i = "acbeadcbaecdbaecabdcae", 0
for a in (33, 44.5, 56, 67.5, 79, 90, 101, 108.5, 127.5, 138):   # with their backs to the lake
    if a == 108.5:
        continue
    HOMES.append((kinds[i], *pol(a, SR - 9), a + 90)); i += 1
for a in (30, 39, 52, 60.5, 69, 77.5, 86, 94.5, 106.5, 115, 124, 133):
    HOMES.append((kinds[i], *pol(a, SR + 9.2), a + 270)); i += 1
for k_, x, y, t in (("a", 70, 92, -90), ("b", 69, 112, -84), ("v", 66, 127, -95),                          # the Ropewalk's men
                    ("f", 22, 24, 30), ("b", 44, 20, -20),                                                 # Stillwood
                    ("a", 70, 234, 180), ("d", 92, 236, 184), ("c", 112, 237, 176), ("b", 134, 235, 190), ("a", 146, 206, 50),   # Dyers' Lines
                    ("b", 160, 226, 30), ("f", 236, 176, -40), ("b", 176, 170, 10), ("a", 232, 238, 140),  # Clay Cuts
                    ("c", 190, 102, 0), ("a", 234, 103, -20), ("b", 234, 142, -90), ("a", 192, 144, 180),  # Founders' Yard
                    ("t", 86, 167, 60), ("t", 104, 173, 10), ("f", 62, 148, -60),                          # the Reeds
                    ("h", 219, 24, -35), ("b", 204, 22, 10)):                                              # Headspring
    HOMES.append((k_, x, y, t))
for k_, x, y, t in HOMES:
    a, r = where(x, y)
    if 22 < a < 146 and abs(r - SR) < 12:
        pad(x, y, 7.5, STREET)
    elif MARSH(a, r) > .2:
        pad(x, y, 6.2, .25)
    elif not inside(x, y, YARD) and math.dist((x, y), HILL) > 20:
        pad(x, y)
pad(46, 110, 7), pad(46, 98, 7, base(46, 110)), pad(46, 122, 7, base(46, 110)), pad(46, 86, 7, base(46, 110)), pad(46, 134, 7, base(46, 110))

# ------------------------------------------------------------------ what things are made of
exec(part(war_src, 'SPEC["turf"]', "def ground_mat"))
SPEC["rock"] = dict(SPEC["wall"], tint="8d8a80", bright=1.15, scale=.1, mix=.75)
SPEC["rockfar"] = dict(SPEC["wall"], tint="858c84", bright=1.1, scale=.02, mix=.85)
SPEC["brick"] = dict(SPEC["wall"], tint="96543a", mix=.85, bright=1.15, scale=.9)
SPEC["kiln"] = dict(SPEC["wall"], tint="a06a4c", mix=.85, bright=1.1, scale=.5)
for n_, c_ in (("cloth_r", "a82018"), ("cloth_i", "1e3f8a"), ("cloth_y", "d99a24"), ("cloth_g", "2d7d62"), ("cloth_w", "ded5c2"), ("cloth_p", "6a2f74")):
    plain(n_, c_, .85)
plain("reed", "8a8f45", .75), plain("reed2", "a8a05a", .75), plain("cattail", "5a3a22", .9), plain("clayjar", "a5532c", .7), plain("ash", "24211f", .95), plain("ember", "ff7a22", .6, 0, 5)
plain("foam", "dfeef0", .35), plain("steel", "b9bec6", .26, 1), plain("leather", "4c2f1d", .7), plain("cord", "c9b78f", .9)

g_ = plain("glass", "b8d4d0", .04)
g_.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .24
plain("shard", "e4f6f4", .05, 0, .12).node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .62
LEAP, LEAP_AT = ord("a") * 7 + 2, (3.25, -4.0, 1.94)         # the house, and its window, that somebody jumps out of


def scorch():
    """What fire and years did: plaster off the brick, soot where a house has burned (the attribute 'burn')."""
    for n in ("plaster", "boards", "dark", "red", "wood", "brick", "slate", "jade", "thatch", "stone", "stone2", "cloth_r", "cloth_i", "cloth_y", "cloth_g", "cloth_w", "cloth_p", "canvas"):
        m = mat(n)
        t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        co = t.nodes.new("ShaderNodeTexCoord")

        def noise(s, d=6):
            k = t.nodes.new("ShaderNodeTexNoise")
            k.inputs["Scale"].default_value, k.inputs["Detail"].default_value = s, d
            t.links.new(co.outputs["Object"], k.inputs[0])
            return k.outputs[0]

        def ramp(x, lo, hi):
            k = t.nodes.new("ShaderNodeMapRange")
            k.inputs[1].default_value, k.inputs[2].default_value = lo, hi
            t.links.new(x, k.inputs[0])
            return k.outputs[0]

        def mix(f, a, c, how="MIX"):
            k = t.nodes.new("ShaderNodeMix")
            k.data_type, k.blend_type = "RGBA", how
            for i, q in ((0, f), (6, a), (7, c)):
                if hasattr(q, "node"):
                    t.links.new(q, k.inputs[i])
                else:
                    k.inputs[i].default_value = q
            return k.outputs[2]
        inp = b.inputs["Base Color"]
        col_ = inp.links[0].from_socket if inp.links else tuple(inp.default_value)
        if n == "plaster":
            br = t.nodes.new("ShaderNodeTexBrick")           # bricks where the plaster has dropped
            uv = t.nodes.new("ShaderNodeSeparateXYZ")
            ad, cb = t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeCombineXYZ")
            t.links.new(co.outputs["Object"], uv.inputs[0]), t.links.new(uv.outputs[0], ad.inputs[0]), t.links.new(uv.outputs[1], ad.inputs[1]), t.links.new(ad.outputs[0], cb.inputs[0]), t.links.new(uv.outputs[2], cb.inputs[1]), t.links.new(cb.outputs[0], br.inputs[0])
            br.inputs["Scale"].default_value, br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 1, .3, .1, .012
            br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (.23, .085, .045, 1), (.15, .06, .035, 1), (.16, .14, .12, 1)
            col_ = mix(ramp(noise(1.7), .35, .75), col_, mix(1.0, col_, (.62, .55, .46, 1), "MULTIPLY"))
            bare = ramp(noise(.62, 9), .575, .59)
            col_ = mix(bare, col_, br.outputs[0])
            bu = t.nodes.new("ShaderNodeBump")
            bu.invert = True
            bu.inputs["Distance"].default_value = .03
            t.links.new(bare, bu.inputs["Height"]), t.links.new(bu.outputs[0], b.inputs["Normal"])
        else:
            col_ = mix(ramp(noise(1.1), .42, .8), col_, mix(1.0, col_, (.45, .42, .40, 1), "MULTIPLY"))
        if n.startswith("cloth"):                            # torn by weather and arrows
            t.links.new(ramp(noise(.95, 5), .655, .645), b.inputs["Alpha"])
        at, ad = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeMath")
        at.attribute_name, ad.operation = "burn", "ADD"
        t.links.new(at.outputs["Fac"], ad.inputs[0]), t.links.new(noise(1.4), ad.inputs[1])
        t.links.new(mix(ramp(ad.outputs[0], .62, 1.2), col_, (.012, .011, .010, 1)), inp)


scorch()
exec(part(war_src, "def ground_mat", "def paving").replace("    earth = mix(noise(.6)", "    grass = mix(edge_('dry'), grass, mix(1.0, grass, (1.5, 1.14, .74, 1), 'MULTIPLY'))\n    earth = mix(noise(.6)").replace("    grass = tex(", "    edge_ = edge\n    grass = tex(", 1).replace('t.links.new(col_, b.inputs["Base Color"])', '''col_ = mix(edge("clay"), col_, mix(noise(.9), (.20, .085, .04, 1), (.40, .20, .09, 1)))
    col_ = mix(edge("char"), col_, (.03, .027, .024, 1))
    t.links.new(col_, b.inputs["Base Color"])'''))
exec(part(war_src, "def paving", "# the land"))

# the land itself
line = [-1900, -1500, -1150, -860, -620, -440, -310, -220, -150, -100, -70, -48, -32, -20, -10]
xs_ = line + list(range(0, 251)) + [250 - q for q in line[::-1]]
n_ = len(xs_)
CHAR = [(x + random.uniform(-9, 9), y + random.uniform(-9, 9), random.uniform(1.5, 4.5)) for _, x, y, _ in HOMES for _ in range(2)]
vs, earth, clay, char = [], [], [], []
dry = []
for y in xs_:
    for x in xs_:
        vs.append(W(x, y, height(x, y)))
        k = c = b_ = 0
        if -12 < x < 262 and -12 < y < 262:
            a, r = where(x, y)
            for pts, h_ in ROADS:
                k = max(k, 1.15 - .62 * max(0, seg(x, y, pts) - h_ + 1) / 1.3)
            k = max(k, .72 if inside(x, y, YARD, 1) else 0, 1.0 - max(0, abs(stream(x, y)[0] - 6.5) - .8) * .4, .9 * ease((ISLE + 6 - r) / 3), .75 * MARSH(a, r), 1 - abs(r - LAKE - 1) * .35)
            d = math.dist((x, y), CLAY) + 2.2 * mn.noise(V((x * .09, y * .09, 4)))
            c = 1.1 * ease((41 - d) / 4)
            b_ = max(1.2 * ease((q + 1.5 - math.hypot(x - u, y - v)) / 3) * .62 for u, v, q in CHAR)
        earth.append(max(0, k)), clay.append(c), char.append(b_), dry.append(.42 + .9 * mn.noise(V((x * .022, y * .022, 60))))
land = mesh("land", vs, [(j * n_ + i, (j + 1) * n_ + i, (j + 1) * n_ + i + 1, j * n_ + i + 1) for j in range(n_ - 1) for i in range(n_ - 1)], ground_mat(), True)
for n, q in (("earth", earth), ("clay", clay), ("char", char), ("dry", dry)):
    land.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", q)
WATER = water()
v, f, drops = [], [], []
last = None
for a in range(45, 441):                                     # the stream, and the lips it falls over
    lv = LEVEL[a]
    if last is not None and last - lv > .5:
        k = len(v)
        v += [W(*pol(a, arm(a) + q), last) for q in (-6, 6)]
        f.append((k - 2, k - 1, k + 1, k)), drops.append((a, last, lv))
        v += [W(*pol(a, arm(a) + q), lv) for q in (-6, 6)]
    else:
        v += [W(*pol(a, arm(a) + q), lv) for q in (-6, 6)]
        if len(v) > 2:
            k = len(v) - 2
            f.append((k - 2, k - 1, k + 1, k))
    last = lv
mesh("stream", v, f, WATER, True)
mesh("source", [W(*[q + e for q, e in zip(pol(45, arm(45)), (6.2 * math.cos(i), 6.2 * math.sin(i)))], LEVEL[45] - .01) for i in [math.tau * k / 30 for k in range(30)]], [tuple(range(30))], WATER)
mesh("lake", [W(*pol(a, 67), -1.12) for a in range(0, 360, 5)], [tuple(range(72))], WATER)
for a, hi, lo in drops:                                      # white water
    v, f = [], []
    for i in range(41):
        for j in range(9):
            t = j / 8
            x, y = pol(a + .1 + (1.2 * t ** .6 + .25 * mn.noise(V((i * .8, t * 2, a)))) * 57 / arm(min(a, 440)) * 1.0, arm(a) - 5.2 + 10.4 * i / 40)
            v.append(W(x, y, hi + .05 - (hi - lo) * t ** 1.7 + .12 * mn.noise(V((i * .9, t * 3, a)))))
    for i in range(40):
        for j in range(8):
            k = i * 9 + j
            f.append((k, k + 1, k + 10, k + 9))
    mesh("fall", v, f, "foam", True)

# ------------------------------------------------------------------ building kit, and houses after a war
exec(part(war_src, "class Kit:", "FL = 3.5"))
FL = 3.5
Clean = Kit


class Ruin(Clean):
    """The same house with the war gone through it: walls breached, roof and floors fallen in, soot."""
    def __init__(s, seed, w, d, floors):
        super().__init__()
        s.rnd, s.seed = random.Random(seed), seed
        r, top = s.rnd, .24 + floors * FL
        hx, hy, side_ = r.uniform(-.05, .28) * w, r.uniform(-.24, .0) * d, 1
        s.roof = [(hx, hy, r.uniform(1.9, 2.6)), (r.uniform(-.42, -.1) * w, r.uniform(.15, .4) * d, r.uniform(1.0, 1.7)), (r.uniform(-.4, -.15) * w, r.uniform(-.55, -.35) * d, r.uniform(.8, 1.5))]
        s.floor = (hx + r.uniform(-.5, .5), hy + .3, r.uniform(1.0, 1.45))
        s.breach = []
        for lv in range(floors):
            z = .24 + lv * FL
            for p in r.sample([(w / 2, r.uniform(-.2, .2) * d), (-w / 2, r.uniform(-.1, .3) * d), (r.uniform(.2, .4) * w, -d / 2), (-r.uniform(.22, .4) * w, d / 2), (r.uniform(-.1, .4) * w, d / 2)], 3):
                s.breach.append((*p, z + (r.uniform(.3, 1.5) if lv == 0 else r.uniform(1.6, 3.2)), r.uniform(.8, 1.55)))
        if seed == LEAP:
            s.breach = [b for b in s.breach if math.dist(b[:3], LEAP_AT) > 1.5 + b[3]]
        q = -1 if seed == LEAP else r.choice((-1, 1))                                # the front is always torn open somewhere, low on one side and high on the other
        s.breach += [(q * r.uniform(.27, .40) * w, -d / 2, .24 + r.uniform(.9, 1.7), r.uniform(1.15, 1.6))] + ([(-q * r.uniform(.22, .42) * w, -d / 2, .24 + FL + r.uniform(1.4, 2.6), r.uniform(1.3, 1.9))] if floors > 1 else [])
        s.fire = [(r.uniform(-.5, .5) * w, r.uniform(-.5, .5) * d, r.uniform(.5, top), r.uniform(2.2, 4.2)) for _ in range(3)] + [(hx, hy, top, 2.8)]
        s.w, s.d, s.top = w, d, top

    def gone(s, x, y, z, grow=0.0):
        k = .35 * mn.noise(V((x * 1.9, y * 1.9, z * 1.9)))
        return any(math.dist((x, y, z), b[:3]) < b[3] + k + grow for b in s.breach)

    def open_(s, x, y, grow=0.0):
        k = .45 * mn.noise(V((x * 1.4, y * 1.4, 5)))
        return any(math.dist((x, y), b[:2]) < b[2] + k + grow for b in s.roof)

    def wall(s, a, b, z0, z1, holes, m="plaster", t=.2):
        ax = a[1] == b[1]
        L_ = (b[0] - a[0]) if ax else (b[1] - a[1])
        sign, L_ = (1, L_) if L_ > 0 else (-1, -L_)
        at = lambda u, z, o: (a[0] + sign * u, a[1] + o, z) if ax else (a[0] + o, a[1] + sign * u, z)

        def grid(lo, hi, fixed):
            fixed = sorted({lo, hi, *[min(hi, max(lo, q)) for q in fixed]})
            g = []
            for p, q in zip(fixed, fixed[1:]):
                n = max(1, round((q - p) / .24))
                g += [p + (q - p) * i / n for i in range(n)]
            return g + [hi]
        us, zs = grid(0, L_, [q for h in holes for q in h[:2]]), grid(z0, z1, [z0 + q for h in holes for q in h[2:]])
        keep, torn = {}, set()
        for i in range(len(us) - 1):
            for j in range(len(zs) - 1):
                u, z = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if any(h[0] < u < h[1] and z0 + h[2] < z < z0 + h[3] for h in holes):
                    continue
                p = at(u, z, 0)
                if s.gone(*p):
                    torn.add((i, j))
                    continue
                keep[i, j] = "brick" if s.gone(*p, .2) else m
        jag = {}
        for i, j in torn:
            for p in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)):
                if 0 < p[0] < len(us) - 1 and 0 < p[1] < len(zs) - 1:
                    jag[p] = (s.rnd.uniform(-.1, .1), s.rnd.uniform(-.1, .1))

        def pt(i, j, o):
            e = jag.get((i, j), (0, 0))
            return at(us[i] + e[0], zs[j] + e[1], o)
        for (i, j), k in keep.items():
            sq = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            s.add([pt(*p, t / 2) for p in sq] + [pt(*p, -t / 2) for p in sq], [(3, 2, 1, 0), (4, 5, 6, 7)] if ax == (sign > 0) else [(0, 1, 2, 3), (7, 6, 5, 4)], k)
            for (di, dj), (p, q) in (((-1, 0), (0, 3)), ((1, 0), (1, 2)), ((0, -1), (0, 1)), ((0, 1), (3, 2))):
                if (i + di, j + dj) not in keep:
                    s.add([pt(*sq[p], t / 2), pt(*sq[q], t / 2), pt(*sq[q], -t / 2), pt(*sq[p], -t / 2)], [(0, 1, 2, 3)], "brick" if (i + di, j + dj) in torn else k)

        def bit(u0, u1, q0, q1, m, t=t, lean=0.0):
            p = at((u0 + u1) / 2, (q0 + q1) / 2, 0)
            if u1 - u0 > .01 and q1 - q0 > .01 and not s.gone(*p, .05):
                v = [at(u + (lean if q > q0 else 0), q, o) for u in (u0, u1) for o in (-t / 2, t / 2) for q in (q0, q1)]
                s.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
        for h0, h1, q0, q1 in sorted(holes):
            for e in (h0 - .07, h1 - .03):
                bit(e, e + .1, z0 + q0, z0 + q1, "dark", t + .1)
            bit(h0 - .12, h1 + .12, z0 + q1 - .05, z0 + q1 + .09, "dark", t + .12)
            if q0 > .3:
                bit(h0 - .12, h1 + .12, z0 + q0 - .09, z0 + q0 + .02, "dark", t + .16)
                mid = at((h0 + h1) / 2, z0 + (q0 + q1) / 2, 0)
                leap = s.seed == LEAP and math.dist(mid, LEAP_AT) < .5
                pane = 9 if leap else s.rnd.random()         # glass: whole, or broken to its teeth, or none left
                rest = 0 if leap else s.rnd.random() if pane < .4 else s.rnd.random() * .5
                if pane < .35 and not s.gone(*mid, .7):
                    s.add([at(u, z0 + e, 0) for u, e in ((h0, q0), (h1, q0), (h1, q1), (h0, q1))], [(0, 1, 2, 3)], "glass")
                elif (pane < .9 or leap) and not s.gone(*mid, .5):
                    cu, cz = (h0 + h1) / 2, z0 + (q0 + q1) / 2
                    edge_ = [(h0 + (h1 - h0) * i / 7, z0 + q0) for i in range(7)] + [(h1, z0 + q0 + (q1 - q0) * i / 7) for i in range(7)] + [(h1 - (h1 - h0) * i / 7, z0 + q1) for i in range(7)] + [(h0, z0 + q1 - (q1 - q0) * i / 7) for i in range(7)]
                    for p, q in zip(edge_, edge_[1:] + edge_[:1]):
                        if s.rnd.random() < .85:
                            k = s.rnd.uniform(.12, .5)
                            tip = ((p[0] + q[0]) / 2 * (1 - k) + cu * k, (p[1] + q[1]) / 2 * (1 - k) + cz * k)
                            s.add([at(*p, 0), at(*q, 0), at(*tip, 0)], [(0, 1, 2)], "glass")
                for k in range(1, 5):
                    if s.rnd.random() < rest:
                        e = h0 + (h1 - h0) * k / 5
                        bit(e - .02, e + .02, z0 + q0, z0 + q1 - (s.rnd.uniform(0, .9) if s.rnd.random() < .5 else 0), "red", .05)
                for k in range(1, 4):
                    if s.rnd.random() < rest:
                        e = z0 + q0 + (q1 - q0) * k / 4
                        bit(h0, h1 - (s.rnd.uniform(0, .8) if s.rnd.random() < .5 else 0), e - .02, e + .02, "red", .05)

    def box(s, x0, y0, z0, x1, y1, z1, m):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        if m == "boards" and y1 - y0 > .8 and hasattr(s, "floor"):       # floors and ceilings, plank by plank
            hole = None if z1 < 1 else s.floor if z1 < s.top - .3 else "roof"
            n = max(1, round((x1 - x0) / .28))
            for i in range(n):
                a, b = x0 + (x1 - x0) * i / n + .008, x0 + (x1 - x0) * (i + 1) / n - .008
                runs, y = [], y0
                if hole is None:
                    runs = [(y0, y1)]
                else:
                    out = lambda y: s.open_((a + b) / 2, y, .15) if hole == "roof" else math.dist(((a + b) / 2, y), hole[:2]) < hole[2]
                    start = None
                    k = .12 + .0
                    while y < y1:
                        if out(y) and start is not None:
                            runs.append((start, y + s.rnd.uniform(-.1, .35))); start = None
                        elif not out(y) and start is None:
                            start = y if y == y0 else y - s.rnd.uniform(-.1, .35)
                        y += k
                    if start is not None:
                        runs.append((start, y1))
                for p, q in runs:
                    if q - p > .05:
                        e = s.rnd.uniform(-.006, .006)
                        Clean.box(s, a, max(p, y0), z0 + e, b, min(q, y1), z1 + e, "boards")
            return
        if m in ("red", "dark", "gold") and (x1 - x0 > 2.5 or y1 - y0 > 2.5):       # long beams break where the wall is gone
            n = max(1, round(max(x1 - x0, y1 - y0) / .5))
            for i in range(n):
                p = (x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0, y1) if x1 - x0 > y1 - y0 else (x0, x1, y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n)
                if not s.gone((p[0] + p[1]) / 2, (p[2] + p[3]) / 2, (z0 + z1) / 2, -.25):
                    Clean.box(s, p[0], p[2], z0, p[1], p[3], z1, m)
            return
        Clean.box(s, x0, y0, z0, x1, y1, z1, m)

    def gable(s, w, d, z, rise, m, over=.95, rough=False):
        k0, f0 = len(s.v), len(s.f)
        Clean.gable(s, w, d, z, rise, m, over, rough)
        keep = []
        for i in range(f0, len(s.f)):
            q = [s.v[j] for j in s.f[i]]
            c = [sum(p[k] for p in q) / len(q) for k in range(3)]
            if not (s.open_(c[0], c[1]) and c[2] > z - .2):
                keep.append(i)
        s.m[f0:], s.f[f0:] = [s.m[i] for i in keep], [s.f[i] for i in keep]
        X, Y = w / 2 + over, d / 2 + over                    # the rafters it lay on
        line_ = lambda k: z + rise * (1 - k) ** 1.45 - over * .28 * k - .2
        x = -w / 2 + .3
        while x < w / 2:
            for q in (1, -1):
                pts = [(x, q * Y * k / 6, line_(k / 6)) for k in range(7)]
                for a, b in zip(pts, pts[1:]):
                    if not s.open_((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -.75 - .5 * s.rnd.random()):
                        s.rod(a, b, .065, "dark", 5)
            x += .85
        for q in (1, -1):
            for k in (.3, .62):
                s.rod((-w / 2, q * Y * k, line_(k) - .08), (w / 2, q * Y * k, line_(k) - .08), .07, "dark", 5)

    def heap(s, x, y, z, r, n, kinds=("brick", "brick", "stone", "plaster", "dark")):
        """Rubble: most of it low, a few long splinters out of it."""
        for _ in range(n):
            a, q = s.rnd.uniform(0, 6.28), r * s.rnd.random() ** .7
            e = s.rnd.uniform(.05, .17) * (1.35 - q / r)
            p = V((x + q * math.cos(a), y + q * math.sin(a), z + e * .5 + (1 - q / r) ** 1.5 * r * .32 * s.rnd.random()))
            chunk(s, p, (e * s.rnd.uniform(.8, 1.7), e, e * .6), s.rnd, s.rnd.choice(kinds))

    def done(s, name):
        keep = []                                            # awnings and cloth hang only where their wall still stands
        for i, q in enumerate(s.f):
            c = [sum(s.v[j][k] for j in q) / len(q) for k in range(3)]
            if not (c[1] < -s.d / 2 - .12 and .9 < c[2] < s.top - .6 and s.names[s.m[i]] in ("slate", "jade", "cloth_a", "cloth_b", "dark", "gold") and s.gone(c[0], -s.d / 2, c[2], .35)):
                keep.append(i)
        s.m, s.f = [s.m[i] for i in keep], [s.f[i] for i in keep]
        for x, y, r in s.roof[:1] + [s.floor]:               # what came down lies under the hole
            s.heap(x, y, .24, r * .62, 45)
        for x, y, z, r in s.breach:
            if z < 2.5:
                n = V((x, y, 0)).normalized()
                s.heap(x, y, .1, r * 1.1, 34, ("brick", "brick", "plaster"))
                s.heap(x + .9 * (1 if x > s.w / 2 - .1 else -1 if x < -s.w / 2 + .1 else 0), y + .9 * (1 if y > s.d / 2 - .1 else -1 if y < -s.d / 2 + .1 else 0), -.05, r, 26, ("brick", "brick", "stone"))
        d = Clean.done(s, name)
        burn = []
        for p in d.vertices:
            burn.append(max(0, max(1 - math.dist(p.co, q[:3]) / q[3] for q in s.fire)) ** .6)
        d.attributes.new("burn", "FLOAT", "POINT").data.foreach_set("value", burn)
        return d


def chunk(k, p, e, rnd, m):
    """One broken piece, turned any way."""
    q = Matrix.Rotation(rnd.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(rnd.uniform(-.5, .5), 3, "X") @ Matrix.Rotation(rnd.uniform(-.5, .5), 3, "Y")
    v = [V(p) + q @ V((i * e[0] * rnd.uniform(.7, 1), j * e[1] * rnd.uniform(.7, 1), h * e[2])) for i in (-1, 1) for j in (-1, 1) for h in (-1, 1)]
    k.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)


exec(part(war_src, "def house(", "plain(\"cloth_b\""))
plain("cloth_b", "2a5fa8", .85), plain("cloth_a", "c98a2e", .85)
KIND = {"a": (10, 8, 2, "slate"), "b": (9, 7.5, 1, "slate"), "c": (11, 8.5, 2, "jade"), "d": (9, 7.5, 1, "slate", "cloth_b"), "e": (10, 8, 2, "slate", "cloth_a"), "f": (8, 7, 1, "jade"), "t": (9, 7, 1, "thatch"), "v": (8.5, 7, 2, "slate"), "h": (14, 10, 2, "slate")}
H = {}
for n, q in KIND.items():
    for s_ in (1, 2):
        Kit = lambda n=n, q=q, s_=s_: Ruin(ord(n) * 7 + s_, *q[:3])
        H[n + str(s_)] = house(*q)
Kit = Clean
print("WHO houses made", flush=True)
TAKEN, BUILT = [], []
for i, (k_, x, y, t) in enumerate(HOMES):
    TAKEN.append((x, y, 7.6 if k_ != "h" else 10))
    BUILT.append((k_, put(H[k_ + str(1 + i % 2)], x, y, t, z=height(x, y)), x, y, t))

# ------------------------------------------------------------------ the bell
BX = W(CX, CY, -1.6)
BT = Matrix.Translation(BX) @ Matrix.Rotation(math.radians(17), 4, V((-math.sin(math.radians(300)), math.cos(math.radians(300)), 0)))
bell_m = bpy.data.materials.new("bronze")
bell_m.use_nodes = True
t, b = bell_m.node_tree, bell_m.node_tree.nodes["Principled BSDF"]
co = t.nodes.new("ShaderNodeTexCoord")
nz = [t.nodes.new("ShaderNodeTexNoise") for _ in range(2)]
mp = t.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (1, 1, .22)               # the green runs down it
t.links.new(co.outputs["Object"], mp.inputs[0]), t.links.new(mp.outputs[0], nz[0].inputs[0]), t.links.new(co.outputs["Object"], nz[1].inputs[0])
nz[0].inputs["Scale"].default_value, nz[0].inputs["Detail"].default_value, nz[1].inputs["Scale"].default_value, nz[1].inputs["Detail"].default_value = .75, 9, 5, 8
rp, mx, me_, bu = t.nodes.new("ShaderNodeValToRGB"), t.nodes.new("ShaderNodeMix"), t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeBump")
e = rp.color_ramp.elements
e[0].position, e[0].color, e[1].position, e[1].color = .40, (.30, .155, .050, 1), .66, (.075, .20, .165, 1)
q = e.new(.52); q.color = (.155, .105, .050, 1)
t.links.new(nz[0].outputs[0], rp.inputs[0])
mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "OVERLAY", .5
t.links.new(rp.outputs[0], mx.inputs[6]), t.links.new(nz[1].outputs[0], mx.inputs[7]), t.links.new(mx.outputs[2], b.inputs["Base Color"])
me_.inputs[1].default_value, me_.inputs[2].default_value, me_.inputs[3].default_value, me_.inputs[4].default_value = .45, .62, .9, .15
t.links.new(nz[0].outputs[0], me_.inputs[0]), t.links.new(me_.outputs[0], b.inputs["Metallic"])
b.inputs["Roughness"].default_value = .42
bu.inputs["Distance"].default_value, bu.inputs["Strength"].default_value = .06, .6
t.links.new(nz[1].outputs[0], bu.inputs["Height"]), t.links.new(bu.outputs[0], b.inputs["Normal"])
haze(bell_m, 3200), MATS.__setitem__("bronze", bell_m), SPEC.__setitem__("bronze", {"type": "plain"})
PROF = [(0, 9.9), (.7, 10.0), (1.6, 9.5), (4, 8.8), (8, 8.25), (12, 7.8), (14.5, 6.9), (16.2, 5.2), (17.2, 2.8), (17.6, 0.05)]


def prof(z):
    for (a, p), (c, q) in zip(PROF, PROF[1:]):
        if a <= z <= c:
            return p + (q - p) * ease((z - a) / (c - a)) * .5 + (q - p) * (z - a) / (c - a) * .5


CRACKS = [(18, .24, 11.5), (196, .14, 7.5)]                  # where, half its width in radians, how high it runs


def lips(n, z):
    a, w_, top = CRACKS[n]
    w_ = w_ * max(0, 1 - z / top) ** .6
    j = lambda s: w_ * (1 + .55 * mn.noise(V((z * .9, s, n)))) if w_ else 0
    lean = .09 * mn.noise(V((z * .5, 9, n))) * (1 if z < top else 0)
    return math.radians(a) + lean - j(1), math.radians(a) + lean + j(5)


bell = bpy.data.objects.new("bell", None)
col.objects.link(bell)
bell.matrix_world = BT
zs = [17.6 * (i / 90) for i in range(91)]
for n in (0, 1):
    v, f, N_ = [], [], 130
    for z in zs:
        a0, a1 = lips(n, z)[1], lips(1 - n, z)[0]
        a1 += math.tau if a1 < a0 else 0
        for i in range(N_ + 1):
            a = a0 + (a1 - a0) * i / N_
            v.append((prof(z) * math.cos(a), prof(z) * math.sin(a), z))
    for j in range(90):
        for i in range(N_):
            k = j * (N_ + 1) + i
            f.append((k, k + 1, k + N_ + 2, k + N_ + 1))
    o = mesh("bell", v, f, "bronze", True, bell)
    w_ = o.modifiers.new("s", "SOLIDIFY")
    w_.thickness, w_.offset = .55, -1
    for z, r in ((1.0, .2), (1.9, .11), (11.3, .13), (11.8, .2), (14.3, .16)):        # hoops
        a0, a1 = lips(n, z)[1], lips(1 - n, z)[0]
        a1 += math.tau if a1 < a0 else 0
        tube([((prof(z) + .03) * math.cos(a), (prof(z) + .03) * math.sin(a), z) for a in [a0 + (a1 - a0) * i / 90 for i in range(91)]], r, "bronze", parent=bell)
run = []                                                     # the water's own road, cast round it three times
for i in range(700):
    u = i / 699
    z, a = 10.9 - 8.6 * u, u * math.tau * 3.2
    cut = any(min(abs((a - p) % math.tau), abs((a - q) % math.tau)) < .03 or (a - p) % math.tau < (q - p) for p, q in (lips(0, z), lips(1, z)) if q - p > .001)
    if cut:
        if len(run) > 2:
            tube(run, .15, "bronze", parent=bell)
        run = []
    else:
        r = prof(z) + .06
        run.append((r * math.cos(a), r * math.sin(a), z))
tube(run, .15, "bronze", parent=bell)
bo = Kit()
for i in range(36):                                          # its bosses
    a = math.tau * i / 36
    for z in (12.5, 13.5):
        if i % 9 < 7:
            d = V((math.cos(a), math.sin(a), .25)).normalized()
            p = V((prof(z) * math.cos(a), prof(z) * math.sin(a), z))
            bo.rod(p - d * .1, p + d * .24, .27, "bronze", 12), bo.rod(p + d * .2, p + d * .42, .16, "bronze", 12)
for o in (bo.done("boss"),):
    o = bpy.data.objects.new("boss", o)
    col.objects.link(o)
    o.parent = bell
tube([(2.2 * math.cos(a), 0, 17.2 + 3.0 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]], .5, "bronze", parent=bell)
tube([(0, 2.2 * math.cos(a), 17.2 + 2.3 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]], .4, "bronze", parent=bell)
TOP = BT @ V((0, 0, 19.3))

# the one rope that still holds it, over a frame on the town's shore
FX, FY = pol(118, 41)
FZ = height(FX, FY)
fr = Kit()
ax = math.radians(118)
fr_dir, fr_side = V((math.cos(ax), math.sin(ax), 0)), V((-math.sin(ax), math.cos(ax), 0))
for q in (1, -1):
    for e in (1, -1):
        fr.rod(fr_side * q * 3.6 + fr_dir * e * 3.0 + V((0, 0, -1.5)), fr_side * q * 2.4 + V((0, 0, 13.4)), .36, "log", 10)
    fr.rod(fr_side * q * 3.1 + fr_dir * 1.7 + V((0, 0, 5)), fr_side * q * 3.1 - fr_dir * 1.7 + V((0, 0, 5)), .2, "log", 8)
fr.rod(fr_side * 3.6 + V((0, 0, 12.6)), fr_side * -3.6 + V((0, 0, 12.6)), .42, "log", 12)
for z in (5, 9):
    fr.rod(fr_side * 3.1 + V((0, 0, z)), fr_side * -3.1 + V((0, 0, z)), .2, "log", 8)
for i in range(30):                                          # the ladder up to it
    fr.rod(fr_side * 2.0 + fr_dir * (2.5 - 2.3 * i / 30) + V((0, 0, .2 + .42 * i)), fr_side * 1.3 + fr_dir * (2.5 - 2.3 * i / 30) + V((0, 0, .2 + .42 * i)), .05, "log", 6)
for e in (2.0, 1.3):
    fr.rod(fr_side * e + fr_dir * 2.6 + V((0, 0, -.3)), fr_side * e + V((0, 0, 13)), .07, "log", 6)
put(fr.done("frame"), FX, FY, 0, z=FZ), TAKEN.append((FX, FY, 5))


def cable(pts, r=.5, turns=.55, m="rope"):
    """Three strands laid round one another."""
    length, out = 0, [[], [], []]
    for i, p in enumerate(pts):
        p = V(p)
        d = (V(pts[min(i + 1, len(pts) - 1)]) - V(pts[max(i - 1, 0)])).normalized()
        u = d.cross(V((0, 0, 1))).normalized()
        w_ = u.cross(d)
        length += (p - V(pts[i - 1])).length if i else 0
        for k in range(3):
            a = length * turns / r * .55 + k * math.tau / 3
            out[k].append(p + (u * math.cos(a) + w_ * math.sin(a)) * r * .52)
    for q in out:
        tube(q, r * .56, m)


SPEC["rope"] = dict(SPEC["bark"], tint="a98a58", bright=3.0, mix=.9, scale=3)
MATS.pop("rope", None)
A, B, C = TOP, W(FX, FY, FZ + 13.3), W(*pol(118, 53), STREET - 1.0)
cable([A.lerp(B, i / 90) + V((0, 0, -3.0 * math.sin(math.pi * i / 90))) for i in range(91)] + [B.lerp(C, i / 40) + V((0, 0, -.5 * math.sin(math.pi * i / 40))) for i in range(1, 41)])
knot = Kit()
knot.turn([(0, 0), (1.9, 0), (1.9, .5), (1.5, .6), (1.5, 1.6), (0, 1.7)], (0, 0, -.6), "stone", 20)
put(knot.done("anchor"), *pol(118, 53.5), 0)
for z in (.2, .9, 1.5):                                      # and round the loop
    tube([TOP + V((1.0 * math.cos(a), 1.0 * math.sin(a), z - 1.0 + .3 * math.cos(a))) for a in [math.tau * i / 24 for i in range(25)]], .33, "rope")
TAKEN.append((*pol(118, 53), 3))

# its light: fires left burning inside
glow = bpy.data.objects.new("glow", bpy.data.lights.new("glow", "POINT"))
col.objects.link(glow)
glow.location = W(CX + 1, CY, 4.2)
glow.data.energy, glow.data.color, glow.data.shadow_soft_size = 1500, (1, .55, .22), .5

# ------------------------------------------------------------------ small things
rk = random.Random(5)
ROCKS = []
for i in range(4):
    k = Kit()
    n, v, f = 10, [], []
    for j in range(7):
        for q in range(n):
            a, e = math.tau * q / n, math.pi * (j / 6 - .5)
            p = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e) * .75))
            v.append(p * (1 + .5 * mn.noise(p * 1.3 + V((i * 7, 0, 0))) + .18 * mn.noise(p * 3.4 + V((i * 3, 5, 0)))))
    for j in range(6):
        for q in range(n):
            f.append((j * n + q, j * n + (q + 1) % n, (j + 1) * n + (q + 1) % n, (j + 1) * n + q))
    k.add(v, f, "rock")
    ROCKS.append(k.done("rock"))
exec(part(war_src, "cart = Kit()", "for x, y, t in ((186"))
dr = Kit()                                                   # a supply drop: a lacquered chest, the paper lantern that bore it lying spent beside it
dr.box(-.72, -.5, .06, .72, .5, .84, "red"), dr.box(-.78, -.56, .84, .78, .56, 1.0, "dark"), dr.box(-.6, -.4, 1.0, .6, .4, 1.06, "red")
for x in (-.72, .72):
    for y in (-.5, .5):
        dr.box(x - .07, y - .07, 0, x + .07, y + .07, .88, "gold")
for y in (-.53, .53):
    dr.box(-.74, y - .02, .40, .74, y + .02, .48, "gold"), dr.box(-.14, y - .04, .34, .14, y + .04, .62, "gold")
for x in (-.3, .3):
    dr.box(x - .035, -.58, .05, x + .035, .58, 1.03, "gold")
dr.turn([(0, 0), (.16, 0), (.11, .05), (.2, .16), (.22, .25), (.17, .25), (.14, .16), (0, .14)], (0, 0, 1.06), "gold", 24)        # the censer the smoke comes from
v, f = [], []
for i in range(49):
    for j in range(13):
        a, u = math.tau * i / 48, j / 12
        q = 1.25 * math.sin(math.pi * (.08 + .84 * u)) ** .6
        v.append((1.75 + q * math.cos(a) * 1.05, .55 + q * math.sin(a), max(.02, .05 + .62 * u * (1 + .5 * math.sin(a * 2)) + .10 * math.sin(a * 9) * math.sin(math.pi * u))))
for i in range(48):
    for j in range(12):
        k = i * 13 + j
        f.append((k, k + 13, k + 14, k + 1))
dr.add(v, f, "cloth_r")
for x, y in ((.7, .5), (.7, -.5)):
    dr.rod((x, y, .95), (1.3, .5 + y * .6, .25), .018, "rope", 5)
DROP = dr.done("drop")
exec(part(war_src, "GOODS = {n:", "for n, x, y, t in ((\"stall_red\", 64"))
exec(part(war_src, "blade = Kit()", "mn_e = {}"))
exec(part(war_src, "rope = Kit()", "# ------------------------------------------------------------------ grass near"))
exec(part(war_src, "def bridge(", "bridge(62").replace("z=0)", "z=BZ)"))
for a in (100, 150, 236, 300, 356):
    BZ = LEVEL[a] + 1.1
    bridge(*pol(a, arm(a)), a - 90, 20, 4.4)


def planks(pts, wd=1.8, gaps=()):
    """A boardwalk on piles. pts: x, y, z."""
    k, r = Kit(), random.Random(3)
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
        a, b = W(x0, y0, z0), W(x1, y1, z1)
        d = (b - a); n = int(d.length / .3); d.normalize()
        s = V((-d.y, d.x, 0)).normalized()
        for i in range(n):
            p = a.lerp(b, (i + .5) / n)
            if any(math.dist(p.xy, W(*g[:2]).xy) < g[2] for g in gaps) or r.random() < .05:
                continue
            e, t_ = wd / 2 + r.uniform(-.12, .15), r.uniform(-.06, .06)
            v = [p + s * (q * e) + d * (o * .135 + q * t_) + V((0, 0, h)) for q in (-1, 1) for o in (-1, 1) for h in (-.07, 0)]
            k.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "wood" if i % 3 else "dark")
            if i % 9 == 4:
                for q in (-1, 1):
                    k.rod(p + s * q * wd * .46 + V((0, 0, -5.5)), p + s * q * wd * .46 + V((0, 0, .55)), .1, "log", 7)
    o = bpy.data.objects.new("walk", k.done("walk"))
    col.objects.link(o)


sx, sy = pol(18, 33.5)
ex, ey = pol(18, 17)
planks([(sx, sy, .35), (ex, ey, 1.15)], 2.4, [(*pol(18, 26.5), 1.1)])
for i in range(9):                                           # stepping stones to the other crack
    x, y = pol(204 + 2 * math.sin(i * 2), 33 - 2.0 * i)
    put(ROCKS[i % 4], x, y, i * 50, 1.15, z=-1.1)
WALK = [(*pol(206, 62), .45), (*pol(214, 50), .2), (*pol(228, 44), .2), (*pol(246, 47), .2), (*pol(256, 60), .6)]
planks(WALK), planks([WALK[1], (*pol(204, 36), .1)], 1.5)


def ribbon(a0, a1):                                          # the street's old paving
    v, f = [], []
    n = int((a1 - a0) * 1.2)
    for i in range(n + 1):
        for j in range(-3, 4):
            x, y = pol(a0 + (a1 - a0) * i / n, SR + j * .87)
            v.append(W(x, y, STREET + .07))
    for i in range(n):
        for j in range(6):
            k = i * 7 + j
            f.append((k, k + 1, k + 8, k + 7))
    mesh("paved", v, f, PAVE)


PAVE = paving()
ribbon(30, 137)

# the Ropewalk: one long roof without walls
RW, rz = Ruin(77, 7, 52, 1), height(46, 110)
RW.breach, RW.roof, RW.fire = [], [(1.5, -14, 2.6), (-1, 12, 1.8), (1, 20, 1.3)], [(0, -14, 3, 5)]
for i in range(13):
    y = -25.5 + 51 * i / 12
    for x in (-3.3, 3.3):
        Clean.box(RW, x - .16, y - .16, -.8, x + .16, y + .16, 4.0, "red"), Clean.box(RW, x - .3, y - .3, -.8, x + .3, y + .3, .25, "stone")
    RW.rod((-3.5, y, 3.8), (3.5, y, 3.8), .14, "dark", 6)
    if i % 2 == 0:
        RW.rod((-1.6, y, 1.25), (1.6, y, 1.25), .07, "log", 6), RW.rod((-1.5, y, -.3), (-1.5, y, 1.6), .08, "log", 6), RW.rod((1.5, y, -.3), (1.5, y, 1.6), .08, "log", 6)
for x in (-3.3, 3.3):
    Clean.box(RW, x - .14, -25.7, 3.75, x + .14, 25.7, 4.05, "dark"), Clean.box(RW, x - .16, -25.7, 3.66, x + .16, 25.7, 3.74, "gold")
for x in (-1.1, -.4, .4, 1.1):
    for i in range(24):
        q = lambda i: (x, -25 + 50 * i / 24, 1.36 - .12 * abs(math.sin(math.pi * i / 4)))
        if not (x == .4 and i > 9):
            RW.rod(q(i), q(i + 1), .07, "rope", 6)
RK = Clean()                                                 # its roof, ridge along y: made along x and turned
rr = Ruin(77, 52, 7, 1)
rr.breach, rr.fire, rr.roof, rr.floor = [], [(-14, 0, 5, 5)], [(-14, 1.5, 2.6), (12, -1, 1.8), (21, 1, 1.4)], (-14, .5, 1.2)
rr.gable(52, 7, 4.0, 2.3, "slate")
o = put(Ruin.done(rr, "ropewalk roof"), 46, 110, 90, z=rz)
RW.roof, RW.floor = [(1, -14, 1.8)], (-1, 12, 1.0)
put(Ruin.done(RW, "ropewalk"), 46, 110, 0, z=rz)
TAKEN += [(46, y, 6) for y in range(84, 140, 6)]
wh = Kit()                                                   # the wheel that twisted the strands
for i in range(24):
    a, b = math.tau * i / 24, math.tau * (i + 1) / 24
    wh.rod((math.cos(a) * 1.7, 0, 2 + math.sin(a) * 1.7), (math.cos(b) * 1.7, 0, 2 + math.sin(b) * 1.7), .11, "dark", 6)
    if i % 3 == 0:
        wh.rod((0, 0, 2), (math.cos(a) * 1.7, 0, 2 + math.sin(a) * 1.7), .07, "wood", 6)
for q in (-.5, .5):
    wh.rod((-.9, q, -.4), (0, q, 2.2), .1, "log", 6), wh.rod((.9, q, -.4), (0, q, 2.2), .1, "log", 6)
wh.rod((0, -.7, 2), (0, .7, 2), .1, "iron", 8)
put(wh.done("wheel"), 46, 82, 0), put(wh.done("wheel"), 46, 138.5, 0)
co_ = Kit()
for j in range(5):
    co_.turn([(.85, 0), (1.1, .1), (1.1, .2), (.85, .3), (.6, .2), (.6, .1), (.85, 0)], (0, 0, .28 * j), "rope", 20)
COIL = co_.done("coil")
for x, y in ((41, 90), (40.5, 104), (51.5, 118), (41, 127), (51.6, 96), (51, 133)):
    put(COIL, x, y, 0, random.uniform(.7, 1.1))

# Founders' Yard
kn = Kit()
kn.turn([(0, -1), (4.5, -1), (4.5, .5), (4.25, .6), (4.4, 2.6), (4.1, 5), (3.2, 7.8), (2.1, 10.4), (1.7, 12.8), (1.95, 13.1), (1.95, 13.6), (1.35, 13.6), (1.2, 12), (0, 11.8)], (0, 0, 0), "kiln", 40)
for z, r in ((2.6, 4.42), (5.0, 4.14), (7.8, 3.24), (10.4, 2.14)):
    kn.turn([(r - .1, -.12), (r + .12, -.1), (r + .12, .1), (r - .1, .12)], (0, 0, z), "iron", 40)
for i in range(8):                                           # the mouth, and the fire not yet out
    a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
    kn.add([(r * math.cos(a), y, 1.5 + r * math.sin(a)) for y in (-4.05, -4.85) for a, r in ((a0, 1.2), (a1, 1.2), (a1, 1.75), (a0, 1.75))], [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)], "brick")
for q in (1, -1):
    kn.box(q * 1.2, -4.85, -.5, q * 1.75, -3.9, 1.5, "brick")
kn.box(-1.2, -4.3, -.5, 1.2, -4.2, 2.72, "ash"), kn.add([(-1.0, -4.5, .25), (1.0, -4.5, .25), (1.0, -4.32, .8), (-1.0, -4.32, .8)], [(0, 1, 2, 3)], "ember")
KILN = kn.done("kiln")
for x, y, t, s_ in ((212, 101, 0, 1.05), (224, 103, 10, .9), (232, 120, -90, 1.0)):
    put(KILN, x, y, t, s_), TAKEN.append((x, y, 5.5))
cp = Kit()
cp.turn([(10.9, -5), (9.9, -5), (9.9, .55), (10.9, .55), (10.9, -5)], (0, 0, 0), "stone", 60)
cp.turn([(0, -4.9), (5.4, -4.9), (5.1, -3), (4.6, 0), (3.6, 2.2), (1.6, 3.1), (0, 3.2)], (0, 0, 0), "kiln", 40)
for z, r in ((-3, 5.14), (-.6, 4.76), (1.6, 3.98)):
    cp.turn([(r - .1, -.1), (r + .1, -.1), (r + .1, .1), (r - .1, .1)], (0, 0, z), "iron", 40)
for i in range(14):
    cp.box(-1.1, -9.9 + .32 * i, -4.9, 1.1, -9.58 + .32 * i, .4 - .36 * i, "stone")
put(cp.done("casting pit"), *CAST, 90, z=7.2), TAKEN.append((*CAST, 12.5))
cr_ = Kit()
for q in (1, -1):
    cr_.rod((q * 2.4, 0, -1), (0, 0, 13), .3, "log", 9)
cr_.rod((0, 5, -1), (0, 0, 12.6), .26, "log", 9), cr_.rod((0, 1.5, 7), (0, -11, 14.5), .24, "log", 9), cr_.rod((0, 0, 12.9), (0, -10.8, 14.4), .07, "rope", 6), cr_.rod((0, -10.8, 14.3), (0, -10.8, 6.2), .08, "rope", 6), cr_.turn([(0, -.3), (.4, 0), (.4, .5), (0, .8)], (0, -10.8, 5.6), "iron", 10)
put(cr_.done("crane"), 221.5, 126, -75), TAKEN.append((221.5, 126, 4))
an = Kit()                                                   # an upgrade place: anvil, hearth, trough, and a flag one sees from afar
an.turn([(.45, 0), (.38, .1), (.34, .6), (.4, .72), (0, .72)], (0, 0, 0), "log", 14), an.box(-.16, -.12, .72, .16, .12, .9, "iron"), an.box(-.42, -.16, .9, .34, .16, 1.08, "iron"), an.add([(.34, -.14, .93), (.34, .14, .93), (.34, .14, 1.08), (.34, -.14, 1.08), (.75, 0, 1.06)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "iron")
an.box(-2.6, -.8, -.3, -1.1, .8, .95, "brick"), an.box(-2.4, -.6, .95, -1.3, .6, 1.0, "ember"), an.box(1.5, -.5, 0, 2.4, .9, .6, "stone"), an.box(1.6, -.4, .6, 2.3, .8, .61, "blue")
for x in (-3.0, 3.0):
    an.rod((x, 1.9, -.5), (x, 1.9, 3.6), .1, "red", 8)
an.rod((-3.2, 1.9, 3.5), (3.2, 1.9, 3.5), .09, "dark", 8), an.rod((-2.9, 1.9, 1.2), (2.9, 1.9, 1.2), .05, "dark", 6)
for i in range(7):
    an.rod((-2.1 + .6 * i, 1.8, .1), (-2.1 + .6 * i, 1.86, 2.2), .03, "dark", 6), an.rod((-2.1 + .6 * i, 1.86, 2.2), (-2.1 + .6 * i, 1.87, 2.75), .05, "steel", 4)
an.rod((3.0, 1.9, 3.4), (3.0, 1.9, 8.2), .07, "dark", 6)
v = [(3.0 + 2.6 * i / 10, 1.9 + .22 * math.sin(i * .9) * i / 10, z) for i in range(11) for z in (6.4 + .05 * i, 8.1 - .04 * i)]
an.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(10)], "cloth_y")
ANVIL = an.done("anvil")
SMITHS = [(199, 110, -35), (199, 209, 30), (210, 41, 200)]
for x, y, t in SMITHS:
    put(ANVIL, x, y, t), TAKEN.append((x, y, 4))

# Dyers' Lines: vats, and cloth hung to dry for years
DYES = ("cloth_r", "cloth_i", "cloth_y", "cloth_g", "cloth_p")
for i in range(13):
    x, y = 72 + (i % 7) * 8.4 + random.uniform(-.8, .8) + (4 if i > 6 else 0), 217.5 if i > 6 else 229
    vt = Kit()
    vt.turn([(1.9, -.8), (1.95, .9), (1.6, .95), (1.55, .55), (0, .55)], (0, 0, 0), "stone", 26), vt.turn([(1.56, .7), (0, .7)], (0, 0, 0), DYES[i % 5], 26)
    if seg(x, y, ROADS[9][0]) > 3.5:
        put(vt.done("vat"), x, y), TAKEN.append((x, y, 2))


def cloths(x, y, t, n, seed):
    k, r = Kit(), random.Random(seed)
    for i in range(n + 1):
        k.rod((i * 3.1, 0, -.6), (i * 3.1, 0, 5.2), .1, "log", 7), k.rod((i * 3.1, -1.0, -.5), (i * 3.1, 0, 3.2), .06, "log", 6)
    k.rod((-.3, 0, 5.05), (n * 3.1 + .3, 0, 5.05), .08, "log", 7)
    for i in range(n):
        if r.random() < .12:
            continue
        m, drop, wd, ph = r.choice(DYES + ("cloth_w",)), r.uniform(3.4, 4.5), 2.5, r.uniform(0, 6)
        rip, v, f = r.uniform(-.5, 1.3), [], []
        for a in range(17):
            for b in range(15):
                u, q = a / 16, b / 14
                long = drop * (1 - .22 * max(0, mn.noise(V((u * 5, seed, i)))) - (.35 if abs(u - rip) < .1 else 0))
                v.append((i * 3.1 + .3 + wd * u, .05 + (.10 + .22 * q) * math.sin(u * 8 + ph) + q * q * .5 * math.sin(ph), 5.08 - long * q))
        for a in range(16):
            for b in range(14):
                e = a * 15 + b
                f.append((e, e + 1, e + 16, e + 15))
        k.add(v, f, m)
    put(k.done("line"), x, y, t)
    c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
    for i in range(n + 1):
        TAKEN.append((x + c * i * 3.1, y - s * i * 3.1, 1.6))


for j, (x, y, t, n) in enumerate(((74, 210, 4, 6), (98, 209, -3, 6), (76, 205, 6, 5), (99, 204, 0, 6), (121, 211, 8, 5), (122, 206, 12, 5), (80, 243, 2, 5), (100, 244, -2, 6), (122, 244, 3, 4), (121, 229, 2, 3))):
    cloths(x, y, t, n, j)

# Clay Cuts
jar = Kit()
jar.turn([(0, 0), (.3, 0), (.5, .45), (.48, .8), (.28, 1.05), (.33, 1.15), (.26, 1.15), (.2, 1.0), (0, .9)], (0, 0, 0), "clayjar", 18)
JAR = jar.done("jar")
for _ in range(70):
    a, r = random.uniform(0, 6.3), random.choice((11, 20.5, 31, 39)) + random.uniform(-1.5, 1.5)
    x, y = CLAY[0] + r * math.cos(a), CLAY[1] + r * math.sin(a)
    if all(math.hypot(x - p, y - q) > r_ for p, q, r_ in TAKEN):
        put(JAR, x, y, random.uniform(0, 360), random.uniform(.6, 1.2))
put(KILN, 213, 226, 160, .62), TAKEN.append((213, 226, 3))
for x, y, t in ((190, 190, 50), (222, 200, 100), (202, 196, 10), (166, 200, 30), (203, 138, 60), (222, 146, 60), (150, 92, 20), (74, 220, 80)):
    put(CART, x, y, t), TAKEN.append((x, y, 3))

# Headspring: the stair of the hill, and the gate the bell was meant for
T0, T1 = (190, 53), (207.5, 42.2)
n = 64
st = Kit()
hz = [height(T0[0] + (T1[0] - T0[0]) * i / n, T0[1] + (T1[1] - T0[1]) * i / n) for i in range(n + 1)]
ln = math.dist(T0, T1) / n
for i in range(n):
    if i % 13 != 7:
        st.box(ln * i, -2.6, -1.6 + hz[i] - hz[0], ln * (i + 1) + .05, 2.6, hz[i] - hz[0] + .22, "stone")
    if i % 8 == 0:
        for q in (-3.0, 3.0):
            st.box(ln * i - .3, q - .3, -1.5 + hz[i] - hz[0], ln * i + .3, q + .3, 1.3 + hz[i] - hz[0], "stone")
put(st.done("stair"), *T0, math.degrees(math.atan2(T0[1] - T1[1], T1[0] - T0[0])), z=hz[0]), TAKEN.extend([(T0[0] + (T1[0] - T0[0]) * i / 5, T0[1] + (T1[1] - T0[1]) * i / 5, 4) for i in range(6)])
gt = Kit()                                                   # the empty gate
for q in (1, -1):
    gt.box(q * 6 - .6, -.6, -1, q * 6 + .6, .6, 15, "red"), gt.box(q * 6 - .95, -.95, -1, q * 6 + .95, .95, 1.2, "stone")
    gt.box(q * 6 - .7, -.7, 12.2, q * 6 + .7, .7, 12.5, "gold")
gt.box(-7.6, -.5, 13.0, 7.6, .5, 13.9, "red"), gt.box(-5.4, -.3, 10.8, 5.4, .3, 11.4, "red"), gt.box(-7.7, -.55, 13.3, 7.7, .55, 13.5, "gold")
gt.gable(15.5, 2.6, 15.0, 1.3, "slate", .8), gt.rod((0, 0, 13), (.1, 0, 8.6), .22, "rope", 9), gt.rod((.1, 0, 8.7), (.3, .2, 8.0), .3, "rope", 9)
put(gt.done("gate"), 205.5, 33, 55), TAKEN.extend([(205.5, 33, 7)])
po = Kit()
po.turn([(4.2, -1.5), (4.2, .5), (3.6, .55), (3.5, -.1), (0, -.1)], (0, 0, 0), "stone", 36), po.turn([(3.6, .25), (0, .25)], (0, 0, 0), "blue", 36)
put(po.done("spring"), 222, 42), TAKEN.append((222, 42, 5))

# what the war left about: barricades, arrows, carts on their sides, banners, siege stones
ba = Kit()
for i in range(6):
    q = -1 if i % 2 else 1
    ba.rod((i * .55 - 1.4, -q * .75, -.25), (i * .55 - 1.4 + random.uniform(-.1, .1), q * .85, 1.5), .075, "log", 7), ba.turn([(.075, 0), (0, .3)], (i * .55 - 1.4, q * .85, 1.45), "log", 6)
ba.rod((-1.9, 0, .6), (1.9, 0, .68), .1, "log", 7)
BARRI = ba.done("barricade")
bn = Kit()
bn.rod((0, 0, -.5), (.25, 0, 5.4), .055, "dark", 6), bn.rod((-.1, 0, 5.1), (1.5, 0, 5.15), .035, "dark", 6)
v = [(.25 + 1.2 * a / 8, .12 * math.sin(a + b * .6) * b / 9, 5.1 - 2.9 * b / 9 * (1 - .4 * abs(math.sin(a * 1.7)) * (b > 6))) for a in range(9) for b in range(10)]
bn.add(v, [(a * 10 + b, a * 10 + b + 1, a * 10 + b + 11, a * 10 + b + 10) for a in range(8) for b in range(9)], "cloth_r")
BANNER = bn.done("banner")
aw = Kit()
for i in range(7):
    x, y = random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2)
    d = V((random.uniform(-.5, .1), random.uniform(-.2, .4), 1)).normalized()
    p = V((x, y, -.08))
    aw.rod(p, p + d * .8, .012, "wood", 5)
    for q in (V((1, 0, 0)), V((0, 1, 0))):
        aw.add([p + d * .6 + q * .04, p + d * .8 + q * .05, p + d * .8 - q * .05, p + d * .6 - q * .04], [(0, 1, 2, 3)], "cloth_w")
ARROWS = aw.done("arrows")
deb = []
for i in range(3):
    k = Ruin(90 + i, 4, 4, 1)
    k.fire = [(0, 0, .2, 1.2)]
    k.heap(0, 0, -.02, 1.5, 60)
    for _ in range(5):
        a = k.rnd.uniform(0, 6.3)
        k.rod((k.rnd.uniform(-1, 1), k.rnd.uniform(-1, 1), .05), (1.9 * math.cos(a), 1.9 * math.sin(a), k.rnd.uniform(.1, .9)), .07, "dark", 6)
    k.roof, k.floor, k.breach = [], (0, 0, .5), []
    deb.append(Ruin.done(k, "debris"))
for a, off, t in ((47, 1.2, 20), (63, -1.6, -30), (84, 1.4, 10), (97, -1.3, 60), (112, 1.5, 0), (130, -1.0, 35)):
    x, y = pol(a, SR + off)
    put(BARRI, x, y, a + 90 + t, z=STREET), TAKEN.append((x, y, 1))
for _ in range(95):                                          # mostly by the houses' walls
    k_, o, x, y, t = random.choice(BUILT)
    a, r = random.uniform(0, 6.3), random.uniform(6.6, 9)
    px, py = x + r * math.cos(a), y + r * math.sin(a)
    if stream(px, py)[0] > 8 and math.dist((px, py), (CX, CY)) > 36 and all(math.hypot(px - p, py - q) > 5.4 for _, _, p, q, _ in BUILT):
        what = random.choice((deb[0], deb[1], deb[2], ARROWS, ARROWS, BANNER))
        put(what, px, py, random.uniform(0, 360), random.uniform(.8, 1.15))
for x, y, t in ((*pol(74, SR + 1.9), 30), (*pol(121, SR - 1.8), 100), (170, 98, 30)):        # carts overturned
    o = put(CART, x, y, t, z=height(x, y) + 1.25)
    o.rotation_euler = (0, math.radians(97), math.radians(t))
    TAKEN.append((x, y, 2.5))
DR = [(114, 213.8), (214, 159)]
TAKEN.append((95, 199, 3))                                   # (kept clear, so that the trees of every picture agree)
for x, y in DR:
    put(DROP, x, y)
TAKEN.append((214, 159, 3))
for _ in range(70):
    k_, o, x, y, t = random.choice(BUILT[:13] + BUILT[14:])
    q = o.matrix_world if False else Matrix.Rotation(math.radians(t), 4, "Z") @ V((random.choice((-1, 1)) * random.uniform(2.6, 4.6), -KIND[k_][1] / 2 - random.uniform(.6, 1.1), 0))
    px, py = x + q.x, y - q.y
    if MARSH(*where(px, py)) < .1:
        stand(GOODS[random.choice(("crate", "barrel", "barrel"))], W(px, py, height(px, py)), random.uniform(0, 90), 1)

for a, off, t, e in ((99, 3.9, 0, .8), (104.5, -3.6, 70, .9), (109, 3.0, 140, .75), (115, -2.6, 30, .8), (92, -3.2, 200, .8)):
    put(deb[int(a) % 3], *pol(a, SR + off), t, e, z=STREET + .05)
for i, (x, y) in enumerate(((194, 125), (197, 133), (192, 117), (205, 138), (201, 104), (185, 106), (226, 134), (186, 112), (200, 129.5))):
    put(deb[i % 3] if i % 2 == 0 else (ARROWS, BARRI, BANNER, BARRI)[i // 2 % 4], x, y, i * 67, .9), TAKEN.append((x, y, 1.5))
# lanterns on ropes over the street: a bold man can cross by them from roof to roof
la = Kit()
la.turn([(0, 0), (.12, .01), (.22, .14), (.24, .28), (.22, .42), (.12, .55), (0, .56)], (0, 0, 0), "lantern", 16), la.rod((0, 0, .55), (0, 0, .8), .015, "dark", 5)
LAN = la.done("hang")
for a0, a1 in ((36, 39), (58, 60), (78, 77.5), (100, 96), (126, 124)):
    p, q = W(*pol(a0, SR - 5.0), STREET + 6.6), W(*pol(a1, SR + 5.0), STREET + 6.6)
    sag = lambda t: p.lerp(q, t) + V((0, 0, -.8 * math.sin(math.pi * t)))
    tube([sag(i / 16) for i in range(17)], .045, "rope")
    for t in random.sample((.2, .4, .6, .8), 2):
        o = bpy.data.objects.new("hang", LAN)
        col.objects.link(o)
        o.location = sag(t) - V((0, 0, .8))
hook = Kit()
hook.rod((0, .2, 6.95), (0, -1.75, 7.1), .07, "log"), hook.turn([(.05, -.1), (.12, 0), (.05, .1)], (0, -1.5, 7.02), "rope", 10)
HOOK, ROPED = hook.done("hook"), []
for i in (1, 6, 9, 14, 19, 21, 28, 30, 34, 35, 36):              # where one may climb
    k_, o, x, y, t = BUILT[i]
    if KIND[k_][2] == 2:
        M_ = o.matrix_basis if False else Matrix.Translation(o.location) @ Matrix.Rotation(math.radians(t), 4, "Z")
        for d_, e in ((HOOK, 0), (ROPE, -1.5)):
            r = bpy.data.objects.new("rope", d_)
            col.objects.link(r)
            r.matrix_world = M_ @ Matrix.Translation((-KIND[k_][0] * .34, -KIND[k_][1] / 2 + e, -.1 if e else 0))
        ROPED.append((x, y))

# ------------------------------------------------------------------ what grows
exec(part(war_src, "TREES = {}", "free = lambda"))
for n in ("bush", "bush_flowers"):
    got = city(n)
    TREES[n + "1"] = [(o.data, o.matrix_world.copy()) for o in got if o.type == "MESH"]
    for o in got:
        bpy.data.objects.remove(o)


def free(x, y, g=0.0):
    a, r = where(x, y)
    return stream(x, y)[0] > 8 and r > 36 and MARSH(a, r) < .12 and not inside(x, y, YARD, 1) and math.dist((x, y), CLAY) > 42 and min(seg(x, y, p) - q for p, q in ROADS) > 1.5 + g and all(math.hypot(x - p, y - q) > r_ + 1 + g for p, q, r_ in TAKEN)


n = tries = 0
while n < 620 and tries < 26000:
    tries += 1
    x, y = random.uniform(1, 249), random.uniform(1, 249)
    wood = (x < 62 and y < 62) or x < 20 or (x > 238 and y > 60)
    if not free(x, y) or math.dist((x, y), HILL) < 24 or seg(x, y, [(212, 50), (175, 75)]) < 15 or seg(x, y, [(175, 73), (120, 112)]) < 6 or math.dist((x, y), pol(18, 42)) < 12 or (not wood and mn.noise(V((x * .035, y * .035, 50))) < .02):
        continue
    hill_ = math.dist((x, y), HILL) < 50
    tree(random.choice(("tree_blossom", "tree_blossom2")) if (hill_ and random.random() < .6) or random.random() < .03 else random.choice(("tree_green", "tree_green2")), x, y, random.uniform(1.5, 2.1) if wood else random.uniform(.9, 1.45))
    TAKEN.append((x, y, .9 if wood else 1.9))
    n += 1
n = 0
while n < 420:
    x, y = random.uniform(0, 250), random.uniform(0, 250)
    if free(x, y):
        tree(random.choice(("bush", "bush", "bush_flowers")), x, y, random.uniform(.8, 1.6))
        n += 1
for _ in range(330):
    a = random.uniform(45, 440)
    x, y = pol(a, arm(a) + random.choice((-1, 1)) * random.uniform(5.6, 8.6))
    if min(seg(x, y, p) - q for p, q in ROADS) > .8:
        put(random.choice(ROCKS), x, y, random.uniform(0, 360), random.uniform(.25, .95))
for _ in range(60):
    x, y = pol(random.uniform(0, 360), random.uniform(15.5, 19))
    if math.dist((x, y), pol(18, 17)) > 3.5:
        put(random.choice(ROCKS), x, y, random.uniform(0, 360), random.uniform(.3, 1.1))
n = 0
while n < 9000:                                              # the woods beyond
    a, r = random.uniform(0, 6.3), 150 + 900 * random.random() ** 1.3
    x, y = 125 + r * math.cos(a), 125 + r * math.sin(a)
    if inside(x, y, (-3, -3, 253, 253)) or mn.noise(V((x * .012, y * .012, 77))) < -.18:
        continue
    tree("tree_green" if random.random() < .55 else "tree_green2", x, y, random.uniform(1.3, 2.3), "2")
    n += 1
print("WHO trees stand", flush=True)

# pillars of stone about the land
rp_ = random.Random(8)
n = 0
while n < 34:
    a, r = rp_.uniform(0, 360), rp_.uniform(290, 1000)
    x, y = 125 + r * math.cos(math.radians(a)), 125 + r * math.sin(math.radians(a))
    if y > 250 and abs(x - 125) < 330 and r < 640:           # not before the eye of the whole map
        continue
    rad, hh = rp_.uniform(20, 46) * (.7 + r / 1300), rp_.uniform(60, 150) * (.6 + r / 900)
    v, f, N_, M_ = [], [], 36, 22
    z0 = height(x, y) - 20
    for j in range(M_ + 1):
        k = j / M_
        q = rad * (1.55 - .55 * ease(k * 2.0) - .30 * k) * (1 - max(0, (k - .68) / .32) ** 2.2) ** .5 if k < 1 else 0
        for i in range(N_):
            c, s_ = math.cos(math.tau * i / N_), math.sin(math.tau * i / N_)
            e = 1 + .75 * mn.noise(V((c * 1.1 + n * 9, s_ * 1.1, k * 1.3))) - .5 * abs(mn.noise(V((c * 2.6 + n * 9, s_ * 2.6, k * .8)))) + .22 * mn.noise(V((c * 5 + n * 9, s_ * 5, k * 6)))
            v.append(W(x + c * q * e, y + s_ * q * e, z0 + (hh + 20) * k))
    for j in range(M_):
        for i in range(N_):
            f.append((j * N_ + i, j * N_ + (i + 1) % N_, (j + 1) * N_ + (i + 1) % N_, (j + 1) * N_ + i))
    mesh("pillar", v, f, "rockfar", True)
    for _ in range(26):
        b_, e = rp_.uniform(0, 6.3), rad * .42 * rp_.random() ** .5
        M0 = Matrix.Translation(W(x + e * math.cos(b_), y + e * math.sin(b_), z0 + (hh + 20) * (.97 - .5 * (e / rad) ** 2) - 2.0)) @ Matrix.Scale(rp_.uniform(1.6, 2.6), 4)
        for d, m in TREES["tree_green2"]:
            o = bpy.data.objects.new("t", d)
            col.objects.link(o)
            o.matrix_world = M0 @ m
    n += 1

# reeds, and boats gone down among them
RD = []
for s_ in range(3):
    k, r = Kit(), random.Random(s_)
    for i in range(30):
        a, q = r.uniform(0, 6.3), .62 * math.sqrt(r.random())
        p, hh, b_ = V((q * math.cos(a), q * math.sin(a), -.5)), r.uniform(1.7, 2.9), r.uniform(0, 6.3)
        d, w_ = V((math.cos(b_), math.sin(b_), 0)) * hh * r.uniform(.05, .28), V((-math.sin(b_), math.cos(b_), 0)) * .022
        pts = [p + d * u * u + V((0, 0, hh * u)) for u in (0, .4, .75, 1)]
        for u, (e, g) in enumerate(zip(pts, pts[1:])):
            k.add([e - w_ * (1 - u * .25), e + w_ * (1 - u * .25), g + w_ * (.7 - u * .34), g - w_ * (.7 - u * .34)], [(0, 1, 2, 3)], "reed" if i % 3 else "reed2")
        if i % 7 == 0:
            k.rod(pts[2], pts[2] + V((d.x * .1, d.y * .1, .30)), .022, "cattail", 6)
    RD.append(k.done("reed"))
HIDE = pol(222, 51.5)
n = 0
while n < 5200:
    a, r = random.uniform(182, 264), random.uniform(33, 66)
    x, y = pol(a, r)
    if MARSH(a, r) < .25 or mn.noise(V((x * .11, y * .11, 40))) < -.06 or min(seg(x, y, [p[:2] for p in WALK]), seg(x, y, [WALK[1][:2], pol(204, 36)])) < 1.5 or any(math.hypot(x - p, y - q) < 5.6 for _, _, p, q, _ in BUILT) or math.dist((x, y), HIDE) < 1.5 or min(seg(x, y, p) - q for p, q in ROADS) < .6:
        continue
    put(random.choice(RD), x, y, random.uniform(0, 360), random.uniform(.75, 1.1), z=max(height(x, y), -1.5))
    n += 1
for i in range(46):                                          # thick about the one who hides, open only behind him
    a = math.atan2(-(pol(230, 44.2)[1] - HIDE[1]), pol(230, 44.2)[0] - HIDE[0]) + random.uniform(-2.0, 2.0)
    x, y = HIDE[0] + random.uniform(1.15, 3.2) * math.cos(a), HIDE[1] - random.uniform(1.15, 3.2) * math.sin(a)
    if seg(x, y, [p[:2] for p in WALK]) > 1.3:
        put(random.choice(RD), x, y, random.uniform(0, 360), random.uniform(.6, .85), z=max(height(x, y), -1.5))
bt = Kit()
N_ = 14
v = []
for i in range(N_ + 1):
    u = i / N_ * 2 - 1
    wd, lo, hi = .95 * (1 - abs(u) ** 2.4) + .03, .45 * abs(u) ** 3, .62 + .4 * abs(u) ** 2.5
    v += [(u * 2.9, -wd, hi), (u * 2.9, -wd * .7, lo + .1), (u * 2.9, 0, lo), (u * 2.9, wd * .7, lo + .1), (u * 2.9, wd, hi)]
f = [(i * 5 + j, i * 5 + j + 5, i * 5 + j + 6, i * 5 + j + 1) for i in range(N_) for j in range(4) if not (i in (9, 10) and j == 3)]
bt.add(v, f, "boards"), bt.add([(x, y * .93, z + .05) for x, y, z in v], [q[::-1] for q in f], "dark")
for y in (0, 4):
    for i in range(N_):
        bt.rod(v[i * 5 + y], v[i * 5 + 5 + y], .05, "dark", 6)
for x in (-1.2, .9):
    bt.box(x - .15, -.85, .42, x + .15, .85, .48, "wood")
BOAT = bt.done("boat")
for x, y, t, tip in ((*pol(219.5, 50.2), 62, 16), (*pol(236, 40), 10, 24), (*pol(210, 42), 120, -12), (*pol(248, 41), -30, 20)):
    o = put(BOAT, x, y, t, 1.1, z=-1.15)
    o.rotation_euler = (math.radians(tip), math.radians(6), math.radians(t))

# ------------------------------------------------------------------ people
exec(part(war_src, "CROWD = {}", "# loot: a helmet"))

# ------------------------------------------------------------------ loot, at its true size beside a man
lt = Kit()
lt.turn([(.135, 0), (.15, .03), (.15, .10), (.125, .18), (.07, .235), (0, .25)], (0, 0, 0), "steel", 24), lt.turn([(.152, .0), (.172, -.005), (.172, .025), (.152, .035)], (0, 0, 0), "gold", 24), lt.turn([(.03, .235), (.02, .28), (.035, .30), (0, .34)], (0, 0, 0), "gold", 10)
for i in range(5):
    a = math.radians(40 + 25 * i)
    lt.add([(.15 * math.cos(a + q), .15 * math.sin(a + q), z) for q in (-.2, .2) for z in (.02, -.10)], [(0, 1, 3, 2)], "leather")
HELM = lt.done("helmet")
lt = Kit()
lt.add([(0, -.025, .02), (.70, -.02, .02), (.80, 0, .02), (.70, .02, .02), (0, .025, .02), (.4, 0, .034)], [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)], "steel"), lt.box(-.02, -.075, .005, .012, .075, .04, "gold"), lt.rod((-.17, 0, .022), (-.02, 0, .022), .015, "red", 8), lt.turn([(0, -.02), (.026, 0), (0, .03)], (-.19, 0, .022), "gold", 8)
SWORD = lt.done("sword")
lt = Kit()
pts = [(.75 * math.sin(a), .34 * math.cos(a) - .08 + .10 * abs(math.sin(a)) ** 6, .02) for a in [math.radians(-86 + 172 * i / 24) for i in range(25)]]
for a, b in zip(pts, pts[1:]):
    lt.rod(a, b, .014, "wood", 6)
lt.rod(pts[0], pts[-1], .003, "cord", 4), lt.rod((-.07, .262, .02), (.07, .262, .02), .019, "red", 8)
BOW = lt.done("bow")
lt = Kit()
lt.rod((0, 0, .06), (.55, 0, .06), .055, "leather", 12)
for i in range(7):
    y, z = .035 * math.cos(i * .9), .06 + .03 * math.sin(i * .9)
    lt.rod((.5, y, z), (.74, y * 1.3, z), .006, "wood", 5), lt.box(.66, y * 1.3 - .012, z - .002, .74, y * 1.3 + .012, z + .002, "cloth_r")
QUIVER = lt.done("quiver")
lt = Kit()
lt.turn([(0, 0), (.045, .005), (.06, .05), (.045, .095), (.018, .12), (.018, .15), (.026, .155), (0, .158)], (0, 0, 0), "potion", 16), lt.turn([(.02, .15), (.02, .175), (0, .178)], (0, 0, 0), "cord", 10)
FLASK = lt.done("flask")
lt = Kit()                                                   # a breastplate lying on its back
for m, s_, lo in (("steel", 1, 0), ("gold", 1.03, .0)):
    v, f = [], []
    for i in range(13):
        for j in range(15):
            u, a = i / 12, math.pi * j / 14
            wd = .21 * (1 - .22 * math.sin(math.pi * u) ** 2) * (1 - .25 * max(0, u - .8) / .2)
            v.append((-.24 + .48 * u, wd * math.cos(a) * s_, .15 * math.sin(a) ** .8 * s_ * (1 - .1 * u) + .01))
    for i in range(12):
        for j in range(14):
            k = i * 15 + j
            if m == "steel" or i in (0, 11) or j in (0, 13):
                f.append((k, k + 1, k + 16, k + 15))
    lt.add(v, f, m)
PLATE = lt.done("plate")
lt = Kit()
for q in (-.07, .07):
    lt.box(q - .045, -.13, 0, q + .045, .14, .07, "leather"), lt.turn([(.052, .05), (.05, .2), (.062, .28), (.05, .28)], (q, -.07, 0), "leather", 12), lt.turn([(.064, .24), (.064, .27)], (q, -.07, 0), "gold", 12)
BOOTS = lt.done("boots")
lt = Kit()
lt.rod((-.82, 0, .03), (.82, 0, .03), .02, "dark", 10)
for q in (-.82, .6):
    lt.rod((q, 0, .03), (q + .22, 0, .03), .027, "gold", 12)
POLE = lt.done("pole")
lt = Kit()
lt.turn([(.16, 0), (.2, .05), (.15, .16), (.06, .19), (.05, .21), (.08, .25), (0, .24)], (0, 0, 0), "canvas", 14), lt.turn([(.065, .18), (.065, .21)], (0, 0, 0), "red", 12)
POUCH = lt.done("pouch")

# one house, gone through by the war, seen from within
k0 = Ruin(ord("a") * 7 + 1, 10, 8, 2)
k_, home_, hx, hy, ht = next(b for b in BUILT if b[0] == "a" and b[1].data == H["a1"])
MI = Matrix.Translation(home_.location) @ Matrix.Rotation(math.radians(ht), 4, "Z")
HOLE = k0.floor


def within(d, x, y, turn=0, z=.25, size=1.0, tip=(0, 0)):
    o = bpy.data.objects.new("in", d)
    col.objects.link(o)
    o.matrix_world = MI @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tip[0]), 4, "X") @ Matrix.Rotation(math.radians(tip[1]), 4, "Y") @ Matrix.Scale(size, 4)
    return o


fu = Kit()
fu.box(-.9, -.45, .68, .9, .45, .76, "wood")
for x, y, h in ((-.8, -.36, 0), (-.8, .36, 0), (.8, .36, .36)):
    fu.box(x - .05, y - .05, h, x + .05, y + .05, .68, "dark")
TABLE = fu.done("table")
fu = Kit()
for z in (0, .7, 2.0):
    fu.box(-.8, -.2, z, .8, .2, z + .05, "wood")
for x in (-.8, .78):
    fu.box(x, -.2, 0, x + .04, .2, 2.05, "dark")
SHELF = fu.done("shelf")
fu = Kit()
for x in (-.19, .19):
    for y in (-.19, .19):
        fu.box(x - .025, y - .025, 0, x + .025, y + .025, .46, "dark")
fu.box(-.22, -.22, .46, .22, .22, .5, "wood")
STOOL = fu.done("stool")
war = Ruin(501, 10, 8, 2)                                    # beams down, planks over a window, shards, ash
war.fire = [(-1.5, .9, .4, 2.6), (3, -2, 1, 2.0), (HOLE[0], HOLE[1], 1, 2.2)]
for a, b, r in (((HOLE[0] - 2.2, HOLE[1] - .9, .35), (HOLE[0] + 1.3, HOLE[1] + .8, 3.55), .11), ((HOLE[0] + 1.6, HOLE[1] - 1.5, .33), (HOLE[0] - .6, HOLE[1] + 1.0, 2.2), .09), ((HOLE[0] - .5, HOLE[1] + .9, .36), (HOLE[0] + 2.1, HOLE[1] + 1.1, .5), .1)):
    war.rod(a, b, r, "dark", 6)
for z, e in ((1.35, .12), (1.85, -.1), (2.3, .05)):
    war.add([(-4.0 + 2.0 * i, -3.84 + o, z + (e if i else -e) + h) for i in (0, 1) for o in (0, .05) for h in (0, .22)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "wood")
for _ in range(150):                                         # crumbs and shards everywhere
    x, y = war.rnd.uniform(-3.3, 4.8), war.rnd.uniform(-3.8, 1.2)
    e = war.rnd.uniform(.015, .05)
    chunk(war, (x, y, .25 + e * .4), (e * 1.5, e, e * .5), war.rnd, war.rnd.choice(("brick", "plaster", "plaster", "clayjar", "dark")))
for _ in range(26):
    x, y, a = war.rnd.uniform(-3.2, 4.6), war.rnd.uniform(-3.6, 1.1), war.rnd.uniform(0, 3.1)
    l_ = war.rnd.uniform(.25, .8)
    war.rod((x, y, .28), (x + l_ * math.cos(a), y + l_ * math.sin(a), .28 + war.rnd.uniform(0, .05)), .022, "dark", 4)
for _ in range(60):
    x, y, a = war.rnd.choice((-3.25, 3.25, -4.2)) + war.rnd.uniform(-1, 1), war.rnd.uniform(-3.8, -2.3), war.rnd.uniform(0, 6.3)
    war.add([(x + e * math.cos(a + q), y + e * math.sin(a + q), .262) for q, e in ((0, .11), (1.9, .05), (3.6, .07))], [(0, 1, 2)], "glass")
war.heap(4.3, -3.2, .24, .8, 50), war.heap(-2.6, .9, .24, .7, 30, ("plaster", "brick", "dark"))
for x, z, a in ((1.3, 1.9, .2), (.9, 1.5, -.15), (-.9, 2.4, .1), (-.5, 1.3, .25)):                    # arrows in the back wall
    p, d = V((x, 1.27, z)), V((a, -1, .18)).normalized()
    war.rod(p, p + d * .72, .010, "wood", 5)
    for q in (V((1, 0, 0)), V((0, 0, 1))):
        war.add([p + d * .55 + q * .035, p + d * .72 + q * .045, p + d * .72 - q * .045, p + d * .55 - q * .035], [(0, 1, 2, 3)], "cloth_r")
war.roof, war.floor, war.breach = [], (0, 9, .01), []
d_ = Ruin.done(war, "wreck")
within(d_, 0, 0, 0, 0)
within(TABLE, -1.6, .35, 24, .72, tip=(78, 0)), within(SHELF, -.25, 1.0, 3, .25), within(STOOL, 1.0, -2.9, 30, .47, tip=(90, 0)), within(STOOL, -.9, -1.9, 70, .25)
within(JAR, .3, .85, 0, .25, .55), within(JAR, -2.6, -2.6, 40, .45, .5, tip=(80, 0))
for d_, x, y, t, e in ((SWORD, 2.0, -2.0, 205, (0, 0)), (HELM, 2.75, -2.45, 200, (0, 0)), (BOW, 1.0, -1.45, 25, (0, 0)), (QUIVER, 1.5, -.75, -20, (0, 0)), (FLASK, 2.35, -1.45, 0, (0, 0)), (FLASK, 2.52, -1.32, 0, (0, 0)), (PLATE, 3.2, -1.55, 70, (0, 0)), (BOOTS, 3.55, -2.2, 160, (0, 0)), (POUCH, .2, -2.6, 0, (0, 0)), (POLE, -.3, -.55, 10, (0, 0))):
    within(d_, x + .1, y - .55, t, .256, 1.12, e)
lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA"))
col.objects.link(lamp)
lamp.matrix_world = MI @ Matrix.Translation((3.9, .6, 3.3)) @ Matrix.Rotation(math.radians(-35), 4, "X") @ Matrix.Rotation(math.radians(25), 4, "Y")
lamp.data.energy, lamp.data.color, lamp.data.size = 230, (.86, .91, 1), 2.0
# loot out of doors, by the hero's feet in the street
for d_, a, off, t in ((SWORD, 99.5, .9, 30), (FLASK, 99.2, 1.5, 0), (HELM, 101.0, 1.9, 60), (POUCH, 102.5, -.6, 0)):
    put(d_, *pol(a, SR + off), t, 1.12, z=STREET + .08)

# what is left of a beaten fighter: his own coffer, tied with his sash, his weapon stood in the ground by it
ob = Kit()
ob.box(-.42, -.27, .04, .42, .27, .40, "wood")
for x in (-.42, .42):
    for y in (-.27, .27):
        ob.box(x - .035, y - .035, 0, x + .035, y + .035, .44, "iron")
v = [(x, .30 * math.cos(a), .40 + .15 * math.sin(a)) for x in (-.45, .45) for a in [math.pi * i / 8 for i in range(9)]]
ob.add(v, [(j, j + 1, j + 10, j + 9) for j in range(8)] + [tuple(range(9))[::-1], tuple(range(9, 18))], "dark")
ob.turn([(.305, -.055), (.325, 0), (.305, .055)], (0, 0, 0), "cloth_y", 4)
ob.v[-12:] = [(q[2] * 1.0, q[0] * .98, .30 + q[1] * .86) for q in ob.v[-12:]]
ob.box(-.06, -.30, .36, .06, -.275, .24, "cloth_y"), ob.rod((.62, .1, -.1), (.55, .05, 1.05), .018, "steel", 6), ob.rod((.535, .04, 1.3), (.55, .05, 1.05), .02, "red", 6), ob.box(.47, .02, 1.02, .63, .08, 1.06, "gold")
COFFER = ob.done("coffer")
FELL = (pol(104, SR - 1.7), (216.2, 161.2))
put(COFFER, *FELL[0], 200, 1.15, z=STREET + .07), put(COFFER, *FELL[1], 30, 1.15)
# a drop sends up red smoke from the censers on its corners: seen from the whole land
def smoke(x, y, hi=26, lean=5.5, wide=4.2, color=(.85, .03, .025, 1), thick=3.0):
    v, f, N_ = [], [], 20
    z0, c0 = height(x, y) + 1.1, W(x, y)
    for j in range(17):
        u = j / 16
        for i in range(N_):
            a, q = math.tau * i / N_, 1.1 * (.6 + wide * u ** .8)
            v.append((c0.x + lean * u ** 1.6 + q * math.cos(a), c0.y + q * math.sin(a), z0 + hi * u))
    for j in range(16):
        for i in range(N_):
            f.append((j * N_ + i, j * N_ + (i + 1) % N_, (j + 1) * N_ + (i + 1) % N_, (j + 1) * N_ + i))
    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.remove(t.nodes["Principled BSDF"])

    def M(op, a, b=0.0, c=None):
        k = t.nodes.new("ShaderNodeMath")
        k.operation = op
        for q, e in zip(k.inputs, (a, b, c)):
            if e is not None:
                if hasattr(e, "node"):
                    t.links.new(e, q)
                else:
                    q.default_value = e
        return k.outputs[0]
    co, sp, no = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "TexNoise"))
    t.links.new(co.outputs["Object"], sp.inputs[0]), t.links.new(co.outputs["Object"], no.inputs[0])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.6 / wide, 6, .5
    u = M("MAXIMUM", M("DIVIDE", M("SUBTRACT", sp.outputs[2], z0), hi), .001)
    dx = M("SUBTRACT", M("SUBTRACT", sp.outputs[0], c0.x), M("MULTIPLY", M("POWER", u, 1.6), lean))
    dy = M("SUBTRACT", sp.outputs[1], c0.y)
    q = M("DIVIDE", M("SQRT", M("ADD", M("MULTIPLY", dx, dx), M("MULTIPLY", dy, dy))), M("ADD", M("MULTIPLY", M("POWER", u, .8), wide), .6))
    puff = M("SUBTRACT", M("ADD", M("MULTIPLY", M("SUBTRACT", no.outputs[0], .5), 3.2), .62), q)       # billows: its edge is the noise's
    den = M("MULTIPLY", M("MULTIPLY", M("MAXIMUM", M("MINIMUM", M("MULTIPLY", puff, 2.5), 1.0), 0.0), M("MAXIMUM", M("SUBTRACT", 1.0, M("POWER", u, 1.3)), 0.0)), thick)
    vol = t.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = color
    t.links.new(den, vol.inputs["Density"]), t.links.new(vol.outputs[0], t.nodes["Material Output"].inputs["Volume"])
    return mesh("smoke", v, f + [tuple(range(N_))[::-1], tuple(range(16 * N_, 17 * N_))], m)


for x, y in ((234, 96), (150, 60), (41, 88), (158, 228)):     # fires still burning somewhere
    smoke(x, y, 48, 20, 7, (.09, .085, .08, 1), .32)
for x, y in DR:
    smoke(x, y)
for d_, x, y, t in ((PLATE, 213.2, 161.0, 40), (HELM, 214.3, 161.5, 10), (POLE, 212.4, 160.0, 70), (FLASK, 215.1, 160.6, 0), (FLASK, 215.3, 160.75, 0)):
    put(d_, x, y, t, 1.12, z=height(x, y) + .03)

# ------------------------------------------------------------------ sky, sun, camera
exec(part(ship_src, "# sky and sun\n", "me = stand(HERO"))
sun.data.color, sun.data.energy = (1, .87, .70), 4.6
sc.render.use_persistent_data = True
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 8
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
exec(part(war_src, "def behind(", "def rope_at"))


def lawn(x, y, r, count):
    for _ in range(count):
        a, q = random.uniform(0, 6.3), r * math.sqrt(random.random())
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        ix, iy = round(px), round(py)
        if not (0 <= ix <= 250 and 0 <= iy <= 250) or any(math.hypot(px - u, py - v) < w_ * .66 for u, v, w_ in TAKEN if w_ > 2.6):
            continue
        k = (iy + len(line)) * n_ + ix + len(line)
        if earth[k] > .42 or clay[k] > .4 or char[k] > .45 or stream(px, py)[0] < 6.8 or math.dist((px, py), (CX, CY)) < 35:
            continue
        put(TUFT, px, py, random.uniform(0, 360), random.uniform(.7, 1.35))


NAMES = {"The Fallen Bell": (CX, CY, 21), "Hollowring Town": (*pol(82, SR), 16), "Headspring": (214, 30, 50), "Founders' Yard": (212, 122, 25), "Clay Cuts": (202, 205, 16), "Dyers' Lines": (104, 222, 18), "The Reeds": (*pol(226, 50), 7), "The Ropewalk": (46, 110, 20), "Stillwood": (28, 30, 30)}
MARKS = {"smith": [(x, y, height(x, y)) for x, y, _ in SMITHS], "rope": [(x, y, height(x, y) + 9) for x, y in ROPED] + [(46, 96, 17), (FX, FY, 15)], "hide": [(*HIDE, 1), (24, 48, 16), (96, 207, 13), (CLAY[0] + 12, CLAY[1] + 8, 4), (CX - 12, CY + 6, 3)], "drop": [(x, y, 12) for x, y in DR]}
SUN = {"over": (.62, .45, -.64), "bell": (-.62, .22, -.55), "street": (.35, .62, -.60), "inside": None, "height": (.55, -.40, -.52), "hide": (.72, -.18, -.52), "yard": (-.5, .55, -.55), "cloth": (.5, .6, -.5), "drop": (-.6, .45, -.55), "jump": (.3, .6, -.62)}
FAR = [(k, k.inputs[1].default_value) for m in bpy.data.materials if m.use_nodes for k in m.node_tree.nodes if k.type == "MATH" and k.operation == "DIVIDE" and k.inputs[1].default_value > 1000]
print("WHO hole", HOLE, k0.roof[0], k0.breach, flush=True)
for v_ in views:
    lamp.hide_render = v_ != "inside"
    sc.view_settings.exposure = {"inside": .7, "street": .65, "over": .25}.get(v_, .1)
    for k, far in FAR:
        k.inputs[1].default_value = far * (3.2 if v_ == "over" else 1)
    if SUN[v_]:
        sun.rotation_euler = V(SUN[v_]).to_track_quat("-Z", "Y").to_euler()
    if v_ == "over":
        look((0, -268, 318), (0, -6, 0), 27.5)
        bpy.context.view_layer.update()
        on = lambda p: (lambda s: (s.x, 1 - s.y))(world_to_camera_view(sc, cam, W(*p)))
        json.dump({"names": {n: on(p) for n, p in NAMES.items()}, "marks": {n: [on(p) for p in q] for n, q in MARKS.items()}}, open(P + "shots/wm2_names.json", "w"))
    elif v_ == "bell":
        me = pol(18, 36.5)
        lawn(*pol(18, 42), 14, 2500)
        man(HERO["idle"], me, (CX, CY)), man(CROWD["guard"], pol(33, 15.5), me), man(CROWD["monkey_king_m"], pol(18, 21), pol(14, 18), .98)
        behind(me, (CX, CY), height(*me), 5.2, 1.5, 2.3, 7.4, 62, 24)
    elif v_ == "street":
        a = 96
        me = pol(a, SR + .4)
        lawn(*pol(108, SR), 24, 5200)
        man(HERO["run"], me, pol(a + 12, SR), STREET + .07), man(CROWD["monkey_king_m"], pol(a + 17, SR - 1), me, STREET + .07), man(CROWD["guard"], pol(a + 21, SR + 1.4), me, STREET + .07)
        behind(me, pol(a + 13, SR - .6), STREET, 4.8, 1.0, 3.1, 2.1, 58)
    elif v_ == "inside":
        q, t_ = MI @ V((-.2, -2.75, .25)), MI @ V((1.6, -.6, .25))
        r = stand(HERO["crouch"], q, 0, 1.2374)
        r.rotation_euler.z = math.atan2(t_.x - q.x, -(t_.y - q.y))
        d = MI.to_3x3() @ V((-.10, .12, -1))                # the sun falls in by the roof
        sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        look(MI @ V((4.6, .7, 2.55)), MI @ V((-1.0, -2.2, .5)), 64)
    elif v_ == "height":
        me = (211, 51.5)
        z = height(*me)
        man(HERO["idle"], me, (CX, CY)), man(CROWD["guard"], (206.5, 54), (190, 70))
        lawn(206, 57, 9, 1500)
        behind(me, (116, 116), z, 4.6, 1.6, 4.7, -6.0, 52, 30)
    elif v_ == "hide":
        z = height(*HIDE)
        goal = pol(230, 44.2)
        man(HERO["crouch"], HIDE, goal, max(z, -1.35)), man(CROWD["guard"], goal, pol(216, 49), .22), man(CROWD["monkey_king_m"], pol(224.5, 45.2), pol(214, 50), .22)
        behind(HIDE, goal, max(z, -1.2), 3.4, 1.1, 2.0, 1.1, 56, 9)
    elif v_ == "yard":
        me = (190, 130)
        man(HERO["walk"], me, (212, 116)), man(CROWD["smith"] if "smith" in CROWD else CROWD["townsman_a"], (217.5, 136), (210, 130)), man(CROWD["guard"], (203, 109), (212, 104))
        behind(me, (213, 114), height(*me), 6.5, 2.0, 4.4, 2.4, 60, 16)
    elif v_ == "drop":
        me = (212.7, 163.6)
        lawn(214, 158, 18, 8000)
        man(HERO["walk"], me, DR[1]), man(CROWD["monkey_king_m"], (216.5, 149), DR[1])
        behind(me, (215.6, 158.6), height(*me), 4.2, 2.3, 2.7, 1.9, 58, 10)
    elif v_ == "jump":
        k_, o, x, y, t = BUILT[13]
        assert o.data == H["a2"]
        M_ = Matrix.Translation(o.location) @ Matrix.Rotation(math.radians(t), 4, "Z")
        got, rig = someone("assets/hero/hero.glb", "jump", .5)
        dress(got)

        def bend(name, deg):
            b_ = rig.pose.bones.get(name)
            q = rig.matrix_world.to_3x3().inverted() @ V((1, 0, 0))
            c = b_.head.copy()
            b_.matrix = Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, q.normalized()) @ Matrix.Translation(-c) @ b_.matrix
            bpy.context.view_layer.update()
        for n, deg in (("spine_01", 14), ("spine_02", 12), ("thigh_l", -78), ("calf_l", 92), ("thigh_r", -18), ("calf_r", 62), ("cape_1", 25)):
            if n in rig.pose.bones:
                bend(n, deg)
        stand(freeze(got), M_ @ V((3.2, -5.0, .95)), t, 1.2374, (8, 0))
        sh, r = Kit(), random.Random(4)
        for _ in range(260):                                 # the glass goes with him
            u = r.random()
            c = V((3.25 + r.gauss(0, .55 + .5 * u), -4.1 - 2.6 * u, max(.1, 1.9 + r.gauss(0, .55) - 1.0 * u * u)))
            a, b = (V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() for _ in range(2))
            e = r.uniform(.03, .13)
            sh.add([c + a * e, c + b * e, c - a * e * .7], [(0, 1, 2)], "shard")
        q = bpy.data.objects.new("shards", sh.done("shards"))
        col.objects.link(q)
        q.matrix_world = M_
        q = M_ @ V((-2.5, -10.5, 0))
        man(CROWD["guard"], (q.x + 125, 125 - q.y), (x, y), STREET + .07)
        look(M_ @ V((-.4, -10.0, 1.5)), M_ @ V((2.9, -4.8, 2.05)), 46)
    else:
        me = (84, 207.3)
        lawn(96, 208, 18, 5000)
        man(HERO["walk"], me, (100, 206)), man(CROWD["guard"], (103, 206.3), (90, 207))
        behind(me, (101, 206.4), height(*me), 4.8, 1.0, 2.9, 1.7, 58)
    bpy.context.view_layer.update()
    sc.render.filepath = f"{P}shots/wm2_{v_}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", v_, flush=True)
