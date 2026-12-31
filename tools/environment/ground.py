"""Renders a map's ground as one painted image in 1024 px chunks, with every object's shadow.
blender -b --python ground.py -- MAP_ID OUT_DIR SAMPLES PART PARTS"""
import json
import math
import random
import sys
import time

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
import scene  # noqa: E402
from human import lin, material, mesh  # noqa: E402
from mathutils import Vector as V  # noqa: E402

map_id, out, samples, part, parts = sys.argv[sys.argv.index("--") + 1:]
data = json.load(open(f"/work/shared/maps/{map_id}.json"))
W, H, T = data["width"], data["height"], data["tiles"]
PAD = 16                      # tiles painted beyond the map, continuing its edge
span = lambda n: range(-PAD, n + PAD)
placed = data["objects"] + data.get("scenery", [])
CH = 1024
began = time.time()
human.reset()
kit.init()
root = scene.setup(CH, CH, (0, 0), int(samples))
sc = bpy.context.scene
fixed = set(sc.collection.objects)


def slabs(name, tex, size, tint, mortar=.03):
    """Large worn flagstones: brick pattern for the joints, photo for the surface."""
    m = kit.photo(name, tex, .23, tint, .78, 1.0, .45)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    co = n.new("ShaderNodeTexCoord")
    warp = n.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 3
    br = n.new("ShaderNodeTexBrick")
    br.offset, br.squash = .5, 1
    for k, v in (("Scale", 1), ("Mortar Size", mortar), ("Mortar Smooth", .5), ("Brick Width", size), ("Row Height", size * .8), ("Bias", 0)):
        br.inputs[k].default_value = v
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (.68, .67, .66, 1), (1.12, 1.1, 1.05, 1)
    br.inputs["Mortar"].default_value = (.2, .22, .14, 1)
    add = n.new("ShaderNodeVectorMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = (.05, .05, 0)
    l.new(co.outputs["Object"], warp.inputs["Vector"])
    l.new(warp.outputs["Color"], add.inputs[0])
    l.new(co.outputs["Object"], add.inputs[2])
    l.new(add.outputs[0], br.inputs["Vector"])
    s = b.inputs["Base Color"].links[0].from_socket
    mul = n.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    l.new(s, mul.inputs[0])
    l.new(br.outputs["Color"], mul.inputs[1])
    l.new(mul.outputs[0], b.inputs["Base Color"])
    bp = n.new("ShaderNodeBump")
    bp.invert = True
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .9, .05
    l.new(br.outputs["Fac"], bp.inputs["Height"])
    l.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    l.new(bp.outputs[0], b.inputs["Normal"])
    return m


def surface(name, keep, mat, z=0.0):
    vs, fs, idx = [], [], {}
    for y in span(H):
        for x in span(W):
            if keep(x, y):
                q = []
                for a, b in ((x, y + 1), (x + 1, y + 1), (x + 1, y), (x, y)):
                    if (a, b) not in idx:
                        idx[a, b] = len(vs)
                        vs.append((a, -b, z))
                    q.append(idx[a, b])
                fs.append(q)
    return mesh(name, vs, fs, mat) if fs else None


def at(x, y):
    if not (-PAD <= x < W + PAD and -PAD <= y < H + PAD):
        return None
    return T[min(max(y, 0), H - 1)][min(max(x, 0), W - 1)]



surface("stone", lambda x, y: at(x, y) in "s", slabs("slab", "large_sandstone_blocks_01", 1.5, "a59e92"))
surface("paving", lambda x, y: at(x, y) in "p", slabs("pave", "granite_tile_03", .9, "66707c", .025))
surface("deck", lambda x, y: at(x, y) in "d", slabs("deck", "large_sandstone_blocks_01", 1.0, "b8ab98", .025))
surface("soil", lambda x, y: at(x, y) in "g", kit.photo("soil", "leafy_grass", .35, "4e7a28", .8, 1.15, .8, .9, .4))
surface("water", lambda x, y: at(x, y) in "wd", kit.water_mat("canal", "2f7f88", "0e3a48", 1.3, .3), -.75)
b = kit.Boxes()
for y in span(H):
    for x in span(W):
        if at(x, y) != "w":
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if at(x + dx, y + dy) == "w":  # quay wall and coping
                    X, Y = x + .5 + dx * .5, -(y + .5 + dy * .5)
                    ex, ey = (.12, .5) if dx else (.5, .12)
                    b.box("stone", X - ex, Y - ey, -1.4, X + ex, Y + ey, -.04)
                    b.box("stone2", X - ex * 1.6 if dx else X - ex, Y - ey * 1.6 if dy else Y - ey, -.04, X + ex * 1.6 if dx else X + ex, Y + ey * 1.6 if dy else Y + ey, .1)
            for dx in (-1, 1):
                for dy in (-1, 1):  # corners that point into the land
                    if at(x + dx, y + dy) == "w" and at(x + dx, y) != "w" and at(x, y + dy) != "w":
                        X, Y = x + .5 + dx * .5, -(y + .5 + dy * .5)
                        b.box("stone2", X - .19, Y - .19, -.04, X + .19, Y + .19, .1)
                        b.box("stone", X - .12, Y - .12, -1.4, X + .12, Y + .12, -.04)
b.done(.03)

# grass: instanced tufts, creeping irregularly over the edge of the paving
r = random.Random(3)
blade = [kit.leafy("blade%d" % i, c) for i, c in enumerate((["2c5a18", "4c8424", "86ae40"], ["3a6a1e", "5c8c2a", "98b84c"]))]
kinds = []
for k in range(8):
    vs, fs = [], []
    for _ in range(26):
        a, d = r.uniform(0, 6.28), abs(r.gauss(0, .13))
        p, h, q = V((math.cos(a) * d, math.sin(a) * d, 0)), r.uniform(.07, .2), r.uniform(0, 6.28)
        s, lean = V((math.cos(q), math.sin(q), 0)) * .013, V((r.gauss(0, .05), r.gauss(0, .05), 0))
        i = len(vs)
        vs += [tuple(p - s), tuple(p + s), tuple(p + s * .6 + lean * .5 + V((0, 0, h * .6))), tuple(p - s * .6 + lean * .5 + V((0, 0, h * .6))), tuple(p + lean + V((0, 0, h)))]
        fs += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    o = mesh("tuft", vs, fs, blade[k % 2])
    kinds.append((o, [], []))
foot = {k: v["footprint"] for k, v in json.load(open("/work/shared/data/objects.json")).items()}
for y in span(H):
    for x in span(W):
        if at(x, y) != "g":
            continue
        edge = any(at(x + a, y + c) in ("s", "p") for a in (-1, 0, 1) for c in (-1, 0, 1))
        for _ in range(26 if edge else 17):
            e = .35 if edge else 0
            px, py = x + r.uniform(-e, 1 + e), y + r.uniform(-e, 1 + e)
            if at(int(math.floor(px)), int(math.floor(py))) in ("w", "d", None):
                continue
            _, vs, fs = r.choice(kinds)
            k, q, i = r.uniform(.7, 1.35) / math.sqrt(2), r.uniform(0, 6.28), len(vs)
            vs += [(px + math.cos(q + a * math.pi / 2) * k, -py + math.sin(q + a * math.pi / 2) * k, 0) for a in range(4)]
            fs.append((i, i + 1, i + 2, i + 3))
# one tuft per face, scaled by the face: tens of thousands of instances from eight objects
for o, vs, fs in kinds:
    if not fs:
        bpy.data.objects.remove(o)
        continue
    field = mesh("field", vs, fs, blade[0])
    field.instance_type, field.use_instance_faces_scale = "FACES", True
    field.show_instancer_for_render = False
    o.parent = field

# fallen petals under blossom trees
vs, fs = [], []
for o in placed:
    if "blossom" in o["type"]:
        for _ in range(420):
            a, d = r.uniform(0, 6.28), abs(r.gauss(0, 2.1))
            px, py = o["x"] + math.cos(a) * d, o["y"] + math.sin(a) * d
            t = at(int(math.floor(px)), int(math.floor(py)))
            if t in ("w", None):
                continue
            z, q, s = (.012 if t != "g" else r.uniform(.05, .16)), r.uniform(0, 6.28), r.uniform(.022, .042)
            u, w = V((math.cos(q), math.sin(q), r.uniform(-.3, .3))) * s, V((-math.sin(q), math.cos(q), 0)) * s * .7
            c, i = V((px, -py, z)), len(vs)
            vs += [tuple(c - u), tuple(c + w), tuple(c + u), tuple(c - w)]
            fs.append((i, i + 1, i + 2, i + 3))
mesh("petals", vs, fs, kit.M["petal"])
for o in sc.collection.objects:
    if o not in fixed and o.parent is None:
        o.parent = root

# every placed object casts its shadow but stays out of the picture
for t in sorted({o["type"] for o in placed}):
    before = set(sc.collection.objects)
    kit.OBJECTS[t]()
    col = bpy.data.collections.new(t)
    for o in [o for o in sc.collection.objects if o not in before]:
        sc.collection.objects.unlink(o)
        col.objects.link(o)
        o.visible_camera = False
    for p in placed:
        if p["type"] == t:
            e = bpy.data.objects.new(t, None)
            e.instance_type, e.instance_collection = "COLLECTION", col
            e.location, e.parent = (p["x"], -p["y"], 0), root
            sc.collection.objects.link(e)

cam, home = sc.camera, sc.camera.location.copy()
e = scene.chars.ELEV
up = V((0, math.sin(e), math.cos(e)))
pw, ph = (W + H + 4 * PAD) * 64, (W + H + 4 * PAD) * 32
ox, oy = (H + 2 * PAD) * 64, PAD * 64  # map corner (0, 0) inside the painted image
jobs = []
if part == "0":
    json.dump({"origin": [ox, oy], "chunk": CH, "scenery": data.get("scenery", [])}, open(f"{out}/{map_id}.json", "w"))
for cy in range(math.ceil(ph / CH)):
    for cx in range(math.ceil(pw / CH)):
        # skip chunks that lie outside the diamond
        nx = min(max(pw / 2, cx * CH), cx * CH + CH)
        ny = min(max(ph / 2, cy * CH), cy * CH + CH)
        if abs(nx - pw / 2) / (pw / 2) + abs(ny - ph / 2) / (ph / 2) < 1:
            jobs.append((cx, cy))
print("scene ready %.0fs" % (time.time() - began), flush=True)
for cx, cy in jobs[int(part)::int(parts)]:
    cam.location = home + V((1, 0, 0)) * ((cx * CH - ox) / scene.PX) - up * ((cy * CH - oy) / scene.PX)
    sc.render.filepath = f"{out}/{map_id}_{cx}_{cy}.png"
    bpy.ops.render.render(write_still=True)
print("DONE", len(jobs))
