"""The Monkey King as a base body (face, hair, tail, plain red cloth) and separate pieces he may put on or take off:
crown, shoulders, chest, bracers, belt, skirt, boots, cape. Measured in the pixels of ref/hero_apose.png.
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
S, CX, BY = 1.78 / 1240, 571, 1466               # metres in one pixel, his middle, his soles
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
J = {"pelvis": (571, 850), "spine_01": (571, 800), "spine_02": (571, 705), "spine_03": (571, 600), "neck_01": (571, 428), "head": (571, 385)}
mid0 = old["spine_01"][0].y
joint = {n: P(*q, (old[n][0].y - mid0) * .6) for n, q in J.items()}
for s, k in (("l", 1), ("r", -1)):
    for n, q in {"clavicle": (597, 462), "upperarm": (698, 478), "lowerarm": (786, 642), "hand": (853, 796), "thigh": (624, 880), "calf": (698, 1105), "foot": (729, 1392)}.items():
        joint[f"{n}_{s}"] = P(CX + k * (q[0] - CX), q[1], (old[f"{n}_{s}"][0].y - mid0) * .5)
    joint["ball_" + s] = P(CX + k * 176, 1452, joint["foot_" + s].y - .135)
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
        b.tail = P(571, 240, q.y)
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


def piece(name, kd, at=0.0, trim=None):
    """One converted piece laid on its own outline in the picture. kd squeezes its depth, at is where its middle stands."""
    bpy.ops.wm.ply_import(filepath=REF + f"so_{name}.ply")
    o = view.objects.active
    o.name = name + "_hi"
    c, b = coords(o), BOX[name]                  # converter: y up, z toward the viewer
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
