"""Exports every kind of object of the Twin City map as a GLB plus the numbers behind its materials.
blender -b --python export_city.py -- OUT_DIR"""
import json
import math
import random
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
from human import lin, tube  # noqa: E402,F401
from mathutils import Vector as V  # noqa: E402

out = sys.argv[-1]
SPEC = {}


def spy(module, name, kind, names, defaults):
    real = getattr(module, name)

    def f(*a, **k):
        m = real(*a, **k)
        p = dict(defaults)
        p.update(zip(names, a))
        p.update(k)
        p["type"] = kind
        SPEC[m.name] = p
        return m
    return f


human.material = spy(human, "material", "plain", ["name", "color", "metal", "rough", "bump", "scale", "wear", "kind", "emit"], dict(metal=0, rough=.6, bump=0, scale=40, wear=.25, kind="noise", emit=0))
kit.material = human.material
kit.photo = spy(kit, "photo", "photo", ["name", "tex", "scale", "tint", "mix", "bright", "bump", "rough", "vary"], dict(scale=.5, tint="808080", mix=.5, bright=1, bump=.8, rough=None, vary=.3))
kit.leafy = spy(kit, "leafy", "leafy", ["name", "cols"], {})
kit.water_mat = spy(kit, "water_mat", "water", ["name", "col", "deep", "wave", "strength"], dict(wave=3, strength=.35))
material, mesh = human.material, human.mesh
human.reset()
kit.init()
M = kit.M
exec(open("/work/tools/concept/realtree.py").read())
full_leaf, full_spray = leaf, spray
LOD = [1, 1.0, False]


def leaf(store, r, p, d, size, slim=.24):                      # noqa: F811
    if not LOD[2]:
        return full_leaf(store, r, p, d, size * LOD[1], slim)
    vs, fs = store
    s = d.cross((UPW + V((r.gauss(0, .6), r.gauss(0, .6), 0))).normalized()).normalized()
    size *= LOD[1]
    i = len(vs)
    vs += [tuple(p), tuple(p + d * size * .42 + s * size * .26), tuple(p + d * size), tuple(p + d * size * .42 - s * size * .26)]
    fs.append((i, i + 1, i + 2, i + 3))


full_bloom = bloom


def bloom(store, r, p, size):                                  # noqa: F811
    if not LOD[2]:
        return full_bloom(store, r, p, size * LOD[1])
    vs, fs = store
    n = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.3, 1))).normalized()
    a = n.orthogonal().normalized() * size * LOD[1] * 1.05
    b_, i = n.cross(a), len(vs)
    vs += [tuple(p + a), tuple(p + b_), tuple(p - a), tuple(p - b_)]
    fs.append((i, i + 1, i + 2, i + 3))


def spray(leaves, blooms, wood, r, p, d, L, many, size):       # noqa: F811
    return full_spray(leaves, blooms, [[], []] if LOD[2] else wood, r, p, d, L, max(1, round(many * LOD[0])), size)


def dummy():
    h = human.CHARACTERS["training_dummy"]()
    k = 112 / (128 / math.sqrt(2))
    h.rig.scale = (k, k, k)


jobs = {k: f for k, f in kit.OBJECTS.items() if not k.startswith("tree") and not k.startswith("bush")}
for t in ("tree_green", "tree_green2", "tree_blossom", "tree_blossom2"):
    for i, lod in enumerate(([.62, 1.15, False], [.42, 1.3, True], [.17, 1.95, True])):
        jobs[f"{t}_lod{i}"] = (lambda f=kit.OBJECTS[t], lod=lod: (LOD.__setitem__(slice(None), lod), f()))
for t in ("bush", "bush_flowers"):
    jobs[t] = (lambda f=kit.OBJECTS[t]: (LOD.__setitem__(slice(None), [.7, 1.2, True]), f()))
jobs["training_dummy"] = dummy
only = sys.argv[-2].split(",") if sys.argv[-2] != "--" else None
sc = bpy.context.scene
for name, build in jobs.items():
    if only and not any(name.startswith(q) for q in only):
        continue
    before = set(bpy.data.objects)
    build()
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for o in [o for o in bpy.data.objects if o not in before and o.type == "MESH"]:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        w = o.matrix_world
        nw = w.to_3x3().inverted().transposed()
        slots = [s.material.name if s.material else "none" for s in o.material_slots] or ["none"]
        normals = [tuple((nw @ n.vector).normalized()) for n in me.corner_normals]
        co = [tuple(w @ v.co) for v in me.vertices]
        flip = w.determinant() < 0
        for t in me.loop_triangles:
            g = groups.setdefault(slots[min(t.material_index, len(slots) - 1)], ([], [], []))
            order = (0, 2, 1) if flip else (0, 1, 2)
            for c in order:
                g[0].append(co[t.vertices[c]])
                g[1].append(normals[t.loops[c]])
            g[2].append((id(o), t.vertices[0], t.vertices[1], t.vertices[2]))
        ev.to_mesh_clear()
    made = []
    tris = 0
    for mat, (vs, ns, ids) in groups.items():
        leafy_ = SPEC.get(mat, {}).get("type") == "leafy"
        weld, faces, vv, nn = {}, [], [], []
        for i in range(0, len(vs), 3):
            f = []
            for j in range(3):
                key = tuple(round(x, 4) for x in vs[i + j]) + tuple(round(x, 2) for x in ns[i + j])
                if key not in weld:
                    weld[key] = len(vv)
                    vv.append(vs[i + j])
                    nn.append(ns[i + j])
                f.append(weld[key])
            if len(set(f)) == 3:
                faces.append(f)
        me = bpy.data.meshes.new(mat)
        me.from_pydata(vv, [], faces)
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
        me.normals_split_custom_set_from_vertices(nn)
        if leafy_:                                             # one random shade a leaf
            up = list(range(len(vv)))

            def root_(i):
                while up[i] != i:
                    up[i] = up[up[i]]
                    i = up[i]
                return i
            for f in faces:
                a = root_(f[0])
                up[root_(f[1])] = a
                up[root_(f[2])] = a
            rr = random.Random(7)
            shade = {}
            at = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
            for i in range(len(vv)):
                q = shade.setdefault(root_(i), rr.random())
                at.data[i].color = (q, q, q, 1)
        m = bpy.data.materials.get("x_" + mat) or bpy.data.materials.new("x_" + mat)
        me.materials.append(m)
        o = bpy.data.objects.new(mat, me)
        sc.collection.objects.link(o)
        made.append(o)
        tris += len(faces)
    for o in bpy.data.objects:
        o.select_set(o in made)
    bpy.ops.export_scene.gltf(filepath=f"{out}/{name}.glb", use_selection=True, export_animations=False, export_materials="EXPORT",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_texcoords=False)
    lo = [min(v[k] for g in groups.values() for v in g[0]) for k in range(3)]
    hi = [max(v[k] for g in groups.values() for v in g[0]) for k in range(3)]
    print("OBJ", name, tris, "tris", [round(x, 1) for x in lo + hi], flush=True)
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o)
json.dump(SPEC, open(f"{out}/materials_{(only or ['all'])[0]}.json", "w"), indent=1)
print("DONE", flush=True)
