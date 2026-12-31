"""Builds adult human characters in Blender from CC0 MakeHuman assets plus armour modelled here."""
import glob
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from bl_ext.user_default.mpfb.services.humanservice import HumanService

MH = "/assets/mh"


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, color, metal=0.0, rough=.6, bump=0.0, scale=40.0, wear=.25, kind="noise", emit=0.0):
    """Principled material with surface variation, so nothing looks like flat plastic."""
    m = bpy.data.materials.new(name)
    m.use_fake_user = True  # MPFB purges unused data while loading assets
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    co = n.new("ShaderNodeTexCoord")
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = 9
    t.inputs["Detail"].default_value = 6
    l.new(co.outputs["Object"], t.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB")
    c = lin(color)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
    r.color_ramp.elements[0].color = [x * (1 - wear) for x in c[:3]] + [1]
    r.color_ramp.elements[1].color = [min(1, x * (1 + wear)) for x in c[:3]] + [1]
    l.new(t.outputs["Fac"], r.inputs["Fac"])
    l.new(r.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    if bump:
        w = n.new({"noise": "ShaderNodeTexNoise", "scales": "ShaderNodeTexVoronoi", "weave": "ShaderNodeTexWave"}[kind])
        w.inputs["Scale"].default_value = scale
        l.new(co.outputs["Object"], w.inputs["Vector"])
        k = n.new("ShaderNodeBump")
        k.inputs["Strength"].default_value = bump
        k.inputs["Distance"].default_value = .01
        l.new(w.outputs["Distance" if kind == "scales" else "Fac"], k.inputs["Height"])
        l.new(k.outputs["Normal"], b.inputs["Normal"])
    return m


def paint(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
        p.use_smooth = True


class Human:
    def __init__(self, name, macro, skin, hair, hair_color, brows="eyebrow001"):
        race = {"asian": .55, "caucasian": .45, "african": 0.0}
        self.name = name
        self.body = HumanService.create_human(scale=.1, macro_detail_dict=dict(macro, race=race))
        self.rig = HumanService.add_builtin_rig(self.body, "game_engine")
        HumanService.set_character_skin(f"{MH}/skins/{skin}/{skin}.mhmat" if os.path.exists(f"{MH}/skins/{skin}/{skin}.mhmat") else glob.glob(f"{MH}/skins/{skin}/*.mhmat")[0],
                                        self.body, skin_type="MAKESKIN")
        self.asset("eyes", "high-poly", "Eyes")
        self.asset("eyebrows", brows, "Eyebrows")
        self.asset("eyelashes", "eyelashes01", "Eyelashes")
        if hair:
            self.tint(self.asset("hair", hair, "Hair"), hair_color)
        self.parts = []
        self.cape = None
        self.edges = {}
        self.held = []      # props in a hand, hidden while a planted prop is used instead
        self.hidden = []    # props shown only in one animation

    def asset(self, folder, name, kind):
        f = glob.glob(f"{MH}/{folder}/{name}/*.mhclo")
        if not f:
            raise FileNotFoundError(f"{folder}/{name}: {os.listdir(f'{MH}/{folder}')}")
        return HumanService.add_mhclo_asset(f[0], self.body, asset_type=kind, subdiv_levels=1, material_type="MAKESKIN")

    def wear(self, name, mat=None):
        o = self.asset("clothes", name, "Clothes")
        if mat:
            paint(o, mat)
        return o

    @staticmethod
    def tint(o, color):
        """Recolours a textured material while keeping its strands and transparency."""
        for m in o.data.materials:
            nt = m.node_tree
            for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
                s = b.inputs["Base Color"]
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                mul = nt.nodes.new("ShaderNodeVectorMath")
                mul.operation = "SCALE"
                mul.inputs[0].default_value = lin(color)[:3]
                ma = nt.nodes.new("ShaderNodeMath")
                ma.operation = "MULTIPLY_ADD"
                ma.inputs[1].default_value, ma.inputs[2].default_value = 4, .35
                if s.links:
                    nt.links.new(s.links[0].from_socket, bw.inputs[0])
                    nt.links.new(bw.outputs[0], ma.inputs[0])
                    nt.links.new(ma.outputs[0], mul.inputs["Scale"])
                    nt.links.new(mul.outputs[0], s)
                b.inputs["Roughness"].default_value = .42

    def bone(self, name):
        b = self.rig.data.bones[name]
        w = self.rig.matrix_world
        return w @ b.head_local, w @ b.tail_local

    def attach(self, o, weights):
        """weights: function(world position) -> {bone: weight}"""
        for v in o.data.vertices:
            for b, k in weights(o.matrix_world @ v.co).items():
                g = o.vertex_groups.get(b) or o.vertex_groups.new(name=b)
                g.add([v.index], k, "REPLACE")
        mod = o.modifiers.new("Armature", "ARMATURE")
        mod.object = self.rig
        o.parent = self.rig
        self.parts.append(o)
        return o

    def rigid(self, o, bone):
        return self.attach(o, lambda _p: {bone: 1})


def mesh(name, verts, faces, mat, thick=0.0, bevel=0.0, sub=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if thick:
        s = o.modifiers.new("Solid", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = bevel, 2
    if sub:
        s = o.modifiers.new("Sub", "SUBSURF")
        s.levels = s.render_levels = sub
    paint(o, mat)
    return o


def grid(name, f, nu, nv, mat, closed=False, **kw):
    """Surface f(u, v) with u, v in 0..1."""
    nu_ = nu if closed else nu + 1
    vs = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu_)]
    fs = [(j * nu_ + i, j * nu_ + (i + 1) % nu_, (j + 1) * nu_ + (i + 1) % nu_, (j + 1) * nu_ + i) for j in range(nv) for i in range(nu)]
    return mesh(name, vs, fs, mat, **kw)


def tube(name, pts, r, mat, seg=8, taper=None):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 3
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    for p, k in zip(s.points, taper or []):
        p.radius = k
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    paint(o, mat)
    return o


# ---------------------------------------------------------------- armour pieces
def pauldrons(h, steel, trim, size=1.0, layers=3):
    """Layered shoulder plates with a rolled rim."""
    for s in ("l", "r"):
        a, b = h.bone(f"upperarm_{s}")
        ax = (b - a).normalized()
        side = 1 if a.x > 0 else -1
        up = Vector((0, 0, 1))
        out = (up - ax * up.dot(ax)).normalized()
        fwd = ax.cross(out).normalized()
        for k in range(layers):
            r = (.098 - k * .008) * size
            c = a + ax * (-.01 + k * .045) * size + out * .004

            def f(u, v, r=r, c=c, k=k):
                t = (u - .5) * 3.7
                q = math.sin(v * 1.25 + .32)
                flare = 1 + .16 * v ** 3
                return c + (out * math.cos(t) + fwd * math.sin(t)) * r * q * flare + ax * (v * .1 - .035) * size
            h.rigid(grid(f"pauldron{k}{s}", f, 18, 6, steel, thick=.007, sub=1), f"upperarm_{s}")
            h.rigid(tube(f"rim{k}{s}", [f(i / 24, 1) for i in range(25)], .0055 * size, trim), f"upperarm_{s}")
        del side


def skirt(h, mat, trim, length=.42, panels=6, flare=.13, gap=.12, layers=1, wide=1.0):
    """Hanging armoured panels around the hips, weighted between pelvis and thighs."""
    top = h.bone("pelvis")[0].z + .07
    tl, tr = h.bone("thigh_l")[0], h.bone("thigh_r")[0]
    cy = (tl.y + tr.y) / 2 - .005
    tau = 2 * math.pi
    for lay in range(layers):
        L = length * (1 - .4 * lay)
        for i in range(panels):
            a0, a1 = (i + gap / 2) / panels * tau, (i + 1 - gap / 2) / panels * tau

            def f(u, v, a0=a0, a1=a1, L=L, lay=lay):
                a = a0 + (a1 - a0) * u + tau / panels / 2
                k = v + .06 * math.sin(math.pi * u) * v
                rx, ry = .172 * wide + flare * v + .012 * lay, .14 * wide + flare * v + .012 * lay
                fold = 1 + .02 * math.sin(u * math.pi * 3) * v
                return Vector((math.sin(a) * rx * fold, cy - math.cos(a) * ry * fold, top - k * L - .02 * lay))

            def w(p, L=L):
                v = max(0, min(1, (top - p.z) / L))
                side = 1 / (1 + math.exp(-p.x * 26))
                k = min(.88, v * 1.25)
                return {"pelvis": 1 - k, "thigh_l": k * side, "thigh_r": k * (1 - side)}
            h.attach(grid(f"panel{lay}{i}", f, 6, 8, mat, thick=.008, sub=1), w)
            edge = [f(0, j / 12) for j in range(13)] + [f(j / 8, 1) for j in range(1, 9)] + [f(1, 1 - j / 12) for j in range(1, 13)]
            h.attach(tube(f"edge{lay}{i}", edge, .0055, trim), w)


def belt(h, mat, trim, k=1.0):
    top = h.bone("pelvis")[0].z + .085
    cy = (h.bone("thigh_l")[0].y) - .005
    ring = lambda u, v: Vector((math.sin(u * 2 * math.pi) * (.171 + .01 * math.sin(v * math.pi)) * k, cy - math.cos(u * 2 * math.pi) * (.13 + .01 * math.sin(v * math.pi)) * k, top - .035 + v * .07))
    h.rigid(grid("belt", ring, 32, 4, mat, closed=True, thick=.014), "pelvis")
    for v in (0, 1):
        h.rigid(tube(f"beltrim{v}", [ring(i / 32, v) for i in range(33)], .006, trim), "pelvis")
    c = ring(0, .5)
    disc = lambda u, v: c + Vector((math.sin(u * 2 * math.pi) * v * .042, -.02 - .012 * math.cos(v * 1.5), math.cos(u * 2 * math.pi) * v * .042))
    h.rigid(grid("buckle", disc, 20, 4, trim, closed=True, thick=.008), "pelvis")


def cape(h, mat, trim, length=1.12, width=.27):
    """Cape hung from the shoulders. Shape keys are driven later to make it flow."""
    a, b = h.bone("clavicle_l")[1], h.bone("clavicle_r")[1]
    z0, y0 = (a.z + b.z) / 2 + .045, max(a.y, b.y) + .035

    def f(u, v, flow=0.0, ph=0.0):
        s = u * 2 - 1
        w = width * (.72 + .55 * v ** .8)
        fold = .024 * math.sin(s * 11 + ph) * v ** .7
        wrap = .085 * (1 - s * s) * (1 - v) ** 2 * 1.0
        y = y0 + wrap + .045 + .1 * v ** .7 + flow * v ** 1.6 + fold + .02 * math.sin(v * 7 - ph) * flow * 2
        return Vector((s * w, y, z0 - .05 * s * s * (1 - v) - length * v * (1 - .32 * min(1, flow) * v)))
    o = grid("cape", f, 30, 26, mat, thick=.006)
    for key, fl, ph in (("flow0", 0, 0), ("flowA", .55, 0), ("flowB", .62, 2.1), ("flowC", .5, 4.2)):
        k = o.shape_key_add(name=key)
        k.value = 0
        i = 0
        for jj in range(27):
            for ii in range(31):
                k.data[i].co = f(ii / 30, jj / 26, fl, ph)
                i += 1

    def weight(p):
        v = max(0, min(1, (z0 - p.z) / length))
        return {"spine_03": 1 - v * .75, "pelvis": v * .75}
    h.attach(o, weight)
    for s in (0, 1):
        c = f(s * .9 + .05, 0) + Vector((0, -.05, .0))
        h.rigid(grid(f"clasp{s}", lambda u, v: c + Vector((math.sin(u * 6.283) * v * .035, -.015 * math.cos(v * 1.5), math.cos(u * 6.283) * v * .035)), 16, 3, trim, closed=True, thick=.01), "spine_03")
    return o


def sword(h, steel, trim, grip, length=1.0, width=.036, hand="r", glow=None):
    """Broad double-edged blade held along the grip axis of the hand."""
    wrist = h.bone(f"hand_{hand}")[0]
    knuckle = h.bone(f"middle_01_{hand}")[0]
    idx, pinky = h.bone(f"index_01_{hand}")[0], h.bone(f"pinky_01_{hand}")[0]
    d = (idx - pinky).normalized()          # blade leaves on the index side
    palm = (knuckle - wrist).normalized()
    n = d.cross(palm).normalized()
    thumb = h.bone(f"thumb_02_{hand}")[1]
    toward = 1 if (thumb - knuckle).dot(n) > 0 else -1
    c = wrist.lerp(knuckle, .98) + n * toward * .032
    P = lambda along, across, out: c + d * along + palm * across + n * out
    B = lambda t: width * (1.0 - .12 * math.sin(t * math.pi) + .18 * max(0, t - .7)) * (1 if t < .86 else (1 - t) / .14)
    vs, fs = [], []
    N = 24
    for i in range(N + 1):
        t = i / N
        w, z = max(B(t), .001), .008 * (1 - .5 * t)
        x = .1 + t * length
        vs += [P(x, -w, 0), P(x, -w * .3, z), P(x, w * .3, z), P(x, w, 0), P(x, w * .3, -z), P(x, -w * .3, -z)]
    for i in range(N):
        for k in range(6):
            fs.append((i * 6 + k, i * 6 + (k + 1) % 6, i * 6 + 6 + (k + 1) % 6, i * 6 + 6 + k))
    fs.append((5, 4, 3, 2, 1, 0))
    o = mesh("blade", vs, fs, steel)
    for p in o.data.polygons:
        p.use_smooth = False
    parts = [o, tube("grip", [P(-.09, 0, 0), P(.075, 0, 0)], .014, grip),
             tube("guard", [P(.075 + .05 * abs(s) ** 2, s * .085, 0) for s in [x / 6 - 1 for x in range(13)]], .014, trim),
             tube("pommel", [P(-.115, 0, 0), P(-.09, 0, 0)], .021, trim),
             tube("collar", [P(.075, 0, 0), P(.125, 0, 0)], .023, trim)]
    if glow:
        parts.append(tube("core", [P(.13 + i / 12 * length * .8, 0, 0) for i in range(13)], .009, glow))
    for q in parts:
        h.rigid(q, f"hand_{hand}")
    h.edges[hand] = (P(.15, 0, 0), P(.1 + length, 0, 0))


def grip_frame(h, hand="r", roll=0.0):
    """P(along, across, out): points in the fist's frame; along runs up the held weapon."""
    wrist = h.bone(f"hand_{hand}")[0]
    knuckle = h.bone(f"middle_01_{hand}")[0]
    d = (h.bone(f"index_01_{hand}")[0] - h.bone(f"pinky_01_{hand}")[0]).normalized()
    palm = (knuckle - wrist).normalized()
    n = d.cross(palm).normalized()
    if (h.bone(f"thumb_02_{hand}")[1] - knuckle).dot(n) < 0:
        n = -n
    c = wrist.lerp(knuckle, .98) + n * .032
    palm, n = palm * math.cos(roll) + n * math.sin(roll), n * math.cos(roll) - palm * math.sin(roll)
    return lambda along, across=0.0, out=0.0: c + d * along + palm * across + n * out


def turned(P, prof, mat, seg=16, wave=None):
    """Lathe around the weapon axis; prof: [(along, radius)]. wave(angle, along) scales the radius."""
    def f(u, v):
        i = min(len(prof) - 1, round(v * (len(prof) - 1)))
        x, r = prof[i]
        r *= wave(u * 2 * math.pi, x) if wave else 1
        return P(x, math.cos(u * 2 * math.pi) * r, math.sin(u * 2 * math.pi) * r)
    return grid("turned", f, seg, len(prof) - 1, mat, closed=True)


def curl(P, x, a0, turns, size, r, mat, girth):
    """A cloud scroll: a spiral wrapped onto the shaft surface."""
    pts = []
    for i in range(34):
        t = i / 33
        k = size * (1 - t) ** .8
        w = t * turns * 2 * math.pi
        a = a0 + math.cos(w) * k / girth
        pts.append(P(x + math.sin(w) * k, math.cos(a) * girth, math.sin(a) * girth))
    return tube("curl", pts, r, mat, taper=[1.15 - .75 * i / 33 for i in range(34)])


def glaive(h, steel, edge, trim, shaft, length=1.0):
    """Pole blade: broad sweeping edge, hooked back, cloud-shaped gilt socket."""
    P = grip_frame(h, roll=.8)      # turned so the broad side shows from the front
    parts = [turned(P, [(-.95 + i / 30 * 1.72, .0165) for i in range(31)], shaft, 12)]
    parts.append(turned(P, [(-1.06, .001), (-1.03, .014), (-.98, .025), (-.95, .021), (-.9, .024), (-.88, .017)], trim))
    for x in (-.32, .2, .52):
        parts.append(turned(P, [(x - .035, .017), (x - .03, .024), (x - .012, .02), (x, .027), (x + .012, .02), (x + .03, .024), (x + .035, .017)], trim))
    parts.append(turned(P, [(.68, .017), (.7, .03), (.72, .024), (.75, .04), (.78, .03), (.82, .034), (.88, .026), (.93, .012)], trim))
    for s in (-1, 1):                       # guard and flames that hold the blade
        parts.append(tube("guard", [P(.76 + .05 * q * q, s * q * .1, 0) for q in [i / 8 for i in range(9)]], .013, trim, taper=[1.3, 1.25, 1.2, 1.1, 1, .9, .75, .6, .3]))
        for k in (0, 1):
            parts.append(tube("flame", [P(.8 + t * (.2 + .06 * k), s * (.032 + .022 * math.sin(t * 3.1)) + .02 * t, (k * 2 - 1) * .014 * (1 - t)) for t in [i / 10 for i in range(11)]], .011, trim, taper=[1.4 - 1.2 * i / 10 for i in range(11)]))
    N, L = 40, .74 * length

    def profile(t):                         # back and edge of the blade, across the pole
        bend = .1 * t ** 2.2 - .035 * math.sin(t * math.pi)
        wide = .055 + .085 * math.sin(min(1, t * 1.15) * math.pi * .62) ** 1.4
        wide *= 1 if t < .7 else max(.02, 1 - ((t - .7) / .3) ** 1.7)
        back = bend - wide * .55
        if .16 < t < .3:                    # hook on the back
            back -= .05 * math.sin((t - .16) / .14 * math.pi) ** .6
        return back + .09 * max(0, t - .7), bend + wide
    va, fa, vb, fb = [], [], [], []
    for i in range(N + 1):
        t = i / N
        b, e = profile(t)
        m, x, z = b + (e - b) * .66, .84 + t * L, .0095 * (1 - .7 * t)
        va += [P(x, b, z * .5), P(x, m, z), P(x, m, -z), P(x, b, -z * .5)]
        vb += [P(x, m, z), P(x, e, 0), P(x, m, -z)]
    for i in range(N):
        fa += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        fb += [(i * 3 + k, i * 3 + k + 1, i * 3 + 4 + k, i * 3 + 3 + k) for k in range(2)]
    parts += [mesh("blade", va, fa, steel), mesh("edge", vb, fb, edge)]
    for q in parts[-2:]:
        for f in q.data.polygons:
            f.use_smooth = False
    parts.append(tube("inlay", [P(.9 + t * L * .72, sum(profile(.09 + t * .72)) / 2 - .012, .0085) for t in [i / 16 for i in range(17)]], .0035, trim))
    parts.append(tube("inlay", [P(.9 + t * L * .72, sum(profile(.09 + t * .72)) / 2 - .012, -.0085) for t in [i / 16 for i in range(17)]], .0035, trim))
    h.edges["r"] = (P(-.3), P(.86 + L, .05))
    for q in parts:
        h.rigid(q, "hand_r")


def staff(h, silver, shaft, trim):
    """Long lacquered staff; both ends swell into carved silver clouds."""
    P = grip_frame(h)
    parts = [turned(P, [(-.92 + i / 30 * 1.92, .0185) for i in range(31)], shaft, 14)]
    for s, x0, k in ((1, .82, 1.0), (-1, -.78, .85)):
        L = .3 * k
        parts.append(turned(P, [(x0 + s * L * t, (.021 + .03 * math.sin(min(1, t * 1.02) * math.pi * .78) ** 1.3) * (1 if t < .97 else .4)) for t in [i / 20 for i in range(21)]], silver, 18))
        for i in range(16):
            t = .06 + i / 16 * .86
            g = .024 + .03 * math.sin(t * math.pi * .78) ** 1.3
            parts.append(curl(P, x0 + s * L * t, i * 2.4, 1.6 if i % 2 else 2.1, .032 * k + .01 * (i % 3), .0065, silver, g))
        parts.append(turned(P, [(x0 + s * L * .94, .03), (x0 + s * L, .034), (x0 + s * L * 1.07, .024), (x0 + s * L * 1.11, .001)], silver))
        for q in (0, .07):                  # collars and gilt studs along the lacquer
            parts.append(turned(P, [(x0 - s * (q + .02), .019), (x0 - s * (q + .014), .025), (x0 - s * q, .025), (x0 - s * (q - .006), .019)], silver))
        for i in range(5):
            parts.append(tube("stud", [P(x0 - s * (.13 + i * .03), .0175, .004), P(x0 - s * (.13 + i * .03), .0215, .005)], .005, trim))
        for i in range(2):
            parts.append(curl(P, x0 - s * (.2 + .0 * i), i * 3.14, 1.7, .03, .005, silver, .0215))
    h.edges["r"] = (P(.7), P(1.15))
    for q in parts:
        h.rigid(q, "hand_r")


FIRE = (("ff4a00", .42), ("ffa818", 1.1))       # colour and strength of the ember bed and of its bright core


def molten(name, color, emit):
    """Light only: no reflection washes the colour out."""
    m = material(name, "140400", 0, .9, emit=emit)
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = lin(color)
    b.inputs["Specular IOR Level"].default_value = 0
    return m


def staff_body(P, gold, lacquer, below=.45, above=1.45):
    """The Monkey King's staff around any frame P(along, across, out): black iron between two long gold
    ends, ringed and carved with cloud scrolls. Both ends are alike, so it reads from every side."""
    lo, hi = -below - .07, above + .19
    end = .26 * (hi - lo) / 2.16
    parts = [turned(P, [(lo + (hi - lo) * i / 34, .0215) for i in range(35)], lacquer, 14)]
    for tip, inward in ((lo, 1), (hi, -1)):
        x = lambda d: tip + inward * d
        parts.append(turned(P, [(x(0), .001), (x(.004), .026), (x(.016), .035), (x(.04), .036), (x(.05), .029), (x(end), .029),
                                (x(end + .01), .037), (x(end + .03), .037), (x(end + .04), .029), (x(end + .055), .029), (x(end + .06), .022)], gold, 18))
        for i in range(9):
            parts.append(curl(P, x(.08 + (end - .1) * i / 8), i * 2.3, 1.5 if i % 2 else 1.9, .026, .0055, gold, .031))
    ember, core = molten("ember", *FIRE[0]), molten("core", *FIRE[1])      # living fire set into the iron
    a0, a1 = lo + end + .07, hi - end - .07
    for ph in (0, math.pi):
        for r, thick, mat in ((.0195, .0085, ember), (.0265, .0032, core)):
            parts.append(tube("vein", [P(a0 + (a1 - a0) * i / 90, math.cos(i * .42 + ph) * r, math.sin(i * .42 + ph) * r) for i in range(91)], thick, mat, seg=6))
    for tip, inward in ((lo, 1), (hi, -1)):                                  # glowing seams in the gold
        for d in (.055, end * .52, end - .006, end + .047):
            parts.append(turned(P, [(tip + inward * (d + k), r) for k, r in ((-.007, .028), (-.005, .0335), (.005, .0335), (.007, .028))], ember, 18))
    mid = (lo + hi) / 2
    for d in (-.16, .16):
        parts.append(turned(P, [(mid + d + k, r) for k, r in ((-.03, .022), (-.022, .030), (-.008, .026), (0, .033), (.008, .026), (.022, .030), (.03, .022))], gold))
    return parts, hi


def pillar(h, gold, lacquer, length=1.0):
    """The staff in the right fist. length 1.0 draws about 2.2 m of staff, 1.55 about 3.2 m."""
    P = grip_frame(h)
    parts, tip = staff_body(P, gold, lacquer, .62 * length, 1.28 * length)
    h.edges["r"] = (P(-.2 * length), P(tip))
    for q in parts:
        h.rigid(q, "hand_r")
        h.held.append(q)


def planted(h, gold, lacquer, length=1.0):
    """The same staff standing on the ground at the character's origin, on the root rather than a bone, so
    the body can climb it during the slam. Hidden in every other animation. Returns its height."""
    foot = .62 * length + .07
    P = lambda along, across=0.0, out=0.0: Vector((across, out, along + foot))
    parts, tip = staff_body(P, gold, lacquer, .62 * length, 1.28 * length)
    for q in parts:
        q.parent = h.rig
        h.hidden.append(q)
    h.standing = (P(-.2 * length), P(tip))
    return tip + foot


def blob(center, size, mat, turn=0.0, seg=20):
    """An ellipsoid; turn leans it sideways, in radians."""
    c, (rx, ry, rz) = Vector(center), size

    def f(u, v):
        a, b = u * 2 * math.pi, .02 + v * (math.pi - .04)
        p = Vector((math.sin(a) * math.sin(b) * rx, -math.cos(a) * math.sin(b) * ry, math.cos(b) * rz))
        return c + Vector((p.x * math.cos(turn) + p.z * math.sin(turn), p.y, p.z * math.cos(turn) - p.x * math.sin(turn)))
    return grid("blob", f, seg, seg // 2 + 2, mat, closed=True, sub=1)


def fur(tufts, mat, name="fur"):
    """tufts: (root, direction * length, width). Curved strands that droop toward the tip; all share one mesh."""
    vs, fs = [], []
    for root, d, w in tufts:
        side = d.cross(Vector((0, 0, 1)))
        side = (side if side.length > 1e-4 else Vector((1, 0, 0))).normalized()
        up = side.cross(d).normalized()
        i = len(vs)
        for k, q in ((0, 1), (.35, .95), (.7, .6)):
            c = root + d * k - Vector((0, 0, .22 * d.length * k * k))
            vs += [c + side * w * q, c - side * w * q, c + up * w * q * .8]
        vs.append(root + d - Vector((0, 0, .22 * d.length)))
        for r in (0, 3):
            fs += [(i + r + k, i + r + (k + 1) % 3, i + r + 3 + (k + 1) % 3, i + r + 3 + k) for k in range(3)]
        fs += [(i + 6 + k, i + 6 + (k + 1) % 3, i + 9) for k in range(3)]
    return mesh(name, vs, fs, mat)


def lamellar(name, color, dark="3a2410", rows=62, metal=1):
    """Small overlapping plates in rows, each with a shadowed joint."""
    m = material(name, color, metal, .3, 0, 40, .3)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    co, sep, add, com, br = (n.new(f"ShaderNode{k}") for k in ("TexCoord", "SeparateXYZ", "Math", "CombineXYZ", "TexBrick"))
    l.new(co.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["X"], add.inputs[0])
    l.new(sep.outputs["Y"], add.inputs[1])
    l.new(add.outputs[0], com.inputs[0])
    l.new(sep.outputs["Z"], com.inputs[1])
    l.new(com.outputs[0], br.inputs["Vector"])
    for k, v in (("Scale", rows), ("Mortar Size", .05), ("Mortar Smooth", .5), ("Brick Width", .75), ("Row Height", 1.0)):
        br.inputs[k].default_value = v
    base = b.inputs["Base Color"].links[0].from_socket
    l.new(base, br.inputs["Color1"])
    l.new(base, br.inputs["Color2"])
    br.inputs["Mortar"].default_value = lin(dark)
    l.new(br.outputs["Color"], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, .006
    l.new(br.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def tiger(name="tiger"):
    """Orange pelt with broken black stripes."""
    m = material(name, "c8741c", 0, .7, .5, 70, .25)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    co, w, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexWave"), n.new("ShaderNodeValToRGB")
    w.bands_direction = "Z"
    for k, v in (("Scale", 5.5), ("Distortion", 7), ("Detail", 2.5), ("Detail Scale", 1.6)):
        w.inputs[k].default_value = v
    e = r.color_ramp.elements
    e[0].position, e[1].position = .30, .42
    e[0].color, e[1].color = lin("1a0f0a"), lin("d8862a")
    l.new(co.outputs["Object"], w.inputs["Vector"])
    l.new(w.outputs["Color"], r.inputs["Fac"])
    l.new(r.outputs["Color"], b.inputs["Base Color"])
    return m


def monkey_head(h, coat, pale, skin, gold):
    """Replaces the human head: a furred skull, a heart-shaped bare face, a muzzle, round ears, golden eyes,
    the fillet that no other class has, and two long pheasant plumes."""
    top = crown(h)
    a = h.bone("head")[0]
    for o in list(bpy.context.scene.collection.objects):
        if any(k in o.name.lower() for k in ("eyebrow", "eyelash", "high-poly")):
            bpy.data.objects.remove(o)
    k = h.body.modifiers.new("nohead", "MASK")
    k.vertex_group, k.invert_vertex_group, k.threshold = "head", True, .6
    C = Vector((0, a.y - .012, top - .112))
    at = lambda x, y, z: C + Vector((x, y, z))
    put = lambda o: h.rigid(o, "head")
    smooth = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))

    def face(d):
        """One continuous surface: skull, brow ridge, deep sockets, cheekbones, muzzle and jaw."""
        X, Z, front = d.x, d.z, smooth(-d.y * 1.6)
        g = lambda x0, z0, sx, sz: math.exp(-(((abs(X) - x0) if x0 else X) / sx) ** 2 - ((Z - z0) / sz) ** 2) * front
        y = d.y * .100
        y -= .022 * g(0, .31 + .16 * abs(X), .52, .085) - .006 * g(0, .33, .07, .12)
        y += .015 * g(.33, .13, .15, .10)
        y -= .014 * g(.50, -.04, .15, .13)
        y -= .033 * g(0, -.46, .37, .25)
        y -= .009 * g(0, -.02, .12, .20) + .011 * g(0, -.22, .16, .07)
        y += .013 * g(.44, -.40, .13, .18)
        y -= .012 * g(0, -.76, .20, .10)
        y += .0075 * math.exp(-((Z + .50 + .35 * X * X) / .024) ** 2 - (X / .36) ** 4) * front          # mouth
        y += .0045 * math.exp(-((Z + .20 + (abs(X) - .16) * 1.1) / .035) ** 2 - ((abs(X) - .24) / .12) ** 2) * front   # folds beside the nose
        y += .006 * math.exp(-((abs(X) - .055) / .028) ** 2 - ((Z + .245) / .024) ** 2) * front         # nostrils
        jaw = 1 - .20 * smooth((-Z - .25) / .7)
        return Vector((d.x * .088 * jaw, y, d.z * .118))

    def bare(d):
        """1 where the face has no fur."""
        X, Z = abs(d.x), d.z
        if d.y > -.25:
            return 0
        r = (X / .62) ** 2 + ((Z + .16) / .62) ** 2
        return smooth((1.12 - r) / .28) * smooth((.24 + .26 * X - Z) / .08)
    N, M = 200, 130

    def unit(u, v):
        q, t = u * 2 * math.pi, .02 + v * (math.pi - .04)
        return Vector((math.sin(q) * math.sin(t), -math.cos(q) * math.sin(t), math.cos(t)))
    o = grid("head", lambda u, v: C + face(unit(u, v)), N, M, coat, closed=True)
    tone = o.data.color_attributes.new("bare", "FLOAT_COLOR", "POINT")
    for j in range(M + 1):
        for i in range(N):
            d = unit(i / N, j / M)
            k = bare(d)
            dark = 1.2 * math.exp(-((abs(d.x) - .33) / .17) ** 2 - ((d.z - .12) / .13) ** 2) + .5 * math.exp(-((d.z + .20 + (abs(d.x) - .16) * 1.1) / .05) ** 2 - ((abs(d.x) - .24) / .14) ** 2) + .8 * math.exp(-((d.z + .50 + .35 * d.x ** 2) / .03) ** 2 - (d.x / .3) ** 4)
            tone.data[j * N + i].color = (k, min(1, dark), 0, 1)
    blend = coat.copy()                                                          # fur colour outside, skin inside, darker round eyes and mouth
    blend.use_fake_user = True
    n, l = blend.node_tree.nodes, blend.node_tree.links
    bsdf = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    attr, sep = n.new("ShaderNodeVertexColor"), n.new("ShaderNodeSeparateColor")
    attr.layer_name = "bare"
    l.new(attr.outputs[0], sep.inputs[0])
    flesh = next(x for x in skin.node_tree.nodes if x.type == "VALTORGB").color_ramp.elements
    m1, m2 = n.new("ShaderNodeMixRGB"), n.new("ShaderNodeMixRGB")
    m1.inputs[1].default_value = [(p + q) / 2 for p, q in zip(flesh[0].color, flesh[1].color)]
    m1.inputs[2].default_value = [c * .22 for c in list(flesh[0].color)[:3]] + [1]
    l.new(sep.outputs[1], m1.inputs[0])
    l.new(sep.outputs[0], m2.inputs[0])
    l.new(bsdf.inputs["Base Color"].links[0].from_socket, m2.inputs[1])
    l.new(m1.outputs[0], m2.inputs[2])
    l.new(m2.outputs[0], bsdf.inputs["Base Color"])
    next(x for x in n if x.type == "BUMP").inputs["Strength"].default_value = .3
    paint(o, blend)
    put(o)
    put(blob(at(0, .014, -.105), (.060, .066, .06), coat))                       # neck
    eye, pupil = material("eye", "ffb21e", 0, .12, 0, 40, .1, emit=.8), material("pupil", "0a0605", 0, .1)
    for s in (-1, 1):
        e = face(Vector((s * .33, -.93, .13)).normalized())
        c = C + e + Vector((0, .0060, 0))
        put(blob(c, (.0138, .0108, .0112), eye, seg=18))
        put(blob(c + Vector((-s * .0006, -.0102, -.0008)), (.0054, .0018, .0060), pupil, seg=12))
        lid = lambda t, up: c + Vector((s * (-.0150 + .030 * t), -.0095 + .0060 * (2 * t - 1) ** 2, (up * .0078 * math.sin(t * math.pi) + .0075 * t - .0028)))
        put(tube("lid", [lid(i / 10, 1) + Vector((0, 0, -.0014 * (1 - i / 10))) for i in range(11)], .0036, skin, taper=[.7, 1, 1.2, 1.3, 1.3, 1.3, 1.2, 1.1, 1, .8, .5]))
        put(tube("lid", [lid(i / 10, -1) for i in range(11)], .0022, skin))
        put(blob(at(s * .098, .012, .006), (.013, .028, .036), coat, s * .2))    # ears
        put(blob(at(s * .104, .002, .006), (.009, .020, .027), skin, s * .2))
    tufts, light = [], []
    for i in range(5200):                                                        # combed back over the skull, out and down at the cheeks
        t = math.acos(1 - 1.86 * (i + .5) / 5200)
        q = i * 2.399963
        d = Vector((math.sin(q) * math.sin(t), -math.cos(q) * math.sin(t), math.cos(t)))
        k = bare(d)
        if k > .30:
            continue
        j = .7 + .6 * ((i * 53) % 101) / 101
        s = 1 if d.x > 0 else -1
        cheek = smooth((-d.y + .15) / .5) * smooth((.30 - d.z) / .3)
        chin = smooth((-d.z - .62) / .2) * smooth((-d.y + .3) / .4)
        back = Vector((d.x * .25, .95, .10 + .35 * max(0, d.z)))
        side = Vector((s * .62, .42, -.62))
        way = back.lerp(side, cheek).lerp(Vector((d.x * .5, -.12, -1)), chin).normalized() + d * .22
        size = (.034 + .046 * max(0, d.z) * smooth((d.y + .75) / .6)) * (1 - cheek) + .052 * cheek
        size = size * (1 - chin) + .048 * chin
        size *= .45 + .55 * smooth((.30 - k) / .30)
        (light if cheek + chin > .55 else tufts).append((C + face(d) * .985, way.normalized() * size * j, .0030))
    for i in range(240):                                                         # shaggy brows, low in the middle
        t = (i % 120) / 119
        s = 1 if i < 120 else -1
        d = Vector((s * (.03 + .52 * t), -.9, .22 + .17 * t + .05 * (i % 4) / 3)).normalized()
        light_ = Vector((s * .8, -.35, .30 + .35 * t)).normalized()
        tufts.append((C + face(d) + Vector((0, -.001, .002 * (i % 3))), light_ * .020, .0030))
    put(fur(tufts, coat))
    put(fur(light, pale, "ruff"))
    # the fillet sits low on the brow and closes in two horns, the plumes rise from it
    ring = lambda u, z=0.0, g=0.0: at(math.sin(u * 6.28318) * (.097 + g), -math.cos(u * 6.28318) * (.110 + g), .070 + z + .010 * math.cos(u * 6.28318))
    put(grid("fillet", lambda u, v: ring(u, (v - .5) * .015, .003), 48, 2, gold, closed=True, thick=.008))
    for z in (-.008, .008):
        put(tube("fillet", [ring(i / 48, z, .005) for i in range(49)], .0042, gold))
    gem = ring(0) + Vector((0, -.010, .004))
    put(blob(gem, (.015, .009, .018), gold, seg=16))
    put(blob(gem + Vector((0, -.007, 0)), (.009, .006, .012), material("ruby", "c01018", .1, .08, 0, 40, .1, emit=.7), seg=16))
    for s in (-1, 1):
        put(tube("horn", [gem + Vector((s * (.012 + .040 * t), .004 + .020 * t, .010 + .050 * math.sin(t * 1.9))) for t in [i / 10 for i in range(11)]], .0062, gold, taper=[1.2 - .9 * i / 10 for i in range(11)]))
    base = at(0, .012, .108)                                                     # crown over the topknot
    put(blob(base, (.034, .034, .030), coat))
    for r, z in ((.036, .012), (.030, .034)):
        put(tube("crown", [base + Vector((math.sin(i / 24 * 6.28318) * r, -math.cos(i / 24 * 6.28318) * r, z)) for i in range(25)], .0055, gold))
    for i in range(7):                                                           # flame-shaped leaves
        q = i / 7 * 6.28318
        tall = .075 if i == 0 else .055
        put(tube("leaf", [base + Vector((math.sin(q) * (.034 + .014 * math.sin(t * 3.1)), -math.cos(q) * (.034 + .014 * math.sin(t * 3.1)), .010 + tall * t)) for t in [k / 8 for k in range(9)]],
                 .0105, gold, taper=[.8, 1, 1.05, 1, .9, .75, .55, .35, .1]))
    red, dark = material("plume", "b4161a", 0, .6, .3, 60, .25), material("plumeband", "5a0c10", 0, .6, .3, 60, .2)
    for s in (-1, 1):
        def spine(t, s=s):
            return base + Vector((s * (.014 + .17 * t + .05 * math.sin(t * 3)), -.02 + .10 * t + .40 * t * t, .035 + .60 * math.sin(t * 2.1) - .14 * t * t))
        put(tube("quill", [spine(i / 24) for i in range(25)], .0052, gold, taper=[1.2 - i / 26 for i in range(25)]))
        for i in range(17):                                                      # overlapping barbs
            t0, t1 = .05 + .93 * i / 17, .05 + .93 * (i + 1.5) / 17
            wide = lambda t: .026 * math.sin(min(1, t * 1.6 + .2) * math.pi / 2) * (1 if t < .7 else max(.02, 1 - min(1, (t - .7) / .3) ** 1.6))
            put(grid("vane", lambda u, v, t0=t0, t1=t1: spine(min(1, t0 + (t1 - t0) * v)) + Vector((s * (u - .5) * 2 * wide(t0) * (1 - .55 * v), .014 * abs(u - .5), 0)), 4, 3, dark if i % 4 == 3 else red, thick=.003))


def monkey_tail(h, coat, side=1):
    """Leaves the pelvis, swings out beside the cape and curls at the end. It follows the hips."""
    p = h.bone("pelvis")[0]
    pts = []
    for i in range(40):
        t = i / 39
        if t < .6:
            q = t / .6
            pts.append(p + Vector((side * .46 * q, .10 + .30 * q ** .8, -.04 - .24 * math.sin(q * 2.0) + .06 * q)))
        else:
            q = (t - .6) / .4
            base = p + Vector((side * .46, .40, -.04 - .24 * math.sin(2.0) + .06))
            w = q * 5.2 - .5
            r = .17 * (1 - .55 * q)
            pts.append(base + Vector((side * (r * math.sin(w) + .17 * math.sin(.5)), .05 * q, .17 * math.cos(.5) - r * math.cos(w) + .12 * q)))
    h.rigid(tube("tail", pts, .022, coat, taper=[1.15 - .5 * i / 39 for i in range(40)]), "pelvis")
    tufts = []
    for i in range(420):
        t = i / 419 * 38
        k, f_ = int(t), t - int(t)
        c, d = pts[k].lerp(pts[k + 1], f_), (pts[k + 1] - pts[k]).normalized()
        n = d.orthogonal().normalized()
        n = n * math.cos(i * 2.4) + d.cross(n) * math.sin(i * 2.4)
        tufts.append((c + n * .015, (d * .8 + n * .55).normalized() * .040, .0055))
    h.rigid(fur(tufts, coat, "tailfur"), "pelvis")


# ---------------------------------------------------------------- characters
def mats(cloth, armour, trim):
    return dict(
        under=material("under", "1c1a20", 0, .75, .5, 90, .3),
        cloth=material("cloth", cloth, 0, .72, .35, 60, .22),
        leather=material("leather", "3a261b", 0, .5, .6, 55, .35),
        steel=material("steel", armour, 1, .3, .25, 30, .3),
        trim=material("trim", trim, 1, .24, .15, 40, .2),
        blade=material("blade", "d4dde6", 1, .16, 0, 1, .08))


def warrior_m(helm=False):
    h = Human("warrior_m", dict(gender=1, age=.56, muscle=.92, weight=.56, proportions=.92, height=.62, cupsize=.5, firmness=.5),
              "toigo_light_skin_male_bronze", "short04" if helm else "faydaen_hair_1", "1c1512")
    m = mats("7a1a20", "77818f", "c8963c")
    h.wear("matcreator_mc-bodysuit-2021", m["under"])
    h.wear("matcreator_mc-scifi-armor_jupiter7", m["steel"])
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    h.tint(h.asset("clothes", "grinsegold_beard_sigmund_wip", "Clothes"), "1c1512")
    pauldrons(h, m["steel"], m["trim"], 1.22)
    skirt(h, m["cloth"], m["trim"], .4, 6, .1, wide=1.1)
    belt(h, m["leather"], m["trim"], 1.06)
    if helm:
        helmet(h, m["steel"], m["trim"], material("plume", "8e1a1c", 0, .7, 0, 40, .4))
    h.cape = cape(h, m["cloth"], m["trim"])
    p = pole_mats()
    glaive(h, p["dark"], p["edge"], p["gilt"], p["shaft"])
    return h


def warrior_f(helm=False):
    h = Human("warrior_f", dict(gender=0, age=.52, muscle=.66, weight=.44, proportions=.95, height=.58, cupsize=.55, firmness=.8),
              "toigo_light_skin_female_bronze_with_makeup", "short02" if helm else "long01", "2c1810")
    m = mats("1d3f86", "aeb7c2", "d8b25a")
    h.wear("matcreator_mc-bodysuit-2021", m["under"])
    h.wear("matcreator_mc-scifi-armor_jupiter7", m["steel"])
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    pauldrons(h, m["steel"], m["trim"], .95)
    skirt(h, m["cloth"], m["trim"], .4, 6, .12, wide=1.12)
    belt(h, m["leather"], m["trim"])
    if helm:
        helmet(h, m["steel"], m["trim"], material("plume", "24489a", 0, .7, 0, 40, .4))
    h.cape = cape(h, m["cloth"], m["trim"], 1.05, .22)
    sword(h, m["blade"], m["trim"], m["leather"], .92, .03)
    return h


def pole_mats():
    return dict(dark=material("darksteel", "6a2c16", .9, .36, .45, 35, .5, emit=.35), edge=material("edge", "ff8a2a", .3, .3, .2, 40, .3, emit=2.2),
                gilt=material("gilt", "c08a34", 1, .3, .35, 40, .35), shaft=material("shaft", "241a18", .2, .45, .4, 60, .3),
                silver=material("silver", "9aa0a8", 1, .34, .35, 45, .55), lacquer=material("lacquer", "5c1a14", .05, .28, .25, 50, .3))


def mage(name, gender):
    man = gender == 1
    h = Human(name, dict(gender=gender, age=.6 if man else .5, muscle=.62 if man else .5, weight=.48 if man else .42, proportions=.9, height=.62 if man else .56, cupsize=.5, firmness=.7),
              "middleage_asian_male" if man else "toigo_light_skin_with_natural_makeup", "long01" if man else "braid01", "cfd0d4" if man else "17100e")
    robe = material("robe", "20324f" if man else "6a1f45", 0, .68, .4, 55, .25)
    h.wear("matcreator_mc-bodysuit-2021", material("under", "1a1a22", 0, .75, .5, 90, .3))
    h.wear("donitz_monk_robe", robe)
    p, m = pole_mats(), mats("d9c9a0" if man else "2a1a3c", "8a8f98", "d0a040")
    if man:
        h.tint(h.asset("clothes", "rehmanpolanski_beard_viking", "Clothes"), "cfd0d4")
    skirt(h, m["cloth"], m["trim"], .5, 4, .1, wide=1.12)
    belt(h, m["leather"], m["trim"], 1.12)
    pauldrons(h, robe, m["trim"], 1.0, 2)
    h.cape = cape(h, robe, m["trim"], 1.1, .24)
    staff(h, p["silver"], p["lacquer"], p["gilt"])
    return h


def crown(h):
    """Highest point of the finished head; raw vertices ignore the body shape."""
    bpy.context.view_layer.update()
    a = h.bone("head")[0]
    e = h.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    z = max(v.z for v in (h.body.matrix_world @ q.co for q in me.vertices) if abs(v.x) < .07 and abs(v.y - a.y) < .1)
    e.to_mesh_clear()
    return z


def helmet(h, steel, trim, plume):
    """Open steppe helmet: ridged bowl, brow band, cheek and neck guards, and a long horse-hair plume."""
    a, b = h.bone("head")
    top = crown(h)
    cy, z0 = a.y - .012, top - .118          # brow line
    rx, ry = .092, .112

    def bowl(u, v):
        t, q = u * 2 * math.pi, v * math.pi / 2
        k = math.cos(q) ** .82 * (1 + .022 * math.cos(t * 8) * math.cos(q))
        return Vector((math.sin(t) * rx * k, cy - math.cos(t) * ry * k, z0 + .142 * math.sin(q) ** 1.05))
    h.rigid(grid("bowl", bowl, 48, 12, steel, closed=True, thick=.006), "head")
    band = lambda u, v: Vector((math.sin(u * 6.2832) * (rx + .006), cy - math.cos(u * 6.2832) * (ry + .006), z0 - .012 + v * .03 + .012 * max(0, math.cos(u * 6.2832)) ** 8))
    h.rigid(grid("brow", band, 48, 2, trim, closed=True, thick=.006), "head")
    for i in range(8):                          # ribs up to the finial
        h.rigid(tube("rib", [bowl(i / 8, k / 10) * 1.0 + Vector((0, 0, .002)) for k in range(10)], .0042, trim), "head")
    tip = z0 + .142
    for z, r0 in ((0, .022), (.02, .014), (.034, .019)):
        h.rigid(tube("finial", [(0, cy, tip + z - .008), (0, cy, tip + z + .012)], r0, trim), "head")

    def guard(u, v):                            # lamellar curtain round the neck, open at the face
        t = (.19 + .62 * u) * 2 * math.pi
        row = 1 + .03 * (v * 5 % 1)
        return Vector((math.sin(t) * (rx + .004 + .03 * v) * row, cy - math.cos(t) * (ry + .004 + .022 * v) * row, z0 - .012 - .15 * v))
    h.rigid(grid("guard", guard, 40, 20, steel, thick=.005), "head")
    h.rigid(tube("hem", [guard(i / 40, 1) for i in range(41)], .005, trim), "head")
    for i in range(110):                        # plume: strands that rise, then fall behind
        t = i * 2.399
        w = .05 * math.sqrt(i / 110)
        dx, dy = math.sin(t) * w, math.cos(t) * w
        L = .4 + .12 * ((i * 37) % 10) / 10
        pts = [(dx * (.25 + 1.3 * q), cy + dy * (.25 + q) + .30 * q ** 1.5 + .02, tip + .03 + .15 * math.sin(min(1, q * 1.5) * math.pi * .62) - L * max(0, q - .3) ** 1.5) for q in [k / 9 for k in range(10)]]
        h.attach(tube("plume", pts, .0042, plume, taper=[1 - .07 * k for k in range(10)]), lambda p: {"head": 1})


def bow(h, wood, trim, string):
    """Recurved composite bow in the left fist. Returns the string anchor used for drawing."""
    P = grip_frame(h, "l")
    N = 36
    limb = lambda t: (t * .78, .02 - .15 * math.sin(min(1, abs(t) * 1.08) * math.pi / 2) ** 2 + .2 * max(0, abs(t) - .74) ** 1.25 * 2.4)
    pts = [limb(i / N * 2 - 1) for i in range(N + 1)]
    F = lambda along, back: P(along, -back - .0, 0)
    parts = [tube("bow", [F(x, -y) for x, y in pts], .0155, wood, taper=[.55 + .75 * (1 - abs(i / N * 2 - 1)) for i in range(N + 1)]),
             tube("grip", [F(-.07, -.02), F(.07, -.02)], .021, trim)]
    for k in (-1, 1):
        for q in (.2, .55, .97):
            x, y = limb(k * q)
            parts.append(tube("ring", [F(x - .012, -y), F(x + .012, -y)], .019 if q < .9 else .013, trim))
    a, b = limb(-.97), limb(.97)
    parts.append(tube("string", [F(a[0], -a[1]), F(b[0], -b[1])], .0028, string))
    for q in parts:
        h.rigid(q, "hand_l")


def quiver(h, leather, trim, shaft, feather):
    a, b = h.bone("spine_03")[0], h.bone("spine_03")[1]
    base = Vector((.1, max(a.y, b.y) + .15, a.z - .2))
    d = Vector((-.42, .03, 1)).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized()
    out = side.cross(d).normalized()
    ring = lambda x, r, t: base + d * x + side * math.cos(t) * r + out * math.sin(t) * r * .75
    h.rigid(grid("quiver", lambda u, v: ring(v * .5, .05 + .016 * v, u * 6.2832), 20, 6, leather, closed=True, thick=.008), "spine_03")
    for v in (.03, .3, .49):
        h.rigid(tube("hoop", [ring(v, .056 + .016 * v * 2, i / 20 * 6.2832) for i in range(21)], .006, trim), "spine_03")
    for i in range(9):
        t = i * 2.4
        c = ring(.1, .032 * math.sqrt(i / 9), t) - base
        p = base + c
        h.rigid(tube("arrow", [p, p + d * (.56 + .03 * (i % 3))], .0045, shaft), "spine_03")
        e = p + d * (.47 + .03 * (i % 3))
        for k in range(3):
            q = k * 2.094 + i
            w = side * math.cos(q) + out * math.sin(q)
            h.rigid(mesh("fletch", [e, e + w * .024 + d * .02, e + w * .024 + d * .085, e + d * .1], [(0, 1, 2, 3)], feather, thick=.002), "spine_03")


def hood(h, cloth, trim):
    """Deep hood with a pointed brow; leaves the face open."""
    a, _ = h.bone("head")
    top = crown(h)
    cy, cz = a.y - .005, top - .12

    def f(u, v):
        t = (u - .5) * 2                        # ear to ear over the head
        q = v                                   # brow to nape
        ang = t * math.pi * .74
        depth = -.128 + .27 * q
        w = .108 + .028 * math.sin(q * math.pi) - .02 * q
        ht = .142 + .03 * math.sin(q * math.pi * .8) - .1 * q ** 2.2
        low = max(0, abs(t) - .62) / .38
        return Vector((math.sin(ang) * w * (1 - .1 * low), cy + depth + .03 * low * (1 - q), cz + math.cos(ang) * ht - .1 * low))
    h.rigid(grid("hood", f, 30, 16, cloth, thick=.008, sub=1), "head")
    h.rigid(tube("hoodrim", [f(i / 40, 0) for i in range(41)], .006, trim), "head")

    def cowl(u, v):
        t = u * 2 * math.pi
        r = .085 + .15 * v ** 1.1
        return Vector((math.sin(t) * r * 1.12, cy + .02 - math.cos(t) * r * .82, cz - .085 - .15 * v + .035 * math.sin(v * math.pi)))
    h.rigid(grid("cowl", cowl, 40, 8, cloth, closed=True, thick=.01, sub=1), "spine_03")
    h.rigid(tube("cowlrim", [cowl(i / 40, 1) for i in range(41)], .006, trim), "spine_03")


def straps(h, leather, trim):
    """Crossed baldrics over the chest with small buckles."""
    a = h.bone("spine_02")[0]
    for s in (1, -1):
        pts = []
        for i in range(25):
            t = i / 24
            hit, at, n, _ = h.body.ray_cast(Vector((s * (.15 - .3 * t), -2, a.z + .27 - .33 * t)), Vector((0, 1, 0)))
            if hit:
                pts.append(at + n * .03)
        h.attach(tube("strap", pts, .014, leather), lambda p: {"spine_03": min(1, max(0, (p.z - a.z) / .16)), "spine_01": 1 - min(1, max(0, (p.z - a.z) / .16))})


def archer(name, gender):
    man = gender == 1
    h = Human(name, dict(gender=gender, age=.52, muscle=.78 if man else .62, weight=.46 if man else .4, proportions=.95, height=.62 if man else .58, cupsize=.5, firmness=.8),
              "toigo_light_skin_male_bronze" if man else "toigo_light_skin_female_bronze_with_makeup", "short02" if man else "ponytail01", "3a2416" if man else "5a2c14")
    m = mats("2f5136" if man else "2c6a5a", "6d6a5e", "c09a4a")
    hide = material("hide", "5a3b24", 0, .55, .6, 45, .35)
    h.wear("matcreator_mc-bodysuit-2021", material("under", "2c3324" if man else "233330", 0, .8, .6, 80, .3))
    h.wear("culturalibre_hero-heroine_gloves_1", hide)
    h.wear("rehmanpolanski_viking_boots" if man else "culturalibre_heroine_boots_1", hide)
    if man:
        h.wear("rehmanpolanski_viking_tunic", m["cloth"])
    else:
        h.wear("matcreator_mc-scifi-armor_jupiter7", hide)
    pauldrons(h, hide, m["trim"], .9 if man else .82, 2)
    skirt(h, m["cloth"], m["trim"], .34, 4, .1, gap=.2, wide=1.16 if man else 1.12)
    belt(h, m["leather"], m["trim"], 1.13 if man else 1.05)
    h.cape = cape(h, m["cloth"], m["trim"], .85, .2)
    quiver(h, hide, m["trim"], material("ash", "b08d5a", 0, .6), material("feather", "d8d2c4", 0, .8))
    bow(h, material("yew", "6e3218", 0, .35, .4, 60, .35), m["trim"], material("string", "e8e0cc", 0, .7))
    return h


def assassin(name, gender):
    man = gender == 1
    h = Human(name, dict(gender=gender, age=.5, muscle=.8 if man else .66, weight=.44 if man else .38, proportions=.98, height=.6 if man else .57, cupsize=.5, firmness=.8),
              "toigo_light_skin_male_bronze" if man else "toigo_light_skin_female_bronze_with_makeup", "short04" if man else "bob02", "15110f" if man else "1a0f16")
    m = mats("3a1c46" if man else "571426", "4c505a", "a9adb6")
    hide = material("hide", "201a1e", 0, .42, .6, 45, .35)
    h.wear("matcreator_mc-bodysuit-2021", material("under", "17151b", 0, .7, .6, 80, .3))
    h.wear("matcreator_mc-scifi-armor_jupiter7", hide)
    h.wear("culturalibre_hero-heroine_gloves_1", hide)
    pauldrons(h, m["steel"], m["trim"], .78, 2)
    skirt(h, m["cloth"], m["trim"], .44, 4, .07, gap=.34, wide=1.1)
    belt(h, m["leather"], m["trim"], 1.04)
    if man:
        hood(h, m["cloth"], m["trim"])
    else:
        h.cape = cape(h, m["cloth"], m["trim"], .7, .13)
    for hand in "rl":
        sword(h, m["blade"], m["trim"], m["leather"], .5, .028, hand)
    return h


def two_tone(o, low, height):
    """Everything of a garment below a height gets a second material."""
    o.data.materials.append(low)
    w = o.matrix_world
    for f in o.data.polygons:
        if (w @ f.center).z < height:
            f.material_index = 1


def rope(h, pts, mat, r=.010, bone="spine_03"):
    """Two twisted strands along a path."""
    pts = [Vector(p) for p in pts]
    n = len(pts) * 5
    for ph in (0, math.pi):
        out = []
        for i in range(n):
            t = i / (n - 1) * (len(pts) - 1)
            k = min(int(t), len(pts) - 2)
            c, d = pts[k].lerp(pts[k + 1], t - k), (pts[k + 1] - pts[k]).normalized()
            a = d.cross(Vector((0, 1, 0)))
            a = (a if a.length > .1 else Vector((1, 0, 0))).normalized()
            q = i * .9 + ph
            out.append(c + (a * math.cos(q) + d.cross(a) * math.sin(q)) * r * .62)
        h.rigid(tube("rope", out, r * .72, mat, seg=6), bone)


def monkey_king(name, gender, long=False):
    """The fifth class: a scowling monkey in layered antique gold, tiger pelt at the hips, a knotted yellow sash,
    a red cape, a flame crown with two plumes and the iron staff. The man is russet, the woman silver.
    long=True draws the staff at its grown length, for the atlas the client uses at 4.5 reach and up."""
    man = gender == 1
    h = Human(name, dict(gender=gender, age=.42, muscle=.9 if man else .7, weight=.46 if man else .4, proportions=.95, height=.58 if man else .55, cupsize=.4, firmness=.8),
              "toigo_light_skin_male_bronze" if man else "toigo_light_skin_female_bronze_with_makeup", None, None)
    coat = material("coat", "7a4420" if man else "b4ada4", 0, .82, 1.0, 120, .45)
    pale = material("ruff", "b98548" if man else "efe9de", 0, .85, .4, 90, .3)
    skin = material("face", "b8705a" if man else "cf8f80", 0, .55, .25, 60, .15)
    gold = material("gold", "d29a38", 1, .27, .25, 40, .3)
    plate = lamellar("plate", "9c6c28" if man else "b4bac6", "3a2410" if man else "3c3e4a")
    red = material("red", "9c1a18" if man else "7c1230", 0, .7, .35, 60, .22)
    trousers = material("trousers", "5a1816" if man else "2c1a34", 0, .8, .4, 70, .3)
    boots = material("boots", "2a1a14", 0, .5, .6, 55, .4)
    yellow = material("sash", "e0a424", 0, .65, .4, 80, .22)
    iron = material("iron", "17151a", .7, .3, .3, 50, .35)
    hot = material("hotgold", "e0902a", 1, .26, .25, 40, .25, emit=.13)   # the staff's ends shine by themselves
    hip, knee = h.bone("pelvis")[0], h.bone("calf_l")[0]
    two_tone(h.wear("matcreator_mc-bodysuit-2021", coat), trousers, hip.z + .06)      # furred arms, cloth legs
    cuirass = h.wear("matcreator_mc-scifi-armor_jupiter7", plate)
    two_tone(cuirass, boots, knee.z - .02)
    h.wear("culturalibre_hero-heroine_gloves_1", material("wrap", "5a2418", 0, .6, .6, 60, .35))
    monkey_head(h, coat, pale, skin, gold)
    for s in "lr":                                                # greaves: knee boss, shin plate, two straps
        k, f = h.bone(f"calf_{s}")
        ax = (f - k).normalized()
        P = lambda d, a_, r, k=k, ax=ax: k + ax * d + Vector((math.sin(a_) * r, -math.cos(a_) * r * 1.05 + .012, 0))
        h.rigid(blob(P(.0, 0, .070), (.045, .026, .055), gold), f"calf_{s}")
        h.rigid(grid("shin", lambda u, v: P(.05 + .24 * v, (u - .5) * 2.0, .070 - .014 * v + .008 * math.cos((u - .5) * 3)), 12, 6, plate, thick=.008, sub=1), f"calf_{s}")
        for d in (.05, .29):
            h.rigid(tube("greave", [P(d, i / 24 * 6.28318, .073 - .058 * (d - .05)) for i in range(25)], .0065, gold), f"calf_{s}")
    pauldrons(h, plate, gold, 1.22 if man else 1.0)
    for s in "lr":                                                # cloud scrolls standing on the shoulders
        a, b = h.bone(f"upperarm_{s}")
        x = 1 if a.x > 0 else -1
        for i in range(6):
            t = i / 5
            c = a + Vector((x * (-.02 + .05 * t), -.055 + .11 * t, .115 - .012 * abs(i - 2.5)))
            h.rigid(tube("scroll", [c + Vector((x * (.030 * q + .018 * math.sin(q * 5)), .018 * math.cos(q * 5) * (t - .5) * 2, .062 * q)) for q in [k / 8 for k in range(9)]], .0095, gold, taper=[1.2, 1.15, 1.1, 1, .85, .7, .5, .35, .15]), f"upperarm_{s}")
    waist = hip.z + .10                                           # a wrapped middle closes the gap over the belt
    cy = h.bone("thigh_l")[0].y - .005
    h.attach(grid("wrap", lambda u, v: Vector((math.sin(u * 6.28318) * (.150 - .010 * v if man else .138 - .012 * v), cy - math.cos(u * 6.28318) * (.118 + .006 * v), waist + .13 * v)), 36, 5, boots, closed=True, thick=.012),
             lambda p: {"pelvis": 1 - min(1, (p.z - waist) / .13), "spine_01": min(1, max(0, (p.z - waist) / .13))})
    k = .98 if man else .92
    skirt(h, red, gold, .50, 4, .09, gap=.22, wide=k - .02)       # red cloth, the tiger pelt over it
    skirt(h, tiger(), gold, .33, 5, .10, gap=.1, wide=k + .04)
    belt(h, boots, gold, k + .03)
    front = cy - .13 * (k + .03) - .030                           # the yellow sash: twice round, a knot, long ends
    for dz in (.004, .030):
        h.rigid(tube("sash", [(math.sin(i / 32 * 6.28318) * .184 * k, cy - math.cos(i / 32 * 6.28318) * .143 * k - .004, hip.z + .058 + dz + .006 * math.sin(i)) for i in range(33)], .0125, yellow), "pelvis")
    knot = Vector((.045, front, hip.z + .072))
    h.rigid(blob(knot, (.026, .020, .022), yellow), "pelvis")
    for a_, L in ((-.6, .07), (.7, .08)):                         # loops of the bow
        h.rigid(tube("loop", [knot + Vector((math.sin(a_ + q) * L * math.sin(q * 1.0), -.012 * math.sin(q), .5 * L * math.sin(q * 2) - .02 * q)) for q in [i / 12 * math.pi for i in range(13)]], .010, yellow), "pelvis")
    for x, L, w in ((-.022, .40, 1), (.030, .31, -1)):
        h.attach(grid("sashend", lambda u, v: knot + Vector((x * (1 + 2 * v) + (u - .5) * (.030 + .030 * v), -.010 - .075 * v + .012 * math.sin(v * 7 + w), -L * v)), 4, 12, yellow, thick=.006),
                 lambda p: {"pelvis": .55, "thigh_l": .45})
    chest = h.bone("spine_03")[0]

    def on_chest(x, z):                                           # cord across the breastplate
        near = Vector((x, 0, z))
        for o in (cuirass, h.body):
            ok, p, _, _ = o.ray_cast(o.matrix_world.inverted() @ Vector((x, -2, z)), Vector((0, 1, 0)))
            if ok and (not near.y or (o.matrix_world @ p).y < near.y):
                near = o.matrix_world @ p
        return near + Vector((0, -.016, 0))
    rope(h, [on_chest(-.12 + .23 * t, chest.z + .17 - .27 * t) for t in [i / 14 for i in range(15)]], yellow, .010)
    neck = h.bone("neck_01")[0]
    h.rigid(grid("scarf", lambda u, v: neck + Vector((math.sin(u * 6.28318) * (.080 + .055 * v), .014 - math.cos(u * 6.28318) * (.078 + .040 * v), .022 - .070 * v + .010 * math.sin(u * 40) * v)), 40, 8, red, closed=True, thick=.014, sub=1), "spine_03")
    monkey_tail(h, coat)
    h.cape = cape(h, red, gold, .95, .2)
    size = 1.55 if long else 1.0
    pillar(h, hot, iron, size)
    h.staff_top = planted(h, hot, iron, size)
    return h


def civilian(name, gender, skin, hair, tone, clothes, robe, trim, hat=None, weight=.45, age=.55, beard=None):
    h = Human(name, dict(gender=gender, age=age, muscle=.55, weight=weight, proportions=.85, height=.55, cupsize=.45, firmness=.7), skin, hair, tone)
    for piece, color in clothes:
        h.wear(piece, material(piece, color, 0, .82, .5, 60, .25))
    if beard:
        h.tint(h.asset("clothes", beard, "Clothes"), tone)
    cloth, gilt = material("sash", robe, 0, .75, .4, 60, .2), material("trim", trim, .2, .5, .2, 40, .2)
    belt(h, cloth, gilt, (1.1 if gender else 1.0) if len(clothes) > 2 else (1.06 if gender else .96))
    top, y = h.bone("pelvis")[0].z + .06, h.bone("pelvis")[0].y

    def tail(u, v, x=0.0):                      # sash ends hanging in front
        return Vector((x + (u - .5) * (.07 + .02 * v), y - .165 - .035 * v, top - .42 * v))
    for x, k in ((.02, 1), (-.05, .8)):
        h.attach(grid("sash", lambda u, v: tail(u, v * k, x), 4, 8, cloth, thick=.006), lambda p: {"pelvis": .5, "thigh_l": .25, "thigh_r": .25})
    if hat:
        a = h.bone("head")[0]
        z = crown(h)
        h.rigid(turned(lambda q, x=0.0, y=0.0: Vector((x, a.y - .01 + y, z - .05 + q)), [(0, .102), (.03, .106), (.05, .1), (.07, .085), (.075, .06), (.12, .055), (.13, .04), (.135, .001)], material("hat", hat, 0, .8, .4, 50, .2), 28), "head")
    return h


def guard():
    h = Human("guard", dict(gender=1, age=.58, muscle=.88, weight=.55, proportions=.85, height=.62, cupsize=.5, firmness=.5), "toigo_light_skin_male_bronze", "short04", "1c1512")
    m = mats("5a1a18", "7a5a48", "b98a3c")
    h.wear("matcreator_mc-bodysuit-2021", material("under", "4a1614", 0, .8, .5, 90, .3))
    h.wear("matcreator_mc-scifi-armor_jupiter7", material("lamellar", "6a3a2a", .5, .42, .9, 42, .35, kind="scales"))
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    pauldrons(h, m["steel"], m["trim"], 1.05)
    skirt(h, material("plates", "6a2a20", .3, .45, .9, 45, .35, kind="scales"), m["trim"], .46, 6, .08, wide=1.1)
    belt(h, m["leather"], m["trim"], 1.06)
    helmet(h, material("helm", "8d939c", 1, .3, .25, 30, .3), m["trim"], material("plume", "8e1a1c", 0, .7, 0, 40, .4))
    sword(h, m["blade"], m["trim"], m["leather"], .85, .032)
    return h


TOWN = {
    "elder": lambda: civilian("elder", 1, "middleage_asian_male", "rehmanpolanski_hair_bun_brown", "d8d8d6", [("matcreator_mc-bodysuit-2021", "2a2c3c"), ("donitz_monk_robe", "8d8f9c")], "3a4468", "c8b27a", age=.85, weight=.4, beard="rehmanpolanski_beard_viking"),
    "merchant": lambda: civilian("merchant", 1, "middleage_asian_male", "short04", "1a1412", [("matcreator_mc-bodysuit-2021", "222a38"), ("donitz_monk_robe", "34507a")], "24385c", "c8a24a", hat="22304c", weight=.62, age=.65, beard="wdg_scruffy_beard"),
    "smith": lambda: civilian("smith", 1, "toigo_light_skin_male_bronze", "short04", "15100e", [("rehmanpolanski_viking_pants", "2f2620"), ("rehmanpolanski_viking_boots", "3a261b"), ("rehmanpolanski_viking_tunic", "7a3a22")], "3a261b", "8a6a3a", weight=.6, age=.6, beard="grinsegold_beard_sigmund_wip"),
    "tailor": lambda: civilian("tailor", 0, "toigo_light_skin_with_natural_makeup", "rehmanpolanski_hair_bun_brown", "17100e", [("matcreator_mc-bodysuit-2021", "5a2a3c"), ("donitz_monk_robe", "b05a78")], "7a2c4c", "e0c070"),
    "townsman_a": lambda: civilian("townsman_a", 1, "toigo_light_skin_male_bronze", "rehmanpolanski_hair_bun_brown", "17100e", [("rehmanpolanski_viking_pants", "3a3c42"), ("rehmanpolanski_viking_boots", "2c2420"), ("rehmanpolanski_viking_tunic", "8a949c")], "59646e", "3c444c"),
    "townsman_b": lambda: civilian("townsman_b", 1, "middleage_asian_male", "rehmanpolanski_hair_bun_brown", "1c1410", [("rehmanpolanski_viking_pants", "4a3a2c"), ("rehmanpolanski_viking_boots", "2c2018"), ("rehmanpolanski_viking_tunic", "8a6a48")], "6a4a30", "3a281a"),
    "townswoman": lambda: civilian("townswoman", 0, "toigo_light_skin_with_natural_makeup", "long01", "120d0c", [("matcreator_mc-bodysuit-2021", "c8c4b8"), ("donitz_monk_robe", "5a86b8")], "3a5f94", "d8d0b8"),
    "guard": guard,
}


class Dummy:
    """Wooden training figure on a post. It only sways and breaks."""
    cape, edges = None, {}

    def __init__(self):
        self.rig = bpy.data.objects.new("Dummy", None)
        self.body = bpy.data.objects.new("Pivot", None)
        for o in (self.rig, self.body):
            bpy.context.scene.collection.objects.link(o)
        self.body.parent = self.rig
        wood, dark, rope = material("wood", "8f7046", 0, .75, .9, 18, .3), material("dark", "6a4626", 0, .8, .9, 18, .35), material("rope", "c8ab74", 0, .9, .8, 90, .3)
        up = lambda q, x=0.0, y=0.0: Vector((x, y, q))
        arm = lambda q, x=0.0, y=0.0: Vector((q, x, 1.28 + y))
        parts = [turned(up, [(0, .3), (.05, .3), (.08, .26), (.09, .06)], dark, 24), turned(up, [(.05, .055), (.8, .05), (1.7, .045)], dark, 14),
                 turned(up, [(.78, .1), (.8, .135), (.95, .14), (1.12, .165), (1.3, .19), (1.38, .17), (1.42, .08), (1.44, .05)], wood, 24),
                 turned(up, [(1.45, .05), (1.48, .09), (1.56, .118), (1.64, .115), (1.72, .08), (1.75, .001)], wood, 24),
                 turned(arm, [(-.62, .001), (-.6, .06), (-.55, .07), (-.42, .055), (-.2, .06), (0, .06), (.2, .06), (.42, .055), (.55, .07), (.6, .06), (.62, .001)], wood, 16)]
        for z, r0 in ((.86, .143), (1.08, .163), (1.2, .18), (1.46, .062), (.5, .058)):
            for k in range(3):
                parts.append(tube("rope", [(math.sin(i / 24 * 6.2832) * (r0 + .008), math.cos(i / 24 * 6.2832) * (r0 + .008), z + k * .02) for i in range(25)], .011, rope))
        for s in (-1, 1):
            for k in range(3):
                parts.append(tube("rope", [(s * (.3 + k * .02), math.sin(i / 16 * 6.2832) * .066, 1.28 + math.cos(i / 16 * 6.2832) * .066) for i in range(17)], .01, rope))
        for q in parts:
            q.parent = self.body

    def pose(self, anim, t):
        a = 0
        if anim == "hit":
            a = 15 * math.sin(t * math.pi * 2.5) * (1 - t) ** 1.3
        elif anim == "death":
            a = 84 * min(1, t / .8) ** 2 - 5 * math.sin(max(0, t - .8) / .2 * math.pi)
        self.body.rotation_euler = (math.radians(a), 0, 0)


CHARACTERS = {**TOWN, "training_dummy": Dummy, "warrior_m": warrior_m, "warrior_f": warrior_f, "warrior_m_helm": lambda: warrior_m(True), "warrior_f_helm": lambda: warrior_f(True), "mage_m": lambda: mage("mage_m", 1), "mage_f": lambda: mage("mage_f", 0),
              "archer_m": lambda: archer("archer_m", 1), "archer_f": lambda: archer("archer_f", 0),
              "assassin_f": lambda: assassin("assassin_f", 0),
              "monkey_king_m": lambda: monkey_king("monkey_king_m", 1), "monkey_king_f": lambda: monkey_king("monkey_king_f", 0),
              "monkey_king_m_long": lambda: monkey_king("monkey_king_m_long", 1, True), "monkey_king_f_long": lambda: monkey_king("monkey_king_f_long", 0, True)}
