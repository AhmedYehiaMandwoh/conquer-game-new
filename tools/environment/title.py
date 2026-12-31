"""Title picture and HUD portraits. blender -b --python title.py -- OUT_DIR faces [NAME...] | plate WIDTH SAMPLES | heroes WIDTH SAMPLES [NAME...]
plate: the temple square without people. heroes: every class standing there, transparent, with
heroes.json (place in the picture, weapon position). tools/ui/login.py turns both into client art."""
import json
import math
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402
import scene  # noqa: E402
from mathutils import Vector as V  # noqa: E402

EVERYONE = [f"{c}_{g}" for c in ("warrior", "mage", "archer", "assassin", "monkey_king") for g in "mf" if (c, g) != ("assassin", "m")]
out, what, *rest = sys.argv[sys.argv.index("--") + 1:]
human.reset()


def aim(o, target):
    o.rotation_euler = (V(target) - o.location).to_track_quat("-Z", "Y").to_euler()


if what == "faces":
    for name in rest or EVERYONE:
        human.reset()
        h = human.CHARACTERS[name]()
        lib = motion.Library(h.rig)
        lib.pose(1, "Idle_Loop", 0)
        for q in h.held + h.hidden:
            q.hide_render = True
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

w, samples, names = int(rest[0]), int(rest[1]), rest[2:]
HIGH = w * 1080 // 2046      # same shape as docs/concept/login.jpg


def view():
    kit.init()
    scene.setup(w, HIGH, (0, 0), samples)
    sc = bpy.context.scene
    cam = sc.camera
    cam.data.type, cam.data.lens = "PERSP", 34
    cam.location = V((0, -4.6, 1.15))
    aim(cam, (0, 6, 2.35))
    return sc


def place(build, x, y, turn=0.0, k=1.0):
    col = bpy.context.scene.collection
    before = set(col.objects)
    build()
    e = bpy.data.objects.new("place", None)
    col.objects.link(e)
    for o in [o for o in col.objects if o not in before and o is not e]:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler.z, e.scale = (x, y, 0), turn, (k, k, k)


def sky(sc):
    """Pale blue with soft clouds, warm near the ground."""
    nt = sc.world.node_tree
    n, link = nt.nodes.new, nt.links.new
    bg = nt.nodes["Background"]
    g, m, r = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeValToRGB")
    link(g.outputs["Generated"], m.inputs[0])
    link(m.outputs["Z"], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[1].position = 0, .7
    e[0].color, e[1].color = (1, .78, .58, 1), (.16, .36, .78, 1)
    mid = e.new(.22)
    mid.color = (.56, .7, .92, 1)
    warp = n("ShaderNodeMapping")
    warp.inputs["Scale"].default_value = (1.6, 1.6, 6)
    noise, cut, mix = n("ShaderNodeTexNoise"), n("ShaderNodeValToRGB"), n("ShaderNodeMixRGB")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 9
    cut.color_ramp.elements[0].position, cut.color_ramp.elements[1].position = .47, .72
    link(g.outputs["Generated"], warp.inputs[0])
    link(warp.outputs[0], noise.inputs["Vector"])
    link(noise.outputs[0], cut.inputs[0])
    link(cut.outputs[0], mix.inputs[0])
    link(r.outputs[0], mix.inputs[1])
    mix.inputs[2].default_value = (1, .95, .9, 1)
    link(mix.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .85


FLOOR = [(-40, -20, 0), (40, -20, 0), (40, 60, 0), (-40, 60, 0)]
if what == "plate":
    sc = view()
    sc.render.film_transparent = False
    kit.mesh("floor", FLOOR, [(0, 1, 2, 3)], kit.photo("floor", "marble_01", .3, "a59e92", .75, .95, .6))
    place(lambda: kit.hall(12, 2.9, 2.5, .95, "slate", "s", 1.35), 0, 15)
    place(lambda: kit.hall(10, 2.7, 2.3, .6, "slate", "s"), -14, 20)
    place(lambda: kit.hall(10, 2.7, 2.3, .6, "jade", "s"), 14, 20)
    place(lambda: kit.tree("blossom", 8, 6.0), -5.6, 6.5)
    place(lambda: kit.tree("blossom", 21, 6.8), 6.2, 7.0)
    place(kit.post, -2.6, 5.2)
    place(kit.post, 2.6, 5.2)
    sky(sc)
    sc.render.filepath = f"{out}/plate.png"
    bpy.ops.render.render(write_still=True)
    raise SystemExit

from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

info = {}
for name in names or EVERYONE:
    human.reset()
    h = human.CHARACTERS[name]()
    style = render.CAST[name][0]
    lib = motion.Library(h.rig)
    sc = view()
    sky(sc)
    floor = kit.mesh("floor", FLOOR, [(0, 1, 2, 3)], kit.photo("floor", "marble_01", .3, "a59e92", .75, .95, .6))
    floor.is_shadow_catcher = True
    n, clip = render.SETS[style]["idle"][:2]
    lib.pose(n, clip, .1)
    if style in ("pole", "staff"):
        motion.carry(h.rig, side=.46)
    if style == "bow":
        render.draw_bow(h.rig, "idle", 0)
    if style == "pillar":
        for q in h.hidden:
            q.hide_render = True
        render.crouch(h.rig, .25)
        render.shoulder(h.rig)
    motion.flow(h.cape, .3, .45)
    left = name.endswith("_m")
    h.rig.location, h.rig.rotation_euler.z = (-.92 if left else .98, 0, 0), math.radians(14 if left else -16)
    sc.render.filepath = f"{out}/{name}.png"
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.update()
    blades = []
    for hand in sorted(h.edges, reverse=True):
        b = f"hand_{hand}"
        m = h.rig.matrix_world @ h.rig.pose.bones[b].matrix @ h.rig.data.bones[b].matrix_local.inverted()
        at = [world_to_camera_view(sc, sc.camera, m @ p) for p in h.edges[hand]]
        blades.append([round(v) for q in at for v in (q.x * w, (1 - q.y) * HIGH)])
    info[name] = blades
    print("DONE", name, blades)
json.dump(info, open(f"{out}/heroes.json", "w"))
