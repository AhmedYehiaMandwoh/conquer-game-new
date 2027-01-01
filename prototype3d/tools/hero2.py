"""The Monkey King as a base body (face, hair, tail, plain red cloth) and separate pieces he may put on or take off:
crown, shoulders, chest, bracers, belt, skirt, boots, cape. Measured in the pixels of ref/own/*.jpg,
which share one pose and one frame.
blender -b --python hero2.py -- OUT_DIR ATLAS_SIZE"""
import json
import math
import os
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters", "/work/prototype3d/tools"]
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out, size = args[0], int(args[1])
REF = "/work/prototype3d/ref/"
S, CX, BY = 1.78 / 948, 427, 1099               # metres in one pixel, his middle, his soles
P = lambda x, y, d=0.0: Vector(((x - CX) * S, d, (BY - y) * S))
pix = lambda c: (c[:, 0] / S + CX, BY - c[:, 2] / S)
ss = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))

human.reset()
sc = bpy.context.scene
sc.render.fps = 30
view = bpy.context.view_layer
h = human.Human("hero", dict(gender=1, age=.5, muscle=.80, weight=.45, proportions=.92, height=.56, cupsize=.4, firmness=.8), "toigo_light_skin_male_bronze", None, None)
rig = h.rig
for o in [o for o in bpy.data.objects if o.type == "MESH" and o != h.body]:
    bpy.data.objects.remove(o)

# ------------------------------------------------ the skeleton, on the picture's joints
old = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones}
J = {"pelvis": (427, 645), "spine_01": (427, 605), "spine_02": (427, 535), "spine_03": (427, 455), "neck_01": (427, 318), "head": (427, 285)}
mid0 = old["spine_01"][0].y
joint = {n: P(*q, (old[n][0].y - mid0) * .6) for n, q in J.items()}
for s, k in (("l", 1), ("r", -1)):
    for n, q in {"clavicle": (447, 332), "upperarm": (513, 342), "lowerarm": (590, 500), "hand": (632, 603), "thigh": (469, 662), "calf": (527, 856), "foot": (546, 1040)}.items():
        joint[f"{n}_{s}"] = P(CX + k * (q[0] - CX), q[1], (old[f"{n}_{s}"][0].y - mid0) * .5)
    joint["ball_" + s] = P(CX + k * 135, 1090, joint["foot_" + s].y - .135)
kids = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "head"}
for s in "lr":
    kids.update({f"clavicle_{s}": f"upperarm_{s}", f"upperarm_{s}": f"lowerarm_{s}", f"lowerarm_{s}": f"hand_{s}", f"thigh_{s}": f"calf_{s}", f"calf_{s}": f"foot_{s}", f"foot_{s}": f"ball_{s}"})

# the human body is carried onto those joints, each limb stretched along its own bone
M = {}
for n, (a, t) in old.items():
    if n in joint and n in kids:
        a1, b0, b1 = joint[n], old[kids[n]][0], joint[kids[n]]
        u0, u1 = (b0 - a).normalized(), (b1 - a1).normalized()
        k = (b1 - a1).length / (b0 - a).length
        R = u0.rotation_difference(u1).to_matrix().to_4x4()
        sc_ = Matrix.Identity(4)
        if not n.startswith("foot"):
            for i in range(3):
                for j in range(3):
                    sc_[i][j] += (k - 1) * u0[i] * u0[j]
        M[n] = Matrix.Translation(a1) @ R @ sc_ @ Matrix.Translation(-a)
for s in "lr":
    b = old["hand_" + s][0]
    turn = (b - old["lowerarm_" + s][0]).rotation_difference(joint["hand_" + s] - joint["lowerarm_" + s])
    H_ = Matrix.Translation(joint["hand_" + s]) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-b)
    for n in ["hand", *motion.FINGERS]:
        M[f"{n}_{s}"] = H_
    M["ball_" + s] = Matrix.Translation(joint["ball_" + s]) @ M["foot_" + s].to_quaternion().to_matrix().to_4x4() @ Matrix.Translation(-old["ball_" + s][0])
M["head"] = Matrix.Translation(joint["head"] - old["head"][0])
handT = {s: M["hand_" + s] for s in "lr"}
src = h.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
groups = {g.index: g.name for g in h.body.vertex_groups}
names = [n for n in old if n in M]
NI = {n: i for i, n in enumerate(names)}
BW = np.zeros((len(src.vertices), len(names)))
for i, v in enumerate(src.vertices):
    for g in v.groups:
        if groups.get(g.group) in NI:
            BW[i, NI[groups[g.group]]] = g.weight
BW /= np.maximum(BW.sum(1, keepdims=True), 1e-6)
co = np.array([(*(h.body.matrix_world @ v.co), 1) for v in src.vertices])
MM = np.array([np.array(M[n]) for n in names])
BV = np.einsum("vb,bij,vj->vi", BW, MM, co)[:, :3]
BF = [tuple(p.vertices) for p in src.polygons]
uvl = src.uv_layers.active.data
BU = [[tuple(uvl[l].uv) for l in p.loop_indices] for p in src.polygons]
print("INFO: body", len(BV), "height %.2f" % BV[:, 2].max(), flush=True)

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = rig.data.edit_bones
for b in eb:
    b.use_connect = False
for n, q in joint.items():
    b = eb[n]
    b.head = q
    if n in kids:
        b.tail = joint[kids[n]]
    elif n == "head":
        b.tail = P(427, 165, q.y)
    elif n.startswith("ball"):
        b.tail = q + Vector((0, -.07, 0))
for s in "lr":
    for n in ["hand", *motion.FINGERS]:
        if f"{n}_{s}" in eb:
            b = eb[f"{n}_{s}"]
            b.head, b.tail = handT[s] @ old[f"{n}_{s}"][0], handT[s] @ old[f"{n}_{s}"][1]
bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------ helpers
def bind(o, weights):
    gs = {}
    for i, w in enumerate(weights):
        w = sorted(((k, b) for b, k in w.items() if k > .004), reverse=True)[:4]
        t = sum(k for k, _ in w)
        for k, b in w:
            if b not in gs:
                gs[b] = o.vertex_groups.new(name=b)
            gs[b].add([i], k / t, "REPLACE")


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
    if weights:
        bind(o, weights)
    me.materials.append(mat)
    me.shade_smooth()
    return o


def coords(o):
    c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c)
    return c.reshape(-1, 3)


def put(o, c):
    o.data.vertices.foreach_set("co", np.asarray(c, np.float32).ravel()); o.data.update()


def drop(o, gone):
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.where(gone)[0]], context="VERTS")
    b.to_mesh(o.data); b.free()


def outward(o):
    b = bmesh.new(); b.from_mesh(o.data)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces); b.to_mesh(o.data)
    b.free()


def copy(o, name):
    q = o.copy(); q.data = o.data.copy(); q.name = name; sc.collection.objects.link(q)
    return q


def join(os_, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in os_:
        o.select_set(True)
    view.objects.active = os_[0]
    if len(os_) > 1:
        bpy.ops.object.join()
    os_[0].name = name
    return os_[0]


xsoft, xstaff, xhero = (bpy.data.materials.new(n) for n in ("x_soft", "x_staff", "x_hero"))
BOX = json.load(open(REF + "pieces.json"))
HI, LO = {}, {}                                  # the fine and the light mesh of every part


def piece(name, kd, at=0.0, trim=None, src_=None):
    """One converted piece laid on its own outline in the picture. kd squeezes its depth, at is where its middle stands."""
    bpy.ops.wm.ply_import(filepath=REF + f"so_{src_ or name}.ply")
    o = view.objects.active
    o.name = name + "_hi"
    c, b = coords(o), BOX[src_ or name]
    ed = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
    deg = np.maximum(np.bincount(ed.ravel(), minlength=len(c)), 1)[:, None]
    for lam in (.6, -.62) * (3 if name == "head" else 6):      # the closing left fine steps on flat plates
        acc = np.stack([np.bincount(ed[:, 0], c[ed[:, 1], i], len(c)) + np.bincount(ed[:, 1], c[ed[:, 0], i], len(c)) for i in range(3)], 1)
        c = c + lam * (acc / deg - c)
                  # converter: y up, z toward the viewer
    lo, hi = c.min(0), c.max(0)
    k = (b[3] - b[1]) * S / (hi[1] - lo[1])
    kx = (b[2] - b[0]) * S / (hi[0] - lo[0])
    n = np.stack([(c[:, 0] - lo[0]) * kx + (b[0] - CX) * S, -(c[:, 2] - (lo[2] + hi[2]) / 2) * k * kd + at, (c[:, 1] - lo[1]) * k + (BY - b[3]) * S], 1)
    put(o, n)
    outward(o)
    if trim:
        x, y = pix(n)
        drop(o, trim(x, y, n[:, 1]))
    c = coords(o)
    print("INFO: piece", name, "stretch %.2f" % (kx / k), "box", c.min(0).round(3), c.max(0).round(3), "tris", len(o.data.polygons), flush=True)
    HI[name] = o
    return o


def light(name, tris):
    o = copy(HI[name], name)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > tris:
        d = o.modifiers.new("less", "DECIMATE"); d.ratio = tris / n
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); view.objects.active = o
        bpy.ops.object.modifier_apply(modifier="less")
    LO[name] = o
    return o


# ------------------------------------------------ the body in plain cloth
def mirror(o, name):
    q = copy(o, name)
    c = coords(q); c[:, 0] *= -1; put(q, c)
    b = bmesh.new(); b.from_mesh(q.data); bmesh.ops.reverse_faces(b, faces=b.faces); b.to_mesh(q.data); b.free()
    return q


def depth(c, y0, y1, half, cx=CX):
    """Middle and thickness of a body between two heights, near a column of the picture."""
    x, y = pix(c)
    d = c[(y > y0) & (y < y1) & (np.abs(x - cx) < half), 1]
    a, b = np.percentile(d, [1, 99])
    return (a + b) / 2, b - a


body = piece("body", .86)
BC = coords(body)
m0, t0 = depth(BC, 380, 470, 50)
BC[:, 1] -= m0 - joint["spine_03"].y; put(body, BC)
print("INFO: chest depth %.3f, waist %.3f, human waist %.3f" % (t0, depth(BC, 510, 540, 50)[1], depth(BV, 510, 540, 50)[1]), flush=True)
hm, ht = depth(BC, 285, 300, 25)                 # his neck
head = piece("head", .95)
c = coords(head)
nm, nt_ = depth(c, 285, 300, 25)
c[:, 1] += hm - nm; put(head, c)
fx, fy = pix(c)
ss_ = lambda t: (lambda k: k * k * (3 - 2 * k))(np.clip(t, 0, 1))
r = np.hypot(c[:, 0], c[:, 1] - hm)               # under the chin and the nape his neck narrows, down into any collar
on, lim = fy > 236, .118 - .046 * ss_((fy - 236) / 64) - .016 * ss_((fy - 298) / 20)
q = np.minimum(1, lim / np.maximum(r, 1e-6))
back_ = on & (c[:, 1] > hm - .02)
c[back_, 0] *= q[back_]; c[back_, 1] = hm + (c[back_, 1] - hm) * q[back_]
put(head, c)
fx, fy = pix(c)
drop(head, (fy > 330) | ((fy > 288) & (np.abs(fx - CX) > 27) & ~back_))      # his collar stays the body's
bx, by = pix(BC)
drop(body, (by < 283) & (np.abs(bx - CX) < 75))
# ------------------------------------------------ the pieces, each around the limb it covers
body_c = coords(body)
cm, ct = depth(BC, 380, 460, 60)
wm, wt = depth(BC, 505, 545, 60)
nat = lambda n: (lambda c, b: np.ptp(c[:, 2]) * (b[3] - b[1]) * S / np.ptp(c[:, 1]))(PLY[n], BOX[n])
PLY = {}
for n in ("chest", "belt", "shoulder", "tasset", "boot"):
    bpy.ops.wm.ply_import(filepath=REF + f"so_{n}.ply")
    o = view.objects.active; PLY[n] = coords(o); bpy.data.objects.remove(o)
axis = lambda a, b, t: joint[a].lerp(joint[b], t).y
WANT = {"chest": (ct * 1.16, cm), "belt": (wt * 1.55, wm), "shoulder": (.315, axis("upperarm_r", "lowerarm_r", .25) + .012), 
        "tasset": (.34, wm), "boot": (.36, 0)}
for n, (d, at) in WANT.items():
    piece(n, d / nat(n), at)
guard = [(226, 575), (216, 604), (200, 632), (178, 626), (188, 590), (204, 560)]        # the plate over the back of his hand stays


def inside(poly, x, y):
    r = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        with np.errstate(all="ignore"):
            r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-9) + x0)
    return r


piece("bracer", .92, 0, lambda x, y, d: (y > 597 - (x - 215) * .10) & ~(inside(guard, x, y) & (d < np.median(d[(y > 560) & (y < 590)]) + .01)), "arm")
c = coords(HI["bracer"]); k, _ = depth(c, 490, 580, 60, 240); c[:, 1] += axis("lowerarm_r", "hand_r", .45) - k; put(HI["bracer"], c)
piece("crown", 1.0, 0, lambda x, y, d: y > 168, "crowned")
c = coords(HI["chest"]); c[:, 0] *= 1.045; put(HI["chest"], c)
c = coords(HI["boot"]); k, _ = depth(c, 900, 1000, 60, 320); c[:, 1] += depth(BC, 900, 1000, 60, 320)[0] - k; put(HI["boot"], c)
c = coords(HI["crown"]); c[:, 1] += depth(coords(head), 160, 190, 40)[0] - .01; put(HI["crown"], c)
CROWN_Y = depth(coords(HI["crown"]), 120, 170, 30)[0]


def sheet_part(name, outline, z, mat=None, thick=.012, n=90):
    """A hanging plate from its outline: outline(u, v) gives the pixel, z(u, v) how far forward it stands."""
    V_ = [P(*outline(i / n, j / (2 * n)), z(i / n, j / (2 * n))) for j in range(2 * n + 1) for i in range(n + 1)]
    F_ = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(2 * n) for i in range(n)]
    o = make(name + "_hi", V_, F_, None, None, mat or xhero)
    m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = thick; m.offset = -1
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); view.objects.active = o
    bpy.ops.object.modifier_apply(modifier="s")
    HI[name] = o
    return o


front_y = wm - wt / 2 - .03
def plate(u, v):                                  # the apron's plate stands proud of its cloth
    x, y = 373 + 108 * u, 588 + 290 * v
    e = min(x - 376, 478 - x, 772 - abs(x - 427) * .62 - y)
    return float(np.clip(e / 4, 0, 1))


sheet_part("apron", lambda u, v: (373 + 108 * u, 588 + (276 + 14 * (1 - (2 * u - 1) ** 2)) * v),
           lambda u, v: front_y - .012 - .055 * v ** .8 - .016 * plate(u, v) + .035 * (2 * u - 1) ** 2)
# a skirt of dark red cloth under the plates, all the way round
RX = lambda v: (.155 + .085 * v)


def ring(u, v):
    a = u * 2 * math.pi
    f = 1 + .03 * math.sin(a * 14) * v
    return Vector((math.sin(a) * RX(v) * f, wm - math.cos(a) * (wt / 2 + .012 + .075 * v if math.cos(a) < 0 else wt / 2 - .004 + .030 * v) * f, (BY - 590 - 205 * v) * S))


nu, nv = 168, 24
o = make("under_hi", [ring(i / nu, j / nv) for j in range(nv + 1) for i in range(nu)], [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)], None, None, xhero)
HI["under"] = o


# ------------------------------------------------ bones for cape, plumes and tail
def chain(name, pts, parent):
    for i in range(len(pts) - 1):
        b = eb.new(f"{name}_{i}")
        b.head, b.tail = pts[i], pts[i + 1]
        b.parent = eb[parent if i == 0 else f"{name}_{i - 1}"]


def tree_of(o):
    return BVHTree.FromPolygons([tuple(v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


T_chest, T_body, T_belt, T_head = (tree_of(o) for o in (HI["chest"], body, HI["belt"], head))


def behind(x, y):
    """How far back he reaches there, armour and all."""
    hits = [t.ray_cast(P(x, y, 3), Vector((0, -1, 0)))[0] for t in (T_chest, T_body, T_belt)]
    return max([q.y for q in hits if q] or [wm + wt / 2])


INNER = ((300, 43), (340, 55), (430, 57), (600, 52), (780, 46), (962, 37))      # the cape's two edges in back.jpg: height, distance from his middle
OUTER = ((300, 85), (340, 92), (400, 112), (470, 127), (600, 150), (800, 190), (962, 215))
edge = lambda e, y: float(np.interp(y, [q[0] for q in e], [q[1] for q in e]))
b_top = max(behind(427 + 70, y) for y in (350, 400, 450)) + .020
b_low = max(behind(427 + q, y) for q in (45, 80) for y in (520, 560, 600)) + .050


def panel(sg, u, v):
    """Half of the cape: u from the inner edge outward, v from the shoulder down."""
    y = 300 + 662 * v - 9 * (1 - ss(v / .05))
    x = edge(INNER, y) + (edge(OUTER, y) - edge(INNER, y)) * u
    d = b_top + (b_low - b_top) * ss(v * 2.4) + .07 * v
    d += (.022 * math.sin(u * 15 + .5) + .008 * math.sin(u * 31 + 1)) * ss(v * 2.2) - .05 * u ** 3 * (1 - .5 * v)
    return P(CX + sg * x, y, cm - .01 + (d - cm + .01) * ss(v / .055))


NC, NJ = 3, 7
SIDES = (("l", 1, 0), ("r", -1, 3))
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



hy = CROWN_Y
plume = {"l": [(459, 118), (467, 92), (477, 52), (488, 24), (501, 13), (514, 24), (523, 56), (529, 100), (531, 168)], "r": [(395, 118), (387, 92), (377, 52), (366, 24), (353, 13), (340, 24), (328, 56), (320, 100), (318, 168)]}
plume = {s: spline([P(x, y, hy + .1 * (i / 8) ** 1.3) for i, (x, y) in enumerate(q)], 42) for s, q in plume.items()}
seat = behind(427, 640)
shirt = T_body.ray_cast(P(427, 690, 3), Vector((0, -1, 0)))[0].y      # it grows under his shirt and comes out below the hem (729), never through the cloth
tail = spline([P(427, 640, shirt - .090), P(426, 690, shirt - .054), P(423, 742, shirt - .040), P(414, 800, shirt - .022), P(403, 860, shirt + .004), P(399, 905, shirt + .038), P(407, 952, shirt + .068), P(436, 992, shirt + .092), P(492, 1008, shirt + .106)], 48)
print("INFO: shirt back %.3f" % shirt, flush=True)
bpy.ops.object.select_all(action="DESELECT")
view.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = rig.data.edit_bones
for s, sg, k0 in SIDES:
    for i in range(NC):
        chain(f"cape{k0 + i}", [panel(sg, i / (NC - 1), .09 + .91 * j / NJ) for j in range(NJ + 1)], "spine_03")
    chain("plume" + s, plume[s][::6], "head")
chain("tail", tail[::6], "pelvis")
bpy.ops.object.mode_set(mode="OBJECT")

along = lambda name, t, n: (lambda j, f: {f"{name}_{j}": 1 - f, f"{name}_{min(n - 1, j + 1)}": f} if j + 1 < n else {f"{name}_{n - 1}": 1})(*(lambda q: (int(q), q - int(q)))(max(0, min(n - 1e-4, t * n - .5))))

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




def cape_w(u, v, k0):
    if v < .09:
        return {"spine_03": 1}
    c = u * (NC - 1)
    i = min(NC - 2, int(c))
    f, t, w = c - i, (v - .09) / .91, {}
    for q, k in ((i, 1 - f), (i + 1, f)):
        for b, r in along(f"cape{k0 + q}", t, NJ).items():
            w[b] = w.get(b, 0) + k * r
    if v < .19:
        r = ss((v - .09) / .10)
        w = {b: k * r for b, k in w.items()}
        w["spine_03"] = 1 - r
    return w


NO = []


def soft_part(name):
    global V, F, U, Wt
    o = make(name, V, F, U, Wt, xsoft)
    if len(NO) == len(V):                        # hair is lit as the head under it, not blade by blade
        o.data.normals_split_custom_set_from_vertices([tuple(q.normalized()) for q in NO])
    NO.clear()
    V, F, U, Wt = [], [], [], []
    return o


V, F, U, Wt = [], [], [], []
for s, sg, k0 in SIDES:
    sheet(lambda u, v: panel(sg, u, v), 44, 44, lambda u, v: (.002 + u * .496, .998 - v * .996), lambda u, v: cape_w(u, v, k0), sg > 0)
g_cape = soft_part("g_cape")
for s in "lr":
    q = plume[s]
    for turn in (0, 1):
        def vane(u, v, turn=turn):
            i = min(41, int(v * 42))
            f = v * 42 - i
            c, d = q[i].lerp(q[i + 1], f), (q[min(42, i + 2)] - q[max(0, i - 1)]).normalized()
            side = d.cross(Vector((0, 1, 0))).normalized()
            depth_ = side.cross(d).normalized()
            ax, other = (side, depth_) if not turn else (depth_, side)
            k = (u - .5) * 2
            return c + ax * k * .0195 * (1 if not turn else .62) + other * .004 * abs(k)
        sheet(vane, 4, 42, lambda u, v: (.502 + u * .121, .004 + v * .992), lambda u, v, s=s: along("plume" + s, v, 7))
g_plume = soft_part("g_plume")
R_tail = lambda t: .0265 * (1.05 - .12 * t) * (1 if t < .90 else max(.10, math.sqrt(max(0, 1 - ((t - .90) / .10) ** 2))))


def tube_at(t, a, r):
    i = min(47, int(t * 48))
    c, d = tail[i].lerp(tail[i + 1], t * 48 - i), (tail[min(48, i + 2)] - tail[max(0, i - 1)]).normalized()
    n = d.cross(Vector((0, 1, 0))).normalized()
    m = d.cross(n)
    return c + (n * math.cos(a) + m * math.sin(a)) * r, n * math.cos(a) + m * math.sin(a), d


sheet(lambda u, v: tube_at(v, u * 2 * math.pi, R_tail(v))[0], 12, 48, lambda u, v: (.628 + u * .118, .02 + v * .96), lambda u, v: along("tail", v, 8))
NO.extend(tube_at(j / 48, i / 12 * 2 * math.pi, 1)[1] for j in range(49) for i in range(13))
rng = np.random.default_rng(3)
for i in range(4200):                            # hairs lying back along it, longer near the tip
    t, a = rng.uniform(.01, .995), rng.uniform(0, 2 * math.pi)
    c, n, d = tube_at(t, a, R_tail(t) * .8)
    L = rng.uniform(.024, .044) * (1 + .4 * ss((t - .7) / .3))
    way = (d * .93 + n * rng.uniform(.10, .24)).normalized()
    sd = way.cross(n).normalized() * .0030
    n0, u0 = len(V), .628 + rng.uniform(0, .10)
    V.extend([c - sd, c + sd, c + way * L * .55 + sd * .7 + n * .001, c + way * L])
    U.extend([(u0, .1), (u0 + .012, .1), (u0 + .012, .5), (u0 + .006, .95)])
    Wt.extend([along("tail", t, 8)] * 4); NO.extend([n] * 4)
    F.extend([(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 3)])
b_tail = soft_part("b_tail")
ctr = P(427, 232, joint["head"].y)               # locks of hair over the solid head, swept up and back
ctr.y = depth(coords(head), 200, 260, 60)[0]
for i in range(8600):
    zc = 1 - 1.9 * (i + .5) / 8600
    a = i * 2.399963
    d = Vector((math.sin(a) * math.sqrt(1 - zc * zc), -math.cos(a) * math.sqrt(1 - zc * zc), zc))
    c = T_head.ray_cast(ctr + d * .6, -d)[0]
    if not c:
        continue
    px_, py_ = (c.x / S) * .878, 318 + (BY - c.z / S - 225) * .878
    front_ = d.y < .12
    if py_ > 408 or abs(px_) > 68 or (py_ > 384 and not front_):
        continue
    ear = 36 < abs(px_) and 306 < py_ < 352 and d.y < .45
    bare_ = front_ and (px_ / 41) ** 2 + ((py_ - 340) / 40) ** 2 < 1
    if ear or bare_:
        continue
    beard = front_ and py_ > 335
    sx_ = 1 if d.x > 0 else -1
    way = (Vector((sx_ * .35, -.05, -1)) if beard else Vector((d.x * .5, .75 - 1.1 * ss(-d.y * 1.4), .62 * max(0, d.z) + .12 - .5 * max(0, -d.z) + 1.1 * ss(-d.y * 1.4)))).normalized()
    n = d
    if d.y > 0 and not beard:                    # over the back it lies down toward the neck
        way = way.lerp(Vector((d.x * .35, .12, -1 + 1.1 * max(0, d.z))), ss(d.y * 1.6)).normalized()
    way = way - n * way.dot(n) * .88
    if way.length < .15:
        way = Vector((0, .2, -1)) - n * Vector((0, .2, -1)).dot(n)
    way.normalize()
    L = rng.uniform(.018, .034) * (.6 if beard else .95 + .3 * max(0, d.z) + .2 * max(0, d.y))
    way = (way * .9 + n * rng.uniform(.0, .10)).normalized()
    sd = way.cross(n)
    if sd.length < .1:
        continue
    sd = sd.normalized() * rng.uniform(.0018, .0034)
    n0, u0 = len(V), .628 + rng.uniform(0, .10)
    r0 = c - n * .003
    V.extend([r0 - sd, r0 + sd, r0 + way * L * .55 + sd * .75, r0 + way * L * .55 - sd * .75, r0 + way * L + n * .002])
    U.extend([(u0, .1), (u0 + .012, .1), (u0 + .012, .5), (u0, .5), (u0 + .006, .95)])
    Wt.extend([{"head": 1}] * 5); NO.extend([n + Vector((0, 0, .25)) + way * .25] * 5)
    F.extend([(n0, n0 + 1, n0 + 2, n0 + 3), (n0 + 3, n0 + 2, n0 + 4)])
b_hair = soft_part("b_hair")


def rope(pts, r):
    """A cord along pts."""
    m_ = len(pts) - 1
    def f(u, v):
        i = round(v * m_)
        d = (pts[min(m_, i + 1)] - pts[max(0, i - 1)]).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((0, 1, 0))).normalized(); b = d.cross(a)
        return pts[i] + (a * math.cos(u * 2 * math.pi) + b * math.sin(u * 2 * math.pi)) * r
    long_ = sum((q - p).length for p, q in zip(pts, pts[1:]))
    sheet(f, 6, m_, lambda u, v: (.752 + .026 * u, .02 + v * min(.96, long_ * 2.2)), lambda u, v: {"head": 1})


def on_hair(x, y, up=.014):
    q = P(x, y, 3); h_ = T_head.ray_cast(q, Vector((0, -1, 0)))[0]
    return Vector((q.x, (h_.y if h_ else ctr.y) + up, q.z))


band = []                                        # the cord that ties the crown, and its bow, as in his back picture
for i in range(61):
    a = math.radians(72 + 216 * i / 60)
    d = Vector((math.sin(a), -math.cos(a), 0)); o_ = Vector((0, ctr.y, P(0, 214, 0).z))
    q = T_head.ray_cast(o_ + d * .5, -d)[0]
    band.append((q if q else o_ + d * .1) + d * .012)
for _ in range(3):
    band = [band[0]] + [band[i - 1] * .25 + band[i] * .5 + band[i + 1] * .25 for i in range(1, 60)] + [band[-1]]
rope(band, .0032)
for sg in (1, -1):
    rope(spline([on_hair(427, 216, .020), on_hair(427 + sg * 9, 209, .024), on_hair(427 + sg * 17, 214, .024), on_hair(427 + sg * 14, 224, .024), on_hair(427 + sg * 5, 221, .022), on_hair(427, 216, .020)], 24), .0026)
    rope(spline([on_hair(427, 216, .020), on_hair(427 + sg * 5, 235, .020), on_hair(427 + sg * 9, 256, .020), P(427 + sg * 12, 276, on_hair(427 + sg * 9, 256, .022).y)], 20), .0026)
rope([on_hair(422, 216, .022), on_hair(425, 215, .026), on_hair(429, 217, .026), on_hair(432, 216, .022)], .0055)
cord = soft_part("cord")


def ring_(u, v):                                 # a cloth collar closes the neck of the chest plate
    a = u * 2 * math.pi
    bk = .5 - .5 * math.cos(a)
    y0 = 314 - 28 * bk
    r_ = .077 + .004 * v + .042 * ss((v - .45) / .55)
    return Vector((math.sin(a) * r_, hm - math.cos(a) * r_, (BY - y0 - (352 - y0) * v) * S))


sheet(ring_, 40, 10, lambda u, v: (.06 + .36 * u, .55 - .2 * v), lambda u, v: {"neck_01": .6 * (1 - v), "spine_03": 1 - .6 * (1 - v)}, True)
collar = soft_part("collar")
# the staff, in the fist
head_ = {b.name: b.head_local.copy() for b in rig.data.bones}
wr, kn = head_["hand_r"], head_["middle_01_r"]
d_ = (head_["index_01_r"] - head_["pinky_01_r"]).normalized()
pal = (kn - wr).normalized()
nn = d_.cross(pal).normalized()
if (rig.data.bones["thumb_02_r"].tail_local - kn).dot(nn) < 0:
    nn = -nn
pal = nn.cross(d_).normalized() * (1 if nn.cross(d_).dot(pal) > 0 else -1)
K = 1.78 / 832 * 1116 / 968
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

exec(open("/work/prototype3d/tools/hero2_body.py").read())
parts = [o for o in bpy.data.objects if o.name[:2] in ("b_", "g_") or o == staff]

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
if True:                                         # the undersides of his boots, as points on their bones
    for low, v in [(o_, v) for o_ in (bpy.data.objects["b_shin"], bpy.data.objects["g_boot"]) for v in o_.data.vertices]:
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
    o.hide_render = False
    o.select_set(True)
rig.name = "hero"
bpy.ops.export_scene.gltf(filepath=f"{out}/hero.glb", use_selection=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_tangents=True, export_force_sampling=True, export_yup=True,
                          export_def_bones=False)
print("WHO tris", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts}, flush=True)
print("DONE", flush=True)
