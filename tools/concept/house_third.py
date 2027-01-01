"""Concept picture: inside a house, from behind the player, for Last Banner. The characters are the 3D models the
sprites are rendered from. blender -b --python house_third.py -- OUT_DIR SAMPLES third"""
inn = open("/work/tools/concept/inn.py").read()
exec(inn.split("# ---------------------------------------------------------------- ground storey\n")[0])
import motion  # noqa: E402
import render  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
house = open("/work/tools/concept/house.py").read()
W, D, HIGH, CUT = 10, 10, 3.9, 2.3
TOP = False
exec(house[house.index("def door_leaf("):house.index("# ---------------------------------------------------------------- the house\n")])


def actor(name, x, y, z, turn, pose="idle", t=.1):
    h = human.CHARACTERS[name]()
    style, lib = render.CAST[name][0], motion.Library(h.rig)
    k, clip = render.SETS[style][pose][:2]
    lib.pose(k, clip, t)
    if style == "pole" and pose == "idle":
        motion.carry(h.rig, side=.46)
    if style == "bow":
        render.draw_bow(h.rig, "attack" if pose == "attack" else "idle", .5 if pose == "attack" else 0)
    if style == "pillar":
        for q in h.hidden:
            q.hide_render = True
        render.crouch(h.rig, .25)
        render.shoulder(h.rig)
    motion.flow(h.cape, .3, .45)
    e = bpy.data.objects.new("who", None)
    e.location, e.rotation_euler.z, e.scale = (x, -y, z), math.radians(turn), (112 / scene.PX,) * 3
    col.objects.link(e)
    h.rig.parent = e


step = lambda x: (7.9 - x) / .38 * .29                                    # height of the stairs at x
actor("monkey_king_m", 5.6, 6.5, .03, -90)
actor("warrior_m", 1.3, 4.7, .03, 84)

flat("floor", 0, 0, 14, D, .02, M["floor"])
pierced(b, 0, 0, 0, D, (1.1, 7.6), 3.8, HIGH)
pierced(b, 0, D, 14, D, (1.6, 4.6, 7.6), None, HIGH)
pierced(b, 0, 0, 14, 0, (), None, HIGH)
B(b, "plaster", -.2, -.2, 3.0, D + .2, HIGH, HIGH + .1)                    # ceiling, open where the stairs go up
B(b, "plaster", 3.0, 2.3, 14, D + .2, HIGH, HIGH + .1)
B(b, "plaster", 8.0, -.2, 14, 2.3, HIGH, HIGH + .1)
for q in range(1, 7):
    B(b, "dark", q * 2 - .11, 2.3 if 3 < q * 2 < 8 else 0, q * 2 + .11, D, HIGH - .26, HIGH)
B(b, "dark", 0, 2.2, 14, 2.42, HIGH - .34, HIGH)
for x in (3.0, 8.4):                                                      # posts by the stairs
    B(b, "red", x - .16, 2.15, x + .16, 2.47, 0, HIGH - .3)
    B(b, "gold", x - .19, 2.12, x + .19, 2.5, HIGH - .5, HIGH - .38)
    B(b, "stone2", x - .24, 2.07, x + .24, 2.55, 0, .25)
for i in range(13):
    x = 7.9 - i * .38
    B(b, "wood", x - .38, .25, x, 2.1, 0, (i + 1) * .29)
    B(b, "dark", x - .03, .25, x + .02, 2.12, (i + 1) * .29 - .05, (i + 1) * .29 + .01)
    if i % 2 == 0:
        B(b, "red", x - .22, 2.02, x - .13, 2.11, (i + 1) * .29, (i + 1) * .29 + .85)
tube("hand", [V((7.75, -2.06, 1.2)), V((3.0, -2.06, 4.8))], .07, M["red"])
door_leaf(b, .25, 3.85, 0)
carpet(2.2, 5.0, 6.6, 8.6)
chest(b, 1.4, 8.7, .95)
cabinet(b, 2.6, 9.2, 1.1)
bed(b, 6.9, 8.75)
shelf(b, .3, 1.9, .7, 3.4, 3)
kit.crate(b, 9.2, -1.0, 0, 1.0)
kit.crate(b, 9.3, -2.1, 0, .8)
kit.crate(b, 9.2, -1.05, 1.0, .75)
for x, y, tint in ((3.7, 5.5, "c0281c"), (4.05, 5.75, "2458c8")):
    kit.lathe(x, -y, [(.07, .05), (.12, .1), (.13, .19), (.095, .28), (.04, .34), (.04, .42), (.055, .43), (.001, .45)], material("flask", tint, 0, .12, 0, 40, .15, emit=.4), 16)
blade(4.1, 7.6, .1, .7)
for x, y in ((2.4, 3.2), (6.0, 3.0)):
    kit.hang(x, -y, 2.95, .2)
for x, y, z, pw in ((3.2, 6, 3.3, 70), (7.5, 6, 3.3, 85), (5.4, 1.4, 3.4, 70), (10.5, 5, 3.2, 60)):
    lamp(x, y, z, pw, (1, .8, .56))
b.done()

# what the door and the windows look out on
flat("grass", -120, -90, 0, 90, -.05, M["soil"])
flat("grass2", 0, D, 60, 90, -.05, M["soil"])
path([(0, 4.8), (-9, 4.8), (-30, 9), (-70, 9)], 1.5)
for x, y, w, d, g in ((-19, -2, 6, 5, "jade"), (-24, 12.5, 6, 5, "slate")):
    before = set(col.objects)
    cottage(w, d, g, False)
    for o in col.objects:
        if o not in before:
            o.location.x += x
            o.location.y -= y
pine = random.Random(4)
put(kit.OBJECTS["tree_green"], [(-12, 13, 1, 0), (-32, 0, 1.1, 1), (-38, 18, 1.1, 2), (-46, 4, 1.2, 0), (-9, -5, 1, 0), (6, 19, 1, 0), (-30, 26, 1, 1), (-50, -9, 1.2, 1), (-52, 14, 1.2, 1)])
put(kit.OBJECTS["tree_blossom"], [(-10.5, 9.6, .9, 0), (-28, 7, 1, 1), (1, 17, 1, 2), (-40, 10.5, 1.1, 1), (-15, 5.6 + 13, 1, 1)])

for o in col.objects:
    if o not in fixed and o.parent is None:
        o.parent = root
root.rotation_euler.z = 0
sun = next(o for o in col.objects if o.type == "LIGHT" and o.data.type == "SUN")
sun.data.energy = 7
sun.rotation_euler = V((.75, .5, -.55)).to_track_quat("-Z", "Y").to_euler()
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.1
sc.cycles.max_bounces = 8
sc.view_settings.exposure = .95
cam = sc.camera
cam.data.type, cam.data.sensor_fit, cam.data.angle, cam.data.clip_end, cam.data.clip_start = "PERSP", "VERTICAL", math.radians(50), 400, .1
eye, goal = V((11.7, -5.7, 2.95)), V((2.2, -5.0, 1.25))
cam.location, cam.rotation_euler = eye, (goal - eye).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
for who, p in (("me", (5.6, -6.5, 2.75)), ("door", (1.3, -4.7, 2.55)), ("stairs", (6.0, -1.2, 1.76 + 2.35))):
    q = world_to_camera_view(sc, cam, V(p))
    print("AT", who, round(q.x * 1920), round((1 - q.y) * 1080), flush=True)
sc.render.film_transparent = False
sc.render.filepath = f"{out}/house_{views[0]}.png"
bpy.ops.render.render(write_still=True)
print("DONE", views[0], flush=True)
