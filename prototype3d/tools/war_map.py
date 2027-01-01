"""The first war map of Last Banner, drawn for Ahmed's word. The places are those of his own picture (ref/war_map.jpeg).
blender -b --python war_map.py -- SCALE% SAMPLES over plaza castle town inside village
Map units are tiles of a metre, x to the east and y to the south, 250 by 250, as in the game."""
import os
src = open("/work/prototype3d/tools/ship.py", encoding="utf8").read()
exec(src[:src.index("# the hull, in strakes\n")])                          # colours, meshes, tubes
exec(src[src.index("# things out of the city itself"):src.index("hall = city(")])
exec(src[src.index("# people\ndef pose("):src.index("CROWD = []")])
import mathutils.noise as mn  # noqa: E402
SHIP.name = "map"
random.seed(11)
W = lambda x, y, z=0.0: V((x - 125, 125 - y, z))
PLAZA, FORT, CAMP = (88, 88, 162, 162), (12, 90, 78, 160), (192, 54, 238, 100)
RIVER = [(-60, 20), (-20, 28), (25, 42), (60, 62), (100, 70), (140, 66), (178, 48), (198, 18), (206, -20), (215, -70)]
ROADS = [([(78, 125), (88, 125)], 4), ([(62, 88), (62, 40), (70, 20)], 2), ([(140, 88), (140, 34), (122, 24), (85, 26)], 2), ([(140, 34), (165, 26)], 2),
         ([(112, 162), (112, 246)], 3.4), ([(6, 200), (172, 200)], 3.6), ([(44, 160), (44, 244)], 2.6), ([(162, 112), (192, 84)], 2.6), ([(162, 118), (182, 132), (244, 138)], 2.2),
         ([(172, 200), (196, 176), (196, 134)], 2.2), ([(82, 88), (82, 200)], 2.4), ([(88, 84), (165, 84), (168, 166), (112, 168)], 2.2), ([(206, 77), (214, 77)], 9)]
FIELDS = [(184, 144, 206, 158), (184, 161, 206, 174), (212, 144, 238, 156), (212, 159, 238, 172), (212, 112, 238, 124), (176, 186, 200, 200), (204, 182, 230, 198)]


def seg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


inside = lambda x, y, r, g=0: r[0] - g <= x <= r[2] + g and r[1] - g <= y <= r[3] + g


def height(x, y):
    d = seg(x, y, RIVER)
    z = .5 * mn.noise(V((x * .05, y * .05, 3)))
    out = max(0, -x, x - 250, -y, y - 250)
    if out:
        z += 75 * ease(out / 420) * (1 + mn.noise(V((x * .006, y * .006, 7)))) + 190 * ease((out - 350) / 900) * abs(mn.noise(V((x * .0016, y * .0016, 2)))) * 2
    for r in (PLAZA, FORT, CAMP):
        if inside(x, y, r, 3):
            z = 0
    return z * ease((d - 7) / 10) - 2.6 * ease((9.5 - d) / 5)


SPEC["turf"] = dict(SPEC["stone"], tex="leafy_grass", tint="6f8a3c", mix=.45, scale=.5, bright=1.25, bump=.5, rough=.9)
SPEC["plaster"] = dict(type="plain", color="ddd0b4", rough=.88)
for k_ in ("leaf_r", "leaf_r2", "blossom_r"):
    SPEC[k_] = dict(type="plain", color={"leaf_r": "4f7a2c", "leaf_r2": "5f8a30", "blossom_r": "f0a8c0"}[k_], rough=.7)
SPEC["lantern"] = dict(SPEC["lantern"], emit=.55)
SPEC["log"] = dict(SPEC["bark"], tint="8a6238", bright=2.6, mix=.7)
SPEC["boards"] = dict(SPEC["wood"], tint="a9713f", bright=3.0)
SPEC["thatch"] = dict(SPEC["bark"], tint="c49a4c", mix=.95, bright=3.2, scale=2.4, bump=1.0, rough=.95)
SPEC["soil"] = dict(SPEC["turf"], tint="6b4a30", mix=.98, bright=1.0)
plain("canvas", "d8ccb0", .9), plain("crop", "5f8f2e", .8), plain("bamboo", "6f9a3a", .45), plain("bleaf", "5c8f35", .7), plain("iron", "9aa0a8", .35, .9), plain("glowbox", "ffb640", .5, 0, 1.6), plain("potion", "c01818", .15), plain("blue", "2454b8", .2), plain("rug", "8a1c1c", .9), plain("rope", "8a6a42", .9)


def ground_mat():
    """Grass, trodden earth and paving, mixed by what the map says of each spot."""
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    co = t.nodes.new("ShaderNodeTexCoord")

    def tex(name, k, scale):
        i, p = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMapping")
        i.image = bpy.data.images.load(f"{P}assets/tex/{name}_{k}_1k.jpg", check_existing=True)
        p.inputs["Scale"].default_value = (scale,) * 3
        t.links.new(co.outputs["Object"], p.inputs[0]), t.links.new(p.outputs[0], i.inputs[0])
        return i.outputs[0]

    def mix(f, a, c, how="MIX"):
        x = t.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", how
        for i, q in ((0, f), (6, a), (7, c)):
            if hasattr(q, "node"):
                t.links.new(q, x.inputs[i])
            else:
                x.inputs[i].default_value = q
        return x.outputs[2]
    noise = lambda s, d=5: (lambda n: (setattr(n.inputs["Scale"], "default_value", s), setattr(n.inputs["Detail"], "default_value", d), t.links.new(co.outputs["Object"], n.inputs[0]), n.outputs[0])[-1])(t.nodes.new("ShaderNodeTexNoise"))

    def edge(attr):
        a, s, r = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeMapRange")
        a.attribute_name = attr
        s.operation = "ADD"
        t.links.new(a.outputs["Fac"], s.inputs[0]), t.links.new(noise(.9), s.inputs[1])
        r.inputs[1].default_value, r.inputs[2].default_value = .88, 1.12
        t.links.new(s.outputs[0], r.inputs[0])
        return r.outputs[0]
    grass = tex("leafy_grass", "diff", .32)
    grass = mix(.75, grass, mix(1.0, grass, (1.05, 1.5, .55, 1), "MULTIPLY"))
    grass = mix(noise(.035, 3), mix(1.0, grass, (.50, .72, .42, 1), "MULTIPLY"), mix(1.0, grass, (.86, 1.02, .58, 1), "MULTIPLY"))
    earth = mix(noise(.6), (.20, .135, .078, 1), (.37, .27, .165, 1))
    earth = mix(.5, earth, mix(1.0, earth, tex("castle_wall_slates", "diff", .5), "OVERLAY"))
    col_ = mix(edge("earth"), grass, earth)
    t.links.new(col_, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    bu, bw = t.nodes.new("ShaderNodeBump"), t.nodes.new("ShaderNodeRGBToBW")
    t.links.new(col_, bw.inputs[0]), t.links.new(bw.outputs[0], bu.inputs["Height"]), t.links.new(bu.outputs[0], b.inputs["Normal"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .7, .1
    return haze(m, 3200)


def paving():
    m = bpy.data.materials.new("paving")
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    co, br, i, x, p = [t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "TexBrick", "TexImage", "Mix", "Mapping")]
    br.inputs["Scale"].default_value, br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 1, 1.5, 1.0, .022
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (1.1, 1.08, 1.04, 1), (.7, .7, .72, 1), (.16, .17, .13, 1)
    i.image, i.projection = bpy.data.images.load(P + "assets/tex/large_sandstone_blocks_01_diff_1k.jpg", check_existing=True), "BOX"
    p.inputs["Scale"].default_value = (.17,) * 3
    x.data_type, x.blend_type, x.inputs[0].default_value = "RGBA", "MULTIPLY", 1
    hs = t.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = .25, 1.05
    bu = t.nodes.new("ShaderNodeBump")
    bu.inputs["Distance"].default_value = .03
    for a, c in ((co.outputs["Object"], br.inputs[0]), (co.outputs["Object"], p.inputs[0]), (p.outputs[0], i.inputs[0]), (i.outputs[0], hs.inputs["Color"]), (hs.outputs[0], x.inputs[6]), (br.outputs[0], x.inputs[7]), (x.outputs[2], b.inputs["Base Color"]), (br.outputs[1], bu.inputs["Height"]), (bu.outputs[0], b.inputs["Normal"])):
        t.links.new(a, c)
    bu.invert = True
    b.inputs["Roughness"].default_value = .75
    return haze(m, 3200)


def water():
    m = plain("river", "1d5a58", .06)
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    n, bu = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeBump")
    n.inputs["Scale"].default_value = 90
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .25, .05
    t.links.new(n.outputs[0], bu.inputs["Height"]), t.links.new(bu.outputs[0], b.inputs["Normal"])
    return m


# the land
line = [-1900, -1500, -1150, -860, -620, -440, -310, -220, -150, -100, -70, -48, -32, -20, -10]
xs_ = line + [i for i in range(0, 251)] + [250 - q for q in line[::-1]]
n_ = len(xs_)
vs, earth = [], []
for y in xs_:
    for x in xs_:
        vs.append(W(x, y, height(x, y)))
        k = 0
        if -12 < x < 262 and -12 < y < 262:
            for pts, half_ in ROADS:
                k = max(k, 1.15 - .62 * max(0, seg(x, y, pts) - half_ + 1) / 1.3)
            k = max(k, *[.9 if inside(x, y, f) else 0 for f in FIELDS], .8 if inside(x, y, CAMP, -1) else 0, .62 if inside(x, y, FORT, -1) else 0)
            k = max(k, .42 if (y > 172 and x < 166) else 0, 1.0 - max(0, abs(seg(x, y, RIVER) - 7.5) - .6) * .4)
        earth.append(max(0, k))
land = mesh("land", vs, [(j * n_ + i, (j + 1) * n_ + i, (j + 1) * n_ + i + 1, j * n_ + i + 1) for j in range(n_ - 1) for i in range(n_ - 1)], ground_mat(), True)
land.data.attributes.new("earth", "FLOAT", "POINT").data.foreach_set("value", earth)
v, f = [], []
for i, (x, y) in enumerate(RIVER):
    a, c = V(RIVER[max(0, i - 1)]), V(RIVER[min(len(RIVER) - 1, i + 1)])
    d = (c - a).normalized()
    v += [W(x - d.y * 13, y + d.x * 13, -1.15), W(x + d.y * 13, y - d.x * 13, -1.15)]
mesh("river", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(RIVER) - 1)], water(), True)


# ------------------------------------------------------------------ building kit
class Kit:
    """Boxes and tiles gathered into one mesh, so that a house can stand many times."""
    def __init__(s):
        s.v, s.f, s.m, s.names = [], [], [], []

    def add(s, v, f, m):
        if m not in s.names:
            s.names.append(m)
        n, k = len(s.v), s.names.index(m)
        s.v += [tuple(q) for q in v]
        s.f += [tuple(n + i for i in q) for q in f]
        s.m += [k] * len(f)

    def box(s, x0, y0, z0, x1, y1, z1, m):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        s.add([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)

    def rod(s, a, b, r, m, n=8):
        a, b = V(a), V(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = [(u * math.cos(math.tau * i / n) + w * math.sin(math.tau * i / n)) * r for i in range(n)]
        s.add([a + q for q in ring] + [b + q for q in ring], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], m)

    def turn(s, prof, at, m, n=16):
        v = [(at[0] + r * math.cos(math.tau * i / n), at[1] + r * math.sin(math.tau * i / n), at[2] + z) for r, z in prof for i in range(n)]
        s.add(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)], m)

    def wall(s, a, b, z0, z1, holes, m="plaster", t=.2):
        """A straight wall from a to b with holes (from, to, low, high), framed in dark wood, latticed if high off the floor."""
        ax = a[1] == b[1]
        L_ = (b[0] - a[0]) if ax else (b[1] - a[1])
        sign, L_ = (1, L_) if L_ > 0 else (-1, -L_)

        def bit(u0, u1, q0, q1, m, t=t):
            if u1 - u0 > .01 and q1 - q0 > .01:
                if ax:
                    s.box(a[0] + sign * u0, a[1] - t / 2, q0, a[0] + sign * u1, a[1] + t / 2, q1, m)
                else:
                    s.box(a[0] - t / 2, a[1] + sign * u0, q0, a[0] + t / 2, a[1] + sign * u1, q1, m)
        u = 0
        for h0, h1, q0, q1 in sorted(holes):
            bit(u, h0, z0, z1, m), bit(h0, h1, z0, z0 + q0, m), bit(h0, h1, z0 + q1, z1, m)
            for e in (h0 - .07, h1 - .03):
                bit(e, e + .1, z0 + q0, z0 + q1, "dark", t + .1)
            bit(h0 - .12, h1 + .12, z0 + q1 - .05, z0 + q1 + .09, "dark", t + .12)
            if q0 > .3:
                bit(h0 - .12, h1 + .12, z0 + q0 - .09, z0 + q0 + .02, "dark", t + .16)
                for k in range(1, 5):
                    e = h0 + (h1 - h0) * k / 5
                    bit(e - .02, e + .02, z0 + q0, z0 + q1, "red", .05)
                for k in range(1, 4):
                    e = z0 + q0 + (q1 - q0) * k / 4
                    bit(h0, h1, e - .02, e + .02, "red", .05)
            u = h1
        bit(u, L_, z0, z1, m)

    def gable(s, w, d, z, rise, m, over=.95, rough=False):
        """A roof with a ridge along x, hollow as a saddle, its corners swept up, its tiles in rolls."""
        X, Y = w / 2 + over, d / 2 + over
        nx, ny = (int(2 * X / .075), 12) if not rough else (40, 8)
        for side_ in (1, -1):
            v, f = [], []
            for i in range(nx + 1):
                x = -X + 2 * X * i / nx
                for j in range(ny + 1):
                    k = j / ny
                    q = z + rise * (1 - k) ** 1.45 + .42 * abs(x / X) ** 5 * (.35 + .65 * k ** 2)
                    q += (.035 * abs(math.sin(math.pi * x / .3)) if not rough else .07 * mn.noise(V((x * 2, k * 6, side_))))
                    v.append((x, side_ * Y * k, q - over * .28 * k))
            for i in range(nx):
                for j in range(ny):
                    a = i * (ny + 1) + j
                    f.append((a, a + 1, a + ny + 2, a + ny + 1)[::side_])
            s.add(v, f, m)
            s.add([(x, y, q - .12) for x, y, q in v[::1]], [q[::-1] for q in f[::1]], "dark")
            e = [v[i * (ny + 1) + ny] for i in range(0, nx + 1, max(1, nx // 24))]
            for p, q in zip(e, e[1:]):
                s.rod((p[0], p[1], p[2] - .06), (q[0], q[1], q[2] - .06), .075, "dark" if rough else "gold", 6)
        for i in range(24):
            x0, x1 = -X + 2 * X * i / 24, -X + 2 * X * (i + 1) / 24
            lift = lambda x: z + rise + .42 * .35 * abs(x / X) ** 5
            s.add([(x, y, lift(x) + h) for x in (x0, x1) for y in (-.13, .13) for h in (-.05, .3)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)], "thatch" if rough else "ridge")
        if not rough:
            for q in (1, -1):
                pts = [(q * (X - .1), 0, z + rise + .3), (q * (X + .25), 0, z + rise + .55), (q * (X + .35), 0, z + rise + .95), (q * (X + .15), 0, z + rise + 1.15)]
                for a, b in zip(pts, pts[1:]):
                    s.rod(a, b, .09, "gold", 6)
        for q in (1, -1):                                    # the gable's own wall
            n = 10
            v = [(q * w / 2, d / 2 * (2 * j / n - 1), z + rise * (1 - abs(2 * j / n - 1) * (d / 2) / Y) ** 1.45 - over * .28 * abs(2 * j / n - 1) * (d / 2) / Y - .1) for j in range(n + 1)]
            s.add([(q * w / 2, -d / 2, z - .3), (q * w / 2, d / 2, z - .3)] + v, [tuple([0, 1] + [n + 2 - j for j in range(n + 1)])[::q]], "plaster")

    def hip(s, w, d, z, rise, m, over=1.1):
        X, Y = w / 2 + over, d / 2 + over
        for s_ in range(4):
            v, f = [], []
            A, B = (X, Y) if s_ % 2 == 0 else (Y, X)
            n, r = int(2 * A / .075), 12
            for j in range(r + 1):
                k = j / r
                for i in range(n + 1):
                    u = -1 + 2 * i / n
                    q = z + rise * (1 - k) ** 1.5 + .55 * k ** 3 * abs(u) ** 4 - over * .28 * k + .03 * abs(math.sin(math.pi * u * A * k / .3))
                    p = (u * A * k, -B * k)
                    for _ in range(s_):
                        p = (-p[1], p[0])
                    v.append((p[0], p[1], q))
            for j in range(r):
                for i in range(n):
                    a = j * (n + 1) + i
                    f.append((a, a + n + 1, a + n + 2, a + 1))
            s.add(v, f, m)
            s.add([(x, y, q - .12) for x, y, q in v], [q[::-1] for q in f], "dark")
            for a, b in zip([v[j * (n + 1)] for j in range(r)], [v[(j + 1) * (n + 1)] for j in range(r)]):
                s.rod((a[0], a[1], a[2] + .06), (b[0], b[1], b[2] + .06), .1, "ridge", 6)
            e = v[r * (n + 1):][::max(1, n // 20)]
            for a, b in zip(e, e[1:]):
                s.rod((a[0], a[1], a[2] - .06), (b[0], b[1], b[2] - .06), .07, "gold", 6)
        s.turn([(.0, 0), (.25, .05), (.16, .3), (.3, .55), (.2, .8), (.06, 1.0), (0, 1.5)], (0, 0, z + rise - .1), "gold")

    def done(s, name):
        d = bpy.data.meshes.new(name)
        d.from_pydata(s.v, [], s.f)
        for n in s.names:
            d.materials.append(mat(n))
        d.polygons.foreach_set("material_index", s.m)
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
        d.set_sharp_from_angle(angle=math.radians(38))
        d.update()
        return d


def put(d, x, y, turn=0, size=1.0, z=None):
    o = bpy.data.objects.new(d.name, d)
    col.objects.link(o)
    o.location, o.rotation_euler.z, o.scale = W(x, y, height(x, y) if z is None else z), math.radians(turn), (size,) * 3
    return o


FL = 3.5                                                    # one storey


def house(w, d, floors, roof, shop=False):
    """Its door is to -Y. Every one can be entered: a hall, a back room, a stair, a second way out."""
    k = Kit()
    k.box(-w / 2 - .25, -d / 2 - .25, -1.2, w / 2 + .25, d / 2 + .25, .18, "stone")
    k.box(-w / 2, -d / 2, .18, w / 2, d / 2, .24, "boards")
    k.box(-1.2, -d / 2 - .75, -.6, 1.2, -d / 2 - .2, .1, "stone")
    for lv in range(floors):
        z = .24 + lv * FL
        win = [(w * .10, w * .10 + 1.5, .95, 2.45), (w * .90 - 1.5, w * .90, .95, 2.45)]
        k.wall((-w / 2, -d / 2), (w / 2, -d / 2), z, z + FL - .1, win + ([(w / 2 - .95, w / 2 + .95, 0, 2.75)] if lv == 0 else [(w / 2 - .8, w / 2 + .8, .95, 2.45)]))
        k.wall((-w / 2, d / 2), (w / 2, d / 2), z, z + FL - .1, [(w * .72 - .7, w * .72 + .7, 0, 2.6)] if lv == 0 else [(w * .25, w * .25 + 1.4, .95, 2.45), (w * .7, w * .7 + 1.4, .95, 2.45)])
        for q in (1, -1):
            k.wall((q * w / 2, -d / 2), (q * w / 2, d / 2), z, z + FL - .1, [(d * .2, d * .2 + 1.4, .95, 2.45)] + ([(d * .66, d * .66 + 1.3, .95, 2.45)] if lv else []))
        k.box(-w / 2 - .14, -d / 2 - .14, z, w / 2 + .14, -d / 2 - .09, z + .5, "stone2"), k.box(-1.0, -d / 2 - .2, z, 1.0, -d / 2 + .15, z + .012, "dark")
        for x in (-w / 2, -w / 2 + w * .36, w / 2 - w * .36, w / 2):
            for y in (-d / 2, d / 2):
                k.box(x - .13, y - .15, z, x + .13, y + .15, z + FL - .1, "red")
        for y in (-d / 2, d / 2):
            k.box(-w / 2 - .2, y - .16, z + FL - .36, w / 2 + .2, y + .16, z + FL - .08, "dark")
            k.box(-w / 2 - .2, y - .18, z + FL - .44, w / 2 + .2, y + .18, z + FL - .38, "gold")
        for x in (-w / 2, w / 2):
            k.box(x - .16, -d / 2 - .2, z + FL - .36, x + .16, d / 2 + .2, z + FL - .08, "dark")
        # the wall between hall and back room, with its doorway
        k.wall((-w / 2 + .1, d * .17), (w / 2 - .1, d * .17), z, z + FL - .1, [(w * .62, w * .62 + 1.5, 0, 2.5)], "plaster", .16)
    if floors > 1:                                           # upper floor with the hole of the stair, along the left wall
        z, sx = .24 + FL, -w / 2 + .15
        k.box(-w / 2 + 1.55, -d / 2, z - .22, w / 2, d / 2, z, "boards"), k.box(-w / 2, -d / 2, z - .22, -w / 2 + 1.55, -d / 2 + .9, z, "boards"), k.box(-w / 2, d * .17, z - .22, -w / 2 + 1.55, d / 2, z, "boards")
        n, y0, y1 = 14, -d / 2 + 1.0, d * .17 - .15
        for i in range(n):
            a = y0 + (y1 - y0) * i / n
            k.box(sx, a, .24 + FL * i / n, sx + 1.3, a + (y1 - y0) / n + .03, .24 + FL * (i + 1) / n, "dark" if i % 2 else "wood")
        for i in range(0, n + 1, 3):
            a = y0 + (y1 - y0) * i / n
            k.box(sx + 1.3, a - .05, .24 + FL * i / n, sx + 1.4, a + .05, .24 + FL * i / n + 1.05, "red")
        k.rod((sx + 1.35, y0, 1.29), (sx + 1.35, y1, 1.29 + FL), .05, "red")
        v, f = [], []                                        # a skirt of tiles between the storeys
        nx = int((w + 1.6) / .075)
        for i in range(nx + 1):
            x = -w / 2 - .8 + (w + 1.6) * i / nx
            for j in range(5):
                v.append((x, -d / 2 - .1 - 1.15 * j / 4, z + .25 - .62 * (j / 4) ** .8 + .03 * abs(math.sin(math.pi * x / .3)) + .2 * abs(x / (w / 2 + .8)) ** 6 * j / 4))
        for i in range(nx):
            for j in range(4):
                a = i * 5 + j
                f.append((a, a + 1, a + 6, a + 5))
        k.add(v, f, roof), k.add([(x, y, q - .1) for x, y, q in v], [q[::-1] for q in f], "dark")
        k.rod((-w / 2 - .8, -d / 2 - 1.25, z - .42), (w / 2 + .8, -d / 2 - 1.25, z - .42), .06, "gold")
    top = .24 + floors * FL
    k.gable(w, d, top - .05, d * .30, roof, rough=roof == "thatch")
    if floors == 1 or True:
        k.box(-w / 2, -d / 2, top - .2, w / 2, d / 2, top - .1, "boards")
    for q in (1, -1):                                        # the door's leaves, open; a lantern each side
        a = math.radians(100)
        p = V((q * .93, -d / 2 - .1, 0))
        e = p + V((q * math.cos(a) * -.9, -math.sin(a) * .9, 0))
        u = (e - p).cross(V((0, 0, 1))).normalized() * .035
        k.add([(*(p + u).xy, .26), (*(e + u).xy, .26), (*(e - u).xy, .26), (*(p - u).xy, .26), (*(p + u).xy, 2.95), (*(e + u).xy, 2.95), (*(e - u).xy, 2.95), (*(p - u).xy, 2.95)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "red")
        x = q * 1.55
        k.rod((x, -d / 2 - .1, 3.0), (x, -d / 2 - .55, 3.0), .03, "dark", 6), k.rod((x, -d / 2 - .5, 3.0), (x, -d / 2 - .5, 2.85), .015, "dark", 6)
        k.turn([(0, 0), (.1, .01), (.19, .12), (.21, .25), (.19, .38), (.1, .49), (0, .5)], (x, -d / 2 - .5, 2.35), "lantern")
    if shop:                                                 # a cloth over the front
        v = [(x, -d / 2 - .1 - 2.1 * j / 4, 3.25 - .85 * j / 4 - .12 * math.sin(math.pi * j / 4)) for x in (-w / 2 + .1, 0, w / 2 - .1) for j in range(5)]
        k.add(v, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(2) for j in range(4)], shop)
        for x in (-w / 2 + .2, w / 2 - .2):
            k.rod((x, -d / 2 - 2.1, -.5), (x, -d / 2 - 2.1, 2.5), .05, "dark")
    return k.done("house")


plain("cloth_b", "2a5fa8", .85), plain("cloth_a", "c98a2e", .85)
H = {"a": house(10, 8, 2, "slate"), "b": house(9, 7.5, 1, "slate"), "c": house(11, 8.5, 2, "jade"), "d": house(9, 7.5, 1, "slate", "cloth_b"), "e": house(10, 8, 2, "slate", "cloth_a"), "f": house(8, 7, 1, "jade"), "t": house(9, 7, 1, "thatch"), "r": house(13, 11, 1, "slate"), "v": house(8.5, 7, 2, "slate")}
print("WHO houses made", flush=True)
TAKEN = []


def home(kind, x, y, turn, r=7.0):
    TAKEN.append((x, y, r))
    return put(H[kind], x, y, turn)


# ------------------------------------------------------------------ Dragon Plaza
def boundary(k, pts, h=3.0, gap=()):
    """A cream wall under tiles."""
    for a, b in zip(pts, pts[1:]):
        k.wall(a, b, -.6, h, [], "plaster", .5)
        ax = a[1] == b[1]
        lo, hi = (min(a[0], b[0]), max(a[0], b[0])) if ax else (min(a[1], b[1]), max(a[1], b[1]))
        c = a[1] if ax else a[0]
        fit = lambda u0, v0, z0, u1, v1, z1, m: k.box(u0, v0, z0, u1, v1, z1, m) if ax else k.box(v0, u0, z0, v1, u1, z1, m)
        fit(lo, c - .32, -.6, hi, c + .32, .7, "stone2"), fit(lo, c - .3, h - .05, hi, c + .3, h + .08, "red")
        n = int((hi - lo) / .1)
        v, f = [], []
        for i in range(n + 1):
            u = lo + (hi - lo) * i / n
            for q, z in ((-.62, h + .08), (-.3, h + .28), (0, h + .55), (.3, h + .28), (.62, h + .08)):
                z += .03 * abs(math.sin(math.pi * u / .3))
                v.append((u, c + q, z) if ax else (c + q, u, z))
        for i in range(n):
            for j in range(4):
                e = i * 5 + j
                f.append((e, e + 1, e + 6, e + 5)[::1 if not ax else -1])
        k.add(v, f, "slate")


def gate(k, x, y, ax, wide=6.0):
    """Two red posts, a beam and a little roof."""
    for q in (1, -1):
        px, py = (x + q * wide / 2, y) if ax else (x, y + q * wide / 2)
        k.box(px - .35, py - .35, -.6, px + .35, py + .35, 5.0, "red"), k.box(px - .5, py - .5, -.6, px + .5, py + .5, .7, "marble")
    for z, t in ((4.4, .28), (3.8, .2)):
        a, b = ((x - wide / 2 - .9, y - t), (x + wide / 2 + .9, y + t)) if ax else ((x - t, y - wide / 2 - .9), (x + t, y + wide / 2 + .9))
        k.box(*a, z, *b, z + .4, "red"), k.box(a[0] - .02, a[1] - .02, z + .14, b[0] + .02, b[1] + .02, z + .24, "gold")


K0 = Kit()
L0 = lambda x, y: (x - 125, 125 - y)
x0, y0, x1, y1 = PLAZA
for a, b in (((x0, y0), (137, y0)), ((143, y0), (x1, y0)), ((x1, y0), (x1, 109)), ((x1, 115), (x1, y1)), ((x1, y1), (115, y1)), ((109, y1), (x0, y1)), ((x0, y1), (x0, 128)), ((x0, 122), (x0, y0))):
    boundary(K0, [L0(*a), L0(*b)])
for x, y, ax in ((140, y0, 1), (x1, 112, 0), (112, y1, 1), (x0, 125, 0)):
    gate(K0, *L0(x, y), ax)
put(K0.done("plaza wall"), 125, 125, z=0)
pave = paving()
sheet = lambda a, b, c, d, z, m: mesh("floor", [W(a, d, z), W(c, d, z), W(c, b, z), W(a, b, z)], [(0, 1, 2, 3)], m)
sheet(x0, y0, x1, y1, .10, pave)
SPEC["band"] = dict(SPEC["wall"], tint="5c5a5e", bright=.8)
for a, b, c, d in ((107, 107, 143, 110), (107, 140, 143, 143), (107, 110, 110, 140), (140, 110, 143, 140)):
    sheet(a, b, c, d, .115, "band")
place(city("pond"), W(125, 125, .1), 0, 1.25)
for n, x, y, t in (("hall_slate_e", 97, 112, 0), ("hall_slate_s", 124, 97, 0), ("hall_jade_e", 153, 128, 180), ("hall_jade_s", 128, 153, 180)):
    place(city(n), W(x, y, .1), t, 1.08)
home("r", 97, 153, 90), home("r", 153, 97, -90), home("r", 153, 153, 180)
for o in col.objects:
    if o.name.startswith("house"):
        o.location.z = .1
p_ = Kit()                                                   # the pavilion at the head of the square
p_.box(-4.6, -4.6, -.6, 4.6, 4.6, .9, "marble")
for i in range(4):
    p_.box(-1.6, -4.6 - .4 * (4 - i), -.5, 1.6, -4.5 - .4 * (3 - i), .9 - .22 * (4 - i) + .1, "stone")
for x in (-3.4, 3.4):
    for y in (-3.4, 3.4):
        p_.rod((x, y, .9), (x, y, 5.6), .24, "red", 14), p_.turn([(.42, 0), (.42, .2), (.3, .35)], (x, y, .9), "marble")
for y in (-3.4, 3.4):
    p_.box(-3.9, y - .15, 5.0, 3.9, y + .15, 5.5, "teal"), p_.box(-3.9, y - .17, 5.45, 3.9, y + .17, 5.55, "gold"), p_.box(y - .15, -3.9, 5.0, y + .15, 3.9, 5.5, "teal")
p_.hip(7.2, 7.2, 5.6, 3.6, "slate")
PAV = p_.done("pavilion")
put(PAV, 98, 98, 45, z=.1)

# ------------------------------------------------------------------ the fortress
F = Kit()
x0, y0, x1, y1 = FORT
HI, TH = 7.5, 3.4


def rampart(a, b):
    ax = a[1] == b[1]
    lo, hi = (min(a[0], b[0]), max(a[0], b[0])) if ax else (min(a[1], b[1]), max(a[1], b[1]))
    c = a[1] if ax else a[0]
    fit = lambda u0, v0, z0, u1, v1, z1, m: F.box(u0, v0, z0, u1, v1, z1, m) if ax else F.box(v0, u0, z0, v1, u1, z1, m)
    fit(lo, c - TH / 2, -1, hi, c + TH / 2, HI - .3, "wall"), fit(lo, c - TH / 2 - .25, -1, hi, c + TH / 2 + .25, .9, "stone2"), fit(lo, c - TH / 2 - .12, HI - .5, hi, c + TH / 2 + .12, HI + .03, "stone2")
    u = lo
    while u < hi - .5:
        for v_ in (c - TH / 2, c + TH / 2 - .5):
            fit(u, v_, HI, min(u + 1.2, hi), v_ + .5, HI + 1.25, "wall")
            fit(min(u + 1.2, hi), v_, HI, min(u + 2.1, hi), v_ + .5, HI + .5, "wall")
        u += 2.1


C0 = ((x0 + x1) / 2, (y0 + y1) / 2)
Lf = lambda x, y: (x - C0[0], C0[1] - y)
GY = 125
for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, GY - 3.2)), ((x1, GY + 3.2), (x1, y1))):
    rampart(Lf(*a), Lf(*b))
gx, gy = Lf(x1, GY)
F.box(gx - TH / 2, gy - 3.3, 5.0, gx + TH / 2, gy + 3.3, HI, "wall")
for i in range(12):                                          # the arch
    a0, a1 = math.pi * i / 12, math.pi * (i + 1) / 12
    for xx in (gx - TH / 2 - .06, gx + TH / 2 + .06):
        pts = [(xx, gy + r * math.cos(a), 2.2 + r * math.sin(a)) for a, r in ((a0, 2.7), (a1, 2.7), (a1, 3.35), (a0, 3.35))]
        F.add(pts, [(0, 1, 2, 3)], "stone2"), F.add(pts, [(3, 2, 1, 0)], "stone2")
for q in (1, -1):
    F.box(gx - TH / 2, gy + q * 2.7, 0, gx + TH / 2, gy + q * 3.3, 5, "wall")
tower = Kit()
tower.box(-3.4, -3.4, -1, 3.4, 3.4, 10, "wall"), tower.box(-3.7, -3.7, -1, 3.7, 3.7, 1.1, "stone2"), tower.box(-3.65, -3.65, 9.5, 3.65, 3.65, 10.1, "stone2")
for x in (-2.7, 2.7):
    for y in (-2.7, 2.7):
        tower.box(x - .18, y - .18, 10, x + .18, y + .18, 13.4, "red")
for y in (-3.2, 3.2):
    tower.box(-3.3, y - .2, 10, 3.3, y + .2, 11.1, "wall"), tower.box(y - .2, -3.3, 10, y + .2, 3.3, 11.1, "wall")
tower.box(-3, -3, 13.0, 3, 3, 13.5, "dark")
tower.hip(6.2, 6.2, 13.5, 2.8, "slate")
TW = tower.done("tower")
fort = put(F.done("fort"), *C0, z=0)
for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
    put(TW, x, y, z=0)
gh = Kit()                                                   # the house over the gate
gh.box(-5.2, -2.6, 0, 5.2, 2.6, .3, "stone2")
gh.wall((-4.6, -2), (4.6, -2), .3, 3.6, [(1, 2.6, .8, 2.5), (3.8, 5.4, 0, 2.6), (6.6, 8.2, .8, 2.5)]), gh.wall((-4.6, 2), (4.6, 2), .3, 3.6, [(1, 2.6, .8, 2.5), (3.8, 5.4, 0, 2.6), (6.6, 8.2, .8, 2.5)])
for q in (-4.6, 4.6):
    gh.wall((q, -2), (q, 2), .3, 3.6, [(1.2, 2.8, 0, 2.6)])
for x in (-4.6, -1.6, 1.6, 4.6):
    for y in (-2, 2):
        gh.box(x - .15, y - .17, .3, x + .15, y + .17, 3.6, "red")
gh.hip(9.6, 4.8, 3.6, 2.6, "slate")
put(gh.done("gatehouse"), x1, GY, 90, z=HI)
place(city("hall_main"), W(30, 125, .05), 90, 1.15)
TAKEN += [(30, 125, 12)]
home("c", 40, 101, 0), home("b", 58, 101, 0), home("a", 40, 149, 180), home("b", 58, 149, 180)
sheet(x0 + 2, GY - 4, x1, GY + 4, .07, pave), sheet(42, 112, 66, 138, .06, pave)
st = Kit()                                                   # steps up to the rampart
for i in range(20):
    st.box(.5 * i, 0, -.5, .5 * i + .5, 2, HI * (i + 1) / 20, "stone2")
S_ = st.done("steps")
put(S_, 20, 93.8, 0, z=0), put(S_, 70, 156.2, 180, z=0)

# ------------------------------------------------------------------ bridges
def bridge(x, y, turn, L=24, wd=5.0):
    k = Kit()
    n = 24
    zf = lambda u: 2.3 * (1 - (2 * u / L) ** 2) + .15
    for i in range(n):
        a, b = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        za, zb = zf(a), zf(b)
        arch = lambda u: max(-3.2, -3.4 + 4.5 * math.sqrt(max(0, 1 - (u / (L * .32)) ** 2)))
        la, lb = min(za - .5, arch(a)), min(zb - .5, arch(b))
        k.add([(s * wd / 2, a, z) for s in (-1, 1) for z in (la, za)] + [(s * wd / 2, b, z) for s in (-1, 1) for z in (lb, zb)], [(0, 1, 5, 4), (2, 6, 7, 3), (1, 3, 7, 5), (0, 4, 6, 2)], "marble")
        for s in (-1, 1):
            k.add([(s * (wd / 2 - .12 + q), u, z + h) for q in (0, .2) for u, z in ((a, za), (b, zb)) for h in (0, .85)], [(0, 1, 3, 2), (4, 6, 7, 5), (1, 5, 7, 3)], "marble")
            if i % 3 == 0:
                k.box(s * (wd / 2) - .2, a - .2, za, s * (wd / 2) + .2, a + .2, za + 1.25, "marble"), k.turn([(.0, 0), (.2, .05), (.22, .2), (.1, .36), (0, .4)], (s * wd / 2, a, za + 1.25), "marble", 12)
    put(k.done("bridge"), x, y, turn, z=0)


bridge(62, 63, 0), bridge(140, 66, 0)

# ------------------------------------------------------------------ bamboo, village, camp, farms, town
b_ = Kit()
for i in range(9):
    a, r = random.uniform(0, 6.3), random.uniform(0, .8)
    x, y, hh, lx, ly = r * math.cos(a), r * math.sin(a), random.uniform(7, 11), random.uniform(-.9, .9), random.uniform(-.9, .9)
    pts = [V((x + lx * t * t, y + ly * t * t, hh * t)) for t in (0, .25, .5, .75, 1)]
    for p, q in zip(pts, pts[1:]):
        b_.rod(p, q, .055, "bamboo", 6)
    for j in range(46):
        t = random.uniform(.38, 1)
        p = V((x + lx * t * t, y + ly * t * t, hh * t))
        a = random.uniform(0, 6.3)
        d = V((math.cos(a), math.sin(a), random.uniform(-.5, .25))) * random.uniform(.5, 1.3)
        w_ = V((-math.sin(a), math.cos(a), 0)) * .11
        for c in (.45, .75, 1):
            e = p + d * c
            b_.add([e - w_ * .3, e + d * .2 + w_, e + d * .5 + V((0, 0, -.25)), e + d * .2 - w_], [(0, 1, 2, 3)], "bleaf")
BAM = b_.done("bamboo")
n = 0
while n < 330:
    x, y = random.uniform(22, 128), random.uniform(6, 84)
    if seg(x, y, RIVER) < 9.5 or min(seg(x, y, p) - q for p, q in ROADS) < 1.6 or (x > 78 and y < 57) or (x > 92 and y > 74) or mn.noise(V((x * .05, y * .05, 31))) < -.12:
        continue
    put(BAM, x, y, random.uniform(0, 360), random.uniform(.8, 1.25))
    n += 1
fence_ = Kit()
for i in range(5):
    fence_.rod((i * .8, 0, -.3), (i * .8, 0, 1.15), .055, "log", 6)
for z in (.45, .9):
    fence_.rod((-.1, 0, z), (3.3, 0, z + .04), .045, "log", 6)
FEN = fence_.done("fence")


def fenced(r, gaps=()):
    for x in range(int(r[0]), int(r[2]) - 2, 3):
        for y in (r[1], r[3]):
            if not any(math.hypot(x + 1.5 - a, y - b) < 2.6 for a, b in gaps):
                put(FEN, x, y)
    for y in range(int(r[1]) + 3, int(r[3]) + 1, 3):
        for x in (r[0], r[2]):
            if not any(math.hypot(x - a, y - 1.5 - b) < 2.6 for a, b in gaps):
                put(FEN, x, y, 90)


for kd, x, y, t in (("v", 124, 14, 0), ("f", 104, 16, 8), ("b", 88, 15, -6), ("f", 92, 36, 176), ("v", 112, 38, 182), ("b", 152, 14, 4), ("f", 158, 38, 200), ("v", 172, 20, -30), ("b", 126, 40, 178)):
    home(kd, x, y, t)
fenced((98, 8, 134, 21), [(104, 21), (124, 21), (119, 21)]), fenced((146, 7, 163, 21), [(152, 21), (155, 21)])
# the camp
x0, y0, x1, y1 = CAMP
pal = Kit()
for i in range(9):
    h = 3.6 + random.uniform(-.25, .25)
    pal.rod((i * .34, 0, -.6), (i * .34, 0, h), .16, "log", 7), pal.turn([(.16, 0), (0, .45)], (i * .34, 0, h), "log", 7)
pal.rod((-.1, .16, 2.4), (2.9, .16, 2.4), .07, "log", 6)
PAL = pal.done("palisade")
for i in range(int((x1 - x0) / 3.06)):
    put(PAL, x0 + i * 3.06, y0, z=0), put(PAL, x0 + i * 3.06, y1, z=0)
for i in range(int((y1 - y0) / 3.06)):
    y = y0 + (i + 1) * 3.06
    put(PAL, x1, y, 90, z=0)
    if abs(y - 1.5 - 84) > 4.2:
        put(PAL, x0, y, 90, z=0)
tent = Kit()
tent.turn([(3.1, 0), (3.1, 1.7), (3.35, 1.65), (1.7, 3.1), (.12, 4.3), (0, 4.3)], (0, 0, 0), "canvas", 24)
tent.turn([(3.14, 1.45), (3.14, 1.7)], (0, 0, 0), "red", 24), tent.rod((0, 0, 4), (0, 0, 5.3), .05, "dark"), tent.box(0, -.02, 4.7, .9, .02, 5.2, "red")
tent.add([(-.8, -3.0, 0), (.8, -3.0, 0), (.35, -3.02, 1.66), (-.35, -3.02, 1.66)], [(0, 1, 2, 3)], "dark")
TEN = tent.done("tent")
for x, y, t in ((203, 61, 20), (213, 60, 0), (224, 62, -15), (231, 72, -70), (230, 84, -100)):
    put(TEN, x, y, t, z=0), TAKEN.append((x, y, 4))
wt = Kit()
for x in (-1.5, 1.5):
    for y in (-1.5, 1.5):
        wt.rod((x * 1.25, y * 1.25, -.4), (x, y, 8.6), .14, "log")
for z in (2.2, 4.4):
    for q in (1, -1):
        wt.rod((-1.8, q * 1.75, z - 1.8), (1.7, q * 1.6, z), .07, "log", 6), wt.rod((q * 1.75, -1.8, z - 1.8), (q * 1.6, 1.7, z), .07, "log", 6)
wt.box(-2, -2, 5.6, 2, 2, 5.8, "wood")
for q in (-1.9, 1.9):
    wt.box(-2, q - .06, 5.8, 2, q + .06, 6.7, "wood"), wt.box(q - .06, -2, 5.8, q + .06, 2, 6.7, "wood")
wt.hip(3.6, 3.6, 8.5, 1.7, "thatch", .6)
for i in range(13):
    wt.rod((-.35, -2.05 - .05 * (12 - i), .2 + .45 * i), (.35, -2.05 - .05 * (12 - i), .2 + .45 * i), .04, "log", 6)
for q in (-.35, .35):
    wt.rod((q, -2.75, -.3), (q, -2.05, 6.2), .05, "log", 6)
WT = wt.done("watch")
put(WT, 197, 75, 90, z=0), put(WT, 233, 59, 200, z=0), put(WT, 72, 74, 0), put(WT, 206, 128, 0)
dum = city("training_dummy")
DUM = [(o.data, o.matrix_world.copy()) for o in dum if o.type == "MESH"]
for o in dum:
    bpy.data.objects.remove(o)
for i in range(12):
    stand(DUM, W(210 + 3.4 * (i % 4), 80 + 4 * (i // 4)), -90, 1)
for i in range(6):
    stand(DUM, W(46 + 4 * (i % 3), 117 if i < 3 else 133), 90, 1)


# farms
cart = Kit()
cart.box(-1.1, -1.9, .85, 1.1, 1.7, 1.0, "wood")
for q in (-1.1, 1.1):
    cart.box(q - .05, -1.9, 1.0, q + .05, 1.7, 1.5, "wood"), cart.rod((q * .75, 1.7, .9), (q * .6, 4.1, .75), .06, "log", 6)
    for i in range(20):
        a, b = math.tau * i / 20, math.tau * (i + 1) / 20
        cart.rod((q * 1.2, math.cos(a) * .8 - .3, .78 + math.sin(a) * .8), (q * 1.2, math.cos(b) * .8 - .3, .78 + math.sin(b) * .8), .07, "dark", 6)
        if i % 4 == 0:
            cart.rod((q * 1.2, -.3, .78), (q * 1.2, math.cos(a) * .8 - .3, .78 + math.sin(a) * .8), .045, "wood", 6)
cart.rod((-1.35, -.3, .78), (1.35, -.3, .78), .08, "dark", 8)
v = [(1.1 * math.cos(a), y, 1.45 + 1.15 * math.sin(a)) for y in (-1.9, -.1, 1.6) for a in [math.pi * i / 10 for i in range(11)]]
cart.add(v, [(i * 11 + j, i * 11 + j + 1, i * 11 + j + 12, i * 11 + j + 11) for i in range(2) for j in range(10)], "canvas")
CART = cart.done("cart")
for x, y, t in ((186, 128, 70), (209, 176, 20), (170, 106, 130), (85, 172, 30), (128, 172, 95), (62, 96, 0), (177, 196, -40)):
    put(CART, x, y, t), TAKEN.append((x, y, 3))
row = Kit()
for i in range(20):
    for j in range(5):
        a = random.uniform(0, 6.3)
        d = V((math.cos(a) * .16, math.sin(a) * .16, .34 + random.uniform(-.08, .14)))
        p = V((i * .5 + random.uniform(-.1, .1), 0, .18))
        w_ = V((-math.sin(a), math.cos(a), 0)) * .07
        row.add([p, p + d * .6 + w_, p + d * 1.3, p + d * .6 - w_], [(0, 1, 2, 3)], "crop")
row.add([(0, -.42, 0), (10, -.42, 0), (10, 0, .24), (0, 0, .24), (10, .42, 0), (0, .42, 0)], [(0, 1, 2, 3), (3, 2, 4, 5)], "soil")
ROW = row.done("row")
for r in FIELDS:
    for i in range(int((r[2] - r[0]) // 10)):
        for j in range(int((r[3] - r[1]) / 1.15)):
            put(ROW, r[0] + 1 + 10 * i, r[1] + .8 + 1.15 * j, size=1)
    fenced((r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1), [((r[0] + r[2]) / 2, r[3] + 1)])
for x, y, t in ((190, 120, 0), (203, 116, 10), (222, 132, 180), (240, 180, -90), (172, 178, 30)):
    home("t", x, y, t)
hay = Kit()
hay.turn([(1.5, 0), (1.65, .7), (1.2, 1.6), (.35, 2.4), (0, 2.5)], (0, 0, 0), "thatch", 18)
HAY = hay.done("hay")
for x, y in ((197, 124), (199, 126.5), (181, 139), (229, 128), (244, 174), (178, 173)):
    put(HAY, x, y), TAKEN.append((x, y, 2))

# the town and its market
ROWS = [(190.5, 0, (12, 25, 58, 72, 92, 126, 139, 153)), (209.5, 180, (18, 32, 58, 71, 84, 98, 127, 141, 156)), (176, 0, (14, 28, 60, 128, 143)), (225, 180, (12, 26, 58, 74, 92, 128, 144)), (238, 0, (20, 34, 60, 96, 130))]
kinds = "aebdcbedavbe"
i = 0
for y, t, xs2 in ROWS:
    for x in xs2:
        home(kinds[i % 12], x + random.uniform(-.8, .8), y + random.uniform(-.5, .5), t + random.uniform(-4, 4))
        i += 1
GOODS = {n: [(o.data, o.matrix_world.copy()) for o in city(n) if o.type == "MESH"] for n in ("stall_amber", "stall_blue", "stall_red", "crate", "barrel", "stone_lantern")}
for o in list(bpy.data.objects):                             # the patterns themselves do not stand in the scene
    if o.parent is None and o.type == "MESH" and any(o.data == d for g in GOODS.values() for d, _ in g):
        bpy.data.objects.remove(o)
for n, x, y, t in (("stall_red", 64, 196.2, 0), ("stall_blue", 51, 203.8, 180), ("stall_amber", 38, 196.4, 0), ("stall_blue", 104, 196.2, 0), ("stall_red", 120, 204, 180), ("stall_amber", 133, 196, 0), ("stall_amber", 107, 180, 90), ("stall_red", 117, 220, -90)):
    stand(GOODS[n], W(x, y, height(x, y)), t, 1), TAKEN.append((x, y, 3))
for _ in range(90):
    x, y = random.choice([(random.uniform(8, 168), random.choice((195.4, 204.8)) + random.uniform(-.6, .6)), (random.choice((40.5, 47.6, 107.8, 116.4)), random.uniform(168, 244))])
    if all(math.hypot(x - a, y - b) > r * .82 for a, b, r in TAKEN):
        stand(GOODS[random.choice(("crate", "crate", "barrel"))], W(x, y, height(x, y)), random.uniform(0, 90), 1)
for x, y in ((106, 106), (144, 106), (106, 144), (144, 144), (84, 121), (84, 129), (136, 84), (144, 84), (108, 166), (116, 166)):
    stand(GOODS["stone_lantern"], W(x, y, .1 if inside(x, y, PLAZA) else height(x, y)), 0, 1.1)
for x, y in ((92, 142), (93.2, 142.6), (142, 158), (143.3, 158.2), (157, 142), (118, 92)):
    stand(GOODS[random.choice(("crate", "barrel"))], W(x, y, .1), random.uniform(0, 90), 1)

# a drop, come down under its own small lantern
dr = Kit()
dr.box(-.8, -.8, 0, .8, .8, 1.3, "wood")
for q in (-.8, .8):
    for p in (-.8, .8):
        dr.box(q - .09, p - .09, -.02, q + .09, p + .09, 1.36, "gold")
    dr.box(-.85, q - .06, .6, .85, q + .06, .75, "gold"), dr.box(q - .06, -.85, .6, q + .06, .85, .75, "gold")
dr.box(-.7, -.7, 1.3, .7, .7, 1.33, "glowbox")
for q in (-.75, .75):
    for p in (-.75, .75):
        dr.rod((q, p, 1.35), (q * .7, p * .7, 4.6), .02, "rope", 5)
dr.turn([(.5, 4.5), (1.2, 5.0), (1.55, 5.9), (1.5, 6.8), (1.0, 7.6), (.45, 7.9), (0, 7.95)], (0, 0, 0), "lantern", 24), dr.turn([(.55, 4.4), (.55, 4.6)], (0, 0, 0), "gold", 24)
DROP = dr.done("drop")
put(DROP, 173, 120), put(DROP, 106, 137, 20, z=.1), TAKEN.append((173, 120, 3))

# ------------------------------------------------------------------ trees
TREES = {}
for n in ("tree_green", "tree_green2", "tree_blossom", "tree_blossom2"):
    for lod in ("1", "2"):
        got = city(f"{n}_lod{lod}")
        TREES[n + lod] = [(o.data, o.matrix_world.copy()) for o in got if o.type == "MESH"]
        for o in got:
            bpy.data.objects.remove(o)


def tree(kind, x, y, s, lod="1"):
    M0 = Matrix.Translation(W(x, y, height(x, y) - .15)) @ Matrix.Rotation(random.uniform(0, 6.3), 4, "Z") @ Matrix.Scale(s, 4)
    for d, m in TREES[kind + lod]:
        o = bpy.data.objects.new("t", d)
        col.objects.link(o)
        o.matrix_world = M0 @ m


free = lambda x, y, g=0: not any(inside(x, y, r, 2.5) for r in (PLAZA, FORT, CAMP)) and not any(inside(x, y, r, 2) for r in FIELDS) and seg(x, y, RIVER) > 11 and min(seg(x, y, p) - q for p, q in ROADS) > 1.8 + g and all(math.hypot(x - a, y - b) > r + 1.2 for a, b, r in TAKEN)
n = tries = 0
while n < 300 and tries < 9000:
    tries += 1
    x, y = random.uniform(2, 248), random.uniform(2, 248)
    bl = y < 58 and 76 < x < 184
    if not free(x, y) or (x < 78 and 20 < y < 84) or (not bl and mn.noise(V((x * .03, y * .03, 50))) < -.05):
        continue
    tree(random.choice(("tree_blossom", "tree_blossom2")) if bl and random.random() < .8 or random.random() < .08 else random.choice(("tree_green", "tree_green2")), x, y, random.uniform(.85, 1.3))
    TAKEN.append((x, y, 1.6))
    n += 1
for x, y, k in ((103, 139, "tree_blossom"), (147, 138, "tree_blossom2"), (139, 104, "tree_green"), (104, 120, "tree_blossom2"), (52, 108, "tree_green2"), (66, 142, "tree_green")):
    tree(k, x, y, .95)
n = 0
while n < 6500:
    a, r = random.uniform(0, 6.3), 150 + 900 * random.random() ** 1.3
    x, y = 125 + r * math.cos(a), 125 + r * math.sin(a)
    if inside(x, y, (-3, -3, 253, 253)) or seg(x, y, RIVER) < 12:
        continue
    tree("tree_green" if random.random() < .55 else "tree_green2", x, y, random.uniform(1.1, 1.8), "2")
    n += 1
print("WHO trees stand", flush=True)

# ------------------------------------------------------------------ people
CROWD = {}
for n, clip in (("guard", "idle"), ("monkey_king_m", "run"), ("townsman_a", "idle"), ("merchant", "idle"), ("monkey_king_m ", "idle")):
    got, rig = someone(f"assets/who/{n.strip()}.glb", clip, .35)
    clothe(got, n.strip())
    CROWD[n] = freeze(got)
HERO = {}
for clip, t in (("idle", .2), ("run", .3), ("walk", .3), ("crouch", .3)):
    got, _ = someone("assets/hero/hero.glb", clip, t)
    dress(got)
    HERO[clip] = freeze(got)
toward = lambda a, b: math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))


def man(body, at, to, z=None, size=1.2374):
    return stand(body, W(*at, height(*at) if z is None else z), toward(at, to), size)


# loot: a helmet, a pole, a sword, red and blue flasks, boots, a chest that stands open
loot = Kit()
loot.turn([(.17, 0), (.185, .06), (.18, .15), (.12, .25), (.04, .3), (0, .3)], (0, 0, 0), "iron", 20), loot.turn([(.20, .0), (.215, .03), (.20, .06)], (0, 0, 0), "gold", 20), loot.turn([(.03, .28), (.02, .36), (.07, .46), (.0, .62)], (0, 0, 0), "red", 10)
HELM = loot.done("helmet")
loot = Kit()
loot.turn([(.0, 0), (.09, .01), (.12, .09), (.09, .17), (.035, .22), (.035, .29), (.05, .3), (0, .31)], (0, 0, 0), "potion", 16), loot.turn([(.05, .29), (.05, .33), (0, .34)], (0, 0, 0), "gold", 10)
loot.turn([(.0, 0), (.09, .01), (.12, .09), (.09, .17), (.035, .22), (.035, .29), (.05, .3), (0, .31)], (.3, .12, 0), "blue", 16)
FLASK = loot.done("flask")
loot = Kit()
loot.rod((-.9, 0, .05), (.9, 0, .05), .035, "dark", 10)
for q in (-.9, .62):
    loot.rod((q, 0, .05), (q + .28, 0, .05), .05, "gold", 12)
POLE = loot.done("pole")
loot = Kit()
loot.add([(0, -.04, .05), (.95, -.03, .05), (1.1, 0, .05), (.95, .03, .05), (0, .04, .05), (.5, 0, .075)], [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)], "iron"), loot.box(-.05, -.14, .03, .02, .14, .08, "gold"), loot.rod((-.28, 0, .05), (-.05, 0, .05), .025, "red")
SWORD = loot.done("sword")
loot = Kit()
loot.box(-.55, -.35, 0, .55, .35, .5, "wood"), loot.box(-.5, -.3, .5, .5, .3, .52, "glowbox")
for x in (-.55, 0, .55):
    loot.box(x - .05, -.38, -.01, x + .05, .38, .53, "gold")
v = [(x, .35 + .35 * math.sin(a) * .9 + .02, .5 + .35 - .35 * math.cos(a) + .1) for x in (-.55, .55) for a in [math.pi * i / 8 for i in range(9)]]
loot.add(v, [(j, j + 1, j + 10, j + 9) for j in range(8)], "wood"), loot.add(v, [(j + 9, j + 10, j + 1, j) for j in range(8)], "gold")
CHEST = loot.done("chest")

# the house of the picture from within: 11 by 8.5, two storeys, its door to the street
IN = (64, 190.5)                                             # replaced below by the one that really stands there
best = min((o for o in col.objects if o.data == H["a"] or o.data == H["c"]), key=lambda o: (o.location - W(60, 190)).length)
MI = best.matrix_world if best.matrix_world.translation.length > 1 else Matrix.Translation(best.location) @ Matrix.Rotation(best.rotation_euler.z, 4, "Z")
MI = Matrix.Translation(best.location) @ Matrix.Rotation(best.rotation_euler.z, 4, "Z")
wd, dp = (10, 8) if best.data == H["a"] else (11, 8.5)


def within(d, x, y, turn=0, z=.25, size=1.0):
    o = bpy.data.objects.new("in", d)
    col.objects.link(o)
    o.matrix_world = MI @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)
    return o


fur = Kit()
fur.box(-1.7, -1.1, .0, 1.7, 1.1, .012, "rug")
for g in (.1, .24):
    for a in ((-1.7 + g, -1.1 + g, 1.7 - g, -1.05 + g), (-1.7 + g, 1.05 - g, 1.7 - g, 1.1 - g), (-1.7 + g, -1.1 + g, -1.65 + g, 1.1 - g), (1.65 - g, -1.1 + g, 1.7 - g, 1.1 - g)):
        fur.box(a[0], a[1], .012, a[2], a[3], .016, "gold")
RUG = fur.done("rug")
fur = Kit()
fur.box(-.9, -.45, .68, .9, .45, .76, "wood")
for x in (-.8, .8):
    for y in (-.36, .36):
        fur.box(x - .05, y - .05, 0, x + .05, y + .05, .68, "dark")
TABLE = fur.done("table")
fur = Kit()
for z in (0, .7, 1.4, 2.0):
    fur.box(-.8, -.2, z, .8, .2, z + .05, "wood")
for x in (-.8, .78):
    fur.box(x, -.2, 0, x + .04, .2, 2.05, "dark")
for z in (.05, .75, 1.45):
    for i in range(4):
        fur.turn([(.0, 0), (.1, 0), (.14, .14), (.1, .3), (.06, .36), (.08, .4), (0, .4)], (-.6 + .4 * i, 0, z), random.choice(("teal", "jade", "marble", "red")), 12)
SHELF = fur.done("shelf")
within(RUG, 1.6, -.95), within(CHEST, 3.75, .25, 0), within(TABLE, -1.5, .75, 0)
within(HELM, 2.9, -.75, 0, .27, 1.5), within(FLASK, 1.9, -.05, 20, .27, 1.3), within(POLE, 1.1, -.5, 12, .27, 1.2), within(SWORD, 2.1, -1.35, 155, .27, 1.3), within(HELM, -1.8, .75, 0, 1.01, 1.2), within(FLASK, -1.2, .7, 0, 1.01, 1.1), within(SHELF, .1, dp * .17 - .32, 0)
lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
col.objects.link(lamp)
lamp.matrix_world = MI @ Matrix.Translation((.4, -.9, 2.9))
lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 330, (1, .80, .56), .25
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
col.objects.link(fill)
fill.matrix_world = MI @ Matrix.Translation((2.6, -3.2, 3.1)) @ Matrix.Rotation(math.radians(38), 4, "X")
fill.data.energy, fill.data.size, fill.data.color = 190, 2.5, (1, .93, .82)
hang = Kit()
hang.turn([(0, 0), (.12, .01), (.22, .14), (.24, .28), (.22, .42), (.12, .55), (0, .56)], (0, 0, 0), "lantern", 20), hang.rod((0, 0, .55), (0, 0, .85), .015, "dark", 6)
within(hang.done("hang"), -.9, -.6, 0, 2.75)

# the rope one may climb by
SP = None
rope = Kit()
for i in range(40):
    a, b = i / 40, (i + 1) / 40
    q = lambda t: (.10 * math.sin(t * 5), .06 * math.sin(t * 7), 7.0 * t + .25)
    rope.rod(q(a), q(b), .035, "rope", 7)
    if i % 5 == 0:
        rope.turn([(.03, -.06), (.085, 0), (.03, .06)], q(a), "rope", 10)
rope.turn([(.42, 0), (.47, .05), (.42, .1), (.36, .05), (.42, 0)], (.15, -.1, .02), "rope", 18), rope.turn([(.3, .08), (.35, .13), (.3, .18), (.24, .13), (.3, .08)], (.15, -.1, .02), "rope", 18)
ROPE = rope.done("rope")

# ------------------------------------------------------------------ grass near the eye
blade = Kit()
plain("blade", "6d9a35", .7), plain("blade2", "587f2c", .7)
for i in range(34):
    a, r = random.uniform(0, 6.3), .42 * math.sqrt(random.random())
    p = V((r * math.cos(a), r * math.sin(a), -.03))
    b = random.uniform(0, 6.3)
    d, hh = V((math.cos(b), math.sin(b), 0)), random.uniform(.16, .42)
    w_ = V((-d.y, d.x, 0)) * .013
    blade.add([p - w_, p + w_, p + d * hh * .25 + V((0, 0, hh * .6)) + w_ * .7, p + d * hh * .25 + V((0, 0, hh * .6)) - w_ * .7, p + d * hh * .7 + V((0, 0, hh))], [(0, 1, 2, 3), (3, 2, 4)], "blade" if i % 3 else "blade2")
TUFT = blade.done("tuft")
mn_e = {}


def lawn(x, y, r, count):
    k = 0
    while k < count:
        a, q = random.uniform(0, 6.3), r * math.sqrt(random.random())
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        k += 1
        ix, iy = round(px), round(py)
        if not (0 <= ix <= 250 and 0 <= iy <= 250) or inside(px, py, PLAZA, .5) or earth[(iy + len(line)) * n_ + ix + len(line)] > .5 or seg(px, py, RIVER) < 8.4 or any(math.hypot(px - a_, py - b_) < r_ * .72 for a_, b_, r_ in TAKEN if r_ > 2):
            continue
        put(TUFT, px, py, random.uniform(0, 360), random.uniform(.7, 1.3))


# ------------------------------------------------------------------ sky, sun, camera
exec(src[src.index("# sky and sun\n"):src.index("me = stand(HERO")])
sun.rotation_euler = V((.50, .62, -.60)).to_track_quat("-Z", "Y").to_euler()
sc.render.use_persistent_data = True
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 8
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402


def behind(me, aim, z=0.0, back=4.6, right=1.0, up=3.0, drop=1.9, fov=56, far=10):
    """The game's own camera: behind him and a little over his shoulder."""
    a, b = W(*me), W(*aim)
    d = (b - a).normalized()
    s = V((d.y, -d.x, 0))
    e = a - d * back + s * right
    g = a + d * far
    look((e.x, e.y, z + up), (g.x, g.y, z + drop), fov)


def rope_at(x, y, z=None):
    put(ROPE, x, y, 0, z=z)


SHOW = {
    "over": lambda: None, "plaza": lambda: None, "castle": lambda: None, "town": lambda: lawn(70, 196, 22, 2500), "inside": lambda: None, "village": lambda: lawn(138, 46, 30, 15000)}
for v_ in views:
    SHOW[v_]()
    lamp.hide_render = fill.hide_render = v_ != "inside"
    sun.rotation_euler = V((-.66, .30, -.62) if v_ == "town" else (.50, .62, -.60)).to_track_quat("-Z", "Y").to_euler()
    if v_ == "over":
        a, e, D_ = math.radians(-45), math.radians(41), 395
        look((D_ * math.cos(e) * math.cos(a), D_ * math.cos(e) * math.sin(a), D_ * math.sin(e)), (4, -6, 0), 31)
        bpy.context.view_layer.update()
        at = {"Dragon Plaza": (125, 125, 20), "The Fortress": (45, 125, 26), "River and Bamboo": (60, 48, 18), "Blossom Village": (128, 22, 18), "Training Camp": (216, 76, 18), "The Farms": (208, 150, 12), "Old Town and Market": (62, 204, 18)}
        out = {}
        for n, (x, y, z) in at.items():
            s = world_to_camera_view(sc, cam, W(x, y, z))
            out[n] = (s.x, 1 - s.y)
        json.dump(out, open(P + "shots/war_names.json", "w"))
    elif v_ == "plaza":
        me = (113.5, 154)
        man(HERO["walk"], me, (123, 128), .1), man(CROWD["monkey_king_m"], (134, 139), (121, 141), .1), man(CROWD["guard"], (119, 140), (134, 139), .1), man(CROWD["townsman_a"], (104, 128), (112, 116), .1)
        behind(me, (122, 128), .1)
    elif v_ == "castle":
        me = (52, 90)
        man(HERO["idle"], me, (68, 124), HI), man(CROWD["guard"], (62, 121), (52, 117), .06), man(CROWD["monkey_king_m"], (54, 117), (62, 121), .06), man(CROWD["townsman_a"], (48, 128), (60, 126), .06)
        behind(me, (74, 128), HI, 4.3, .9, 3.5, .4, 62)
    elif v_ == "town":
        me = (82, 200.6)
        man(HERO["run"], me, (60, 199.6)), man(CROWD["monkey_king_m"], (66, 201.5), (80, 200)), man(CROWD["guard"], (58, 198), (70, 200.5))
        h_ = min((o for o in col.objects if o.data in (H["a"], H["c"], H["e"]) and o.location.y < W(0, 200).y), key=lambda o: (o.location - W(69, 209)).length)
        m_ = Matrix.Translation(h_.location) @ Matrix.Rotation(h_.rotation_euler.z, 4, "Z")
        dep = {H["a"]: 8, H["c"]: 8.5, H["e"]: 8}[h_.data]
        hook = Kit()
        hook.rod((0, -dep / 2 + .2, 6.95), (0, -dep / 2 - 1.75, 7.1), .07, "log"), hook.turn([(.05, -.1), (.12, 0), (.05, .1)], (0, -dep / 2 - 1.5, 7.02), "rope", 10)
        for d_, loc in ((hook.done("hook"), V((-3.4, 0, 0))), (ROPE, V((-3.4, -dep / 2 - 1.5, -.1)))):
            o = bpy.data.objects.new("rope", d_)
            col.objects.link(o)
            o.matrix_world = m_ @ Matrix.Translation(loc)
        behind(me, (60, 199.2), height(*me))
    elif v_ == "inside":
        q, t_ = MI @ V((1.15, -2.55, .25)), MI @ V((2.4, .6, .25))
        r = stand(HERO["walk"], q, 0, 1.2374)
        r.rotation_euler.z = math.atan2(t_.x - q.x, -(t_.y - q.y))
        look(MI @ V((wd / 2 - .5, -dp / 2 + .35, 2.75)), MI @ V((-.9, 1.5, .95)), 64)
    else:
        me = (140.3, 60)
        zf = 2.3 * (1 - ((66 - 60) / 12) ** 2) + .15
        man(HERO["run"], me, (134, 30), zf), man(CROWD["monkey_king_m"], (139, 41), (140, 58)), man(CROWD["guard"], (130, 36), (139, 41))
        behind(me, (133, 26), zf - .2, 4.6, 1.0, 3.3, .9)
    bpy.context.view_layer.update()
    sc.render.filepath = f"{P}shots/war_{v_}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", v_, flush=True)
