"""Pictures of the finished hero. hero3_look.py OUT.png SCALE SAMPLES VIEW... ; VIEW = angle:what:frame[:clip@second]
what: all, plain, or pieces joined by +; frame: body, head, chest, feet"""
import bpy, math, sys
from mathutils import Vector
out, scale, samples, *views = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
A = "/work/prototype3d/assets/hero3/"
bpy.ops.import_scene.gltf(filepath=A + "hero.glb")
sc = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for t in rig.animation_data.nla_tracks: t.mute = True
rig.animation_data.action = None
for m in bpy.data.materials:
    k = m.name.split(".")[0][2:]
    if not m.name.startswith("x_"): continue
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    b, o = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(b.outputs[0], o.inputs[0])
    def tex(n, raw=True):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(A + f"{k}_{n}.png", check_existing=True)
        if raw: t.image.colorspace_settings.name = "Non-Color"
        return t
    a = tex("albedo", False); nt.links.new(a.outputs[0], b.inputs["Base Color"])
    if k == "soft": nt.links.new(a.outputs[1], b.inputs["Alpha"])
    s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex("rmg").outputs[0], s.inputs[0])
    nt.links.new(s.outputs[0], b.inputs["Roughness"]); nt.links.new(s.outputs[1], b.inputs["Metallic"])
    n = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex("normal").outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs["Normal"])
meshes = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH"}
def light(rot, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN")); l.data.energy = e; l.data.angle = size; l.data.color = col; l.rotation_euler = rot; sc.collection.objects.link(l); l.parent = piv
piv = bpy.data.objects.new("piv", None); sc.collection.objects.link(piv)
light((.8, 0, .6), 3.2, .25, (1, .95, .88)); light((.9, 0, -.9), 1.1, .6, (.85, .92, 1)); light((-.9, 0, .4), 1.6, .3)
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
nt = sc.world.node_tree; bg = nt.nodes["Background"]
g, c, r = nt.nodes.new("ShaderNodeTexGradient"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeValToRGB")
mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, math.pi / 2, 0)
nt.links.new(c.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
r.color_ramp.elements[0].color = (.55, .62, .72, 1); r.color_ramp.elements[1].color = (.20, .18, .16, 1)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; cam.parent = piv
sc.render.engine = "CYCLES"; sc.cycles.samples = int(samples); sc.cycles.use_denoising = True
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices()
for d in p.devices: d.use = True
sc.cycles.device = "GPU"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
k = float(scale)
FR = {"hem": (.62, 1.6, 1.0), "wrist": (.93, 1.5, 1.1), "tail": (.45, 2.3, .8), "face": (1.62, 1.25, .9), "arm": (1.25, 1.9, .9), "wide": (1.05, 6.2, .9), "far": (.9, 7.5, .95), "body": (1.0, 5.6, .5), "head": (1.58, 1.9, .9), "chest": (1.25, 2.9, .9), "feet": (.3, 2.6, .9), "waist": (.95, 2.9, .9)}
for i, v in enumerate(views):
    ang, what, fr, *cl = v.split(":")
    # what: all, plain, or some of helmet+plume+armor+boots+cape
    w_ = {"helmet", "plume", "armor", "boots", "cape"} if what == "all" else set() if what == "plain" else set(what.split("+"))
    show = {"staff"} if cl else set()
    show |= {"a_head"} if "helmet" in w_ else {"b_head"}
    show |= {"a_plume"} if "plume" in w_ else set()
    show |= ({"a_body", "a_cowl"} | (set() if "boots" in w_ else {"b_knee"})) if "armor" in w_ else {"b_body"}
    show |= {"a_boot"} if "boots" in w_ else {"b_boot"}
    show |= {"a_cape", "a_tail"} if "cape" in w_ else {"b_tail"}
    if what[0] == "=": show = set(what[1:].split("+"))      # these meshes and no others
    for n, o in meshes.items(): o.hide_render = n not in show
    if cl:
        name, sec = cl[0].split("@")
        act = next(a for a in bpy.data.actions if a.name.split("_")[0].split(".")[0] == name)
        rig.animation_data.action = act
        if getattr(act, "slots", None): rig.animation_data.action_slot = act.slots[0]
        sc.frame_set(int(float(sec) * 30))
    z, dist, w = FR.get(fr, (0, .95, .9))
    piv.rotation_euler = (0, 0, math.radians(float(ang)))
    cam.location = (0, -dist, z + .06 * dist); cam.rotation_euler = (math.pi / 2 - .06, 0, 0)
    if fr in ("hand_r", "hand_l"):      # close to that hand, from that side
        bpy.context.view_layer.update(); h = rig.matrix_world @ rig.pose.bones["middle_01" + fr[4:]].head; a_ = math.radians(float(ang))
        inv = Vector((math.cos(a_) * h.x + math.sin(a_) * h.y, -math.sin(a_) * h.x + math.cos(a_) * h.y, h.z)); cam.location = inv + Vector((0, -dist, .06 * dist))
    sc.render.resolution_x, sc.render.resolution_y = int(1000 * k * (w + .1)), int(1000 * k)
    sc.render.film_transparent = False
    sc.render.filepath = f"{out}_{i}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", i, flush=True)
