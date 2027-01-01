"""The hero after Ahmed's picture: the converted body on our skeleton, with the cape, plumes and tail on spring
bones, real hands, the staff, and the moves. Everything is measured in the picture's pixels.
blender -b --python hero.py -- OUT_DIR ATLAS_SIZE [BODY.ply]"""
import math
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters", "/work/prototype3d/tools"]
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out, size = args[0], int(args[1])
ply = args[2] if len(args) > 2 else None
S = 1.78 / 832                                   # metres in one pixel of the picture
P = lambda x, y, d=0.0: Vector(((x - 443) * S, d, (1085 - y) * S))
ss = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))

human.reset()
sc = bpy.context.scene
sc.render.fps = 30
h = human.Human("hero", dict(gender=1, age=.5, muscle=.85, weight=.5, proportions=.92, height=.56, cupsize=.4, firmness=.8), "toigo_light_skin_male_bronze", None, None)
rig = h.rig
for o in [o for o in bpy.data.objects if o.type == "MESH" and o != h.body]:
    bpy.data.objects.remove(o)

# ------------------------------------------------ the body from the picture
body = None
if ply:
    bpy.ops.wm.ply_import(filepath=ply)
    body = bpy.context.view_layer.objects.active
    me = body.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)                       # converter: y up, z toward the viewer
    lo, hi = co.min(0), co.max(0)
    print("INFO: raw box", lo.round(3), hi.round(3), flush=True)
    k = (1092 - 212) * S / (hi[1] - lo[1])
    kx = (630 - 253) * S / (hi[0] - lo[0])
    print("INFO: scale up %.3f across %.3f" % (k, kx), flush=True)
    z = -(co[:, 2] - (lo[2] + hi[2]) / 2) * k
    new = np.stack([(co[:, 0] - lo[0]) * kx + (253 - 443) * S, z, (co[:, 1] - lo[1]) * k + (1085 - 1092) * S], 1)
    me.vertices.foreach_set("co", new.ravel())
    me.update()
    def outward(o):
        """The converter hands some meshes over inside out."""
        b = bmesh.new(); b.from_mesh(o.data)
        vol = b.calc_volume(signed=True)
        if vol < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces)
            b.to_mesh(o.data)
        b.free()
        print("INFO: volume %.4f" % vol, o.name, flush=True)

    outward(body)
    HB = (387, 212, 504, 406)
    exec(open("/work/prototype3d/tools/hero_head.py").read())
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def mid(x, y, fall=0.0):
    """Depth of the middle of the body behind a pixel."""
    if not body:
        return fall
    a = tree.ray_cast(P(x, y, -3), Vector((0, 1, 0)))[0]
    b = tree.ray_cast(P(x, y, 3), Vector((0, -1, 0)))[0]
    return (a.y + b.y) / 2 if a and b else fall


# ------------------------------------------------ the skeleton, moved onto the picture's joints
old = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones}
spine = mid(443, 560, 0)
J = {"pelvis": (443, 640), "spine_01": (443, 603), "spine_02": (443, 548), "spine_03": (443, 485), "neck_01": (443, 428), "head": (443, 402)}
joint = {n: P(*q, spine) for n, q in J.items()}
joint["head"].y = joint["neck_01"].y = (spine + mid(443, 330, spine)) / 2
for s, sh, up, lo_, ha, th, ca, fo, ba in (("l", (458, 408), (531, 412), (578, 520), (601, 630), (482, 662), (530, 850), (554, 1022), (572, 1072)),
                                           ("r", (428, 408), (355, 412), (305, 520), (280, 630), (404, 662), (376, 850), (353, 1022), (326, 1052))):
    joint["clavicle_" + s] = P(*sh, spine)
    for n, q in (("upperarm", up), ("lowerarm", lo_), ("hand", ha), ("thigh", th), ("calf", ca), ("foot", fo)):
        joint[f"{n}_{s}"] = P(*q, mid(*q, spine))
    joint["ball_" + s] = P(ba[0], 1078, joint["foot_" + s].y - .13)
handT = {}
for s in "lr":
    a, b = old["lowerarm_" + s][0], old["hand_" + s][0]
    turn = (b - a).rotation_difference(joint["hand_" + s] - joint["lowerarm_" + s])
    handT[s] = Matrix.Translation(joint["hand_" + s]) @ turn.to_matrix().to_4x4() @ Matrix.Scale(1.0, 4) @ Matrix.Translation(-b)
hands = h.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
groups = {g.index: g.name for g in h.body.vertex_groups}
isf = lambda n: n[:-2] == "hand" or n[:-2] in motion.FINGERS
keep, wts = {}, {}
for i, v in enumerate(hands.vertices):
    w = {groups[g.group]: g.weight for g in v.groups if g.group in groups and groups[g.group] in old and g.weight > .01}
    f = sum(k for n, k in w.items() if isf(n))
    sd = "l" if v.co.x > 0 else "r"
    wb, we = old["hand_" + sd][0], old["lowerarm_" + sd][0]
    q_ = h.body.matrix_world @ v.co
    sleeve = -.085 < (q_ - wb).dot((wb - we).normalized()) < .02 and (q_ - wb).length < .11      # the wrist goes on inside the bracer
    if f > .35 or sleeve:
        keep[i], wts[i] = h.body.matrix_world @ v.co, w
hv, hf, hw, huv, idx = [], [], [], [], {}
uvl = hands.uv_layers.active.data
for p in hands.polygons:
    if all(i in keep for i in p.vertices):
        for i in p.vertices:
            if i not in idx:
                idx[i] = len(hv)
                sd = "l" if keep[i].x > 0 else "r"
                hv.append(handT[sd] @ keep[i])
                hw.append(wts[i])
        hf.append([idx[i] for i in p.vertices])
        huv.append([tuple(uvl[l].uv) for l in p.loop_indices])
print("INFO: hands", len(hv), "verts", flush=True)

view = bpy.context.view_layer
view.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = rig.data.edit_bones
for b in eb:
    b.use_connect = False
kids = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "head"}
for s in "lr":
    kids.update({f"clavicle_{s}": f"upperarm_{s}", f"upperarm_{s}": f"lowerarm_{s}", f"lowerarm_{s}": f"hand_{s}", f"thigh_{s}": f"calf_{s}", f"calf_{s}": f"foot_{s}", f"foot_{s}": f"ball_{s}"})
for n, q in joint.items():
    b = eb[n]
    b.head = q
    if n in kids:
        b.tail = joint[kids[n]]
    elif n == "head":
        b.tail = P(443, 260, q.y)
    elif n.startswith("ball"):
        b.tail = q + Vector((0, -.07, 0))
for s in "lr":
    for n in ["hand", *motion.FINGERS]:
        if f"{n}_{s}" in eb:
            b = eb[f"{n}_{s}"]
            b.head, b.tail = handT[s] @ old[f"{n}_{s}"][0], handT[s] @ old[f"{n}_{s}"][1]


def chain(name, pts, parent):
    for i in range(len(pts) - 1):
        b = eb.new(f"{name}_{i}")
        b.head, b.tail = pts[i], pts[i + 1]
        b.parent = eb[parent if i == 0 else f"{name}_{i - 1}"]


back = lambda y: (tree.ray_cast(P(443, y, 3), Vector((0, -1, 0)))[0].y if body else .13)
top_y = max(back(400), back(430)) + .022
seat = max(back(560), back(620), back(700), back(760)) + .045


def cape(u, v):
    """u across, v down. It hangs off the shoulders and spreads toward the hem, in deep folds."""
    t = u * 2 - 1
    x = 443 + (372 - 443 + (u * 142)) * (1 - v ** .75) + (t * 172 + 18) * v ** .75
    d = top_y + (seat + .05 - top_y) * ss(v * 2.0) + .06 * v + .035 * (1 - t * t) * (1 - v)
    d += (.042 * math.sin(t * 13.0 + .6 + .5 * math.sin(v * 3)) + .014 * math.sin(t * 27 + 1 + v * 2)) * (.12 + .88 * ss(v * 1.4)) ** 1.0 * min(1, v * 6) - .05 * abs(t) ** 3 * (1 - v * .4)
    return P(x, 383 + 6 * t * t + (520 + 14 * abs(t) ** 3) * v, d)


NC, NJ = 6, 7
for i in range(NC):
    chain(f"cape{i}", [cape(i / (NC - 1), .06 + .94 * j / NJ) for j in range(NJ + 1)], "spine_03")


def spline(pts, n):
    """Even points along a smooth curve through pts."""
    fine = []
    q = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for j in range(24):
            t = j / 24
            fine.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(pts[-1])
    ds = [0]
    for a, b in zip(fine, fine[1:]):
        ds.append(ds[-1] + (b - a).length)
    res, j = [], 0
    for i in range(n + 1):
        w = ds[-1] * i / n
        while j < len(ds) - 2 and ds[j + 1] < w:
            j += 1
        res.append(fine[j].lerp(fine[j + 1], (w - ds[j]) / max(1e-9, ds[j + 1] - ds[j])))
    return res


hy = mid(443, 235, joint["head"].y)
plume = {"l": [(462, 236, 0), (468, 216, .003), (478, 185, .012), (488, 148, .028), (498, 119, .048), (507, 117, .062), (513, 138, .075), (517, 180, .088), (515, 240, .098)],
         "r": [(425, 236, 0), (419, 216, .003), (409, 185, .012), (398, 148, .028), (384, 119, .048), (374, 117, .062), (362, 138, .075), (354, 180, .088), (352, 240, .098)]}
plume = {s: spline([P(x, y, hy + d) for x, y, d in q], 42) for s, q in plume.items()}
for s in "lr":
    chain(f"plume{s}", plume[s][::6], "head")
tail = spline([P(443, 668, seat - .05), P(446, 740, seat - .035), P(452, 830, seat - .02), P(470, 915, seat + .02), P(508, 958, seat + .05), P(556, 957, seat + .06), P(603, 926, seat + .07)], 48)
chain("tail", tail[::6], "pelvis")
bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------ meshes: each one gets its own uv and weights
def make(name, verts, faces, uvs, weights, mat):
    """uvs per vertex; weights per vertex {bone: k}"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs:
        l = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            l.data[lp.index].uv = uvs[lp.vertex_index]
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    bind(o, weights)
    me.materials.append(mat)
    me.shade_smooth()
    return o


def bind(o, weights):
    gs = {}
    for i, w in enumerate(weights):
        w = sorted(((k, b) for b, k in w.items() if k > .004), reverse=True)[:4]
        t = sum(k for k, _ in w)
        for k, b in w:
            if b not in gs:
                gs[b] = o.vertex_groups.new(name=b)
            gs[b].add([i], k / t, "REPLACE")


along = lambda name, t, n: (lambda j, f: {f"{name}_{j}": 1 - f, f"{name}_{min(n - 1, j + 1)}": f} if j + 1 < n else {f"{name}_{n - 1}": 1})(*(lambda q: (int(q), q - int(q)))(max(0, min(n - 1e-4, t * n - .5))))
xsoft, xstaff, xhero = (bpy.data.materials.new(n) for n in ("x_soft", "x_staff", "x_hero"))
V, F, U, Wt = [], [], [], []


def sheet(f, nu, nv, uv, w, flip=False):
    n0 = len(V)
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            V.append(f(u, v)); U.append(uv(u, v)); Wt.append(w(u, v))
    for j in range(nv):
        for i in range(nu):
            a = n0 + j * (nu + 1) + i
            q = (a, a + 1, a + nu + 2, a + nu + 1)
            F.append(q[::-1] if flip else q)


def cape_w(u, v):
    if v < .06:
        return {"spine_03": 1}
    c = u * (NC - 1)
    i = min(NC - 2, int(c))
    f, t, w = c - i, (v - .06) / .94, {}
    for q, k in ((i, 1 - f), (i + 1, f)):
        for b, r in along(f"cape{q}", t, NJ).items():
            w[b] = w.get(b, 0) + k * r
    if v < .16:
        r = ss((v - .06) / .10)
        w = {b: k * r for b, k in w.items()}
        w["spine_03"] = 1 - r
    return w


sheet(cape, 84, 40, lambda u, v: (.002 + u * .496, .998 - v * .996), cape_w)
for s in "lr":
    q = plume[s]
    for turn in (0, 1):                          # two crossed vanes, so a plume has a body from every side
        def vane(u, v, turn=turn):
            i = min(41, int(v * 42))
            f = v * 42 - i
            c, d = q[i].lerp(q[i + 1], f), (q[min(42, i + 2)] - q[max(0, i - 1)]).normalized()
            side = d.cross(Vector((0, 1, 0))).normalized()
            depth = side.cross(d).normalized()
            ax = side if not turn else depth
            other = depth if not turn else side
            k = (u - .5) * 2
            return c + ax * k * .0195 * (1 if not turn else .62) + other * .004 * abs(k)
        sheet(vane, 4, 42, lambda u, v: (.502 + u * .121, .004 + v * .992), lambda u, v, s=s: along("plume" + s, v, 7))
R_tail = lambda t: .0125 * (1.15 - .25 * t) * (1 if t > .04 else .6) * (1 if t < .93 else max(.12, 1 - ((t - .93) / .07) ** 2))


def tube_at(t, a, r):
    i = min(47, int(t * 48))
    c, d = tail[i].lerp(tail[i + 1], t * 48 - i), (tail[min(48, i + 2)] - tail[max(0, i - 1)]).normalized()
    n = d.cross(Vector((0, 1, 0))).normalized()
    m = d.cross(n)
    return c + (n * math.cos(a) + m * math.sin(a)) * r, n * math.cos(a) + m * math.sin(a), d


sheet(lambda u, v: tube_at(v, u * 2 * math.pi, R_tail(v))[0], 10, 48, lambda u, v: (.628 + u * .118, .02 + (v * 5) % 1 * .9 if False else .02 + v * .96), lambda u, v: along("tail", v, 8), True)
rng = np.random.default_rng(3)
for i in range(1500):                            # hairs lying back along it, longer near the tip
    t, a = rng.uniform(.01, .995), rng.uniform(0, 2 * math.pi)
    c, n, d = tube_at(t, a, R_tail(t) * .8)
    L = rng.uniform(.022, .042) * (1 + .5 * ss((t - .7) / .3))
    way = (d * .93 + n * rng.uniform(.22, .5)).normalized()
    sd = way.cross(n).normalized() * .0032
    n0, u0 = len(V), .628 + rng.uniform(0, .10)
    V.extend([c - sd, c + sd, c + way * L * .55 + sd * .7 + n * .001, c + way * L])
    U.extend([(u0, .1), (u0 + .012, .1), (u0 + .012, .5), (u0 + .006, .95)])
    Wt.extend([along("tail", t, 8)] * 4)
    F.extend([(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 3)])
if body:                                         # locks of hair over the solid head, swept up and back
    ctr = P(443, 325, joint["head"].y)
    for i in range(5200):
        zc = 1 - 1.75 * (i + .5) / 5200
        a = i * 2.399963
        d = Vector((math.sin(a) * math.sqrt(1 - zc * zc), -math.cos(a) * math.sqrt(1 - zc * zc), zc))
        c = tree.ray_cast(ctr + d * .6, -d)[0]
        if not c:
            continue
        px_, py_ = c.x / S + 443, 1085 - c.z / S
        front_ = d.y < .12
        if py_ < 256 or py_ > 434 or abs(px_ - 443) > 68 or (c - ctr).length > .24 or (front_ and 276 < py_ < 312) or (py_ > 392 and not front_):
            continue
        ear = 38 < abs(px_ - 443) and 294 < py_ < 366 and d.y < .45
        bare_ = front_ and ((px_ - 443) / 43) ** 2 + ((py_ - 340) / 46) ** 2 < 1 and py_ > 300
        if ear or bare_:
            continue
        beard = front_ and py_ > 345
        sx_ = 1 if d.x > 0 else -1
        way = (Vector((sx_ * .35, -.05, -1)) if beard else Vector((d.x * .5, .75 - 1.1 * ss(-d.y * 1.4), .62 * max(0, d.z) + .12 - .5 * max(0, -d.z) + 1.1 * ss(-d.y * 1.4)))).normalized()
        n = d
        L = rng.uniform(.020, .040) * (.6 if beard else .95 + .3 * max(0, d.z) + .25 * max(0, d.y))
        way = (way * .9 + n * rng.uniform(.0, .13)).normalized()
        sd = way.cross(n)
        if sd.length < .1:
            continue
        sd = sd.normalized() * rng.uniform(.0022, .0042)
        n0, u0 = len(V), .628 + rng.uniform(0, .10)
        r0 = c - n * .003
        V.extend([r0 - sd, r0 + sd, r0 + way * L * .55 + sd * .75, r0 + way * L * .55 - sd * .75, r0 + way * L + n * .003])
        U.extend([(u0, .1), (u0 + .012, .1), (u0 + .012, .5), (u0, .5), (u0 + .006, .95)])
        Wt.extend([{"head": 1}] * 5)
        F.extend([(n0, n0 + 1, n0 + 2, n0 + 3), (n0 + 3, n0 + 2, n0 + 4)])
soft = make("soft", V, F, U, Wt, xsoft)

# the staff, in the fist
head_ = {b.name: b.head_local.copy() for b in rig.data.bones}
wr, kn = head_["hand_r"], head_["middle_01_r"]
d_ = (head_["index_01_r"] - head_["pinky_01_r"]).normalized()
pal = (kn - wr).normalized()
nn = d_.cross(pal).normalized()
if (rig.data.bones["thumb_02_r"].tail_local - kn).dot(nn) < 0:
    nn = -nn
pal = nn.cross(d_).normalized() * (1 if nn.cross(d_).dot(pal) > 0 else -1)
K = S * 1116 / 968
RS = 12.2 * K                                    # the staff's thickness where he holds it
cen = wr.lerp(kn, .93) + nn * (RS + .010)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
b_ = rig.data.edit_bones.new("pole")
b_.head, b_.tail = cen, cen + d_ * .25
b_.parent = rig.data.edit_bones["hand_r"]
bpy.ops.object.mode_set(mode="OBJECT")


def wrap():
    """Closes the right hand round the staff, joint by joint, until the skin meets it."""
    off = lambda p: ((p - cen) - d_ * (p - cen).dot(d_)).length
    sgn = 1 if (Quaternion(d_, .1) @ pal).dot(nn) > 0 else -1
    res = {}
    rb = rig.data.bones
    for f in ("index", "middle", "ring", "pinky"):
        js = [rb[f"{f}_0{i}_r"] for i in (1, 2, 3)]
        pts = [j.head_local.copy() for j in js] + [js[2].tail_local.copy()]
        at, cum, prev = pts[0].copy(), 0, Quaternion()
        for i in range(3):
            seg, best = pts[i + 1] - pts[i], cum
            skin = RS + (.0095 if i < 2 else .008)
            for a in range(0, 100, 2):
                q = Quaternion(d_, sgn * (cum + math.radians(a)))
                if min(off(at + q @ seg * k) for k in (.4, .6, .8, 1)) < skin:
                    break
                best = cum + math.radians(a)
            cum = best
            q = Quaternion(d_, sgn * cum)
            R = js[i].matrix_local.to_quaternion()
            res[js[i].name] = R.inverted() @ (prev.inverted() @ q) @ R
            at, prev = at + q @ seg, q
        print("INFO: grip", f, round(math.degrees(cum)), "tip off %.3f of %.3f" % (off(at), RS), flush=True)
    js = [rb[f"thumb_0{i}_r"] for i in (1, 2, 3)]
    pts = [j.head_local.copy() for j in js] + [js[2].tail_local.copy()]
    best = None
    for a in range(-70, 71, 10):
        for b in range(-60, 61, 10):
            q1 = Quaternion(d_, math.radians(a)) @ Quaternion(pal, math.radians(b))
            for c in range(0, 61, 12):
                q2 = Quaternion(d_, -sgn * math.radians(c)) @ q1
                q3 = Quaternion(d_, -sgn * math.radians(c * .8)) @ q2
                p1 = pts[0] + q1 @ (pts[1] - pts[0]); p2 = p1 + q2 @ (pts[2] - pts[1]); p3 = p2 + q3 @ (pts[3] - pts[2])
                want = RS + .010
                cost = sum(abs(off(p) - want) + 8 * max(0, want - .002 - off(p)) for p in (p1.lerp(p2, .5), p2, p2.lerp(p3, .5), p3))
                side_ = (p3 - cen); side_ -= d_ * side_.dot(d_)
                cost += .03 * (1 - side_.normalized().dot((nn * .9 + pal * .45).normalized())) + .00012 * (abs(a) + abs(b))
                if best is None or cost < best[0]:
                    best = (cost, q1, q2, q3, a, b, c)
    prev = Quaternion()
    for j, q in zip(js, best[1:4]):
        R = j.matrix_local.to_quaternion()
        res[j.name] = R.inverted() @ (prev.inverted() @ q) @ R
        prev = q
    print("INFO: thumb", best[4:], "%.3f" % best[0], flush=True)
    return res


GRIP = wrap()
AT = 405                                         # where on the staff the fist closes
half = [(0, 0), (0, 14), (1.5, 17), (11, 17), (12.5, 15.4), (188, 15.4), (190, 17.6), (201, 17.6), (203, 15.8), (224, 15.8), (226, 17.8), (234, 17.8), (236, 12.3), (404, 12.0), (405.5, 14.0), (410.5, 14.0), (412, 13.0)]
prof = half + [(484, 13.2)] + [(968 - a, r) for a, r in half[::-1]]
V, F, U, Wt = [], [], [], []
fine = [prof[0]]
for a, b in zip(prof, prof[1:]):
    m = max(1, int((b[0] - a[0]) / 60))
    fine += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(1, m + 1)]
N = 28
for x, r in fine:
    for i in range(N + 1):
        a = i / N * 2 * math.pi
        V.append(cen + d_ * (x - AT) * K + (pal * math.cos(a) + nn * math.sin(a)) * r * K)
        U.append((i / N, 1 - x / 968))
        Wt.append({"pole": 1})
for j in range(len(fine) - 1):
    for i in range(N):
        a = j * (N + 1) + i
        F.append((a, a + 1, a + N + 2, a + N + 1))
staff = make("staff", V, F, U, Wt, xstaff)
bm = bmesh.new(); bm.from_mesh(staff.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(staff.data); bm.free()
parts = [soft, staff]
TRIS = 90000
if body:
    exec(open("/work/prototype3d/tools/hero_body.py").read())
else:
    parts.append(make("hands", hv, hf, None, hw, xhero))

# ------------------------------------------------ the moves
for o in parts:
    o.parent = rig
    m = o.modifiers.new("Armature", "ARMATURE")
    m.object = rig
bpy.data.objects.remove(h.body)
lib = motion.Library(rig)
OUT = (.7, .5, -.4)
# clip: library, source, frames, seconds (None = the source's own), stride, how the staff is held
clips = {"idle": (1, "Idle_Loop", 28, 3.2, 1), "walk": (1, "Walk_Loop", 16, None, 1), "run": (1, "Jog_Fwd_Loop", 16, None, .75), "jump": (1, "Jump_Loop", 6, .6, 1),
         "crouch": (1, "Crouch_Idle_Loop", 20, 2.8, 1), "sneak": (1, "Crouch_Fwd_Loop", 16, None, 1), "prone": (1, "A_TPose", 16, 3.0, 1), "crawl": (1, "A_TPose", 16, 1.5, 1),
         "attack1": (2, "Sword_Regular_A", 16, .62, 1), "attack2": (2, "Sword_Regular_B", 16, .60, 1), "attack3": (2, "Sword_Regular_C", 18, .75, 1),
         "jab": (1, "Sword_Idle", 14, .55, 1), "sweep": (1, "Sword_Idle", 18, .75, 1), "slam": (1, "Sword_Idle", 24, 1.15, 1), "raise": (1, "Sword_Idle", 16, .85, 1)}


ONCE = ("attack1", "attack2", "attack3", "jab", "sweep", "slam", "raise")


def lie(t, move):
    """Flat on the ground, chin up, the staff laid out ahead of the right hand."""
    b = rig.pose.bones
    for s in "lr":
        for n in ("thigh", "calf", "foot", "upperarm", "lowerarm"):
            b[f"{n}_{s}"].rotation_quaternion = (1, 0, 0, 0)
    b["pelvis"].rotation_quaternion = (1, 0, 0, 0)
    b["pelvis"].location = (0, 0, 0)
    view.update()
    render.bend(rig, "pelvis", (1, 0, 0), 88)
    view.update()
    w = math.sin(2 * math.pi * t) * move
    render.shift(rig, .28 - b["pelvis"].head.y, .17 + .006 * math.sin(2 * math.pi * t) - b["pelvis"].head.z)
    for s, x, k in (("l", 1, w), ("r", -1, -w)):
        up = max(0, k)
        render.bend(rig, f"thigh_{s}", (1, 0, 0), -6)
        render.bend(rig, f"thigh_{s}", (0, 0, 1), x * (9 + 30 * up))
        render.bend(rig, f"calf_{s}", (0, 0, 1), -x * 46 * up)
        render.bend(rig, f"foot_{s}", (1, 0, 0), 74)
    render.bend(rig, "spine_02", (1, 0, 0), -9)
    render.bend(rig, "spine_03", (1, 0, 0), -10)
    render.bend(rig, "neck_01", (1, 0, 0), -24)
    render.bend(rig, "head", (1, 0, 0), -30)
    motion.carry(rig, forward=.86 + .11 * w, side=.34, height=-.07, lean=(14, 1.2), bow=(1, .2, .2))
    motion.carry(rig, forward=.84 - .11 * w, side=.24, height=-.10, lean=(0, .2), bow=(1, .2, .2), hand="l")


def hold(clip, t):
    """He stands beside the staff; moving, it stays at his right side, clear of the cape."""
    w, ease = math.sin(2 * math.pi * t), render.ease
    rest_ = dict(forward=.13, side=.43, height=.085, lean=(.03, .05), bow=OUT)
    if clip == "idle":
        h_ = .085
        for _ in range(3):                       # its foot stands on the ground beside his
            motion.carry(rig, **{**rest_, "height": h_})
            view.update()
            b = rig.pose.bones["hand_r"]
            h_ -= (b.matrix @ rig.data.bones["hand_r"].matrix_local.inverted() @ (cen - d_ * AT * K)).z - .004
        motion.carry(rig, **{**rest_, "height": h_})
    elif clip == "walk":
        motion.carry(rig, forward=.10 - .05 * w, side=.43, height=.16, lean=(.30, .10), bow=OUT)
    elif clip in ("run", "jump"):
        motion.carry(rig, forward=.05, side=.45, height=.10 + .02 * math.cos(4 * math.pi * t), lean=(2.6, .25), bow=OUT)
    elif clip in ("crouch", "sneak"):
        motion.carry(rig, forward=.22, side=.42, height=.12, lean=(2.4, .25), bow=OUT)
    elif clip in ("prone", "crawl"):
        lie(t, clip == "crawl")
    elif clip.startswith("attack"):
        motion.carry(rig, **rest_, weight=max(0, 1 - t * 6, (t - .82) * 5.5))
    elif clip == "sweep":
        turn = math.radians(-118 + 236 * ease((t - .18) / .60))
        render.crouch(rig, .30 + .25 * math.sin(math.pi * t))
        for b in ("pelvis", "spine_01", "spine_02"):
            render.bend(rig, b, (0, 0, 1), math.degrees(turn) * .16)
        motion.carry(rig, forward=.10 + .40 * max(0, math.cos(turn)), side=.10 - .36 * math.sin(turn), height=.24 + .10 * abs(math.sin(turn)), lean=(9 * math.cos(turn), -9 * math.sin(turn)))
        motion.carry(rig, forward=.02 + .34 * max(0, math.cos(turn)), side=.18 + .30 * math.sin(turn), height=.30, lean=(0, 0), weight=.8, hand="l")
    elif clip == "jab":
        out = ease(t / .18) * -.35 + 1.35 * ease((t - .18) / .17) - ease((t - .55) / .45)
        render.crouch(rig, .22 + .2 * max(0, out))
        render.bend(rig, "spine_01", (1, 0, 0), 14 * out)
        motion.carry(rig, forward=.18 + .46 * out, side=.24, height=.22, lean=(12, .4), bow=OUT)
        motion.carry(rig, forward=.34 + .30 * out, side=-.05, height=.24, lean=(0, 0), hand="l")
    elif clip == "slam":
        air, down = math.sin(math.pi * min(1, t / .62)), ease((t - .42) / .20)
        back = ease((t - .78) / .22)
        render.shift(rig, 0, 1.15 * air)
        render.crouch(rig, .5 + .5 * air + .5 * down * (1 - back))
        render.bend(rig, "spine_01", (1, 0, 0), (-16 * ease(t / .3) + 46 * down) * (1 - back))
        motion.carry(rig, forward=.10 + .42 * down, side=.14, height=.20 + (.60 - .68 * down) * ease(t / .25), lean=(-1.0 + 8 * down ** 2, 0))
        motion.carry(rig, forward=.14 + .34 * down, side=.08, height=.20 + (.52 - .58 * down) * ease(t / .25), lean=(0, 0), weight=1 - back, hand="l")
    elif clip == "raise":
        k = ease(t / .3) * ease((1 - t) / .25)
        motion.carry(rig, forward=.13 + .12 * k, side=.43 - .16 * k, height=.085 + .72 * k, lean=(.03, .05 - .1 * k), bow=OUT)


soles = []
if body:                                         # the undersides of his boots, as points on their bones
    for v in low.data.vertices:
        if v.co.z < .05:
            g = max(v.groups, key=lambda q: q.weight)
            n_ = low.vertex_groups[g.group].name
            if n_[:-2] in ("foot", "ball"):
                soles.append((n_, v.co.copy()))
    soles = soles[::max(1, len(soles) // 160)]


def sole():
    """Height of the lowest point of his boots."""
    view.update()
    m = {n: rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() for n in {q[0] for q in soles}}
    return min([(m[n] @ p).z for n, p in soles] or [0])


rig.animation_data_create()
for clip, (num, src, count, secs, reach) in clips.items():
    s = lib.load(num)
    secs = secs or motion.duration(s, src)
    poses, lowest = [], None
    if clip in ("walk", "run", "sneak"):         # the whole stride is set down until it touches
        lowest = 9
        for f in range(count):
            lib.pose(num, src, f / count, True, reach)
            lowest = min(lowest, sole())
    for f in range(count + 1):
        t = f / count if clip in ONCE else (f / count) % 1
        lib.pose(num, src, 0 if clip in ("jab", "sweep", "slam", "raise", "prone", "crawl") else t * .8 if clip == "attack3" else t, True, reach)
        if clip not in ("jump", "prone", "crawl"):
            render.shift(rig, 0, -(sole() if lowest is None else lowest))
        hold(clip, t)
        for n_, q_ in GRIP.items():
            rig.pose.bones[n_].rotation_quaternion = q_
        view.update()
        poses.append({b.name: (b.location.copy(), b.rotation_quaternion.copy() if b.rotation_mode == "QUATERNION" else b.matrix_basis.to_quaternion()) for b in rig.pose.bones if b.name in motion.BONES})
    act = bpy.data.actions.new(clip)
    rig.animation_data.action = act
    last = {}
    for f, pose in enumerate(poses):
        for bn, (loc, rot) in pose.items():
            b = rig.pose.bones[bn]
            b.rotation_mode = "QUATERNION"
            if bn in last and last[bn].dot(rot) < 0:
                rot = -rot
            last[bn] = rot
            b.location, b.rotation_quaternion = loc, rot
            if bn == "pelvis":
                b.keyframe_insert("location", frame=f * secs * 30 / count)
            b.keyframe_insert("rotation_quaternion", frame=f * secs * 30 / count)
    print("WHO soles", clip, "before %.3f" % (lowest if lowest is not None else 0), flush=True)
    act.use_fake_user = True
    tr = rig.animation_data.nla_tracks.new()
    tr.name = clip
    tr.strips.new(clip, 0, act)
    tr.mute = True
    rig.animation_data.action = None
    print("WHO clip", clip, round(secs, 2), flush=True)
for o in list(bpy.data.objects):
    if o != rig and o not in parts:
        bpy.data.objects.remove(o)
for b in rig.pose.bones:
    b.location, b.rotation_quaternion = (0, 0, 0), (1, 0, 0, 0)
for o in bpy.data.objects:
    o.select_set(True)
rig.name = "hero"
bpy.ops.export_scene.gltf(filepath=f"{out}/hero.glb", use_selection=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_tangents=True, export_force_sampling=True, export_yup=True,
                          export_def_bones=False)
print("WHO tris", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts}, flush=True)
print("DONE", flush=True)
