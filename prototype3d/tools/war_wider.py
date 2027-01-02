"""Bellfall made wider: 120 m of new land to the east of the approved 250 by 250, which stays as it was drawn.
Three places in it: the Chiming Court (its stone is raised by war_court.gd), Tuners' Row and the Goldwood.
Reads tools/war_core.json.gz, what export_war.py wrote into war.json (after an export: gzip that file to there first),
and writes assets/war/war.json. Then: war_minimap.py, and war_check.gd --cells for the server's file.
Run with Python from prototype3d."""
import gzip, json, math, random
import numpy as np

w = json.loads(gzip.open("tools/war_core.json.gz").read())
random.seed(31)
OLD, MORE, H = 250, 120, 250
W = OLD + MORE
COURT, LEVEL = (312.0, 126.0), 16.0            # as in war_court.gd: its middle, and the land about it
ROW = (310.0, 206.0)
WOOD = (306.0, 44.0)
st = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, (a - lo) / (hi - lo))))
mix = lambda a, b, t: a + (b - a) * t

# ---------------------------------------------------------------- what was there, apart
L = w["lines"]
n, s = len(L), L.index(0)
LX = L[:s + OLD + 1] + list(range(OLD + 1, W + 1)) + [q + MORE for q in L[s + OLD + 1:]]
G = {k: np.array(w[k], float).reshape(n, n) for k in ("land", "earth", "clay", "char", "dry")}
a, b = s + OLD, s + OLD + 1                     # the last column of the map, the first beyond it
N = {}
for k, g in G.items():
    t = np.linspace(0, 1, MORE + 1)[None, 1:]
    N[k] = np.hstack([g[:, :b], g[:, a:a + 1] * (1 - t) + g[:, b:b + 1] * t, g[:, b:]])

# ---------------------------------------------------------------- the houses, and what goes with each
#        kind, x, z, the way it faces
NEW = [("c1", 283, 195, .08), ("a1", 296, 196, -.10), ("e2", 324, 195, .05), ("c2", 338, 196, -.06),
       ("a2", 284, 217, math.pi + .1), ("b1", 299, 217, math.pi - .07), ("e1", 334, 218, math.pi + .06), ("h1", 354, 207, -math.pi / 2),
       ("t1", 292, 33, .9), ("v2", 322, 40, -1.1), ("t2", 308, 62, math.pi + .3)]
ROADS = [[(248, 124), (258, 124), (270, 126)], [(312, 168), (310, 188), (310, 206)], [(248, 205), (266, 206), (345, 207)],
         [(312, 84), (307, 66), (304, 46)], [(248, 42), (276, 46), (304, 46)], [(354, 126), (362, 150), (356, 184), (341, 206)]]
ANVIL = (318.0, 216.5)
pads = [(x, z, w["kinds"][k]["size"]) for k, x, z, t in NEW]


def seg(x, z, line):
    best = 1e9
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        dx, dz = x1 - x0, z1 - z0
        t = min(1, max(0, ((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - x0 - dx * t, z - z0 - dz * t))
    return best


road = lambda x, z: min(seg(x, z, r) for r in ROADS)
roll = lambda x, z: 15.4 + .9 * math.sin(x * .071 + 1.3) * math.cos(z * .058) + .6 * math.sin(z * .113 + x * .04)
mounds = []
while len(mounds) < 16:                          # low hills: something to lie behind on open land
    x, z, r = random.uniform(262, 360), random.uniform(14, 236), random.uniform(5, 8)
    if math.hypot(x - COURT[0], z - COURT[1]) > 52 + r and road(x, z) > r + 3 and all(math.hypot(x - q[0], z - q[1]) > 11 + r for q in pads) and all(math.hypot(x - q[0], z - q[1]) > 14 for q in mounds) and math.hypot(x - ANVIL[0], z - ANVIL[1]) > r + 7:
        mounds.append((x, z, r, random.uniform(1.8, 3.2)))


def land(x, z, was):
    y = roll(x, z)
    for u, v, r, t in mounds:
        d = math.hypot(x - u, z - v) / r
        y += t * math.exp(-d * d * 1.6)
    d = math.hypot(x - COURT[0], z - COURT[1])
    y = mix(y, LEVEL, 1 - st(d, 46, 56))
    for u, v, size in pads:                      # level ground under a house and before its doors
        d_ = math.hypot(x - u, z - v)
        y = mix(y, LEVEL - .6, 1 - st(d_, max(size[:2]) * .62 + 1.5, max(size[:2]) * .62 + 6))
    y = mix(y, LEVEL - .6, 1 - st(math.hypot(x - ANVIL[0], z - ANVIL[1]), 5, 9))
    k = st(x, 250, 272) * (1 - st(x, 362, 371)) * st(z, 0, 12) * (1 - st(z, 238, 250))
    y = mix(was, y, k)
    if d < 28:                                   # the bowl; the stone lies on it
        y = LEVEL - 6.5 + .4 * max(0, d - 12)
        y = min(y, LEVEL - .5)
    elif d < 36:
        y = LEVEL - .5 if d < 34.5 else mix(LEVEL - .5, LEVEL, d - 34.5) if d < 35.5 else LEVEL
    return y


for j, z in enumerate(L):
    if not 0 <= z <= H:
        continue
    for x in range(OLD + 1, W + 1):
        i = s + x
        N["land"][j, i] = land(x, z, N["land"][j, i])
        d = math.hypot(x - COURT[0], z - COURT[1])
        e = 1 - st(road(x, z), 1.6, 3.4)
        e = max(e, 1 - st(d, 36, 47), .8 * (1 - st(math.hypot(x - ANVIL[0], z - ANVIL[1]), 4, 8)))
        for u, v, size in pads:
            e = max(e, .9 * (1 - st(math.hypot(x - u, z - v), max(size[:2]) * .55, max(size[:2]) * .55 + 3)))
        N["earth"][j, i] = e
        N["clay"][j, i] = 0
        N["char"][j, i] = .9 * (1 - st(min(math.hypot(x - 326, z - 142), math.hypot(x - 299, z - 212)), 2, 5))
        N["dry"][j, i] = .55 + .4 * (1 - st(math.hypot(x - WOOD[0], z - WOOD[1]), 24, 46))

w["width"], w["lines_x"] = W, LX
for k, g in N.items():
    w[k] = [float(f"{q:.3f}") if k == "land" else float(f"{q:.2f}") for q in g.ravel()]
wet = np.full((H + 1, W + 1), -99.0)
wet[:, :OLD + 1] = np.array(w["wet"], float).reshape(H + 1, OLD + 1)
w["wet"] = [int(q) if q == int(q) else float(q) for q in wet.ravel()]
T = N["land"]


def high(x, z):
    i, j = np.searchsorted(LX, x, "right") - 1, np.searchsorted(L, z, "right") - 1
    i, j = min(max(i, 0), len(LX) - 2), min(max(j, 0), n - 2)
    u, v = (x - LX[i]) / (LX[i + 1] - LX[i]), (z - L[j]) / (L[j + 1] - L[j])
    return float(mix(mix(T[j, i], T[j, i + 1], u), mix(T[j + 1, i], T[j + 1, i + 1], u), v))


r3 = lambda q: float(f"{q:.3f}")


def turned(t, x, y, z, a):
    """A thing turned by the angle a about the upright and moved."""
    c, d = math.cos(a), math.sin(a)
    m = t[4:]
    return [t[0], r3(x), r3(y), r3(z)] + [r3(c * m[i] + d * m[6 + i]) for i in range(3)] + m[3:6] + [r3(-d * m[i] + c * m[6 + i]) for i in range(3)]


# each new house is furnished as one of its kind already is, its rope and hook with it
old_things, old_climb = list(w["things"]), list(w["climb"])
used = {}
for kind, x, z, t in NEW:
    like = [i for i, h in enumerate(w["homes"][:44]) if h[0] == kind] or [i for i, h in enumerate(w["homes"][:44]) if h[0][0] == kind[0]]
    roped = [i for i in like if any(math.hypot(c["foot"][0] - w["homes"][i][1], c["foot"][2] - w["homes"][i][3]) < 7.2 for c in old_climb)]
    h = w["homes"][(roped or like)[0]]
    used[kind] = h[0]
    y = high(x, z)
    w["homes"].append([kind, x, r3(y), z, r3(t)])
    turn = t - h[4]
    size = w["kinds"][kind]["size"]

    def carried(px, pz):
        dx, dz = px - h[1], pz - h[3]
        return (dx * math.cos(h[4]) - dz * math.sin(h[4]), dx * math.sin(h[4]) + dz * math.cos(h[4]))
    for q in old_things:
        u, v = carried(q[1], q[3])
        mine = abs(u) < size[0] / 2 and abs(v) < size[1] / 2 or q[0] in ("rope1", "hook1", "hang1") and math.hypot(u, v) < 7.6
        if mine and -1 < q[2] - h[2] < 9:
            w["things"].append(turned(q, x + u * math.cos(t) + v * math.sin(t), q[2] - h[2] + y, z - u * math.sin(t) + v * math.cos(t), turn))
    for c in old_climb:
        u, v = carried(c["foot"][0], c["foot"][2])
        if math.hypot(u, v) < 7.2:
            at = [r3(x + u * math.cos(t) + v * math.sin(t)), 0, r3(z - u * math.sin(t) + v * math.cos(t))]
            w["climb"].append({e: [at[0], r3(c[e][1] - h[2] + y), at[2]] for e in ("foot", "top")})


def thing(name, x, z, a=0.0, y=None):
    w["things"].append([name, r3(x), r3(high(x, z) if y is None else y), r3(z), r3(math.cos(a)), 0.0, r3(math.sin(a)), 0.0, 1.0, 0.0, r3(-math.sin(a)), 0.0, r3(math.cos(a))])


# two ropes up to the gallery of the court, on the outer side, where its rail is broken
rope = next(q for q in old_things if q[0] == "rope1")
for deg in (142.5, 322.5):
    ca, sa = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    x, z = COURT[0] + ca * 32.45, COURT[1] + sa * 32.45
    thing("rope1", x, z, 0, LEVEL - .1)
    thing("hook1", x - ca * 1.5, z - sa * 1.5, math.atan2(ca, sa), LEVEL)
    w["climb"].append({"foot": [r3(x), LEVEL + .2, r3(z)], "top": [r3(x), LEVEL + 7.0, r3(z)]})
thing("anvil1", *ANVIL, math.pi)
w["upgrades"].append([ANVIL[0], r3(high(*ANVIL)), ANVIL[1], 3.142])
for name, x, z, a_ in [("banner1", 313.4, 219.6, 0), ("banner1", 264, 121, 1.5), ("banner1", 264, 131, 1.5), ("banner1", 307, 170, 0), ("banner1", 317, 170, 0),
                       ("cart1", 276, 209, .5), ("cart1", 305, 176, 2.2), ("cart1", 340, 199.5, 1.2), ("cart1", 300, 50, 2.8), ("cart1", 262, 128, 1.1),
                       ("barricade1", 272, 203, 1.4), ("barricade1", 303.5, 203.5, 1.7), ("barricade1", 310, 180, .1), ("barricade1", 359, 150, .2), ("barricade1", 309, 80, .1), ("barricade1", 267, 124, 1.5),
                       ("coil1", 291, 207, 0), ("coil1", 326, 209, 1)]:
    thing(name, x, z, a_)
w["names"] += [["The Chiming Court", *COURT], ["Tuners' Row", *ROW], ["The Goldwood", *WOOD]]

# ---------------------------------------------------------------- what grows
free = lambda x, z, gap: math.hypot(x - COURT[0], z - COURT[1]) > 49 + gap and road(x, z) > 3 + gap and all(math.hypot(x - q[0], z - q[1]) > 8.5 + gap for q in pads) and math.hypot(x - ANVIL[0], z - ANVIL[1]) > 7 + gap
taken = []


def grow(kinds, many, where, gap, apart, lo, hi):
    tries = 0
    while many and tries < 20000:
        tries += 1
        x, z = where()
        if not (251 < x < W - 1 and 1 < z < H - 1) or not free(x, z, gap) or any(math.hypot(x - u, z - v) < apart for u, v in taken):
            continue
        taken.append((x, z))
        w["trees"].append([random.choice(kinds), r3(x), r3(high(x, z) - .05), r3(z), r3(random.uniform(-3.14, 3.14)), r3(random.uniform(lo, hi))])
        many -= 1


def about(c, r):
    return lambda: (random.gauss(c[0], r), random.gauss(c[1], r))


def ring():
    a_, r = random.uniform(0, 2 * math.pi), random.uniform(50, 58)
    return COURT[0] + math.cos(a_) * r, COURT[1] + math.sin(a_) * r


rim = lambda: random.choice([(random.uniform(355, 369), random.uniform(2, 248)), (random.uniform(252, 368), random.uniform(2, 11)), (random.uniform(252, 368), random.uniform(239, 249))])
grow(["tree_gold", "tree_gold2"], 120, about(WOOD, 24), 0, 4.0, 1.0, 1.9)
grow(["tree_gold", "tree_gold2"], 22, ring, 0, 6.0, 1.0, 1.5)
grow(["tree_green", "tree_green2", "tree_gold"], 80, rim, 0, 4.5, 1.0, 2.0)
grow(["tree_green", "tree_green2", "tree_gold2"], 34, about(ROW, 30), 1, 6.5, .9, 1.4)
grow(["bush", "bush_flowers"], 110, lambda: (random.uniform(252, 368), random.uniform(3, 247)), -1.5, 2.5, .8, 1.5)
many = 64
while many:
    x, z = random.uniform(252, 368), random.uniform(3, 247)
    if free(x, z, -.5) and all(math.hypot(x - u, z - v) > 1.6 for u, v in taken):
        k = random.choice((.6, .9, 1.3, 2.0))
        w["rocks"].append([random.randrange(4), r3(x), r3(high(x, z) - .1 * k), r3(z), r3(random.uniform(-3, 3)), k])
        many -= 1
more = []
for q in w["woods"]:                            # the forest beyond goes east with the hills, and closes behind the new land
    out = q[3] < 0 or q[3] > H
    if out and OLD - MORE < q[1] <= OLD:
        more.append([q[0], r3(q[1] + MORE), r3(high(q[1] + MORE, q[3]) - .1), q[3], r3(q[4] + 1), q[5]])
    if q[1] > OLD:
        q[1] = r3(q[1] + MORE)
w["woods"] += more
json.dump(w, open("assets/war/war.json", "w"), separators=(",", ":"))
print("land %d x %d, houses %d, ropes %d, trees %d, rocks %d, things %d, woods %d; furnished like %s" % (W, H, len(w["homes"]), len(w["climb"]), len(w["trees"]), len(w["rocks"]), len(w["things"]), len(w["woods"]), used))
