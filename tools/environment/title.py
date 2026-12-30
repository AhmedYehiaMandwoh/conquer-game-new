"""Title picture and HUD portraits. blender -b --python title.py -- OUT_DIR title|faces [WIDTH SAMPLES]"""
import math
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
import motion  # noqa: E402
import scene  # noqa: E402
from mathutils import Vector as V  # noqa: E402

out, what, *rest = sys.argv[sys.argv.index("--") + 1:]
human.reset()


def aim(o, target):
    o.rotation_euler = (V(target) - o.location).to_track_quat("-Z", "Y").to_euler()


if what == "faces":
    for name in ("warrior_m", "warrior_f", "mage_m", "mage_f"):
        human.reset()
        h = human.CHARACTERS[name]()
        lib = motion.Library(h.rig)
        lib.pose(1, "Idle_Loop", 0)
        scene.chars.stage(256, 100, (128, 128), 96)
        h.rig.rotation_euler.z = math.radians(24)
        bpy.context.view_layer.update()
        b = h.rig.pose.bones["head"]
        c = h.rig.matrix_world @ ((b.head + b.tail) / 2)
        cam = bpy.context.scene.camera
        cam.data.type, cam.data.lens = "PERSP", 85
        cam.location = c + V((0, -1.25, .12))
        aim(cam, c - V((0, 0, .035)))
        bpy.context.scene.render.filepath = f"{out}/face_{name}.png"
        bpy.ops.render.render(write_still=True)
    raise SystemExit

w, samples = int(rest[0]), int(rest[1])
kit.init()
scene.setup(w, w * 9 // 16, (0, 0), samples)
sc = bpy.context.scene
sc.render.film_transparent = False


def place(build, x, y, turn=0.0, k=1.0):
    before = set(sc.collection.objects)
    build()
    e = bpy.data.objects.new("place", None)
    sc.collection.objects.link(e)
    for o in [o for o in sc.collection.objects if o not in before and o is not e]:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler.z, e.scale = (x, y, 0), turn, (k, k, k)


kit.mesh("floor", [(-40, -20, 0), (40, -20, 0), (40, 60, 0), (-40, 60, 0)], [(0, 1, 2, 3)], kit.photo("floor", "marble_01", .3, "a59e92", .75, .95, .6))
place(lambda: kit.hall(12, 2.9, 2.5, .95, "slate", "s", 1.35), 0, 15)
place(lambda: kit.hall(10, 2.7, 2.3, .6, "slate", "s"), -14, 20)
place(lambda: kit.hall(10, 2.7, 2.3, .6, "jade", "s"), 14, 20)
place(lambda: kit.tree("blossom", 8, 6.0), -5.6, 6.5)
place(lambda: kit.tree("blossom", 21, 6.8), 6.2, 7.0)
place(kit.post, -2.6, 5.2)
place(kit.post, 2.6, 5.2)
for name, x, y, turn, clip, t in (("warrior_m", -.9, 0, 14, "Idle_Loop", .1), ("warrior_f", 1.0, .1, -16, "Idle_Loop", .6)):
    h = human.CHARACTERS[name]()
    motion.Library(h.rig).pose(1, clip, t)
    if name == "warrior_m":
        motion.carry(h.rig, side=.46)
    motion.flow(h.cape, t, .45)
    h.rig.location, h.rig.rotation_euler.z = (x, y, 0), math.radians(turn)
cam = sc.camera
cam.data.type, cam.data.lens = "PERSP", 34
cam.location = V((0, -4.6, 1.15))
aim(cam, (0, 6, 2.35))
cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, 4.6, 2.0
nt = sc.world.node_tree
bg = nt.nodes["Background"]
g, r, m = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(g.outputs["Generated"], m.inputs[0])
nt.links.new(m.outputs["Z"], r.inputs[0])
r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0, .75
r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (1, .62, .36, 1), (.1, .24, .62, 1)
e = r.color_ramp.elements.new(.3)
e.color = (.62, .55, .62, 1)
nt.links.new(r.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = .8
sc.render.filepath = f"{out}/title.png"
bpy.ops.render.render(write_still=True)
print("DONE title")
