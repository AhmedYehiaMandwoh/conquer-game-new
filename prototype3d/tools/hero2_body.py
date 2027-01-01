# runs inside hero2.py: weights, light meshes, one atlas for all, and the body cut into regions each piece can hide
from mathutils.kdtree import KDTree  # noqa: E402
kd_ = KDTree(len(BV))
for i, v in enumerate(BV):
    kd_.insert(v, i)
kd_.balance()
CORE = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"]


def smooth_w(o, W, n):
    ed = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
    deg = np.maximum(np.bincount(ed.ravel(), minlength=len(W)), 1)[:, None]
    for _ in range(n):
        acc = np.zeros_like(W)
        np.add.at(acc, ed[:, 0], W[ed[:, 1]]); np.add.at(acc, ed[:, 1], W[ed[:, 0]])
        W = .45 * W + .55 * acc / deg
    return W


def near_w(o, only=None, n=8):
    """Weights taken from the human body inside, then softened."""
    c = coords(o)
    W = np.zeros((len(c), len(names)))
    for i, q in enumerate(c):
        for _, j, d in kd_.find_n(q, 5):
            W[i] += BW[j] / (d + .01)
    if only:
        for n_, j in NI.items():
            if n_ not in only:
                W[:, j] = 0
    for s in "lr":                                # cloth never follows a finger
        for f in motion.FINGERS:
            W[:, NI["lowerarm_" + s]] += W[:, NI[f"{f}_{s}"]]; W[:, NI[f"{f}_{s}"]] = 0
        W[:, NI["lowerarm_" + s]] += W[:, NI["hand_" + s]]; W[:, NI["hand_" + s]] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    return smooth_w(o, W, n)


def put_w(o, W):
    bind(o, [{names[j]: w[j] for j in np.nonzero(w > .004)[0]} for w in W])


def fixed_w(o, f):
    """f(x pixel, y pixel, depth) -> {bone: array}"""
    c = coords(o); x, y = pix(c)
    W = np.zeros((len(c), len(names)))
    for b, k in f(x, y, c[:, 1]).items():
        W[:, NI[b]] = k
    put_w(o, W)


# ------------------------------------------------ hands with fingers, from the human
cut_t = {}
hv, hf, hw, huv, idx = [], [], [], [], {}
keep = {}
for s in "lr":
    wr, el = np.array(joint["hand_" + s]), np.array(joint["lowerarm_" + s])
    ax = (wr - el) / np.linalg.norm(wr - el)
    cut_t[s] = (wr, ax)
    fi = [NI[f"{n}_{s}"] for n in ["hand", *motion.FINGERS]]
    f = BW[:, fi].sum(1)
    t = (BV - wr) @ ax
    near = np.linalg.norm(BV - wr, axis=1) < .11
    for i in np.where((f > .35) | (near & (t > -.06) & (t < .03)))[0]:
        keep[i] = s
for p, u in zip(BF, BU):
    if all(i in keep for i in p):
        for i in p:
            if i not in idx:
                idx[i] = len(hv)
                hv.append(Vector(BV[i])); hw.append({names[j]: BW[i, j] for j in np.nonzero(BW[i] > .01)[0]})
        hf.append([idx[i] for i in p]); huv.append(u)
hands = make("b_hands", hv, hf, None, hw, xhero)
print("INFO: hands", len(hv), flush=True)
# the converted body's own hands go
c = coords(body)
gone = np.zeros(len(c), bool)
for s in "lr":                                   # the forearm narrows into the wrist
    wr, ax = cut_t[s]
    el = np.array(joint["lowerarm_" + s]); L_ = np.linalg.norm(wr - el)
    tt = (c - el) @ ax / L_
    foot = el + np.outer(tt * L_, ax); r = np.linalg.norm(c - foot, axis=1)
    on = (tt > .45) & (tt < 1.02) & (r < .12) & (np.abs(c[:, 0]) > 140 * S) & (np.sign(c[:, 0]) == np.sign(wr[0]))
    th = (np.array([tuple(q) for q in hv]) - wr) @ ax          # as wide at its end as the hand that comes out of it
    hr = np.linalg.norm(np.array([tuple(q) for q in hv]) - wr - np.outer(th, ax), axis=1)[(th > -.058) & (th < -.012)]
    hr = float(np.percentile(hr[hr < .07], 97)) + .003
    print("INFO: wrist %.3f" % hr, flush=True)
    lim = .062 - (.062 - hr) * step(tt, .45, .84)
    c[on] = (foot + (c - foot) * np.minimum(1, lim / np.maximum(r, 1e-6))[:, None])[on]
put(body, c)
for s in "lr":
    wr, ax = cut_t[s]
    gone |= (((c - wr) @ ax) > -.012) & (np.linalg.norm(c - wr, axis=1) < .24) & (np.abs(c[:, 0]) > 150 * S) & (np.sign(c[:, 0]) == np.sign(wr[0]))
drop(body, gone)
HI["body"] = body

# ------------------------------------------------ light meshes, skinned
for n, t in {"body": 30000, "head": 15000, "chest": 13000, "belt": 15000, "shoulder": 10000, "bracer": 6000, "tasset": 6000, "boot": 8000, "crown": 6000, "apron": 5000, "under": 9000}.items():
    light(n, t)
put_w(LO["body"], near_w(LO["body"], n=14))
fixed_w(LO["head"], lambda x, y, d: {"head": 1 - step(y, 296, 326), "neck_01": step(y, 296, 326)})
put_w(LO["chest"], near_w(LO["chest"], CORE[1:4], 20))
side = lambda x: step(x, CX - 26, CX + 26)
fixed_w(LO["belt"], lambda x, y, d: (lambda low, leg: {"spine_01": 1 - low, "pelvis": low * (1 - leg), "thigh_l": low * leg * side(x), "thigh_r": low * leg * (1 - side(x))})(step(y, 500, 560), step(y, 560, 640) * .30))
fixed_w(LO["shoulder"], lambda x, y, d: {"clavicle_r": .30, "upperarm_r": .70})
fixed_w(LO["bracer"], lambda x, y, d: {"lowerarm_r": 1.0})
fixed_w(LO["tasset"], lambda x, y, d: {"pelvis": 1 - step(y, 606, 790) * .72, "thigh_r": step(y, 606, 790) * .72})
fixed_w(LO["apron"], lambda x, y, d: (lambda g: {"pelvis": 1 - g, "thigh_l": g * side(x), "thigh_r": g * (1 - side(x))})(step(y, 600, 860) * .32))
fixed_w(LO["under"], lambda x, y, d: (lambda g: {"pelvis": 1 - g, "thigh_l": g * side(x), "thigh_r": g * (1 - side(x))})(step(y, 600, 790) * .62))
fixed_w(LO["crown"], lambda x, y, d: {"head": 1.0})
toe_y = joint["ball_r"].y


def boot_w(x, y, d):
    a, t = step(y, 1030, 1056), step(-d, -(toe_y + .05), -(toe_y - .03)) * (y > 1040)
    return {"calf_r": 1 - a, "foot_r": a * (1 - t), "ball_r": a * t}


fixed_w(LO["boot"], boot_w)
for o in LO.values():
    o.data.materials.clear(); o.data.materials.append(xhero); o.data.shade_smooth()
LO["hands"] = hands

# ------------------------------------------------ one atlas
SHARE = {"head": 1.9, "chest": 1.15, "belt": 1.15, "shoulder": 1.15, "bracer": 1.05, "tasset": 1.0, "boot": 1.0, "crown": 1.3, "apron": 1.0, "under": .35, "body": .62, "hands": .9}
l = hands.data.uv_layers.new(name="skin")
for p, u in zip(hands.data.polygons, huv):
    for li, q in zip(p.loop_indices, u):
        l.data[li].uv = q
for o in LO.values():
    a_ = o.data.uv_layers.new(name="UVMap"); o.data.uv_layers.active = a_; a_.active_render = True
bpy.ops.object.select_all(action="DESELECT")
for o in LO.values():
    o.select_set(True)
view.objects.active = LO["head"]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
for n, o in LO.items():
    a_ = o.data.uv_layers["UVMap"].data
    u = np.empty(len(a_) * 2, np.float32); a_.foreach_get("uv", u); a_.foreach_set("uv", u * SHARE[n])
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0012, shape_method="AABB")
bpy.ops.object.mode_set(mode="OBJECT")
print("WHO unwrapped", flush=True)

# ------------------------------------------------ baking, one part at a time so no part shades another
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
em, uvn, skn = (nt.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeUVMap", "ShaderNodeTexImage"))
uvn.uv_map = "skin"
skn.image = bpy.data.images.load([f for f in glob.glob("/assets/mh/skins/toigo_light_skin_male_bronze/*.png") if "thumb" not in f and "normal" not in f.lower()][0])
nt.links.new(uvn.outputs[0], skn.inputs[0])
om = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
bsd = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
sc.render.bake.margin = 6


def high_mat(front, strength):
    """The fine mesh, with the picture's own relief on what faces us and what faces away."""
    m = bpy.data.materials.new("high_" + front); m.use_nodes = True
    t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED")
    N = lambda k: t.nodes.new(k)
    L = t.links.new
    geo, sep, bmp, sn = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeBump"), N("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0]); L(geo.outputs["Normal"], sn.inputs[0])

    def ma(sock, k, c_):
        q = N("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value, q.inputs[2].default_value = k, c_
        L(sock, q.inputs[0]); return q.outputs[0]

    def tex(f, sg):
        cmb, im = N("ShaderNodeCombineXYZ"), N("ShaderNodeTexImage")
        L(ma(sep.outputs[0], sg / S / 864, CX / 864), cmb.inputs[0]); L(ma(sep.outputs[2], 1 / S / 1152, 1 - BY / 1152), cmb.inputs[1])
        im.image = bpy.data.images.load(REF + f"relief_{f}.png", check_existing=True); im.image.colorspace_settings.name = "Non-Color"
        L(cmb.outputs[0], im.inputs[0]); return im.outputs[0]
    mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"
    gt = N("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0; L(sn.outputs[1], gt.inputs[0])
    L(gt.outputs[0], mix.inputs[0]); L(tex(front, 1), mix.inputs[2])
    if front == "front":
        L(tex("back", -1), mix.inputs[3])
    else:
        mix.inputs[3].default_value = .5
    L(mix.outputs[0], bmp.inputs["Height"])
    ab = N("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(sn.outputs[1], ab.inputs[0])
    mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[4].default_value = .3, .7, strength; L(ab.outputs[0], mr.inputs[0])
    L(mr.outputs[0], bmp.inputs["Strength"]); bmp.inputs["Distance"].default_value = .010
    L(bmp.outputs[0], b.inputs["Normal"])
    return m


hm_ = {"armour": high_mat("front", .75), "cloth": high_mat("base", .45), "face": high_mat("base", .30)}
HI["hands"] = copy(hands, "hands_hi")
for n, o in HI.items():
    if n != "hands":
        o.data.materials.clear(); o.data.materials.append(hm_["face" if n == "head" else "cloth" if n == "body" else "armour"]); o.data.shade_smooth()
for o in bpy.data.objects:
    o.hide_render = True


def bake(o, kind, samples=1, src=None, hi=None, **kw):
    sc.cycles.samples = samples
    nt.links.new((em if src else bsd).outputs[0], om.inputs["Surface"])
    if src:
        nt.links.new(src, em.inputs[0])
    bpy.ops.object.select_all(action="DESELECT")
    if hi:
        hi.hide_render = False; hi.select_set(True)
    o.select_set(True); view.objects.active = o
    bpy.ops.object.bake(type=kind, use_clear=True, margin=6, use_selected_to_active=bool(hi), cage_extrusion=.008, max_ray_distance=.02, **kw)
    if hi:
        hi.hide_render = True
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[::-1, :, :3].copy()


os.makedirs(out + "/bake", exist_ok=True)
open(out + "/bake/.gdignore", "w").close()
ORDER = list(LO)
which = np.full((size, size), 255, np.uint8)
MAPS = {k: np.zeros((size, size, 3), np.float32) for k in ("pos", "onrm", "ao", "tnrm", "skin")}
fine = {}
for k, n in enumerate(ORDER):
    o = LO[n]
    o.hide_render = False
    p = bake(o, "POSITION")
    m = np.abs(p).sum(2) > 1e-6
    m &= which == 255
    which[m] = k
    MAPS["pos"][m] = p[m]
    MAPS["onrm"][m] = bake(o, "NORMAL", normal_space="OBJECT")[m]
    MAPS["ao"][m] = bake(o, "AO", 24)[m]
    MAPS["tnrm"][m] = bake(o, "NORMAL", 2, hi=HI[n], normal_space="TANGENT")[m]
    if n == "hands":
        MAPS["skin"][m] = bake(o, "EMIT", src=skn.outputs[0])[m]
    o.hide_render = True
    fine[n] = coords(HI[n])[::3]
    print("WHO baked", n, "%.1f%% of the sheet" % (m.mean() * 100), flush=True)
for k, a in MAPS.items():
    np.save(f"{out}/bake/{k}.npy", a if k == "pos" else a.astype(np.float16))
np.save(f"{out}/bake/which.npy", which)
np.savez(f"{out}/bake/fine.npz", **fine)
json.dump(ORDER, open(f"{out}/bake/order.json", "w"))
hands.data.uv_layers.remove(hands.data.uv_layers["skin"])
nt.nodes.remove(ti)

# ------------------------------------------------ the body in regions; each piece hides the one it covers

def mask_of(n, grow):
    im = bpy.data.images.load(REF + f"pm_{n}.png"); im.colorspace_settings.name = "Non-Color"
    w, h_ = im.size
    a = np.empty(w * h_ * 4, np.float32); im.pixels.foreach_get(a)
    m = a.reshape(h_, w, 4)[::-1, :, 0] > .5
    for _ in range(-grow):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    return m


b = LO["body"]
c = coords(b)
fc = np.array([c[list(p.vertices)].mean(0) for p in b.data.polygons])
x, y = pix(fc)
at = lambda m: m[np.clip(y.astype(int), 0, 1151), np.clip(x.astype(int), 0, 863)]
region = np.array(["b_core"] * len(fc), object)
region[(y < 484) & (np.abs(x - CX) < 130)] = "b_torso"
region[(y >= 478) & (y < 548) & (np.abs(x - CX) < 105)] = "b_sash"
region[(y >= 548) & (y < 722) & (np.abs(x - CX) < 140)] = "b_flap"
region[y > 866] = "b_shin"
T0 = -.20                                         # of the forearm: where a bracer takes the sleeve over
for s in "lr":
    wr, ax = cut_t[s]
    L_ = np.linalg.norm(wr - np.array(joint["lowerarm_" + s]))
    t = 1 + ((fc - wr) @ ax) / L_
    rr = np.linalg.norm(fc - wr - np.outer((fc - wr) @ ax, ax), axis=1)      # his shirt beside the arm is not the arm
    region[(t > T0) & (rr < .11) & (np.abs(x - CX) > 92) & (y < 660)] = "b_arm"
SH = {}
for s in "lr":
    sh, el = np.array(joint["upperarm_" + s]), np.array(joint["lowerarm_" + s])
    SH[s] = (sh, el, (el - sh) / np.linalg.norm(el - sh), np.linalg.norm(el - sh))
    tu = ((fc - sh) @ SH[s][2]) / SH[s][3]
    ra = np.linalg.norm(fc - sh - np.outer(tu * SH[s][3], SH[s][2]), axis=1)
    region[(tu > -.12) & (ra < .125) & ((np.abs(x - CX) > 105) | (y < 470)) & (np.sign(fc[:, 0]) == np.sign(sh[0])) & (np.abs(x - CX) > 62) & (y < 560) & (region != "b_arm")] = "b_sleeve"
mats_ = b.data.materials
mi = {n: i for i, n in enumerate(["b_core", "b_torso", "b_sash", "b_flap", "b_shin", "b_arm", "b_sleeve"])}


region[(region == "b_core") & (y > 330) & (y < 484) & (np.abs(x - CX) >= 88)] = "b_sleeve"
q = bmesh.new(); q.from_mesh(b.data); q.faces.ensure_lookup_table()      # small islands join what is round them
for _ in range(3):
    seen = np.zeros(len(fc), bool)
    for f0 in range(len(fc)):
        if seen[f0]:
            continue
        st_, isle, rim = [f0], [], {}
        seen[f0] = True
        while st_:
            i = st_.pop(); isle.append(i)
            for e in q.faces[i].edges:
                for g_ in e.link_faces:
                    k = g_.index
                    if region[k] == region[f0]:
                        if not seen[k]:
                            seen[k] = True; st_.append(k)
                    else:
                        rim[region[k]] = rim.get(region[k], 0) + 1
        if len(isle) < 400 and rim:
            region[isle] = max(rim, key=rim.get)
q.free()


def part_of(n, keep_face):
    o = copy(b, n)
    q = bmesh.new(); q.from_mesh(o.data); q.faces.ensure_lookup_table()
    bmesh.ops.delete(q, geom=[q.faces[i] for i in np.where(~keep_face)[0]], context="FACES")
    q.verts.ensure_lookup_table()
    seen = set()                                  # crumbs left at the cuts go
    for v in q.verts:
        if v in seen:
            continue
        st_, isle = [v], []
        seen.add(v)
        while st_:
            w = st_.pop(); isle.append(w)
            for e in w.link_edges:
                k = e.other_vert(w)
                if k not in seen:
                    seen.add(k); st_.append(k)
        if len(isle) < 150:
            for w in isle:
                w.tag = True
    bmesh.ops.delete(q, geom=[w for w in q.verts if w.tag], context="VERTS")
    q.to_mesh(o.data); q.free()
    return o


for n in mi:
    o = part_of(n, region == n)
    print("INFO: region", n, len(o.data.polygons), flush=True)
# the sleeve's end, drawn in so that it goes into the bracer
tuck = []
for s in "lr":
    wr, ax = cut_t[s]
    el = np.array(joint["lowerarm_" + s]); L_ = np.linalg.norm(wr - el)
    t = 1 + ((fc - wr) @ ax) / L_
    rr = np.linalg.norm(fc - wr - np.outer((fc - wr) @ ax, ax), axis=1)
    o = part_of("tuck_" + s, (rr < .11) & (t > T0) & (t < .30) & (np.abs(x - CX) > 92) & (y < 640) & (np.sign(fc[:, 0]) == np.sign(wr[0])))
    q = coords(o)
    tt = (q - el) @ ax / L_
    foot = el + np.outer(tt * L_, ax)
    r = np.linalg.norm(q - foot, axis=1)
    lim = .064 - .024 * step(tt, T0, .12)
    put(o, foot + (q - foot) * np.minimum(1, lim / np.maximum(r, 1e-6))[:, None])
    tuck.append(o)
# close cloth under the plates: never through them, and no empty dark behind a gap
line = {}
for s in "lr":                                   # a whole sleeve of its own, shoulder to inside the bracer
    sh, el, ax, L_ = SH[s]
    wr, ax2 = cut_t[s]
    L2 = np.linalg.norm(wr - el)
    pth = spline([Vector(q) for q in (sh - ax * .10 * L_, sh + ax * .30 * L_, sh + ax * .68 * L_, el, el + ax2 * .16 * L2, el + ax2 * .34 * L2)], 40)
    tot = 1.10 * L_ + .34 * L2
    ve = 1.10 * L_ / tot

    def tube(u, v, pth=pth, ve=ve):
        i = min(39, int(v * 40)); c_ = pth[i].lerp(pth[i + 1], v * 40 - i)
        d = (pth[min(40, i + 2)] - pth[max(0, i - 1)]).normalized()
        n_ = d.cross(Vector((0, 1, 0))).normalized(); m_ = d.cross(n_)
        a_ = u * 2 * math.pi
        t_ = (v - ve) / (1 - ve)
        r_ = (.070 + .006 * float(step(v, .35 * ve, ve * .92))) if t_ < 0 else .076 - .030 * float(step(t_, .0, .75))
        r_ *= 1 + .022 * math.sin(v * 46 + 2.2 * math.sin(a_ + 1)) * float(step(v, .3, .6)) * (1 - float(step(t_, .2, .6)))
        return c_ + (n_ * math.cos(a_) + m_ * math.sin(a_)) * r_

    def tube_w(u, v, s=s, ve=ve):
        k = float(step(v, ve - .12, ve + .10)); c_ = .30 * (1 - float(step(v, .05, .35)))
        return {"clavicle_" + s: c_ * (1 - k), "upperarm_" + s: (1 - c_) * (1 - k), "lowerarm_" + s: k}

    V, F, U, Wt = [], [], [], []
    sheet(tube, 24, 48, lambda u, v: (.785 + .212 * u, .02 + .96 * v), tube_w)
    line[s] = make("sl_" + s, V, F, U, Wt, xsoft); outward(line[s])
o = part_of("ln_chest", (region == "b_torso") & (y > 350) & (np.abs(x - CX) < 88)); q = coords(o)
q[:, 0] *= .84; q[:, 1] = cm + (q[:, 1] - cm) * .82; put(o, q); line["chest"] = o
o = part_of("ln_belt", (y > 470) & (y < 650) & (np.abs(x - CX) < 130) & ~np.isin(region, ["b_arm", "b_sleeve"])); q = coords(o)
q[:, 0] *= .84; q[:, 1] = wm + (q[:, 1] - wm) * .84; put(o, q); line["belt"] = o
bpy.data.objects.remove(b)
LO["head"].name = "b_head"
MW = {n: n for n in names}


def other(o, name):
    """The same piece on his left side: same colours, mirrored shape, left bones."""
    q = mirror(o, name)
    for g in q.vertex_groups:
        if g.name.endswith("_r"):
            g.name = g.name[:-2] + "_l"
    return q


def turned(o, name, dy):
    """The apron again, behind him."""
    q = copy(o, name)
    c_ = coords(q); c_[:, 0] *= -1; c_[:, 1] = dy - c_[:, 1]; put(q, c_)
    for g in q.vertex_groups:
        if g.name[:6] == "thigh_":
            g.name = "tmp" + g.name[-1]
    for g in q.vertex_groups:
        if g.name[:3] == "tmp":
            g.name = "thigh_" + ("l" if g.name[3] == "r" else "r")
    return q


join([LO["shoulder"], other(LO["shoulder"], "s2"), line["l"], line["r"]], "g_shoulder")
join([LO["chest"], line["chest"], collar], "g_chest")
join([LO["crown"], cord], "g_crown")
join([LO["belt"], line["belt"]], "g_belt")
join([LO["bracer"], other(LO["bracer"], "s2"), *tuck], "g_bracer")
join([LO["boot"], other(LO["boot"], "s2")], "g_boot")
join([LO["tasset"], other(LO["tasset"], "s2"), turned(LO["apron"], "s3", 2 * wm + .02), LO["apron"], LO["under"]], "g_skirt")

for o in list(bpy.data.objects):
    if o.name.endswith("_hi"):
        bpy.data.objects.remove(o)
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.attributes.get("sharp_face"):
        pass
print("WHO dressed", sorted(o.name for o in bpy.data.objects if o.name[:2] in ("b_", "g_")), flush=True)
