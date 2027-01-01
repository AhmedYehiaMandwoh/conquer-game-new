# runs inside hero.py: weights, a light mesh, its atlas, and what the texture painter needs
high = body
hmat = bpy.data.materials.new("high")
hmat.use_nodes = True
nt = hmat.node_tree
bs = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
geo, sep, com, tex, bmp = (nt.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeTexImage", "ShaderNodeBump"))
nt.links.new(geo.outputs["Position"], sep.inputs[0])


def scaled(sock, k, c):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY_ADD"
    n.inputs[1].default_value, n.inputs[2].default_value = k, c
    nt.links.new(sock, n.inputs[0])
    return n.outputs[0]


nt.links.new(scaled(sep.outputs[0], 1 / S / 864, 443 / 864), com.inputs[0])
nt.links.new(scaled(sep.outputs[2], 1 / S / 1152, 1 - 1085 / 1152), com.inputs[1])
tex.image = bpy.data.images.load("/work/prototype3d/ref/relief.png")
tex.image.colorspace_settings.name = "Non-Color"
nt.links.new(com.outputs[0], tex.inputs[0])
sn = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geo.outputs["Normal"], sn.inputs[0])
ft = nt.nodes.new("ShaderNodeMapRange")                       # relief only where the picture sees him squarely
ft.inputs[1].default_value, ft.inputs[2].default_value = -.25, -.7
nt.links.new(sn.outputs[1], ft.inputs[0])
st = nt.nodes.new("ShaderNodeMath"); st.operation = "MULTIPLY"; st.inputs[1].default_value = .8
nt.links.new(ft.outputs[0], st.inputs[0])
nt.links.new(st.outputs[0], bmp.inputs["Strength"])
bmp.inputs["Distance"].default_value = .012
nt.links.new(tex.outputs[0], bmp.inputs["Height"])
nt.links.new(bmp.outputs[0], bs.inputs["Normal"])
high.data.materials.clear(); high.data.materials.append(hmat)
high.data.shade_smooth()


def inside(poly, x, y):
    r = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        c = ((y0 > y) != (y1 > y))
        with np.errstate(all="ignore"):
            r ^= c & (x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-9) + x0)
    return r


def pix(co):
    return co[:, 0] / S + 443, 1085 - co[:, 2] / S


SKIN = [[(578, 634), (601, 629), (607, 655), (616, 667), (640, 672), (640, 740), (560, 740), (560, 640)],
        [(262, 622), (303, 622), (330, 640), (330, 700), (240, 700), (240, 652), (257, 650)]]
bm = bmesh.new(); bm.from_mesh(high.data)
bm.verts.ensure_lookup_table()
co = np.array([v.co for v in bm.verts])
x, y = pix(co)
gone = inside(SKIN[0], x, y) | inside(SKIN[1], x, y) | inside([(452, 896), (500, 896), (512, 975), (452, 975)], x, y)
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(gone)[0]], context="VERTS")
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
# crumbs that hang in the air go
bm.verts.ensure_lookup_table()
seen, best = set(), []
for v in bm.verts:
    if v in seen:
        continue
    st_, isle = [v], []
    seen.add(v)
    while st_:
        q = st_.pop(); isle.append(q)
        for e in q.link_edges:
            o_ = e.other_vert(q)
            if o_ not in seen:
                seen.add(o_); st_.append(o_)
    best.append(isle)
best.sort(key=len, reverse=True)
print("INFO: islands", [len(i) for i in best[:8]], flush=True)
drop = [v for i in best if len(i) < 600 for v in i]
bmesh.ops.delete(bm, geom=drop, context="VERTS")
bm.to_mesh(high.data); bm.free()
print("INFO: high", len(high.data.polygons), flush=True)

low = high.copy(); low.data = high.data.copy(); sc.collection.objects.link(low); low.name = "low"
tr = sum(len(p.vertices) - 2 for p in low.data.polygons)
view.objects.active = low
d = low.modifiers.new("less", "DECIMATE"); d.ratio = min(1, TRIS / tr)
bpy.ops.object.select_all(action="DESELECT"); low.select_set(True)
bpy.ops.object.modifier_apply(modifier="less")
me = low.data
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
x, y = pix(co)
names = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
W = np.zeros((n, len(names)))
I = {b: i for i, b in enumerate(names)}
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
# trunk, from the feet up
lev = [("pelvis", 640), ("spine_01", 590), ("spine_02", 535), ("spine_03", 470)]
W[:, I["pelvis"]] = step(y, 590, 628)
W[:, I["spine_01"]] = step(y, 545, 585) * (1 - step(y, 590, 628))
W[:, I["spine_02"]] = step(y, 490, 535) * (1 - step(y, 545, 585))
W[:, I["spine_03"]] = 1 - step(y, 490, 535)
left = x >= 443
side = step(x, 443 - 22, 443 + 22)
leg = step(y, 655, 800) * .78
flap = (np.abs(x - 443) < 40) & (y < 905) & (co[:, 1] < np.median(co[:, 1]))          # the apron stays between the legs
leg = np.where(flap, leg * .75, leg)
legs = y > 838
only = legs & ~flap
sd = np.where(only, left.astype(float), side)
knee, ank = step(y, 822, 882), step(y, 1008, 1034)
toe = step(-co[:, 1], -(joint["ball_l"].y + .05), -(joint["ball_l"].y - .03)) * (y > 1030)
leg = np.where(only, np.maximum(leg, step(y, 700, 838)), leg)
W *= (1 - leg)[:, None]
for s, k in (("l", sd), ("r", 1 - sd)):
    kn = np.where(flap, 0, knee)
    W[:, I["thigh_" + s]] += leg * k * (1 - kn)
    W[:, I["calf_" + s]] += leg * k * kn * (1 - ank)
    W[:, I["foot_" + s]] += leg * k * kn * ank * (1 - toe)
    W[:, I["ball_" + s]] += leg * k * kn * ank * toe
# arms: everything outside the armpit line
AL = [(700, 338), (516, 338), (511, 380), (508, 420), (519, 462), (531, 492), (542, 520), (556, 545), (561, 572), (571, 592), (579, 614), (572, 660), (566, 740), (700, 740)]
AR_ = [(180, 338), (372, 338), (376, 380), (379, 420), (366, 462), (357, 492), (350, 520), (347, 545), (340, 575), (332, 600), (322, 640), (316, 740), (180, 740)]
for s, poly in (("l", AL), ("r", AR_)):
    q = inside(poly, x, y)
    W[q] = 0
    a, b, c = (np.array(joint[f"{k}_{s}"]) for k in ("upperarm", "lowerarm", "hand"))
    f1, f2 = (c - b) / np.linalg.norm(c - b), (b - a) / np.linalg.norm(b - a)
    bend = ((co - b) @ ((f1 + f2) / np.linalg.norm(f1 + f2)))
    el = step(bend, -.05, .05)
    plate = 1 - step(y, 455, 500)                              # shoulder plates ride between collar and arm
    W[q, I["clavicle_" + s]] = (plate * .35 * (1 - el))[q]
    W[q, I["upperarm_" + s]] = ((1 - plate * .35) * (1 - el))[q]
    W[q, I["lowerarm_" + s]] = el[q]
HEAD = [(378, 200), (508, 200), (508, 372), (497, 392), (478, 420), (443, 462), (410, 420), (392, 392), (378, 372)]
q = inside(HEAD, x, y)
W[q] = 0
W[q, I["head"]] = 1
ed = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
deg = np.bincount(ed.ravel(), minlength=n)[:, None]
for _ in range(9):
    acc = np.zeros_like(W)
    np.add.at(acc, ed[:, 0], W[ed[:, 1]]); np.add.at(acc, ed[:, 1], W[ed[:, 0]])
    W = .45 * W + .55 * acc / np.maximum(deg, 1)
bind(low, [{names[j]: w[j] for j in np.nonzero(w > .004)[0]} for w in W])
low.data.materials.clear(); low.data.materials.append(xhero)

hd = make("hands", hv, hf, None, hw, xhero)
l = hd.data.uv_layers.new(name="skin")
for p, u in zip(hd.data.polygons, huv):
    for li, q in zip(p.loop_indices, u):
        l.data[li].uv = q
low.data.uv_layers.new(name="skin")
for o_, v_ in ((low, 0), (hd, 1)):
    at_ = o_.data.color_attributes.new("ishand", "FLOAT_COLOR", "POINT")
    for d_c in at_.data:
        d_c.color = (v_, v_, v_, 1)
bpy.ops.object.select_all(action="DESELECT")
low.select_set(True); hd.select_set(True); view.objects.active = low
bpy.ops.object.join()
me = low.data
me.shade_smooth()
at_ = me.uv_layers.new(name="UVMap"); me.uv_layers.active = at_; at_.active_render = True
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0012, area_weight=.3)
bpy.ops.object.mode_set(mode="OBJECT")

sc.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = kind
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = "GPU"
        break
    except Exception:
        pass
import glob  # noqa: E402
xhero.use_nodes = True
nt = xhero.node_tree
img = bpy.data.images.new("bake", size, size, float_buffer=True)
img.colorspace_settings.name = "Non-Color"
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; nt.nodes.active = ti
em, uvn, skn, vc = (nt.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeUVMap", "ShaderNodeTexImage", "ShaderNodeVertexColor"))
uvn.uv_map = "skin"; vc.layer_name = "ishand"
pics = [f for f in glob.glob("/assets/mh/skins/toigo_light_skin_male_bronze/*.png") + glob.glob("/assets/mh/skins/toigo_light_skin_male_bronze/*.jpg") if "thumb" not in f and "normal" not in f.lower()]
print("INFO: skin", pics, flush=True)
skn.image = bpy.data.images.load(pics[0])
nt.links.new(uvn.outputs[0], skn.inputs[0])
om = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
bsd = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
sc.render.bake.margin = 8


def bake(name, kind, samples=1, src=None, from_high=False, **kw):
    sc.cycles.samples = samples
    nt.links.new((em if src else bsd).outputs[0], om.inputs["Surface"])
    if src:
        nt.links.new(src, em.inputs[0])
    bpy.ops.object.select_all(action="DESELECT")
    if from_high:
        high.select_set(True)
        handcopy.select_set(True)
    low.select_set(True); view.objects.active = low
    bpy.ops.object.bake(type=kind, use_clear=True, margin=8, use_selected_to_active=from_high, cage_extrusion=.012, max_ray_distance=.03, **kw)
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a)
    np.save(f"{out}/bake/{name}.npy", a.reshape(size, size, 4)[::-1, :, :3].astype(np.float16 if name != "pos" else np.float32))
    print("WHO baked", name, flush=True)


import os  # noqa: E402
os.makedirs(out + "/bake", exist_ok=True)
open(out + "/bake/.gdignore", "w").close()
handcopy = make("handcopy", hv, hf, None, hw, bpy.data.materials.new("plainhand"))
soft.hide_render = staff.hide_render = True
high.hide_render = handcopy.hide_render = True
bake("pos", "POSITION")
bake("skin", "EMIT", src=skn.outputs[0])
bake("ishand", "EMIT", src=vc.outputs[0])
bake("onrm", "NORMAL", normal_space="OBJECT")
bake("ao", "AO", 48)
high.hide_render = handcopy.hide_render = False
bake("tnrm", "NORMAL", 4, from_high=True, normal_space="TANGENT")
hc = np.empty(len(high.data.vertices) * 3, np.float32); high.data.vertices.foreach_get("co", hc)
np.save(out + "/bake/high.npy", hc.reshape(-1, 3))
me.uv_layers.remove(me.uv_layers["skin"])
me.color_attributes.remove(me.color_attributes["ishand"])
nt.nodes.remove(ti)
parts.append(low)
