"""One character as a single skinned mesh with its look baked into textures, and its moves as clips.
blender -b --python export_who.py -- NAME OUT_DIR TEXTURE_SIZE"""
import math
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402

name, out, size = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
human.reset()
sc = bpy.context.scene
h = human.CHARACTERS[name]()
style = render.CAST[name][0]
rig = h.rig
for q in getattr(h, "hidden", ()):
    bpy.data.objects.remove(q)
if h.cape:                                                     # one resting shape; the game sways it
    for k in h.cape.data.shape_keys.key_blocks[1:]:
        k.value = .3
parts = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
bpy.context.view_layer.update()
capename = h.cape.name if h.cape else ""
fixed = []
for o in parts:                                                # every modifier but the skeleton becomes real
    for m in o.modifiers:
        if m.type == "ARMATURE":
            m.show_viewport = m.show_render = False
        if m.type == "SUBSURF" and len(o.data.vertices) > 6000:
            m.show_viewport = m.show_render = False
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
for o in parts:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    n = bpy.data.objects.new("p_" + o.name, me)
    n.matrix_world = o.matrix_world.copy()
    for g in o.vertex_groups:
        n.vertex_groups.new(name=g.name)
    if o.parent == rig and o.parent_type == "BONE":
        g = n.vertex_groups.get(o.parent_bone) or n.vertex_groups.new(name=o.parent_bone)
        g.add(range(len(me.vertices)), 1, "REPLACE")
    if o.name == capename:                                     # how freely each point may sway
        a = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        zs = [v.co.z for v in me.vertices]
        for i, v in enumerate(me.vertices):
            q = (max(zs) - v.co.z) / (max(zs) - min(zs))
            a.data[i].color = (q, q, q, 1)
    else:
        a = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        for d in a.data:
            d.color = (0, 0, 0, 1)
    sc.collection.objects.link(n)
    if not me.materials:
        me.materials.append(human.material("blank", "808080"))
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    else:
        me.uv_layers.active.name = "UVMap"
    tr = sum(len(p.vertices) - 2 for p in me.polygons)
    if tr > 24000:
        d = n.modifiers.new("less", "DECIMATE")
        d.ratio = 24000 / tr
        bpy.context.view_layer.objects.active = n
        bpy.ops.object.modifier_apply(modifier="less")
    print("WHO part", o.name, tr, [m.name for m in me.materials], flush=True)
    fixed.append(n)
for o in parts:
    bpy.data.objects.remove(o)
for o in bpy.data.objects:
    o.select_set(o in fixed)
bpy.context.view_layer.objects.active = fixed[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = name
me = body.data
me.uv_layers["UVMap"].active_render = True
at = me.uv_layers.new(name="Atlas")
me.uv_layers.active = at
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0015, area_weight=0)
bpy.ops.object.mode_set(mode="OBJECT")
print("WHO joined", len(me.polygons), "faces", len(me.materials), "materials", flush=True)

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
sc.cycles.samples = 4
sc.render.bake.margin = 6
mats = [m for m in me.materials if m]


def bake(kind, what):
    img = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=False)
    if kind != "albedo":
        img.colorspace_settings.name = "Non-Color"
    undo = []
    for m in mats:
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.nodes.active = t
        undo.append((nt, t))
        if what != "NORMAL":
            b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
            o = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
            e = nt.nodes.new("ShaderNodeEmission")
            if b:
                s = b.inputs[what]
                if s.links:
                    nt.links.new(s.links[0].from_socket, e.inputs[0])
                else:
                    v = s.default_value
                    e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
            old = o.inputs["Surface"].links[0].from_socket if o.inputs["Surface"].links else None
            nt.links.new(e.outputs[0], o.inputs["Surface"])
            undo[-1] += (e, o, old)
    bpy.ops.object.bake(type="NORMAL" if what == "NORMAL" else "EMIT", use_clear=True, margin=6)
    for u in undo:
        if len(u) > 2 and u[4]:
            u[0].links.new(u[4], u[3].inputs["Surface"])
        u[0].nodes.remove(u[1])
        if len(u) > 2:
            u[0].nodes.remove(u[2])
    img.filepath_raw = f"{out}/{name}_{kind}.png"
    img.file_format = "PNG"
    img.save()
    print("WHO baked", kind, flush=True)


for kind, what in (("albedo", "Base Color"), ("rough", "Roughness"), ("metal", "Metallic"), ("alpha", "Alpha"), ("normal", "NORMAL")):
    bake(kind, what)
me.uv_layers.remove(me.uv_layers["UVMap"])
me.materials.clear()
me.materials.append(bpy.data.materials.new("x_" + name))
for p in me.polygons:
    p.material_index = 0
body.parent = rig
ar = body.modifiers.new("Armature", "ARMATURE")
ar.object = rig

lib = motion.Library(rig)
clips = {"idle": (1, "Sword_Idle" if style == "pillar" else "Idle_Loop", 28, 2.4, 1), "walk": (1, "Walk_Loop", 16, None, 1), "run": (1, "Jog_Fwd_Loop", 16, None, .6)}
if style == "pillar":
    clips["jump"] = (1, "Jump_Loop", 6, .6, 1)
if style == "town":
    clips = {"idle": clips["idle"]}
sc.render.fps = 30
rig.animation_data_create()
for clip, (n, src, count, secs, reach) in clips.items():
    s = lib.load(n)
    secs = secs or motion.duration(s, src)
    poses = []
    for f in range(count + 1):
        t = (f / count) % 1
        lib.pose(n, src, t, True, reach)
        if style == "pillar":
            if clip == "idle":
                render.crouch(rig, .25)
            render.shoulder(rig)
            render.bpy.context.view_layer.update()
        poses.append({b.name: (b.location.copy(), b.rotation_quaternion.copy() if b.rotation_mode == "QUATERNION" else b.matrix_basis.to_quaternion()) for b in rig.pose.bones})
    act = bpy.data.actions.new(clip)
    rig.animation_data.action = act
    for f, pose in enumerate(poses):
        for bn, (loc, rot) in pose.items():
            b = rig.pose.bones[bn]
            b.rotation_mode = "QUATERNION"
            b.location, b.rotation_quaternion = loc, rot
            b.keyframe_insert("location", frame=f * secs * 30 / count)
            b.keyframe_insert("rotation_quaternion", frame=f * secs * 30 / count)
    act.use_fake_user = True
    tr = rig.animation_data.nla_tracks.new()
    tr.name = clip
    tr.strips.new(clip, 0, act)
    tr.mute = True
    rig.animation_data.action = None
    print("WHO clip", clip, round(secs, 2), flush=True)
for o in list(bpy.data.objects):
    if o not in (rig, body):
        bpy.data.objects.remove(o)
for b in rig.pose.bones:
    b.location, b.rotation_quaternion = (0, 0, 0), (1, 0, 0, 0)
for o in bpy.data.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f"{out}/{name}.glb", use_selection=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_vertex_color="ACTIVE",
                          export_all_vertex_colors=True, export_tangents=False, export_force_sampling=True, export_yup=True)
print("WHO height", round(max(v.co.z for v in me.vertices), 2), flush=True)
print("DONE", flush=True)
