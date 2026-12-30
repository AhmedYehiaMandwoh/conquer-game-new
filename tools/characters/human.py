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
        h = self.asset("hair", hair, "Hair")
        self.tint(h, hair_color)
        self.parts = []
        self.cape = None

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
    for q in parts:
        h.rigid(q, "hand_r")


# ---------------------------------------------------------------- characters
def mats(cloth, armour, trim):
    return dict(
        under=material("under", "1c1a20", 0, .75, .5, 90, .3),
        cloth=material("cloth", cloth, 0, .72, .35, 60, .22),
        leather=material("leather", "3a261b", 0, .5, .6, 55, .35),
        steel=material("steel", armour, 1, .3, .25, 30, .3),
        trim=material("trim", trim, 1, .24, .15, 40, .2),
        blade=material("blade", "d4dde6", 1, .16, 0, 1, .08))


def warrior_m():
    h = Human("warrior_m", dict(gender=1, age=.56, muscle=.92, weight=.56, proportions=.92, height=.62, cupsize=.5, firmness=.5),
              "toigo_light_skin_male_bronze", "faydaen_hair_1", "1c1512")
    m = mats("7a1a20", "77818f", "c8963c")
    h.wear("matcreator_mc-bodysuit-2021", m["under"])
    h.wear("matcreator_mc-scifi-armor_jupiter7", m["steel"])
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    h.tint(h.asset("clothes", "grinsegold_beard_sigmund_wip", "Clothes"), "1c1512")
    pauldrons(h, m["steel"], m["trim"], 1.22)
    skirt(h, m["cloth"], m["trim"], .4, 6, .085, wide=1.24)
    belt(h, m["leather"], m["trim"], 1.2)
    h.cape = cape(h, m["cloth"], m["trim"])
    p = pole_mats()
    glaive(h, p["dark"], p["edge"], p["gilt"], p["shaft"])
    return h


def warrior_f():
    h = Human("warrior_f", dict(gender=0, age=.52, muscle=.66, weight=.44, proportions=.95, height=.58, cupsize=.55, firmness=.8),
              "toigo_light_skin_female_bronze_with_makeup", "long01", "2c1810")
    m = mats("1d3f86", "aeb7c2", "d8b25a")
    h.wear("matcreator_mc-bodysuit-2021", m["under"])
    h.wear("matcreator_mc-scifi-armor_jupiter7", m["steel"])
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    pauldrons(h, m["steel"], m["trim"], .95)
    skirt(h, m["cloth"], m["trim"], .4, 6, .12, wide=1.12)
    belt(h, m["leather"], m["trim"])
    h.cape = cape(h, m["cloth"], m["trim"], 1.05, .22)
    sword(h, m["blade"], m["trim"], m["leather"], .92, .03)
    return h


def pole_mats():
    return dict(dark=material("darksteel", "4a4c52", 1, .36, .45, 35, .45), edge=material("edge", "e6ebf0", 1, .16, .1, 60, .08),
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


def reed_bandit():
    h = Human("reed_bandit", dict(gender=1, age=.6, muscle=.72, weight=.5, proportions=.7, height=.5, cupsize=.5, firmness=.5),
              "toigo_light_skin_male_bronze", "short04", "1a1210")
    m = mats("5a4a2c", "6a6660", "6b5a3a")
    h.wear("rehmanpolanski_viking_tunic", material("tunic", "55512f", 0, .85, .6, 60, .35))
    h.wear("rehmanpolanski_viking_pants", material("pants", "2f2620", 0, .85, .5, 60, .3))
    h.wear("rehmanpolanski_viking_boots", m["leather"])
    h.tint(h.asset("clothes", "wdg_scruffy_beard", "Clothes"), "1a1210")
    belt(h, m["leather"], m["trim"], 1.1)
    pauldrons(h, m["leather"], m["trim"], .9, 2)
    sword(h, m["steel"], m["leather"], m["leather"], .72, .045)
    return h


def recolor_skin(h, color, amount=.85):
    """Pulls the painted skin toward one hue while keeping pores and shading."""
    for m in h.body.data.materials:
        nt = m.node_tree
        for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
            s = b.inputs["Base Color"]
            if not s.links:
                continue
            bw, mul, mix = nt.nodes.new("ShaderNodeRGBToBW"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMix")
            mul.operation, mix.data_type = "SCALE", "RGBA"
            mul.inputs[0].default_value = [c * 1.9 for c in lin(color)[:3]]
            mix.inputs["Factor"].default_value = amount
            src = s.links[0].from_socket
            nt.links.new(src, bw.inputs[0])
            nt.links.new(bw.outputs[0], mul.inputs["Scale"])
            nt.links.new(src, mix.inputs["A"])
            nt.links.new(mul.outputs[0], mix.inputs["B"])
            nt.links.new(mix.outputs["Result"], s)


def moss_ogre():
    h = Human("moss_ogre", dict(gender=1, age=.75, muscle=1.0, weight=.95, proportions=.35, height=.9, cupsize=.6, firmness=.4),
              "old_caucasian_male", "sonntag78_junglebook_hair", "14160e")
    recolor_skin(h, "5f7a3c")
    m = mats("3e3322", "55524a", "8a7a50")
    h.wear("rehmanpolanski_viking_pants", material("pants", "3a2c1e", 0, .9, .8, 40, .4))
    skirt(h, material("fur", "4a3826", 0, .95, 1.2, 35, .5), m["leather"], .42, 6, .12, wide=1.3)
    belt(h, m["leather"], m["steel"], 1.33)
    pauldrons(h, m["steel"], m["leather"], 1.7, 2)
    P = grip_frame(h)
    wood, iron = material("club", "4a3420", 0, .85, 1.2, 22, .5), m["steel"]
    parts = [turned(P, [(-.2 + 1.15 * t, .024 + .07 * max(0, t - .3) ** 1.1) for t in [i / 24 for i in range(25)]] + [(.97, .06), (1.0, .001)], wood, 16, lambda a, x: 1 + .1 * math.sin(a * 3 + x * 9))]
    for x in (.55, .75, .9):
        r = .026 + .07 * max(0, (x + .2) / 1.15 - .3) ** 1.1
        parts.append(turned(P, [(x - .03, r), (x - .028, r + .012), (x + .028, r + .014), (x + .03, r)], iron))
        for i in range(6):
            a = i / 6 * 2 * math.pi + x * 5
            parts.append(tube("spike", [P(x, math.cos(a) * r, math.sin(a) * r), P(x, math.cos(a) * (r + .075), math.sin(a) * (r + .075))], .016, iron, taper=[1.2, .1]))
    for q in parts:
        h.rigid(q, "hand_r")
    return h


def ashen_captain():
    h = Human("ashen_captain", dict(gender=1, age=.7, muscle=.95, weight=.55, proportions=.85, height=.85, cupsize=.5, firmness=.5),
              "old_caucasian_male", "long01", "b9b9b4")
    recolor_skin(h, "8a8f94", .9)
    m = mats("1c1a20", "34363c", "8e2a1c")
    glow = material("ember", "ff4a18", 0, .5, 0, 1, .1, emit=5)
    h.wear("matcreator_mc-bodysuit-2021", m["under"])
    h.wear("matcreator_mc-scifi-armor_jupiter7", m["steel"])
    h.wear("culturalibre_hero-heroine_gloves_1", m["leather"])
    h.wear("culturalibre_skull_helmet", material("bone", "b8b09c", 0, .6, .6, 30, .45))
    pauldrons(h, m["steel"], m["trim"], 1.4)
    skirt(h, m["cloth"], m["trim"], .5, 6, .09, wide=1.12)
    belt(h, m["leather"], m["trim"], 1.13)
    h.cape = cape(h, m["cloth"], m["trim"], 1.15, .28)
    sword(h, m["steel"], m["trim"], m["leather"], 1.25, .062, glow=glow)
    return h


CHARACTERS = {"warrior_m": warrior_m, "warrior_f": warrior_f, "mage_m": lambda: mage("mage_m", 1), "mage_f": lambda: mage("mage_f", 0),
              "reed_bandit": reed_bandit, "moss_ogre": moss_ogre, "ashen_captain": ashen_captain}
