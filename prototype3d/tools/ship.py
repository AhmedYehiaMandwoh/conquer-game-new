"""The flying ship of Last Banner: a wooden junk hung from giant paper lanterns. Drawing for Ahmed first.
blender -b --python ship.py -- SCALE% SAMPLES side deck jump
X is forward, Z is up, the main deck is z = 0, one unit is a metre."""
import json
import math
import random
import sys
import bpy
from mathutils import Matrix, Vector as V
pct, samples, *views = sys.argv[sys.argv.index("--") + 1:]
P = "/work/prototype3d/"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection
SPEC = json.load(open(P + "data/materials.json"))
SPEC.update(json.load(open(P + "assets/city/materials_hall.json")))
SPEC.update(json.load(open(P + "assets/city/materials_tree.json")))
for k_, c_ in (("leaf_r", "4f7a2c"), ("leaf_r2", "5f8a30"), ("blossom_r", "f0a8c0")):
    SPEC[k_] = dict(type="plain", color=c_, rough=.7)
HAZE = (.42, .57, .78, 1)
L, BEAM, AFT = 26.0, 6.6, -11.5             # half length, half width, where the high stern begins
ALT = 120.0                                 # how high it flies
random.seed(4)


def rgb(h):
    return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (1,)


def haze(m, far=5200.0):
    """Far things go blue, as in the game."""
    t = m.node_tree
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs[0].links[0].from_socket
    d, e, x, k = t.nodes.new("ShaderNodeCameraData"), t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeMath")
    e.inputs[0].default_value = HAZE
    k.operation, k.inputs[1].default_value = "DIVIDE", far
    q = t.nodes.new("ShaderNodeMath")
    q.operation, q.inputs[1].default_value = "POWER", 1.0
    c = t.nodes.new("ShaderNodeClamp")
    c.inputs[2].default_value = .93
    for a, b in ((d.outputs["View Distance"], k.inputs[0]), (k.outputs[0], q.inputs[0]), (q.outputs[0], c.inputs[0]), (c.outputs[0], x.inputs[0]), (was, x.inputs[1]), (e.outputs[0], x.inputs[2]), (x.outputs[0], out.inputs[0])):
        t.links.new(a, b)
    return m


MATS = {}


def mat(n):
    if n in MATS:
        return MATS[n]
    s = SPEC[n]
    m = MATS[n] = bpy.data.materials.new("m_" + n)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    if s["type"] == "photo":
        co, mp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (s["scale"] * .5,) * 3
        t.links.new(co.outputs["Object"], mp.inputs[0])
        im = {}
        for k in ("diff", "rough", "nor_gl"):
            i = im[k] = t.nodes.new("ShaderNodeTexImage")
            i.image = bpy.data.images.load(f"{P}assets/tex/{s['tex']}_{k}_1k.jpg", check_existing=True)
            i.projection, i.projection_blend = "BOX", .25
            if k != "diff":
                i.image.colorspace_settings.name = "Non-Color"
            t.links.new(mp.outputs[0], i.inputs[0])
        bw, mu, mx = t.nodes.new("ShaderNodeRGBToBW"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeMix")
        t.links.new(im["diff"].outputs[0], bw.inputs[0])
        mu.operation, mu.inputs[1].default_value = "MULTIPLY", tuple(c * s["bright"] * 2.6 for c in rgb(s["tint"])[:3])
        t.links.new(bw.outputs[0], mu.inputs[0])
        mx.data_type, mx.inputs[0].default_value = "RGBA", s["mix"]
        t.links.new(im["diff"].outputs[0], mx.inputs[6]), t.links.new(mu.outputs[0], mx.inputs[7]), t.links.new(mx.outputs[2], b.inputs["Base Color"])
        if s["rough"] is None:
            t.links.new(im["rough"].outputs[0], b.inputs["Roughness"])
        else:
            b.inputs["Roughness"].default_value = s["rough"]
        bu = t.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5 * s["bump"], .05
        t.links.new(bw.outputs[0], bu.inputs["Height"]), t.links.new(bu.outputs[0], b.inputs["Normal"])
    else:
        c = rgb(s.get("color", "557733"))
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = c, s.get("rough", .7), s.get("metal", 0)
        if s.get("emit"):
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, s["emit"]
    return haze(m)


def plain(n, c, rough=.6, metal=0, emit=0, two=0):
    SPEC[n] = {"type": "plain", "color": c, "rough": rough, "metal": metal, "emit": emit}
    m = mat(n)
    m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = two
    return m


def mesh(n, v, f, m, smooth=False, parent=None):
    d = bpy.data.meshes.new(n)
    d.from_pydata([tuple(q) for q in v], [], f)
    d.validate()
    o = bpy.data.objects.new(n, d)
    col.objects.link(o)
    d.materials.append(mat(m) if isinstance(m, str) else m)
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    o.parent = parent or SHIP
    return o


def box(a, b, m):
    x, y, z = zip(a, b)
    v = [(x[i], y[j], z[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    o = mesh("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    w = o.modifiers.new("b", "BEVEL")
    w.width, w.segments = .025, 2
    return o


def tube(pts, r, m, n=8, parent=None):
    c = bpy.data.curves.new("tube", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 2, True
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    o = bpy.data.objects.new("tube", c)
    col.objects.link(o)
    c.materials.append(mat(m))
    o.parent = parent or SHIP
    return o


def lathe(prof, n, m, at=(0, 0, 0), wave=0):
    v, f = [], []
    for r, z in prof:
        for i in range(n):
            a = math.tau * i / n
            q = r * (1 - wave * (i % 2))
            v.append((at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[2] + z))
    for j in range(len(prof) - 1):
        for i in range(n):
            k = (i + 1) % n
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    return mesh("lathe", v, f, m, True)


SHIP = bpy.data.objects.new("ship", None)
col.objects.link(SHIP)
ease = lambda t: max(0, min(1, t)) ** 2 * (3 - 2 * max(0, min(1, t)))


def half(x):
    """Half the width of the deck at x: broad in the middle, blunt at the bow."""
    return BEAM * (1 - .24 * ease((-x - 6) / 20) - .62 * ease((x - 4) / 22.5) ** 1.15)


def rail(x):
    """The top of the side, rising to both ends as a junk's does."""
    return 1.05 + 3.1 * ease((-x - 8) / 5) + 1.2 * ease((-x - 16) / 10) + 3.4 * max(0, (x - 8) / 18) ** 2


def keel(x):
    return -5.2 + 3.0 * ease((-x - 10) / 17) + 5.0 * max(0, (x - 6) / 20) ** 1.7


# the hull, in strakes
SPEC["hull"] = dict(SPEC["wood"], tint="a5683a", bright=3.4, mix=.9, scale=.5, bump=1.0)
SPEC["lantern"] = dict(SPEC["lantern"], emit=.55)
N, K = 72, 15
xs = [-L + 2 * L * i / N for i in range(N + 1)]


def side(x, t):
    """A point of the side, t from 0 at the rail to 1 at the keel."""
    top, low = rail(x), keel(x)
    z = top + (low - top) * t
    w = half(x) * (1 - .05 * t) * (1 - max(0, (t - .25) / .75) ** 2.6) ** .62 if t < 1 else 0
    return w, z


for s in (1, -1):
    v, f = [], []
    for x in xs:
        for k in range(K + 1):
            w, z = side(x + (1.6 * (1 - k / K) if x == L else 0), k / K)
            v.append((x + 1.8 * (x / L) ** 9 * (1 - k / K) if x > 0 else x - 1.2 * (-x / L) ** 9 * (1 - k / K), s * w, z))
    for i in range(N):
        mid = (xs[i] + xs[i + 1]) / 2
        for k in range(K):
            if abs(mid) < 2.6 and k < 3 and side(mid, k / K)[1] > .12:
                continue                                     # the gap they jump from
            a = i * (K + 1) + k
            f.append((a, a + 1, a + K + 2, a + K + 1)[::s])
    o = mesh("hull", v, f, "hull", True)
    o.data.materials.append(mat("red"))
    for q in o.data.polygons:
        q.material_index = 1 if (min(q.vertices) % (K + 1)) < 3 else 0
    w = o.modifiers.new("s", "SOLIDIFY")
    w.thickness, w.offset = .22, -1
    for t, r, m in ((0, .20, "gold"), (.2, .20, "gold"), (.36, .17, "dark"), (.50, .15, "dark"), (.64, .15, "dark"), (.78, .13, "dark")):
        for part in ([x for x in xs if x < -2.6], [x for x in xs if x > 2.6]) if t < .1 else (xs,):
            tube([(x + (1.8 if x > 0 else -1.2) * (abs(x) / L) ** 9 * (1 - t), s * (side(x, t)[0] + .09), side(x, t)[1]) for x in part], r, m)
# bow and stern boards
for x, e in ((L, 1.8), (-L, -1.2)):
    pts = [(side(x, k / K), k / K) for k in range(K + 1)]
    v = [(x + e * (1 - t), w, z) for (w, z), t in pts] + [(x + e * (1 - t), -w, z) for (w, z), t in pts]
    mesh("board", v, [(k, k + 1, K + 2 + k, K + 1 + k) for k in range(K)], "red")
    for t in (.03, .3, .55):
        w, z = side(x, t)
        tube([(x + e * (1 - t) + .1 * (1 if x > 0 else -1), -w, z), (x + e * (1 - t) + .1 * (1 if x > 0 else -1), w, z)], .15, "gold")
# deck, its boards run fore and aft
v = [q for x in xs for q in ((x, half(x) - .1, .55 * max(0, (x - 12) / 14) * 2), (x, -half(x) + .1, .55 * max(0, (x - 12) / 14) * 2))]
mesh("deck", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N)], "wood")
for y in [k * .55 for k in range(-11, 12)]:
    run = [x for x in xs if half(x) - .2 > abs(y)]
    if len(run) > 1:
        tube([(x, y, .004 + .55 * max(0, (x - 12) / 14) * 2) for x in run], .006, "dark")
# the high stern and its stair
ST = 2.7
back = [x for x in xs if x <= AFT]
v = [q for x in back for q in ((x, half(x) - .1, ST), (x, -half(x) + .1, ST))]
mesh("stern", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(back) - 1)], "wood")
e = back[-1]
w = half(e) - .1
box((e - .15, -w, 0), (e, w, ST), "red")
box((e - .2, -w, ST - .25), (e + .12, w, ST + .03), "gold")
for i in range(9):
    for s in (1, -1):
        box((e + .05 + .33 * (8 - i), s * 4.2 - 1, 0), (e + .05 + .33 * (9 - i), s * 4.2 + 1, ST * (i + 1) / 10), "dark")


def fence(pts, h=1.0):
    for i, p in enumerate(pts):
        box((p[0] - .09, p[1] - .09, p[2]), (p[0] + .09, p[1] + .09, p[2] + h + .16), "red")
        lathe([(0, .0), (.11, .04), (.12, .12), (.05, .2), (0, .24)], 12, "gold", (p[0], p[1], p[2] + h + .16))
    for a, b in zip(pts, pts[1:]):
        for z, r in ((h, .07), (h * .5, .045), (.15, .045)):
            tube([(a[0], a[1], a[2] + z), (b[0], b[1], b[2] + z)], r, "red")
        n = 6
        for k in range(1, n):
            q = V(a).lerp(V(b), k / n)
            tube([(q.x, q.y, q.z + .15), (q.x, q.y, q.z + h * .5)], .025, "red")


fence([(e, y, ST) for y in (-3.05, -1.5, 0, 1.5, 3.05)])
for s in (1, -1):                                            # posts that mark the gap, lit
    for x in (-2.75, 2.75):
        y = s * (half(x) - .05)
        box((x - .16, y - .16, -.1), (x + .16, y + .16, 2.5), "red")
        lathe([(.0, 0), (.2, .02), (.33, .2), (.36, .42), (.33, .64), (.2, .82), (0, .84)], 20, "lantern", (x, y, 2.55))
    box((-2.5, min(s * (half(0) - .1), s * (half(0) + .9)), -.12), (2.5, max(s * (half(0) - .1), s * (half(0) + .9)), .03), "dark")
    box((-2.5, s * (half(0) + .9) - .07, -.16), (2.5, s * (half(0) + .9) + .07, .06), "gold")


# things out of the city itself
def glb(path):
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=P + path)
    return [o for o in bpy.data.objects if o not in had]


def city(name, skin=True):
    got = glb(f"assets/city/{name}.glb")
    for o in got:
        if o.type == "MESH" and skin:
            for s in o.material_slots:
                k = s.material.name.split(".")[0].removeprefix("x_").removeprefix("m_")
                if k in SPEC:
                    s.material = mat(k)
                else:
                    print("WHO no material", name, k, flush=True)
    return got


def place(got, at, turn=0, size=1.0, parent=None):
    r = bpy.data.objects.new("at", None)
    col.objects.link(r)
    for o in got:
        if o.parent is None:
            o.parent = r
    r.location, r.rotation_euler.z, r.scale, r.parent = at, math.radians(turn), (size,) * 3, parent or SHIP
    return r


hall = city("hall_slate_s")
place(hall, (-18.6, 0, ST), 90, .74)
for x, y, t in ((9, 3.1, "crate"), (10.1, 3.0, "crate"), (9.6, 4.1, "barrel"), (-9.4, -5.1, "barrel"), (-8.5, -5.2, "barrel"), (14, -2.3, "crate")):
    place(city(t), (x, y, .1 if x > 12 else 0), random.uniform(0, 80), 1)
# the gong that says: you may jump
for y in (-1.0, 1.0):
    box((-7.1, y - .09, 0), (-6.9, y + .09, 2.7), "red")
box((-7.12, -1.5, 2.55), (-6.88, 1.5, 2.75), "red")
g = lathe([(0, .07), (.25, .09), (.3, .03), (.68, .03), (.74, -.05), (.70, -.06), (0, -.02)], 40, "gold")
g.location, g.rotation_euler.y = (-7, 0, 1.6), math.radians(90)
# painted eyes, so the ship finds its way
for s in (1, -1):
    for r, m, d in ((.95, "gold", .00), (.80, plain("white", "f0e8d8", .5), .04), (.45, plain("black", "0c0a0a", .3), .08), (.13, "white", .12)):
        at = lambda x, t: V((x + 1.8 * (x / L) ** 9 * (1 - t), s * side(x, t)[0], side(x, t)[1]))
        x, t0 = 20.2, .36
        fore, down = (at(x + .6, t0) - at(x - .6, t0)).normalized(), (at(x, t0 + .08) - at(x, t0 - .08)).normalized()
        n = fore.cross(down).normalized()
        n = n if n.y * s > 0 else -n
        c, up = at(x, t0) + n * (.20 + d), fore.cross(n).normalized()
        ring = [c + (fore * math.cos(a) * 1.25 + up * math.sin(a)) * r for a in [math.tau * i / 40 for i in range(40)]]
        mesh("eye", ring + [q - n * .4 for q in ring], [tuple(range(40))] + [(i, (i + 1) % 40, (i + 1) % 40 + 40, i + 40) for i in range(40)], m)

# the lanterns that carry it
def paper(name, c, hot):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    co, sp, ra, no = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB"), t.nodes.new("ShaderNodeTexNoise")
    t.links.new(co.outputs["Generated"], sp.inputs[0]), t.links.new(sp.outputs[2], ra.inputs[0])
    ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = rgb(hot), rgb(c)
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .0, .72
    no.inputs["Scale"].default_value = 6
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = rgb(c), .75
    t.links.new(ra.outputs[0], b.inputs["Emission Color"])
    k = t.nodes.new("ShaderNodeMapRange")
    k.inputs[3].default_value, k.inputs[4].default_value = .12, .5
    t.links.new(no.outputs[0], k.inputs[0]), t.links.new(k.outputs[0], b.inputs["Emission Strength"])
    return haze(m)


RED, CREAM = paper("paper_red", "b81f10", "ff9a38"), paper("paper_cream", "e2b870", "ffc866")
plain("rope", "8a6a42", .9)


def lantern(x, y, z, r, h, skin, reach, y_side=None):
    prof = []
    for i in range(41):
        a = math.pi * (i / 40 - .5)
        w = abs(math.cos(a)) ** .72 * r
        prof.append((max(w, r * .26), h * math.sin(a)))
    n = 64
    v, f = [], []
    for j, (w, q) in enumerate(prof):
        for i in range(n):
            a = math.tau * i / n
            k = w * (1 + .012 * math.cos(a * 16))
            v.append((x + k * math.cos(a), y + k * math.sin(a), z + q))
    for j in range(40):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    mesh("lantern", v, f, skin, True)
    ring = lambda w, q: [(x + w * math.cos(math.tau * i / 64), y + w * math.sin(math.tau * i / 64), z + q) for i in range(65)]
    for j in range(3, 38, 3):                                # bamboo hoops under the paper
        tube(ring(prof[j][0] * 1.014, prof[j][1]), r * .0075, "dark" if j % 9 else "gold")
    for s in (1, -1):
        w = r * .28
        lathe([(0, s * h * 1.0), (w, s * h * .98), (w * 1.18, s * h * 1.0), (w * 1.18, s * h * 1.05), (w * .9, s * h * 1.08), (0, s * h * 1.09)][::s], 32, "gold", (x, y, z))
    tube([(x, y, z - h * 1.05), (x, y, z - h * 1.22)], r * .03, "red")
    for i in range(18):                                      # its tassel
        a = math.tau * i / 18
        tube([(x + r * .05 * math.cos(a), y + r * .05 * math.sin(a), z - h * 1.2), (x + r * .09 * math.cos(a), y + r * .09 * math.sin(a), z - h * 1.48)], r * .012, "red")
    for i in range(12):                                      # ropes: over the paper, then down to the rail
        a = math.tau * (i + .5) / 12
        c, s = math.cos(a), math.sin(a)
        over = [(x + prof[j][0] * 1.022 * c, y + prof[j][0] * 1.022 * s, z + prof[j][1]) for j in range(39, 11, -1)]
        sx = x + reach * c
        sy = (1 if s > 0 else -1) * (half(sx) + .12)
        if abs(sx) < 3.1:
            sx = math.copysign(3.1, sx)
        end = V((sx, sy, rail(sx)))
        tube(over + [end], .045, "rope")


lantern(-15.2, 0, 24.5, 7.0, 8.6, RED, 8.0)
lantern(0, 0, 27.0, 7.9, 9.8, CREAM, 8.0)
lantern(15.2, 0, 24.5, 7.0, 8.6, RED, 8.0)

# fans at the stern: they steer it
plain("sail", "9c2418", .8)
for s in (1, -1):
    root = V((-17.5, s * (half(-17.5) + .1), -.4))
    tips = []
    for i in range(8):
        a = math.radians(-62 + 15 * i)
        d = V((-math.cos(a) * .86, s * .72, math.sin(a) * .55 - .05)).normalized()
        tips.append((d, 10.5 - .18 * (i - 3) ** 2))
    R = 7
    v, f = [], []
    for j, (d, far) in enumerate(tips):
        for k in range(R + 1):
            v.append(root + d * (1.0 + (far - 1.0) * k / R))
    for j in range(7):
        m0 = len(v)
        for k in range(R + 1):                               # cloth sags a little between the battens
            p = (v[j * (R + 1) + k] + v[(j + 1) * (R + 1) + k]) / 2
            v.append(p * 1 + V((0, -s * .12, -.10)) * k / R)
        for k in range(R):
            a, b, c = j * (R + 1) + k, m0 + k, (j + 1) * (R + 1) + k
            f += [(a, a + 1, b + 1, b), (b, b + 1, c + 1, c)]
    mesh("fan", v, f, "sail", True)
    for d, far in tips:
        tube([root, root + d * (far + .25)], .085, "dark")
    for k in (.35, .68, 1):
        tube([root + d * (1 + (far - 1) * k) for d, far in tips], .05, "gold")
# long pennants from the lanterns
for x, z, n in ((-15.2, 34.4, 0), (0, 38.2, 1), (15.2, 34.4, 2)):
    tube([(x, 0, z - 1), (x, 0, z + 3.4)], .07, "dark")
    v = []
    for i in range(31):
        t = i / 30
        y = math.sin(t * 9 + n) * .45 * t ** .6
        for q in (1, -1):
            v.append((x - 7.5 * t, y, z + 2.6 + math.sin(t * 7 + n) * .25 * t + q * .62 * (1 - .8 * t)))
    mesh("pennant", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(30)], "red", True)


# people
def pose(got, clip, t):
    rig = next(o for o in got if o.type == "ARMATURE")
    a = next((a for a in bpy.data.actions if a.name.split(".")[0].split("_Armature")[0] == clip and a.users >= 0 and a in MINE), None)
    if a:
        rig.animation_data_create()
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)
        rig.animation_data.action = a
        if a.slots:
            rig.animation_data.action_slot = a.slots[0]
        lo, hi = a.frame_range
        sc.frame_set(int(lo + (hi - lo) * t))
        bpy.context.view_layer.update()
        mats = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        rig.animation_data_clear()
        for b in rig.pose.bones:
            b.matrix_basis = mats[b.name]
    else:
        print("WHO no clip", clip, [a.name for a in MINE][:20], flush=True)
    return rig


def someone(path, clip, t):
    global MINE
    had = set(bpy.data.actions)
    got = glb(path)
    MINE = [a for a in bpy.data.actions if a not in had]
    rig = pose(got, clip, t)
    shapes = [o for o in got if o.type == "MESH" and not any(m.type == "ARMATURE" for m in o.modifiers) and not o.parent]
    keep = [o for o in got if o not in shapes]
    for o in shapes:
        bpy.data.objects.remove(o)                           # the importer's bone shapes
    return keep, rig


def dress(got):
    for o in got:
        if o.type != "MESH" or not o.material_slots:
            continue
        kind = o.material_slots[0].material.name.split(".")[0].removeprefix("x_")
        m = bpy.data.materials.get("h_" + kind)
        if m is None:
            m = bpy.data.materials.new("h_" + kind)
            m.use_nodes = True
            t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
            im = {}
            for k in ("albedo", "normal", "rmg"):
                i = im[k] = t.nodes.new("ShaderNodeTexImage")
                i.image = bpy.data.images.load(f"{P}assets/hero/{kind}_{k}.png")
                if k != "albedo":
                    i.image.colorspace_settings.name = "Non-Color"
            t.links.new(im["albedo"].outputs[0], b.inputs["Base Color"])
            if kind == "soft":
                t.links.new(im["albedo"].outputs[1], b.inputs["Alpha"])
            s, n = t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeNormalMap")
            t.links.new(im["rmg"].outputs[0], s.inputs[0]), t.links.new(s.outputs[0], b.inputs["Roughness"]), t.links.new(s.outputs[1], b.inputs["Metallic"])
            t.links.new(im["normal"].outputs[0], n.inputs["Color"]), t.links.new(n.outputs[0], b.inputs["Normal"])
        for s in o.material_slots:
            s.material = m


def clothe(got, who):
    m = bpy.data.materials.new("w_" + who)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    for k, to in (("albedo", "Base Color"), ("rough", "Roughness"), ("metal", "Metallic"), ("alpha", "Alpha"), ("normal", None)):
        i = t.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(f"{P}assets/who/{who}_{k}.png")
        if k != "albedo":
            i.image.colorspace_settings.name = "Non-Color"
        if to:
            t.links.new(i.outputs[0], b.inputs[to])
        else:
            n = t.nodes.new("ShaderNodeNormalMap")
            t.links.new(i.outputs[0], n.inputs["Color"]), t.links.new(n.outputs[0], b.inputs["Normal"])
    for o in got:
        for q in o.material_slots if o.type == "MESH" else ():
            q.material = m


def freeze(got):
    """The people as plain meshes, to be stood about many times."""
    dg, out = bpy.context.evaluated_depsgraph_get(), []
    for o in got:
        if o.type == "MESH":
            d = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
            out.append((d, o.matrix_world.copy()))
    for o in got:
        bpy.data.objects.remove(o)
    return out


def stand(body, at, turn, size=1.0, lean=(0, 0), parent=None):
    r = bpy.data.objects.new("who", None)
    col.objects.link(r)
    r.location, r.rotation_euler, r.scale, r.parent = at, (math.radians(lean[0]), math.radians(lean[1]), math.radians(turn)), (size,) * 3, parent or SHIP
    for d, m in body:
        o = bpy.data.objects.new("b", d)
        col.objects.link(o)
        o.parent, o.matrix_basis = r, m
    return r


CROWD = []
for n in ("guard", "townsman_a", "townsman_b", "townswoman", "merchant", "elder", "monkey_king_m"):
    got, rig = someone(f"assets/who/{n}.glb", "idle", random.random() * .9)
    clothe(got, n)
    CROWD.append(freeze(got))
got, _ = someone("assets/hero/hero.glb", "idle", .2)
dress(got)
HERO = freeze(got)
got, rig = someone("assets/hero/hero.glb", "jump", .5)
dress(got)
for b in rig.pose.bones:                                     # the fall lifts his cape
    if b.name.startswith("cape") and b.name.endswith(("_1", "_2")):
        b.rotation_mode = "XYZ"
        b.rotation_euler.x += math.radians(26)
bpy.context.view_layer.update()
DIVE = freeze(got)
ME = (.2, -4.6)
spots, tries = [], 0
while len(spots) < 92 and tries < 6000:
    tries += 1
    x, y = random.uniform(-10.2, 19), random.uniform(-5.6, 5.6)
    if abs(y) > half(x) - .75 or (abs(x) < 4.2 and y < -1.2) or (x < 1.5 and y < 1.4 and x > -7.4) or (-8.0 < x < -5.8 and abs(y) < 2) or (x < -7.5 and abs(y) > 2.9) or (8 < x < 11 and y > 2.2) or (13 < x < 15 and y < -1.5):
        continue
    if all((x - a) ** 2 + (y - b) ** 2 > 1.05 for a, b in spots):
        spots.append((x, y))
for i, (x, y) in enumerate(spots):
    near = -90 if y < 0 else 90
    stand(CROWD[i % 7], (x, y, max(0, .55 * (x - 12) / 14 * 2)), near + 90 + random.uniform(-70, 70), 1.12)
for x, y in ((-13, 3.9), (-13.2, -4.4), (-12.6, 1.2), (-12.8, -1.4)):
    stand(random.choice(CROWD[:4]), (x, y, ST), 90 + random.uniform(-40, 40), 1.12)

# the land far below: only something to fly over, not the war map
LAND = bpy.data.objects.new("land", None)
col.objects.link(LAND)
import mathutils.noise as mn  # noqa: E402


def ground(x, y):
    a = mn.noise(V((x * .0022, y * .0022, 1))) * 70 + mn.noise(V((x * .008, y * .008, 5))) * 16
    far = ease((math.hypot(x, y) - 700) / 1500)
    return -ALT + a * .5 + far * (70 + 190 * abs(mn.noise(V((x * .0011, y * .0011, 9)))) * 1.9)


G = 220
S = 3600
v = [((i / G - .5) * 2 * S, (j / G - .5) * 2 * S) for i in range(G + 1) for j in range(G + 1)]
v = [(x * (.25 + .75 * abs(x) / S), y * (.25 + .75 * abs(y) / S)) for x, y in v]
v = [(x, y, ground(x, y)) for x, y in v]
SPEC["turf"] = dict(SPEC["stone"], tex="leafy_grass", tint="6f8a3c", mix=.6, scale=.06, bright=1.3, bump=.3, rough=.9)
mesh("land", v, [(i * (G + 1) + j, (i + 1) * (G + 1) + j, (i + 1) * (G + 1) + j + 1, i * (G + 1) + j + 1) for i in range(G) for j in range(G)], "turf", True, LAND)
trees = []
for n in ("tree_green_lod2", "tree_green2_lod2", "tree_blossom_lod2", "tree_green_lod2"):
    got = city(n)
    trees.append([(o.data, o.matrix_world.copy()) for o in got if o.type == "MESH"])
    for o in got:
        bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if m.name.startswith("m_leaf") or "blossom" in m.name or "petal" in m.name:
        print("WHO leaf", m.name, flush=True)
made = 0
while made < 11000:
    a, r = random.uniform(0, math.tau), 1500 * random.random() ** .62
    x, y = r * math.cos(a), r * math.sin(a)
    if mn.noise(V((x * .006, y * .006, 20))) < .0:
        continue
    k = trees[0 if random.random() < .5 else (1 if random.random() < .8 else 2)]
    s, t = random.uniform(1.5, 2.6), random.uniform(0, 6.3)
    M0 = Matrix.Translation((x, y, ground(x, y) - .3)) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Scale(s, 4)
    for d, m in k:
        o = bpy.data.objects.new("t", d)
        col.objects.link(o)
        o.matrix_world = M0 @ m
    made += 1
for x, y, n in ((150, -210, "hall_slate_s"), (178, -232, "hall_jade_s"), (132, -250, "hall_main"), (290, 160, "hall_jade_s"), (-120, -330, "hall_slate_s")):
    place(city(n), (x, y, ground(x, y) - .2), random.choice((0, 90)), 1.15, LAND)

# sky and sun
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
t = sc.world.node_tree
co, sp, ra = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
t.links.new(co.outputs["Generated"], sp.inputs[0]), t.links.new(sp.outputs[2], ra.inputs[0])
el = ra.color_ramp.elements
el[0].position, el[0].color = 0, HAZE
el[1].position, el[1].color = .55, (.075, .20, .50, 1)
n = el.new(.16)
n.color = (.27, .45, .74, 1)
no, mp, cr, mx = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeValToRGB"), t.nodes.new("ShaderNodeMix")
mp.inputs["Scale"].default_value = (2.2, 2.2, 9)
no.inputs["Detail"].default_value, no.inputs["Scale"].default_value = 9, 1.3
t.links.new(co.outputs["Generated"], mp.inputs[0]), t.links.new(mp.outputs[0], no.inputs[0]), t.links.new(no.outputs[0], cr.inputs[0])
cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .52, .74
cr.color_ramp.elements[1].color = (.85, .85, .85, 1)
mx.data_type = "RGBA"
mx.inputs[7].default_value = (.95, .95, .97, 1)
t.links.new(cr.outputs[0], mx.inputs[0]), t.links.new(ra.outputs[0], mx.inputs[6]), t.links.new(mx.outputs[2], t.nodes["Background"].inputs[0])
t.nodes["Background"].inputs[1].default_value = 1.1
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
col.objects.link(sun)
sun.data.energy, sun.data.angle, sun.data.color = 4.2, .012, (1, .91, .78)
sun.rotation_euler = V((-.35, .74, -.56)).to_track_quat("-Z", "Y").to_euler()

sc.render.engine = "CYCLES"
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "GPU", int(samples), True
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 12
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, int(pct)
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
cam = sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
col.objects.link(cam)
cam.data.sensor_fit, cam.data.clip_end, cam.data.clip_start = "VERTICAL", 9000, .1


def look(eye, goal, angle):
    cam.data.angle = math.radians(angle)
    cam.location, cam.rotation_euler = eye, (V(goal) - V(eye)).to_track_quat("-Z", "Y").to_euler()


me = stand(HERO, (ME[0], ME[1], 0), 0, 1.12)
for v_ in views:
    extra = []
    if v_ == "side":
        look((31, -52, 5.5), (-1.5, 0, 13.2), 47)
        for x, y, z, a in ((-.5, -10.5, -4, 30), (-5, -13, -13, -50), (-9, -11, -24, 120)):
            extra.append(stand(random.choice(CROWD), (x, y, z), a, 1, (-38, 10)))
        extra.append(stand(DIVE, (2.2, -11.5, .0), 20, 1.12, (-20, 0)))
    elif v_ == "deck":
        look((-4.9, -1.5, 3.0), (4.6, -7.0, 2.1), 64)
    else:
        extra.append(stand(DIVE, (14.5, -24, -11), 75, 1.12, (-22, 0)))
        for x, y, z, a in ((3, -13, -5, 30), (-4, -17, -12, 200), (-9, -12, -8, 120)):
            extra.append(stand(random.choice(CROWD), (x, y, z), a, 1.12, (-38, 10)))
        look((17.6, -27.4, -10.9), (4.6, -9, -3.6), 68)
    sun.rotation_euler = V((.74, -.34, -.58) if v_ == "deck" else (-.35, .74, -.56)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f"{P}shots/ship_{v_}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", v_, flush=True)
    for r in extra:
        for o in list(r.children):
            bpy.data.objects.remove(o)
        bpy.data.objects.remove(r)
