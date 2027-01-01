"""Twin City itself, every object where the map file puts it, as a full 3D world with the new trees.
blender -b --python city_3d.py -- OUT_DIR SAMPLES city_back|city_iso"""
import json
import math
import sys
out_, samples_, view = sys.argv[-3:]
sys.argv[-3:] = ["twin_city", out_, samples_, "0", "1"]
ground = open("/work/tools/environment/ground.py").read()


def cut(a, b):
    global ground
    assert ground.count(a) == 1, (ground.count(a), a)
    ground = ground.replace(a, b)


cut("kit.init()\n", "kit.init()\nM, col = kit.M, bpy.context.scene.collection\nimport random\nexec(open('/work/tools/concept/realtree.py').read())\n")
cut("        o.visible_camera = False\n", "")
cut("    kit.OBJECTS[t]()\n    col = bpy", "    kit.OBJECTS[t]()\n    pack = bpy")
cut("        col.objects.link(o)\n", "        pack.objects.link(o)\n")
cut('"COLLECTION", col\n', '"COLLECTION", pack\n')
exec(ground.split("cam, home = sc.camera, sc.camera.location.copy()")[0])
import motion  # noqa: E402
import render  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
views = [view]
col = sc.collection
third = open("/work/tools/concept/house_third.py").read()
before = set(col.objects)
exec(third[third.index("def actor("):third.index("step = lambda")])
face = lambda x, y, a, c: math.degrees(math.atan2(a - x, c - y))
actor_ = actor


def townsfolk(name, x, y, turn, t=.1):
    h = human.CHARACTERS[name]()
    if name != "training_dummy":
        lib = motion.Library(h.rig)
        k, clip = render.SETS["town"]["idle"][:2]
        lib.pose(k, clip, t)
    e = bpy.data.objects.new("who", None)
    e.location, e.rotation_euler.z, e.scale = (x, -y, 0), math.radians(turn), (112 / scene.PX,) * 3
    col.objects.link(e)
    h.rig.parent = e


BACK = view == "city_back"
ME = (22.9, 29.6) if BACK else (42.5, 39.6)
AIM = (47, 22.5) if BACK else (46, 44)
for x in (25.5, 28.5, 31.5):
    townsfolk("training_dummy", x, 22.5, 0)
if BACK:
    actor("monkey_king_m", *ME, 0, face(*ME, *AIM), "walk", .3)
    townsfolk("townswoman", 34.4, 24.6, face(34.4, 24.6, *ME), .5)
    townsfolk("townsman_b", 38.2, 26.2, -70, .3)
else:
    actor("monkey_king_m", *ME, 0, 45, "walk", .3)
for o in col.objects:
    if o not in before and o.parent is None:
        o.parent = root
cam = sc.camera
cam.data.clip_end = 600
if BACK:
    root.rotation_euler.z = 0
    flat_ = mesh("far", [(-400, -400, -.9), (500, -400, -.9), (500, 400, -.9), (-400, 400, -.9)], [(0, 1, 2, 3)], M["leaf_r"])
    sun = next(o for o in col.objects if o.type == "LIGHT" and o.data.type == "SUN")
    sun.rotation_euler = V((.35, .62, -.62)).to_track_quat("-Z", "Y").to_euler()
    yard = open("/work/tools/concept/yard_3d.py").read()
    exec(yard[yard.index("n, l = sc.world"):yard.index("cam = sc.camera\ncam.data.type")])
    d = (V((AIM[0], -AIM[1])) - V((ME[0], -ME[1]))).normalized()
    side = V((d.y, -d.x))
    p = V((ME[0], -ME[1])) - d * 5.4 + side * 1.1
    g = V((ME[0], -ME[1])) + d * 12
    eye, goal = V((p.x, p.y, 3.1)), V((g.x, g.y, 2.35))
    cam.data.type, cam.data.sensor_fit, cam.data.angle, cam.data.clip_start = "PERSP", "VERTICAL", math.radians(52), .1
    cam.location, cam.rotation_euler = eye, (goal - eye).to_track_quat("-Z", "Y").to_euler()
else:
    e = scene.chars.ELEV
    up = V((0, math.sin(e), math.cos(e)))
    home = V((0, -math.cos(e), math.sin(e))) * 150                       # exactly the game's own camera
    x, y = 44, 41.5
    cam.location = home + V((1, 0, 0)) * ((x - y) * 64 / scene.PX) - up * ((x + y) * 32 / scene.PX)
    cam.data.ortho_scale = 1920 / scene.PX
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.film_transparent = False
bpy.context.view_layer.update()
h_ = root.matrix_world
for who, q, z in (("me", ME, 2.75), ("dummy0", (25.5, 22.5), 2.3), ("dummy1", (28.5, 22.5), 2.3), ("dummy2", (31.5, 22.5), 2.3)):
    s = world_to_camera_view(sc, cam, h_ @ V((q[0], -q[1], z)))
    print("AT", view, who, round(s.x * 1920), round((1 - s.y) * 1080), flush=True)
print("ready %.0fs" % (time.time() - began), flush=True)
sc.render.filepath = f"{out_}/{view}.png"
bpy.ops.render.render(write_still=True)
print("DONE", view, flush=True)
