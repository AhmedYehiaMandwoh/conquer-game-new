"""Concept picture of Last Banner's Dragon Plaza, built from the city kit. Nothing here ships in the client.
blender -b --python dragon_plaza.py -- OUT_DIR SAMPLES VIEW...   VIEW: far | room | roof"""
import math
import random
import re
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
import scene  # noqa: E402
from human import grid, lin, material, mesh, tube  # noqa: E402
from mathutils import Vector as V  # noqa: E402

out, samples, *views = sys.argv[sys.argv.index("--") + 1:]
N = 48            # the plaza is N x N tiles, map corner (0, 0) at the top of the screen
R = 10            # an open room
RING = 36         # radius of the zone in the picture
TALL = 3.0        # walls
human.reset()
kit.init()
M = kit.M
root = scene.setup(1920, 1080, (960, 540), int(samples))
sc = bpy.context.scene
col = sc.collection
fixed = set(col.objects)
src = open("/work/tools/environment/ground.py").read()
exec(re.search(r"def slabs.*?return m\n", src, re.S).group())   # the city's own flagstones

M.update(plaster=material("plaster", "cdbb97", 0, .9, .25, 18, .12), floor=kit.photo("floor", "dark_wooden_planks", .45, "8a5c38", .8, 2.6, .5),
         soil=kit.photo("soil", "leafy_grass", .35, "4e7a28", .8, 1.15, .8, .9, .4), dirt=kit.photo("dirt", "leafy_grass", .5, "9a7a50", .93, 1.2, .5, .95, .25),
         glow=material("glow", "ffc040", 0, .4, 0, 1, .1, emit=1.6), steel=material("steel", "b8c0cc", 1, .25, .2, 40, .15),
         coin=material("coin", "f0b83a", .85, .3, 0, 1, .15, emit=.35),
         rug=material("rug", "7a1f22", 0, .95, .4, 60, .2), zone=material("zone", "46c8ff", 0, .4, 0, 1, .05, emit=6))


def B(b, mat, x0, y0, x1, y1, z0, z1):
    b.box(mat, x0, -y0, z0, x1, -y1, z1)


def flat(name, x0, y0, x1, y1, z, mat):
    return mesh(name, [(x0, -y0, z), (x1, -y0, z), (x1, -y1, z), (x0, -y1, z)], [(0, 1, 2, 3)], mat)


def put(build, places):
    """Builds once, stands everywhere. places: [(x, y, scale, turn)]"""
    before = set(col.objects)
    build()
    c = bpy.data.collections.new("kit")
    for o in [o for o in col.objects if o not in before]:
        col.objects.unlink(o)
        c.objects.link(o)
    for x, y, k, a in places:
        e = bpy.data.objects.new("place", None)
        e.instance_type, e.instance_collection = "COLLECTION", c
        e.location, e.scale, e.rotation_euler.z = (x, -y, 0), (k,) * 3, a
        col.objects.link(e)


def cap(x0, y0, x1, y1, z):
    """Tiled coping along a wall."""
    b = V((x0, -y0, z)), V((x1, -y1, z))
    d = (b[1] - b[0]).normalized()
    side, L, parts = V((-d.y, d.x, 0)), (b[1] - b[0]).length, []
    for s in (-1, 1):
        f = lambda u, v: b[0] + d * u * L + side * s * (.62 - .6 * v) + V((0, 0, v ** 1.4 * .45))
        grid("cap", f, 8, 6, M["slate"], thick=.06)
        n = round(L / .21)
        for i in range(n):
            pts = [f((i + .5) / n, k / 5) for k in range(6)]
            vs = [tuple(p + d * math.cos(math.pi * a / 5) * .058 + V((0, 0, math.sin(math.pi * a / 5) * .07 + .02))) for p in pts for a in range(6)]
            parts.append((vs, [(j * 6 + a, j * 6 + a + 1, j * 6 + a + 7, j * 6 + a + 6) for j in range(5) for a in range(5)] + [tuple(range(6))]))
        tube("eave", [f(0, 0) - V((0, 0, .05)), f(1, 0) - V((0, 0, .05))], .04, M["gold"])
    kit.merge("ribs", parts, M["slate"])
    tube("ridge", [b[0] + V((0, 0, .5)), b[1] + V((0, 0, .5))], .1, M["ridge"])


def wall(b, x0, y0, x1, y1, inner=False, high=TALL):
    """A straight wall between two points; inner: a room's plastered wall with a red frame."""
    t = .2 if inner else .35
    X = (x0, x1) if x0 != x1 else (x0 - t, x0 + t)
    Y = (y0, y1) if y0 != y1 else (y0 - t, y0 + t)
    g = (.06 if x0 == x1 else 0), (.06 if y0 == y1 else 0)
    B(b, "stone", X[0] - g[0], Y[0] - g[1], X[1] + g[0], Y[1] + g[1], 0, .4)
    B(b, "plaster" if inner else "wall", X[0], Y[0], X[1], Y[1], .4, high)
    if inner:
        L = max(x1 - x0, y1 - y0)
        n = max(1, round(L / 2))
        for i in range(n + 1):
            px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            B(b, "red", px - .13 - g[0] * 2, py - .13 - g[1] * 2, px + .13 + g[0] * 2, py + .13 + g[1] * 2, 0, high)
        for z in (1.0, high - .16):
            B(b, "dark", X[0] - g[0], Y[0] - g[1], X[1] + g[0], Y[1] + g[1], z, z + .14)
    if high >= TALL:
        cap(x0, y0, x1, y1, high)


def split(a0, a1, holes):
    """The stretches of a0..a1 that are left when the holes are cut out."""
    r, at = [], a0
    for h0, h1 in sorted(holes):
        if h0 > at:
            r.append((at, h0))
        at = h1
    return r + ([(at, a1)] if at < a1 else [])


def frame(b, x0, y0, x1, y1, high=2.55):
    """Door posts and a lintel in a wall opening."""
    for x, y in ((x0, y0), (x1, y1)):
        B(b, "red", x - .2, y - .2, x + .2, y + .2, 0, high)
        B(b, "gold", x - .23, y - .23, x + .23, y + .23, high - .3, high - .2)
        B(b, "stone2", x - .27, y - .27, x + .27, y + .27, 0, .22)
    e = (.18, 0) if y0 != y1 else (0, .18)
    B(b, "red", x0 - e[0], y0 - e[1], x1 + e[0], y1 + e[1], high, high + .3)
    B(b, "teal", x0 - e[0] * 1.2, y0 - e[1] * 1.2, x1 + e[0] * 1.2, y1 + e[1] * 1.2, high + .08, high + .2)


def chest(b, x, y, k=1.0):
    """Red lacquer with gold bands; faces the lower left, lid ajar, light inside."""
    w, d, h = .62 * k, .4 * k, .5 * k
    B(b, "red", x - w, y - d, x + w, y + d, .08, h)
    for q in (-w, 0, w):
        B(b, "gold", x + q - .05, y - d - .025, x + q + .05, y + d + .025, .06, h + .01)
    for z in (.08, h - .07):
        B(b, "gold", x - w - .03, y - d - .03, x + w + .03, y + d + .03, z, z + .07)
    B(b, "gold", x - .12, y + d, x + .12, y + d + .07, h - .24, h - .02)
    mesh("light", [(x - w + .05, -(y - d + .05), h + .02), (x + w - .05, -(y - d + .05), h + .02), (x + w - .05, -(y + d - .05), h + .02), (x - w + .05, -(y + d - .05), h + .02)], [(0, 1, 2, 3)], M["glow"])
    heap = random.Random(5)
    for _ in range(90):                                     # coins
        a, q = heap.uniform(-1, 1), heap.uniform(-1, 1)
        px, py, z = x + a * (w - .1), -y + q * (d - .1), h + .03 + .13 * (1 - a * a) * (1 - q * q) + heap.uniform(0, .02)
        n = V((heap.gauss(0, .35), heap.gauss(0, .35), 1)).normalized()
        i, j = n.orthogonal().normalized(), n.cross(n.orthogonal().normalized())
        mesh("coin", [tuple(V((px, py, z)) + (i * math.cos(t / 10 * math.tau) + j * math.sin(t / 10 * math.tau)) * .062) for t in range(10)], [tuple(range(10))], M["coin"], thick=.014)
    hinge = V((x, -(y - d), h + .03))
    for mat, g, x0, x1 in (("red", 0, -w, w), ("gold", .02, -w - .03, -w + .08), ("gold", .02, -.06, .06), ("gold", .02, w - .08, w + .03)):
        def lid(u, v, r=d + g, x0=x0, x1=x1):
            a = math.pi * v
            p = V((0, -r - math.cos(math.pi - a) * r, math.sin(a) * r * .75))     # closed: from the hinge forward
            t = math.radians(62)                                                 # opened
            return hinge + V((x0 + (x1 - x0) * u, p.y * math.cos(t) + p.z * math.sin(t), -p.y * math.sin(t) + p.z * math.cos(t)))
        grid("lid", lid, 2, 14, M[mat], thick=.05)
    lamp(x, y, .95, 46, (1, .66, .22))


def lamp(x, y, z, power, tint):
    p = bpy.data.lights.new("lamp", "POINT")
    p.energy, p.color, p.shadow_soft_size = power, tint, .2
    o = bpy.data.objects.new("lamp", p)
    o.location = (x, -y, z)
    col.objects.link(o)


def blade(x, y, z, a, tilt=0.0, L=1.25):
    """A sword; tilt 0 lies on the ground, 90 degrees stands."""
    d = V((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)))
    s = V((-math.sin(a), math.cos(a), 0))
    n = d.cross(s) * .015
    c = V((x, -y, z))
    pts = [c + s * .045, c + d * L * .86 + s * .04, c + d * L, c + d * L * .86 - s * .04, c - s * .045]
    mesh("blade", [tuple(p + n) for p in pts] + [tuple(p - n) for p in pts], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)], M["steel"])
    tube("guard", [c - s * .17, c + s * .17], .04, M["gold"])
    tube("grip", [c, c - d * .3], .032, M["dark"])
    tube("pommel", [c - d * .3, c - d * .36], .05, M["gold"])


def shelf(b, x0, y0, x1, y1, seed):
    r = random.Random(seed)
    for z in (0, .62, 1.22, 1.82):
        B(b, "wood", x0, y0, x1, y1, z + .04, z + .12)
    for x in (x0, x1):
        for y in (y0, y1):
            B(b, "dark", x - .05, y - .05, x + .05, y + .05, 0, 2.0)
    along = x1 - x0 > y1 - y0
    L = (x1 - x0) if along else (y1 - y0)
    for z in (.16, .74, 1.34):
        t = .2
        while t < L - .15:
            x, y = (x0 + t, (y0 + y1) / 2) if along else ((x0 + x1) / 2, y0 + t)
            if r.random() < .45:
                k = r.uniform(.75, 1.1)
                kit.lathe(x, -y, [(.06 * k, z), (.12 * k, z + .1 * k), (.12 * k, z + .2 * k), (.05 * k, z + .3 * k), (.07 * k, z + .34 * k), (.001, z + .34 * k)], M[r.choice(["jade", "teal", "marble", "red"])], 12)
                t += .32
            else:
                for _ in range(r.randint(2, 4)):       # scrolls and books
                    w, h = r.uniform(.05, .09), r.uniform(.24, .36)
                    c = r.choice(["rug", "jade", "slate", "gold", "plaster"])
                    B(b, c, x - (w if along else .13), y - (.13 if along else w), x + (w if along else .13), y + (.13 if along else w), z, z + h)
                    t += w * 2 + .03
                    x, y = (x0 + t, y) if along else (x, y0 + t)


def furnish(b, X, Y, flip):
    """The inside of an open room. Its back walls are the two away from the camera."""
    u = lambda a, c: (X + (c if flip else a), Y + (a if flip else c))         # mirrored rooms share one plan
    flat("floor", X + .1, Y + .1, X + R - .1, Y + R - .1, .03, M["floor"])
    x, y = u(5.1, 5.1)
    flat("rug", x - 2.1, y - 1.6, x + 2.1, y + 1.6, .045, M["rug"])
    for q in (0, 1):
        g = .16 + q * .16
        for a in ((-2.1 + g, -1.6 + g, 2.1 - g, -1.54 + g), (-2.1 + g, 1.54 - g, 2.1 - g, 1.6 - g), (-2.1 + g, -1.6 + g, -2.04 + g, 1.6 - g), (2.04 - g, -1.6 + g, 2.1 - g, 1.6 - g)):
            flat("trim", x + a[0], y + a[1], x + a[2], y + a[3], .05, M["gold"])
    chest(b, x, y - .1, 1.15)
    for i, (a, c) in enumerate(((.55, 1.0), (.55, 7.4))):
        x0, y0 = u(a - .22, c)
        x1, y1 = u(a + .22, c + 1.7)
        shelf(b, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), i + 3 + flip * 7)
    x0, y0 = u(2.2, .42)
    x1, y1 = u(5.6, .7)                                    # weapon rack against the other back wall
    for z in (.5, 1.35):
        B(b, "wood", min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z, z + .1)
    for q in (2.2, 5.6):
        x, y = u(q, .56)
        B(b, "dark", x - .07, y - .2, x + .07, y + .2, 0, 1.6)
    for i in range(6):
        x, y = u(2.55 + i * .54, .8)
        blade(x, y, .42, 0 if flip else math.pi / 2, math.radians(83), 1.3)
    x, y = u(2.2, 7.6)                                      # a low table with elixirs
    b.box("wood", x - .75, -y - .45, .5, x + .75, -y + .45, .58)
    for a in (-.65, .65):
        for c in (-.35, .35):
            b.box("dark", x + a - .05, -y + c - .05, 0, x + a + .05, -y + c + .05, .5)
    for i, c in enumerate(("c0281c", "2458c8", "c0281c")):
        fx, fy = x - .4 + i * .32, -y + (.12 if i % 2 else -.1)
        kit.lathe(fx, fy, [(.07, .59), (.12, .64), (.13, .73), (.09, .82), (.04, .87), (.04, .95), (.055, .96), (.001, .98)], material("flask", c, 0, .12, 0, 40, .15, emit=.4), 16)
    for a, c in ((8.9, .9), (8.2, .8)):
        kit.barrel(u(a, c)[0], -u(a, c)[1], .95)
    x, y = u(8.9, 8.9)
    kit.crate(b, x, -y, 0, .8)
    for a, c, k in ((7.2, 6.9, .6), (7.6, 3.2, 2.1)):       # loot lying about
        x, y = u(a, c)
        blade(x, y, .09, k)
    for a, c in ((.6, 5.2), (7.1, .6)):
        x, y = u(a, c)
        kit.hang(x + (0 if flip else .25), -(y + (.25 if flip else 0)), 2.25, .17)
    lamp(X + 5, Y + 5, 3.4, 120, (1, .78, .5))


def room(b, X, Y, far, near, closed, flip):
    """far: door openings (offsets) in the two back walls (x side, y side); near: the same for the walls toward the camera."""
    x1, y1 = X + R, Y + R
    for a, c in split(0, R, [(d, d + 2) for d in far[0]]):
        wall(b, X, Y + a, X, Y + c, True)
    for a, c in split(0, R, [(d, d + 2) for d in far[1]]):
        wall(b, X + a, Y, X + c, Y, True)
    for d in far[0]:
        frame(b, X, Y + d, X, Y + d + 2)
    for d in far[1]:
        frame(b, X + d, Y, X + d + 2, Y)
    h = TALL - .02 if closed else .5                        # someone is inside: the near walls sink
    for a, c in split(0, R, [(d, d + 2) for d in near[0]]):
        wall(b, x1, Y + a, x1, Y + c, True, h) if closed else B(b, "red", x1 - .2, Y + a, x1 + .2, Y + c, 0, h)
        if not closed:
            B(b, "gold", x1 - .23, Y + a, x1 + .23, Y + c, h, h + .06)
    for a, c in split(0, R, [(d, d + 2) for d in near[1]]):
        wall(b, X + a, y1, X + c, y1, True, h) if closed else B(b, "red", X + a, y1 - .2, X + c, y1 + .2, 0, h)
        if not closed:
            B(b, "gold", X + a, y1 - .23, X + c, y1 + .23, h, h + .06)
    if closed:
        for d in near[0]:
            frame(b, x1, Y + d, x1, Y + d + 2)
        for d in near[1]:
            frame(b, X + d, y1, X + d + 2, y1)
        kit.roof(X + 5, -(Y + 5), 5.7, 5.7, TALL + .1, 2.5, "slate", .7)
    furnish(b, X, Y, flip)


def near_hall():
    """A hall on the camera side of the plaza: its door is behind it, its back is what is seen."""
    b = kit.Boxes()
    b.box("stone", -4.6, -4.6, 0, 4.6, 4.6, .5)
    b.box("stone2", -4.68, -4.68, .48, 4.68, 4.68, .6)
    kit.storey(b, -3.6, -3.6, 3.6, 3.6, .6, 2.5)
    kit.roof(0, 0, 4.7, 4.7, 3.3, 2.3, "slate")
    kit.rail(b, -4.5, -4.5, 4.5, -4.5, .6)
    kit.rail(b, 4.5, -4.5, 4.5, 4.5, .6)
    b.done()


def pavilion():
    b = kit.Boxes()
    b.box("stone", -4, -4, 0, 4, 4, .4)
    b.box("stone2", -4.08, -4.08, .38, 4.08, 4.08, .5)
    b.box("stone2", 4, -1.4, 0, 4.5, 1.4, .25)
    b.box("stone2", -1.4, -4.5, 0, 1.4, -4, .25)
    for x in (-3, 3):
        for y in (-3, 3):
            kit.lathe(x, y, [(.26, .5), (.26, .6), (.18, .66), (.17, 3.5)], M["red"], 16)
    for q in (-3, 3):
        for z, m, w in ((3.1, "teal", .1), (3.34, "gold", .13)):
            b.box(m, -3, q - w, z, 3, q + w, z + .18)
            b.box(m, q - w, -3, z, q + w, 3, z + .18)
    kit.rail(b, -3.7, -3.7, -3.7, 3.7, .5)
    kit.rail(b, -3.7, 3.7, 3.7, 3.7, .5)
    b.done()
    kit.roof(0, 0, 4.3, 4.3, 3.6, 2.0, "jade")
    kit.roof(0, 0, 2.4, 2.4, 5.0, 1.7, "jade", .5)


def gate(axis):
    b = kit.Boxes()
    for q in (-3.1, 3.1):
        x, y = (0, q) if axis == "y" else (q, 0)
        b.box("stone", x - .6, y - .6, 0, x + .6, y + .6, .6)
        kit.lathe(x, y, [(.32, .6), (.32, .75), (.25, .82), (.24, 4.0)], M["red"], 16)
    for z, m, w in ((3.3, "red", .16), (3.7, "teal", .2), (3.9, "gold", .22)):
        if axis == "y":
            b.box(m, -w, -3.3, z, w, 3.3, z + .24)
        else:
            b.box(m, -3.3, -w, z, 3.3, w, z + .24)
    b.done()
    hx, hy = (1.4, 4.1) if axis == "y" else (4.1, 1.4)
    kit.roof(0, 0, hx, hy, 4.2, 1.2, "slate", .5)


# ---------------------------------------------------------------- the ground
flat("grass", -40, -40, N + 40, N + 40, -.03, M["soil"])
stone = slabs("slab", "large_sandstone_blocks_01", 1.5, "a59e92")
paving = slabs("pave", "granite_tile_03", .9, "66707c", .025)
flat("stone", 0, 0, N, N, 0, stone)
c = N / 2
for a in ((c - 11, c - 11, c + 11, c - 8), (c - 11, c + 8, c + 11, c + 11), (c - 11, c - 8, c - 8, c + 8), (c + 8, c - 8, c + 11, c + 8),
          (c - 2, 0, c + 2, c - 11), (c - 2, c + 11, c + 2, N), (0, c - 2, c - 11, c + 2), (c + 11, c - 2, N, c + 2)):
    flat("paving", *a, .008, paving)
road = random.Random(9)


LAYER = [-.024]


def path(pts, w):
    """A trodden road with a ragged edge: a strip for each stretch and a patch over each bend."""
    def sheet(vs, fs):
        LAYER[0] += .0006                                  # never two sheets at one height
        mesh("road", [(x, y, LAYER[0]) for x, y in vs], fs, M["dirt"])
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        a, b_ = V((ax, -ay)), V((bx, -by))
        d = (b_ - a).normalized()
        s, n = V((-d.y, d.x)), max(2, int((b_ - a).length / .5))
        L = [a.lerp(b_, j / n) + s * (w + road.uniform(-.25, .25)) for j in range(n + 1)]
        L += [a.lerp(b_, j / n) - s * (w + road.uniform(-.25, .25)) for j in range(n + 1)]
        sheet(L, [(i, i + 1, n + i + 2, n + i + 1) for i in range(n)])
    for x, y in pts[1:-1]:
        sheet([(x + math.cos(i / 16 * math.tau) * w * road.uniform(.95, 1.15), -y + math.sin(i / 16 * math.tau) * w * road.uniform(.95, 1.15)) for i in range(16)], [tuple(range(16))])


ROADS = [[(c, 0), (c, -6), (c + 5, -16), (c + 5, -40)], [(0, c), (-6, c), (-14, c + 4), (-40, c + 4)], [(c, N), (c, N + 6), (c - 4, N + 16), (c - 4, N + 40)], [(N, c), (N + 6, c), (N + 16, c - 4), (N + 40, c - 4)],
         [(-3.2, 43), (-3.2, 34), (-6, c)], [(43, -3.2), (34, -3.2), (c, -6)], [(N + 3.2, 43), (N + 3.2, 34), (N + 6, c)], [(0, 43), (-3.2, 43)], [(43, 0), (43, -3.2)], [(N, 43), (N + 3.2, 43)]]
for p in ROADS:
    path(p, 1.5 if len(p) == 4 else 1.0)


def on_road(x, y, m=1.7):
    for p in ROADS:
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - ax - dx * t, y - ay - dy * t) < m:
                return True
    return False


def anywhere(r):
    """A place inside the wide picture."""
    p, q = r.uniform(-60, 60), r.uniform(-68, 72)
    return c + (p + q) / 2, c + (q - p) / 2


r = random.Random(3)
blades = [kit.leafy("blade%d" % i, k) for i, k in enumerate((["2c5a18", "4c8424", "86ae40"], ["3a6a1e", "5c8c2a", "98b84c"]))]
for k in range(8):
    vs, fs = [], []
    for _ in range(26):
        a, d = r.uniform(0, 6.28), abs(r.gauss(0, .13))
        p, h, q = V((math.cos(a) * d, math.sin(a) * d, 0)), r.uniform(.07, .2), r.uniform(0, 6.28)
        s, lean = V((math.cos(q), math.sin(q), 0)) * .013, V((r.gauss(0, .05), r.gauss(0, .05), 0))
        i = len(vs)
        vs += [tuple(p - s), tuple(p + s), tuple(p + s * .6 + lean * .5 + V((0, 0, h * .6))), tuple(p - s * .6 + lean * .5 + V((0, 0, h * .6))), tuple(p + lean + V((0, 0, h)))]
        fs += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    tuft = mesh("tuft", vs, fs, blades[k % 2])
    vs, fs = [], []
    for _ in range(9000):
        x, y = anywhere(r)
        if (-.3 < x < N + .3 and -.3 < y < N + .3) or on_road(x, y, 1.35):
            continue
        z, q, i = r.uniform(.7, 1.5) / math.sqrt(2), r.uniform(0, 6.28), len(vs)
        vs += [(x + math.cos(q + a * math.pi / 2) * z, -y + math.sin(q + a * math.pi / 2) * z, 0) for a in range(4)]
        fs.append((i, i + 1, i + 2, i + 3))
    field = mesh("field", vs, fs, blades[0])
    field.instance_type, field.use_instance_faces_scale, field.show_instancer_for_render = "FACES", True, False
    tuft.parent = field

# ---------------------------------------------------------------- the plaza
b = kit.Boxes()
G = (c - 3.1, c + 3.1)
for a, d in split(0, N, [G, (N - R, N)]):
    wall(b, 0, a, 0, d)
    wall(b, a, 0, d, 0)
for a, d in split(0, N, [(0, R), G, (N - R, N)]):
    wall(b, N, a, N, d)
    wall(b, a, N, d, N)
view_roof = views == ["roof"]
room(b, 0, N - R, ([4], [6]), ([2], []), view_roof, False)       # left: a door out, a door to the plaza on two sides
room(b, N - R, 0, ([6], [4]), ([], [2]), False, True)            # right: the same, mirrored
room(b, N - R, N - R, ([], [4]), ([4], []), False, False)        # bottom
b.done()
put(pavilion, [(5.2, 5.2, 1, 0)])
put(kit.OBJECTS["hall_slate_e"], [(5.6, 15.6, 1, 0)])
put(kit.OBJECTS["hall_slate_s"], [(15.6, 5.6, 1, 0)])
put(near_hall, [(42.7, 32.2, 1, 0), (32.2, 42.7, 1, 0)])
put(lambda: gate("y"), [(0, c, 1, 0), (N, c, 1, 0)])
put(lambda: gate("x"), [(c, 0, 1, 0), (c, N, 1, 0)])
put(kit.pond, [(c, c, 1, 0)])
put(kit.post, [(c + a * 6.6, c + d * 6.6, 1, 0) for a in (-1, 1) for d in (-1, 1)] + [(12.3, 36.2, 1, 0), (36.2, 12.3, 1, 0), (12.3, 46, 1, 0)])
put(kit.barrel, [(11.4, 21, 1, 0), (12.3, 20.6, 1, 0), (20.7, 1.6, 1, 0), (1.6, 28.4, 1, 0), (1.5, 29.4, .9, 0), (13.2, 46.6, 1, 0), (46.4, 13, 1, 0)])
put(kit.single_crate, [(1.7, 30.6, 1, 0), (2.5, 29.2, 1.1, .3), (14.2, 46.4, 1.1, .2), (30, 1.7, 1, 0), (31, 1.6, 1.2, .3), (45.6, 14.4, 1.1, 0), (17, 34, 1.1, .4), (17.9, 34.6, .9, 0), (34, 17, 1.1, .2)])
put(kit.OBJECTS["tree_blossom"], [(3.4, 33.4, .85, 0), (33.4, 3.4, .85, 1.2), (28.6, 13.6, .8, 2)])
put(kit.OBJECTS["bush_flowers"], [(1.6, 35.6, 1, 0), (35.6, 1.6, 1, 0), (13.6, 29.4, .9, 1), (29.6, 33.9, .9, 2)])

# outside: trees thin out toward the roads
pine, t = random.Random(12), []
while len(t) < 130:
    x, y = anywhere(pine)
    near = -4.5 < x < N + 4.5 and -4.5 < y < N + 4.5
    if near or (-9 < x < 24 and N < y < N + 13) or on_road(x, y, 3.2) or any(math.hypot(x - q[0], y - q[1]) < 3.6 for q in t):
        continue
    t.append((x, y, pine.uniform(.75, 1.1), pine.uniform(0, 6.28)))
for i, n in enumerate(("tree_green", "tree_green2", "tree_blossom", "tree_green")):
    put(kit.OBJECTS[n], t[i::4])
put(kit.OBJECTS["bush"], [(pine.uniform(-4, -2), y, pine.uniform(.7, 1.1), y) for y in (3, 9, 14, 38, 46.5)] + [(x, pine.uniform(-4, -2), 1, x) for x in (4, 10, 15, 38)] + [(N + 2.3, y, 1, y) for y in (3, 12, 17, 30)] + [(x, N + 2.3, 1, x) for x in (2, 12, 17, 30, 44)])

# the edge of the zone: a bright line on the ground and a veil that thins out upwards
at = lambda i, z: V((c + math.cos(i / 240 * math.tau) * RING, -c + math.sin(i / 240 * math.tau) * RING, z))
tube("zone", [at(i, .1) for i in range(241)], .13 if views == ["far"] else .045, M["zone"])
veil = bpy.data.materials.new("veil")
veil.use_nodes = True
n, l = veil.node_tree.nodes, veil.node_tree.links
n.clear()
g, sep, k = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMapRange")
em, tr, mx, o = n.new("ShaderNodeEmission"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial")
em.inputs[0].default_value, em.inputs[1].default_value = lin("46c8ff"), 1.6
k.inputs["From Max"].default_value, k.inputs["To Min"].default_value, k.inputs["To Max"].default_value = 2.2, .42, 0
l.new(g.outputs["Object"], sep.inputs[0])
l.new(sep.outputs["Z"], k.inputs["Value"])
l.new(k.outputs[0], mx.inputs[0])
l.new(tr.outputs[0], mx.inputs[1])
l.new(em.outputs[0], mx.inputs[2])
l.new(mx.outputs[0], o.inputs[0])
sheet = mesh("veil", [tuple(at(i, z)) for z in (0, 2.2) for i in range(240)], [(i, (i + 1) % 240, 240 + (i + 1) % 240, 240 + i) for i in range(240)], veil)
sheet.visible_shadow = False

for o in col.objects:
    if o not in fixed and o.parent is None:
        o.parent = root

cam, home, scale = sc.camera, sc.camera.location.copy(), sc.camera.data.ortho_scale
e = scene.chars.ELEV
up = V((0, math.sin(e), math.cos(e)))
for v in views:
    tx, ty, k = {"far": (c - .5, c - .5, 3.72), "room": (5.2, 40.7, 1), "roof": (5.2, 40.7, 1)}[v]
    cam.data.ortho_scale = scale * k
    cam.data.clip_end = 600
    cam.location = home + V((1, 0, 0)) * ((tx - ty) * 64 / scene.PX) - up * ((tx + ty) * 32 / scene.PX)
    sc.render.film_transparent = False
    sc.render.filepath = f"{out}/{v}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", v, flush=True)
