"""City pieces for the 2:1 isometric world. 1 Blender unit = 1 tile; X = map x, Y = -(map y)."""
import math
import random
import sys

sys.path.insert(0, "/work/tools/characters")
import bpy  # noqa: E402
from human import grid, lin, material, mesh, paint, tube  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

TAU = 2 * math.pi
V = Vector
M = {}


def photo(name, tex, scale=.5, tint="808080", mix=.5, bright=1.0, bump=.8, rough=None, vary=.3):
    """Photo texture projected from three sides and pulled toward a tint."""
    m = bpy.data.materials.new(name)
    m.use_fake_user = True
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    co, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    l.new(co.outputs["Object"], mp.inputs[0])

    def image(kind, data):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"/assets/tex/{tex}_{kind}_1k.jpg", check_existing=True)
        t.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        t.projection, t.projection_blend = "BOX", .25
        l.new(mp.outputs[0], t.inputs[0])
        return t
    d = image("diff", False)
    bw = n.new("ShaderNodeRGBToBW")
    l.new(d.outputs[0], bw.inputs[0])
    big = n.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = .7, 5
    l.new(co.outputs["Object"], big.inputs["Vector"])
    k = n.new("ShaderNodeMath")  # brightness * (1 + large stains)
    k.operation = "MULTIPLY_ADD"
    k.inputs[1].default_value, k.inputs[2].default_value = vary * 2, bright * 2.6 - vary
    l.new(big.outputs["Fac"], k.inputs[0])
    lum = n.new("ShaderNodeMath")
    lum.operation = "MULTIPLY"
    l.new(bw.outputs[0], lum.inputs[0])
    l.new(k.outputs[0], lum.inputs[1])
    sc = n.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs[0].default_value = lin(tint)[:3]
    l.new(lum.outputs[0], sc.inputs["Scale"])
    mx = n.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["Factor"].default_value = mix
    l.new(d.outputs[0], mx.inputs["A"])
    l.new(sc.outputs[0], mx.inputs["B"])
    l.new(mx.outputs["Result"], b.inputs["Base Color"])
    if rough is None:
        l.new(image("rough", True).outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .05
    l.new(bw.outputs[0], bp.inputs["Height"])
    l.new(bp.outputs[0], b.inputs["Normal"])
    return m


def init():
    M.update(
        stone=photo("stone", "large_sandstone_blocks_01", .28, "b9b4aa", .75, 1.0, .7),
        stone2=material("stone2", "9b968d", 0, .8, .55, 26, .22),
        wall=photo("wall", "castle_wall_slates", .3, "8f8c88", .8, .95, 1.0),
        wood=photo("wood", "dark_wooden_planks", .8, "8a5a34", .85, 2.4, .5),
        dark=photo("dark", "dark_wooden_planks", .8, "4a2c1e", .85, 2.0, .5),
        red=photo("red", "dark_wooden_planks", .6, "b02a1e", .95, 3.0, .15, .34),
        bark=photo("bark", "japanese_cedar_bark", 1.5, "6a4a38", .5, 2.5, 1.0),
        slate=material("slate", "253750", .05, .36, .35, 16, .3),
        jade=material("jade", "1f5c4a", .05, .28, .35, 16, .3),
        ridge=material("ridge", "8f9aa4", 0, .5, .4, 20, .25),
        gold=material("gold", "d09a34", 1, .28, .2, 30, .2),
        teal=material("teal", "1f6a78", 0, .4, .1, 30, .25),
        paper=material("paper", "ffb45a", 0, .8, 0, 1, .25, emit=1.5),
        lantern=material("lantern", "e8321c", 0, .6, .4, 30, .1, emit=1.3),
        marble=material("marble", "a8a49a", 0, .62, .35, 22, .3),
        leaf=leafy("leaf", ["2f5a22", "4c7a2c", "78a23c"]), blossom=leafy("blossom", ["d8709a", "f0a0be", "ffdbe6"]),
        lily=leafy("lily", ["2f6a30", "4c8a3c", "6fa84c"]), petal=leafy("petal", ["e07aa4", "f4aac6", "ffe6ee"]))


def leafy(name, cols):
    m = bpy.data.materials.new(name)
    m.use_fake_user = True
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    g = n.new("ShaderNodeNewGeometry")
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(cols[0]), lin(cols[2])
    e = r.color_ramp.elements.new(.5)
    e.color = lin(cols[1])
    l.new(g.outputs["Random Per Island"], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .6
    tr, mx = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    l.new(r.outputs[0], tr.inputs[0])
    mx.inputs[0].default_value = .35
    out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    l.new(b.outputs[0], mx.inputs[1])
    l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    return m


class Boxes:
    """Collects boxes per material so a building stays a handful of objects."""

    def __init__(self):
        self.d = {}

    def box(self, mat, x0, y0, z0, x1, y1, z1):
        v, f = self.d.setdefault(mat, ([], []))
        i = len(v)
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        v += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        f += [tuple(i + k for k in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]

    def done(self, bevel=.018):
        for mat, (v, f) in self.d.items():
            o = mesh("boxes", v, f, M[mat], bevel=bevel)
            for p in o.data.polygons:
                p.use_smooth = False


def merge(name, parts, mat):
    """parts: list of (verts, faces)"""
    vs, fs = [], []
    for v, f in parts:
        i = len(vs)
        vs += v
        fs += [tuple(a + i for a in q) for q in f]
    return mesh(name, vs, fs, mat)


def lathe(cx, cy, prof, mat, seg=20):
    """prof: [(radius, z)]"""
    return grid("lathe", lambda u, v: V((cx + math.sin(u * TAU) * prof[round(v * (len(prof) - 1))][0], cy + math.cos(u * TAU) * prof[round(v * (len(prof) - 1))][0], prof[round(v * (len(prof) - 1))][1])),
                seg, len(prof) - 1, mat, closed=True)


# ---------------------------------------------------------------- buildings
def roof(cx, cy, hx, hy, z, rise, glaze, lift=.75):
    """Sweeping hip-and-ridge roof with individual barrel-tile ribs."""
    rl = max(.25, hx - hy + .4) if hx > hy else .25
    rw = max(.25, hy - hx + .4) if hy > hx else .25

    def pt(side, s, k, up=0.0):
        ex, ey = hx + (rl - hx) * k, hy + (rw - hy) * k
        zz = z + rise * (k ** 1.6 * .75 + k * .25) + lift * abs(s) ** 4.5 * (1 - k) ** 2.4 + up
        fl = 1 + .05 * abs(s) ** 6 * (1 - k) ** 3
        return V({"n": (cx + s * ex * fl, cy + ey * fl, zz), "s": (cx + s * ex * fl, cy - ey * fl, zz),
                  "w": (cx - ex * fl, cy + s * ey * fl, zz), "e": (cx + ex * fl, cy + s * ey * fl, zz)}[side])
    ribs, ends = [], []
    for side in "nswe":
        half, top = (hx, rl) if side in "ns" else (hy, rw)
        grid("roof", lambda u, v: pt(side, u * 2 - 1, v), 40, 18, M[glaze], thick=.09)
        grid("soffit", lambda u, v: pt(side, u * 2 - 1, v * .4, -.13), 24, 4, M["dark"])
        n = int(half * 2 / .21)
        for i in range(n + 1):
            w = (i / n * 2 - 1) * half          # constant offset along the eave
            pts = []
            for j in range(15):
                k = j / 14
                e = half + (top - half) * k
                if abs(w) > e:
                    break
                pts.append(pt(side, w / e, k, .035))
            if len(pts) < 2:
                continue
            across = V((1, 0, 0)) if side in "ns" else V((0, 1, 0))
            vs, fs = [], []
            for p in pts:
                for a in range(6):
                    t = math.pi * a / 5
                    vs.append(tuple(p + across * math.cos(t) * .058 + V((0, 0, 1)) * (math.sin(t) * .07 - .01)))
            for j in range(len(pts) - 1):
                for a in range(5):
                    fs.append((j * 6 + a, j * 6 + a + 1, j * 6 + a + 7, j * 6 + a + 6))
            fs.append(tuple(range(6)))
            ribs.append((vs, fs))
        for o_, r_, mt in ((-.07, .05, "gold"), (-.2, .07, "red")):
            tube("eave", [pt(side, i / 40 * 2 - 1, 0, o_) for i in range(41)], r_, M[mt])
    merge("ribs", ribs, M[glaze])
    for s, side in ((-1, "n"), (1, "n"), (-1, "s"), (1, "s")):
        hip = [pt(side, s, k / 16, .1) for k in range(17)]
        tube("hip", hip, .11, M["ridge"])
        tube("hipcap", [p + V((0, 0, .1)) for p in hip], .06, M[glaze])
        a, b = hip[0], (hip[0] - hip[2]).normalized()
        tube("horn", [a, a + b * .22 + V((0, 0, .12)), a + b * .32 + V((0, 0, .36)), a + b * .24 + V((0, 0, .56))], .06, M["gold"])
        for q in range(2, 7):  # little guardians along the hip
            lathe(hip[q].x, hip[q].y, [(.05, hip[q].z + .1), (.07, hip[q].z + .2), (.035, hip[q].z + .27), (.05, hip[q].z + .33), (.001, hip[q].z + .38)], M["ridge"], 8)
    zt = z + rise + .1
    A, B = (V((cx - rl, cy, zt)), V((cx + rl, cy, zt))) if hx >= hy else (V((cx, cy - rw, zt)), V((cx, cy + rw, zt)))
    tube("ridge", [A, B], .17, M["ridge"])
    tube("ridge2", [A + V((0, 0, .17)), B + V((0, 0, .17))], .09, M[glaze])
    d = (B - A).normalized()
    for p, s in ((A, -1), (B, 1)):
        tube("finial", [p + V((0, 0, .1)), p + d * s * .2 + V((0, 0, .35)), p + d * s * .1 + V((0, 0, .7)), p - d * s * .12 + V((0, 0, .85))], .085, M["gold"])


def storey(b, x0, y0, x1, y1, z, h, door=None, bay=1.15):
    """Red columns with glowing lattice windows between them."""
    b.box("dark", x0 + .12, y0 + .12, z, x1 - .12, y1 - .12, z + h)
    for side in "sewn":
        horiz = side in "sn"
        L = (x1 - x0) if horiz else (y1 - y0)
        n = max(3, round(L / bay)) | 1
        w = L / n

        def bx(mat, a0, a1, zz0, zz1, d0, d1):
            """a: along the wall, d: outwards depth"""
            if side == "s":
                b.box(mat, x0 + a0, y0 - d1, zz0, x0 + a1, y0 - d0, zz1)
            elif side == "n":
                b.box(mat, x0 + a0, y1 + d0, zz0, x0 + a1, y1 + d1, zz1)
            elif side == "e":
                b.box(mat, x1 + d0, y0 + a0, zz0, x1 + d1, y0 + a1, zz1)
            else:
                b.box(mat, x0 - d1, y0 + a0, zz0, x0 - d0, y0 + a1, zz1)
        for i in range(n + 1):
            a = i * w
            px, py = {"s": (x0 + a, y0), "n": (x0 + a, y1), "e": (x1, y0 + a), "w": (x0, y0 + a)}[side]
            lathe(px, py, [(.19, z), (.19, z + .07), (.14, z + .12), (.125, z + .14), (.125, z + h)], M["red"], 14)
            for t in range(3):  # stacked brackets under the eave
                bx("teal" if t % 2 else "gold", a - .13 - t * .1, a + .13 + t * .1, z + h - .02 + t * .1, z + h + .07 + t * .1, -.1, .16 + t * .13)
        if side in "se":
            for i in range(n):
                a0, a1 = i * w + .13, (i + 1) * w - .13
                if door == side and i == n // 2:
                    bx("wood", a0, a1, z, z + h - .42, -.05, .02)
                    m = (a0 + a1) / 2
                    bx("dark", m - .02, m + .02, z, z + h - .42, .02, .05)
                    for q in (-1, 1):
                        for zz in (.45, .8, 1.15, 1.5):
                            bx("gold", m + q * .16 - .03, m + q * .16 + .03, z + zz, z + zz + .06, .02, .06)
                    bx("gold", a0, a1, z + h - .42, z + h - .36, -.02, .07)
                    continue
                lo, hi = z + .62, z + h - .42
                bx("red", a0, a1, z, lo, -.05, .03)
                bx("dark", a0 + .1, a1 - .1, z + .14, lo - .12, .03, .05)
                bx("paper", a0, a1, lo, hi, -.06, -.02)
                c = max(3, round((a1 - a0) / .17))
                for j in range(c + 1):
                    a = a0 + (a1 - a0) * j / c
                    bx("dark", a - .014, a + .014, lo, hi, -.02, .025)
                r = max(3, round((hi - lo) / .2))
                for j in range(r + 1):
                    q = lo + (hi - lo) * j / r
                    bx("dark", a0, a1, q - .014, q + .014, -.02, .03)
        bx("teal", 0, L, z + h - .36, z + h - .12, -.05, .07)
        bx("gold", 0, L, z + h - .13, z + h - .08, -.05, .09)
        bx("gold", 0, L, z + h - .39, z + h - .35, -.05, .09)


def hang(x, y, z, r=.21):
    lathe(x, y, [(r * .45, z - r), (r * .8, z - r * .75), (r, z - r * .2), (r, z + r * .2), (r * .8, z + r * .75), (r * .45, z + r)], M["lantern"], 14)
    for q in (-1, 1):
        lathe(x, y, [(.001, z + q * r * 1.0), (r * .5, z + q * r * 1.0), (r * .5, z + q * r * 1.22), (.001, z + q * r * 1.22)], M["gold"], 12)
    tube("cord", [V((x, y, z + r)), V((x, y, z + r + .4))], .012, M["dark"])
    tube("tassel", [V((x, y, z - r)), V((x, y, z - r - .28))], .022, M["gold"])
    p = bpy.data.lights.new("lamp", "POINT")
    p.energy, p.color, p.shadow_soft_size = 14, (1, .45, .18), .25
    o = bpy.data.objects.new("lamp", p)
    o.location = (x, y, z - .5)
    bpy.context.scene.collection.objects.link(o)


def rail(b, x0, y0, x1, y1, z, h=.62, step=1.0):
    L = max(abs(x1 - x0), abs(y1 - y0))
    n = max(1, round(L / step))
    hz = abs(x1 - x0) > abs(y1 - y0)
    for i in range(n + 1):
        px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        b.box("stone2", px - .1, py - .1, z, px + .1, py + .1, z + h + .1)
        lathe(px, py, [(.1, z + h + .1), (.06, z + h + .14), (.11, z + h + .22), (.09, z + h + .31), (.001, z + h + .37)], M["stone2"], 10)
        if i < n:
            qx, qy = x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n
            t = (0, .055) if hz else (.055, 0)
            for a, c, k in ((.0, .1, 1), (.17, .4, .75), (h - .12, h, 1.35)):
                b.box("stone2", px - t[0] * k, py - t[1] * k, z + a, qx + t[0] * k, qy + t[1] * k, z + c)


def hall(size, h, rise, plat, glaze, door, upper=0.0):
    b = Boxes()
    s = size / 2 - .25
    back = s - 1.2                      # room in front for the stairs
    x0, x1, y0, y1 = (-s, back, -s, s) if door == "e" else (-s, s, -back, s)
    b.box("stone", x0, y0, 0, x1, y1, plat - .1)
    b.box("stone2", x0 - .07, y0 - .07, plat - .12, x1 + .07, y1 + .07, plat)
    b.box("stone2", x0 - .07, y0 - .07, 0, x1 + .07, y1 + .07, .1)
    n = max(3, round(plat / .2))
    for i in range(n):
        k = plat * (n - i) / (n + 1)
        w, st = 1.5, 1.25 / n
        if door == "e":
            b.box("stone2", x1, -w, 0, x1 + st * (i + 1), w, k)
        else:
            b.box("stone2", -w, y0 - st * (i + 1), 0, w, y0, k)
    for q in (-1, 1):
        if door == "e":
            b.box("stone", x1, q * 1.5 - .12, 0, x1 + 1.0, q * 1.5 + .12, plat * .6)
            rail(b, x1 - .15, q * 1.65, x1 - .15, q * (s - .15), plat)
        else:
            b.box("stone", q * 1.5 - .12, y0 - 1.0, 0, q * 1.5 + .12, y0, plat * .6)
            rail(b, q * 1.65, y0 + .15, q * (s - .15), y0 + .15, plat)
    if door == "e":
        rail(b, x0 + .15, y0 + .15, x1 - .15, y0 + .15, plat)
    else:
        rail(b, x1 - .15, y0 + .15, x1 - .15, y1 - .15, plat)
    g = 1.05
    X0, X1, Y0, Y1 = x0 + g, x1 - g, y0 + g, y1 - g
    storey(b, X0, Y0, X1, Y1, plat, h, door)
    cx, cy, hx, hy = (X0 + X1) / 2, (Y0 + Y1) / 2, (X1 - X0) / 2, (Y1 - Y0) / 2
    z = plat + h + .22
    roof(cx, cy, hx + 1.15, hy + 1.15, z, rise, glaze)
    if upper:
        k = .6
        z2 = z + rise * .42
        storey(b, cx - hx * k, cy - hy * k, cx + hx * k, cy + hy * k, z2, upper, None, .95)
        roof(cx, cy, hx * k + 1.0, hy * k + 1.0, z2 + upper + .2, rise * .85, glaze, .65)
    for q in (.03, .97):
        hang(X0 + (X1 - X0) * q, Y0 - .75, z - .42)
        hang(X1 + .75, Y0 + (Y1 - Y0) * q, z - .42)
    b.done()


# ---------------------------------------------------------------- dragon pond
class Clay:
    """Collects spheres in the old sprite-sculpting space, then fuses them into one stone mesh."""

    def __init__(self, scale, z):
        self.k, self.z, self.balls = scale, z, []

    def ball(self, p, r):
        self.balls.append((V((-p[0], -p[1], p[2])) * self.k + V((0, 0, self.z)), max(r * self.k, .03)))

    def path(self, pts, r0, r1):
        n = len(pts) - 1
        for i in range(n):
            a, b = V(pts[i]), V(pts[i + 1])
            m = max(2, int((b - a).length / 1.2))
            for j in range(m + 1):
                self.ball(a.lerp(b, j / m), r0 + (r1 - r0) * (i + j / m) / n)

    def fuse(self, voxel, mat):
        parts = []
        for c, r in self.balls:
            seg, rings = (14, 8) if r > .1 else (8, 5)
            vs = [tuple(c + V((0, 0, r)))] + [tuple(c + V((math.sin(math.pi * j / rings) * math.cos(TAU * i / seg), math.sin(math.pi * j / rings) * math.sin(TAU * i / seg), math.cos(math.pi * j / rings))) * r) for j in range(1, rings) for i in range(seg)] + [tuple(c - V((0, 0, r)))]
            fs = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
            for j in range(rings - 2):
                a = 1 + j * seg
                fs += [(a + i, a + seg + i, a + seg + (i + 1) % seg, a + (i + 1) % seg) for i in range(seg)]
            a = 1 + (rings - 2) * seg
            fs += [(a + i, len(vs) - 1, a + (i + 1) % seg) for i in range(seg)]
            parts.append((vs, fs))
        o = merge("clay", parts, mat)
        md = o.modifiers.new("Remesh", "REMESH")
        md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
        sm = o.modifiers.new("Smooth", "SMOOTH")
        sm.factor, sm.iterations = .5, 2
        return o


def dragon():
    S = Clay(1 / 21, .55)
    ctl = [(46, -10, 8), (37, 18, 6)]
    for k in range(17):
        t = 1.0 + k / 16 * 2.35 * math.pi
        ctl.append((math.cos(t) * (29 - k * .5), math.sin(t) * (27 - k * .5), 10 + k * 1.95))
    ctl += [(25, -8, 50), (24, 2, 68), (12, 7, 86), (-6, 7, 97), (-20, 8, 100)]
    P = [V(p) for p in ctl]
    pts = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(16):
            t = j / 16
            pts.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    n = len(pts)
    for i, p in enumerate(pts):
        k = i / n
        r = 2.5 + 8.4 * min(1, k * 3) - 3.2 * max(0, k - .72) * 3.5
        S.ball(p, r)
        nx = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        side = nx.cross(V((0, 0, 1))).normalized()
        up = side.cross(nx)
        if i % 3 == 0:                  # overlapping scales
            for q in range(-6, 7):
                an = (q + (i % 2) * .5) * .4
                S.ball(p + (side * math.sin(an) + up * math.cos(an)) * r * .97, 1.35)
        if i % 7 == 0 and k > .06:      # dorsal fins
            u = up if k < .72 else V((.8, -.15, .6))
            S.path([p + u * r * .8, p + u * (r + 5) - nx * 2, p + u * (r + 8.5) - nx * 5], 2.3, .5)
    h = V((-26, 9, 100))
    a = lambda x, y, z: h + V((-x, y, z)) * 1.12
    S.ball(a(0, 0, 0), 9.5)
    S.path([a(4, 0, 3), a(16, 0, 1), a(26, 0, 0)], 7.4, 4.4)
    S.ball(a(28, 0, 3), 3.8)
    S.path([a(3, 0, -7), a(13, 0, -13), a(21, 0, -15)], 4.6, 2.6)
    for s in (-1, 1):
        S.path([a(24, s * 3.6, -2), a(24, s * 3.6, -8)], 1.3, .5)
        S.path([a(15, s * 4.6, -2), a(15, s * 4.6, -7)], 1.1, .5)
        S.path([a(17, s * 3, -13), a(18, s * 3, -8)], 1, .4)
        S.ball(a(9, s * 5.8, 6.5), 3)
        S.path([a(5, s * 6, 10), a(13, s * 7.4, 9.5)], 2, 1)
        S.path([a(-3, s * 5, 8), a(-13, s * 8, 17), a(-26, s * 9, 20), a(-36, s * 10, 30)], 2.8, .8)
        S.path([a(-14, s * 8, 17), a(-18, s * 10, 29)], 1.7, .6)
        S.path([a(28, s * 3.6, 1), a(37, s * 9, 6), a(43, s * 12, -3), a(51, s * 14, 2)], 1.0, .6)
        for q in range(6):
            S.path([a(-3, s * 7, 5 - q * 3.6), a(-13, s * 11, 6 - q * 5), a(-23 + q * 2, s * 13, 3 - q * 6.5)], 2.6, .6)
    S.path([a(6, 0, -13), a(6, 1, -22), a(0, 2, -29)], 2.6, .6)
    for s, y in ((1, 25), (-1, 21)):
        S.path([(s * 20, y - 7, 34), (s * 30, y + 5, 28), (s * 30, y + 10, 10)], 5, 3.2)
        for q in (-1, 0, 1):
            S.path([(s * 30 + q * 3, y + 11, 8), (s * 30 + q * 5.5, y + 18, 2)], 1.9, .7)
    S.fuse(.03, M["marble"])
    return V((-(h.x - 24 * 1.12), -(h.y), h.z - 8)) / 21 + V((0, 0, .55))


def water_mat(name, col, deep, wave=3.0, strength=.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    co = n.new("ShaderNodeTexCoord")
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = wave, 3, 1.2
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .7
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(deep), lin(col)
    l.new(co.outputs["Object"], t.inputs["Vector"])
    l.new(t.outputs[0], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .07
    k = n.new("ShaderNodeBump")
    k.inputs["Strength"].default_value, k.inputs["Distance"].default_value = strength, .1
    l.new(t.outputs[0], k.inputs["Height"])
    l.new(k.outputs[0], b.inputs["Normal"])
    return m


def pond():
    b = Boxes()
    q = 4.6
    for i, (e, z) in enumerate(((q, .16), (q - .22, .34))):
        W = .85 - i * .25
        for x0, y0, x1, y1 in ((-e, -e, e, -e + W), (-e, e - W, e, e), (-e, -e + W, -e + W, e - W), (e - W, -e + W, e, e - W)):
            b.box("stone2" if i else "stone", x0, y0, 0, x1, y1, z)
    e = q - .45
    for p in ((-e, -e, e, -e), (-e, e, e, e), (-e, -e, -e, e), (e, -e, e, e)):
        rail(b, *p, .34, .6, 1.03)
    mesh("water", [(-4, -4, .2), (4, -4, .2), (4, 4, .2), (-4, 4, .2)], [(0, 1, 2, 3)], water_mat("pondwater", "2b8a86", "0b3a40"))
    lathe(0, 0, [(2.1, 0), (2.1, .3), (1.95, .36), (1.95, .5), (1.8, .56), (.001, .56)], M["stone2"], 40)
    for i in range(16):
        t = i / 16 * TAU
        rock((math.cos(t) * 2.2, math.sin(t) * 2.2, .18), .22 + .1 * (i % 3), i)
    mouth = dragon()
    r = random.Random(4)
    streams = []
    for i in range(70):
        ox, oy, sp = r.gauss(0, .05), r.gauss(0, .06), r.uniform(.85, 1.12)
        pts = [mouth + V((.85 * sp * t ** .75 + ox * (1 + 2 * t), -.2 * t + oy * (1 + 2.4 * t), -(mouth.z - .22) * t ** 1.9)) for t in [j / 14 for j in range(15)]]
        streams.append(pts)
    wm = material("spray", "dff6ff", 0, .15, 0, 1, .05, emit=.35)
    for s in streams:
        tube("stream", s, r.uniform(.008, .024), wm)
    end = streams[0][-1]
    for k in range(1, 5):
        tube("ripple", [V((end.x + math.cos(t / 40 * TAU) * k * .2, end.y + math.sin(t / 40 * TAU) * k * .2, .215)) for t in range(41)], .014, wm)
    for i in range(90):
        a, d = r.uniform(0, TAU), abs(r.gauss(0, .22))
        lathe(end.x + math.cos(a) * d, end.y + math.sin(a) * d, [(.001, .2), (r.uniform(.01, .03), .22 + r.random() * .28), (.001, .3 + r.random() * .3)], wm, 5)
    for i in range(34):
        a, d = r.uniform(0, TAU), r.uniform(2.6, 5.2)
        x, y = max(-3.7, min(3.7, math.cos(a) * d)), max(-3.7, min(3.7, math.sin(a) * d))
        if math.hypot(x - end.x, y - end.y) < .9 or math.hypot(x, y) < 2.5:
            continue
        s, cut = r.uniform(.2, .38), r.uniform(0, TAU)
        vs = [(x, y, .225)] + [(x + math.cos(cut + .25 + j / 18 * (TAU - .5)) * s, y + math.sin(cut + .25 + j / 18 * (TAU - .5)) * s, .24) for j in range(19)]
        mesh("lily", vs, [(0, j, j + 1) for j in range(1, 19)], M["lily"], thick=.015)
        if i % 3 == 0:
            flower(x, y, .27, .22)
    b.done()


def flower(x, y, z, s):
    parts = []
    for ring, (n, tilt, k) in enumerate(((9, .35, 1), (8, .75, .85), (6, 1.15, .65))):
        for i in range(n):
            a = (i + ring * .5) / n * TAU
            d, u = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            f = d * math.cos(tilt) + V((0, 0, 1)) * math.sin(tilt)
            c = V((x, y, z))
            parts.append(([tuple(c), tuple(c + f * s * k * .55 + u * s * .2), tuple(c + f * s * k + V((0, 0, .05 * s))), tuple(c + f * s * k * .55 - u * s * .2)], [(0, 1, 2, 3)]))
    merge("flower", parts, M["petal"])
    lathe(x, y, [(.001, z), (s * .17, z + s * .25), (.001, z + s * .4)], M["gold"], 8)


def rock(c, r, seed):
    def f(u, v):
        d = V((math.sin(v * math.pi) * math.cos(u * TAU), math.sin(v * math.pi) * math.sin(u * TAU), math.cos(v * math.pi) * .75))
        return V(c) + d * r * (1 + .5 * noise.noise(d * 1.6 + V((seed * 3.1, 0, 0))))
    grid("rock", f, 14, 9, M["stone2"], closed=True)


# ---------------------------------------------------------------- props
def tree(kind, seed, height=6.2):
    r = random.Random(seed)
    tips = []

    def grow(p, d, L, rad, depth):
        pts, q = [p], d
        for _ in range(4):
            q = (q + V((r.uniform(-.25, .25), r.uniform(-.25, .25), r.uniform(-.02, .16)))).normalized()
            pts.append(pts[-1] + q * L / 4)
        tube("branch", pts, rad, M["bark"], taper=[1, .88, .78, .68, .55])
        if depth == 0:
            tips.append(pts[-1])
            return
        if depth < 3:
            tips.append(pts[2])
        for i in range(3 if depth > 1 else 2):
            a = i / 3 * TAU + r.uniform(0, 2)
            n = (q * .75 + V((math.cos(a), math.sin(a), .25)) * .85).normalized()
            grow(pts[-1 - (i % 2)], n, L * .68, rad * .55, depth - 1)
    grow(V((0, 0, 0)), V((.06, .05, 1)), height * .34, .2, 3)
    for i in range(5):
        a = i / 5 * TAU + .4
        tube("root", [V((0, 0, .3)), V((math.cos(a) * .2, math.sin(a) * .2, .09)), V((math.cos(a) * .5, math.sin(a) * .5, -.06))], .1, M["bark"], taper=[1.1, .75, .3])
    vs, fs = [], []
    for t in tips:
        for _ in range(420):
            d = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .72))).normalized() * r.uniform(.12, .85) ** .7
            c, s = t + d * 1.15, r.uniform(.04, .07)
            n = (d.normalized() + V((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.2, .9)))).normalized()
            a = n.orthogonal().normalized()
            a = Matrix.Rotation(r.uniform(0, TAU), 3, n) @ a
            e = n.cross(a)
            i = len(vs)
            vs += [tuple(c - a * s), tuple(c + e * s * .62), tuple(c + a * s), tuple(c - e * s * .62)]
            fs.append((i, i + 1, i + 2, i + 3))
    mesh("leaves", vs, fs, M[kind])


def bush(kind, seed):
    r = random.Random(seed)
    vs, fs = [], []
    for _ in range(1500):
        d = V((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, .8)))).normalized() * r.uniform(.3, 1) ** .5
        c, s = V((d.x * .5, d.y * .5, d.z * .5 + .05)), r.uniform(.05, .09)
        n = (d + V((r.uniform(-.7, .7),) * 3)).normalized()
        a = Matrix.Rotation(r.uniform(0, TAU), 3, n) @ n.orthogonal().normalized()
        e, i = n.cross(a), len(vs)
        vs += [tuple(c - a * s), tuple(c + e * s * .6), tuple(c + a * s), tuple(c - e * s * .6)]
        fs.append((i, i + 1, i + 2, i + 3))
    mesh("leaves", vs, fs, M["leaf"])
    if kind == "flowers":
        for _ in range(16):
            a, z = r.uniform(0, TAU), r.uniform(.2, .95)
            flower(math.cos(a) * .5 * math.sqrt(1 - z * z), math.sin(a) * .5 * math.sqrt(1 - z * z), z * .5 + .06, .13)


def post():
    lathe(0, 0, [(.34, 0), (.34, .1), (.26, .16), (.13, .24), (.11, .95), (.2, 1.05), (.3, 1.12), (.3, 1.2), (.001, 1.2)], M["stone2"], 6)
    b = Boxes()
    for a in range(4):
        x, y = (.17 if a % 2 else -.17), (.17 if a > 1 else -.17)
        b.box("stone2", x - .045, y - .045, 1.2, x + .045, y + .045, 1.6)
    b.box("paper", -.13, -.13, 1.2, .13, .13, 1.58)
    b.done()
    lathe(0, 0, [(.001, 1.58), (.46, 1.6), (.44, 1.68), (.27, 1.8), (.1, 1.92), (.07, 1.98), (.1, 2.06), (.001, 2.18)], M["stone2"], 6)


def barrel(x=0, y=0, k=1.0):
    n = 9
    lathe(x, y, [(.001, 0)] + [((.3 + .075 * math.sin(i / n * math.pi)) * k, i / n * .95 * k) for i in range(n + 1)] + [(.26 * k, .95 * k), (.26 * k, .9 * k), (.001, .9 * k)], M["wood"], 18)
    for z in (.14, .32, .63, .81):
        rr = (.31 + .075 * math.sin(z / .95 * math.pi)) * k
        tube("hoop", [V((x + math.cos(i / 24 * TAU) * rr, y + math.sin(i / 24 * TAU) * rr, z * k)) for i in range(25)], .02 * k, material("iron", "3a3a40", 1, .5, .3, 40, .3))


def crate(b, x=0, y=0, z=0.0, s=.68):
    h = s / 2
    b.box("wood", x - h + .03, y - h + .03, z + .03, x + h - .03, y + h - .03, z + s - .03)
    t = .045
    for a in (-1, 1):
        for c in (-1, 1):
            b.box("dark", x + a * h - t, y + c * h - t, z, x + a * h + t, y + c * h + t, z + s)
            for zz in (z, z + s - 2 * t):
                b.box("dark", x - h, y + c * h - t, zz, x + h, y + c * h + t, zz + 2 * t)
                b.box("dark", x + a * h - t, y - h, zz, x + a * h + t, y + h, zz + 2 * t)


def stall(cloth):
    b = Boxes()
    for x in (-1.75, 1.75):
        for y, h in ((-1.05, 2.45), (1.05, 2.75)):
            b.box("dark", x - .06, y - .06, 0, x + .06, y + .06, h)
    b.box("wood", -1.6, -.75, .75, 1.6, .75, .85)
    b.box("wood", -1.5, -.7, 0, 1.5, .7, .75)
    cm = material("canopy", cloth, 0, .85, .5, 50, .16)

    def f(u, v):
        x = (u * 2 - 1) * 2.05
        sag = .16 * math.sin(u * math.pi) + .05 * math.sin(u * TAU * 3) * v
        return V((x, 1.35 - v * 2.9, 2.95 - v * .45 - sag * (.4 + .6 * math.sin(v * math.pi)) - max(0, v - .9) * 2.2))
    grid("canopy", f, 40, 24, cm, thick=.03)
    tube("hem", [f(i / 40, 1) for i in range(41)], .03, M["gold"])
    r = random.Random(len(cloth) + int(cloth[:2], 16))
    fruit = [material("f%d" % i, c, 0, .35, 0, 1, .2) for i, c in enumerate(("c8281c", "e8902a", "7aa82e", "e8c83a"))]
    for i in range(4):
        x0 = -1.45 + i * .74
        b.box("dark", x0, -.65, .85, x0 + .66, .1, 1.0)
        for _ in range(26):
            c, s = V((x0 + .33 + r.uniform(-.25, .25), -.28 + r.uniform(-.3, .3), 1.02)), r.uniform(.065, .085)
            c.z += .13 * (1 - (abs(c.x - x0 - .33) / .3 + abs(c.y + .28) / .35) / 2)
            lathe(c.x, c.y, [(.001, c.z - s), (s * .8, c.z - s * .6), (s, c.z), (s * .8, c.z + s * .6), (.001, c.z + s * .92)], fruit[i], 9)
    crate(b, 1.3, -1.15, 0, .55)
    b.done()


def trade_table():
    """The merchant's counter: a plank table with a chest and elixirs."""
    b = Boxes()
    b.box("wood", -.92, -.36, .62, .92, .36, .7)
    for x in (-.82, .72):
        for y in (-.3, .2):
            b.box("wood", x, y, 0, x + .1, y + .1, .62)
    b.box("wood", -.8, -.26, .2, .8, -.2, .27)
    b.box("wood", -.8, .2, .2, .8, .26, .27)
    b.box("wood", .3, -.2, .7, .74, .16, .98)
    b.box("wood", .27, -.23, .98, .77, .19, 1.04)
    b.done()
    cloth = material("cloth", "7a2420", 0, .85, .3, 60, .2)
    mesh("runner", [(-.35, -.4, .5), (.1, -.4, .5), (.1, -.375, .712), (-.35, -.375, .712), (.1, .375, .712), (-.35, .375, .712)], [(0, 1, 2, 3), (3, 2, 4, 5)], cloth, thick=.01)
    for i, (x, y, c) in enumerate(((-.7, -.12, "c0281c"), (-.55, .1, "2458c8"), (-.5, -.2, "c0281c"), (-.2, .02, "2458c8"), (-.02, -.18, "3a9a48"))):
        lathe(x, y, [(.05, .71), (.075, .75), (.08, .81), (.06, .87), (.025, .9), (.025, .95), (.034, .96), (.001, .975)], material(f"flask{i}", c, 0, .12, 0, 40, .15, emit=.25), 16)


def portal():
    lathe(0, 0, [(1.95, 0), (1.95, .16), (1.8, .2), (1.8, .34), (1.62, .4), (.001, .4)], M["stone2"], 48)
    glow = material("rune", "4fd8ff", 0, .4, 0, 1, .1, emit=4)
    for rr in (1.45, 1.15):
        tube("rune", [V((math.cos(i / 48 * TAU) * rr, math.sin(i / 48 * TAU) * rr, .41)) for i in range(49)], .022, glow)
    d = V((1, 1, 0)).normalized()      # faces the camera
    c = V((0, 0, 2.0))
    ring = lambda t, k=1.0: c + (d * math.cos(t) * 1.15 + V((0, 0, 1)) * math.sin(t) * 1.6) * k
    for i in range(22):
        t = i / 22 * TAU
        a, e = ring(t - .125), ring(t + .125)
        tube("seg", [a, ring(t, 1.03), e], .2, M["stone2"])
        if i % 2:
            tube("sigil", [ring(t - .05) + V((.19, -.19, 0)) * .72, ring(t + .05) + V((.19, -.19, 0)) * .72], .035, glow)
    m = bpy.data.materials.new("vortex")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, em = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
    at = n.new("ShaderNodeVertexColor")
    at.layer_name = "Col"
    l.new(at.outputs[0], em.inputs[0])
    em.inputs[1].default_value = 1.6
    l.new(em.outputs[0], out.inputs[0])
    o = grid("vortex", lambda u, v: ring(u * TAU, max(v, .001) * .95), 96, 40, m, closed=True)
    col = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i in range(len(o.data.vertices)):
        u, v = (i % 96) / 96, (i // 96) / 40
        s = .5 + .5 * math.sin(u * TAU * 3 + v * 11)
        s = s * .75 + .25 * noise.noise(V((math.cos(u * TAU) * v * 4, math.sin(u * TAU) * v * 4, 0)))
        a, b_ = lin("0d2a8a"), lin("7fe8ff")
        k = max(0, min(1, s * .8 + (1 - v) * .5))
        col.data[i].color = [a[j] + (b_[j] - a[j]) * k for j in range(3)] + [1]


def wall(axis, L=4.0):
    b = Boxes()
    B = (lambda m, a0, d0, z0, a1, d1, z1: b.box(m, a0, d0, z0, a1, d1, z1)) if axis == "x" else (lambda m, a0, d0, z0, a1, d1, z1: b.box(m, d0, a0, z0, d1, a1, z1))
    h = L / 2
    B("stone", -h, -.8, 0, h, .8, .45)
    B("wall", -h, -.65, .45, h, .65, 3.7)
    B("stone2", -h, -.75, 3.7, h, .75, 3.88)
    B("red", -h, -.6, 3.88, h, .6, 4.02)
    b.done(.03)
    parts = []
    for s in (-1, 1):
        f = lambda u, v: V((-h + u * L, s * (1.02 - v), 4.02 + v ** 1.4 * .72)) if axis == "x" else V((s * (1.02 - v), -h + u * L, 4.02 + v ** 1.4 * .72))
        grid("cap", f, 8, 8, M["slate"], thick=.07)
        n = round(L / .21)
        for i in range(n):
            pts = [f((i + .5) / n, k / 6) for k in range(7)]
            ac = V((1, 0, 0)) if axis == "x" else V((0, 1, 0))
            vs = [tuple(p + ac * math.cos(math.pi * a / 5) * .058 + V((0, 0, math.sin(math.pi * a / 5) * .07 + .02))) for p in pts for a in range(6)]
            parts.append((vs, [(j * 6 + a, j * 6 + a + 1, j * 6 + a + 7, j * 6 + a + 6) for j in range(6) for a in range(5)] + [tuple(range(6))]))
        tube("eave", [f(0, 0) - V((0, 0, .06)), f(1, 0) - V((0, 0, .06))], .045, M["gold"])
    merge("ribs", parts, M["slate"])
    e = [V((-h, 0, 4.82)), V((h, 0, 4.82))] if axis == "x" else [V((0, -h, 4.82)), V((0, h, 4.82))]
    tube("ridge", e, .13, M["ridge"])


def bridge_rail():
    b = Boxes()
    rail(b, -2.6, 0, 2.6, 0, 0, .7, 1.04)
    b.done()


def single_crate():
    b = Boxes()
    crate(b)
    b.done()


OBJECTS = {
    "hall_main": lambda: hall(12, 2.9, 2.5, .95, "slate", "e", 1.35),
    "hall_slate_s": lambda: hall(10, 2.7, 2.3, .6, "slate", "s"),
    "hall_jade_s": lambda: hall(10, 2.7, 2.3, .6, "jade", "s"),
    "hall_slate_e": lambda: hall(10, 2.7, 2.3, .6, "slate", "e"),
    "hall_jade_e": lambda: hall(10, 2.7, 2.3, .6, "jade", "e"),
    "pond": pond, "portal": portal,
    "stall_amber": lambda: stall("c8843a"), "stall_blue": lambda: stall("2c4a9a"), "stall_red": lambda: stall("9a2a24"),
    "trade_table": trade_table, "stone_lantern": post, "barrel": barrel, "crate": single_crate,
    "tree_green": lambda: tree("leaf", 5, 6.4), "tree_green2": lambda: tree("leaf", 11, 7.0),
    "tree_blossom": lambda: tree("blossom", 8, 6.0), "tree_blossom2": lambda: tree("blossom", 21, 6.8),
    "bush": lambda: bush("plain", 2), "bush_flowers": lambda: bush("flowers", 3),
    "wall_x": lambda: wall("x"), "wall_y": lambda: wall("y"), "bridge_rail": bridge_rail,
}
