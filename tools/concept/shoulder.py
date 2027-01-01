"""Concept pictures: the yard and the house from the player's shoulder, with calmer, more lifelike light.
blender -b --python shoulder.py -- OUT_DIR SAMPLES back|third"""
import sys
view = sys.argv[-1]
text = open("/work/tools/concept/" + {"back": "yard_3d.py", "third": "house_third.py"}[view]).read()


def swap(a, b):
    global text
    assert text.count(a) == 1, (text.count(a), a)
    text = text.replace(a, b)


swap("ME, DOOR, WINDOW, FOE = (14.0, 8.4)", "ME, DOOR, WINDOW, FOE = (14.9, 12.2)") if view == "back" else None
if view == "back":
    swap('actor("monkey_king_m", *ME, .0, face(*ME, 10.6, 4.4), "walk", .3)',
         'ACTOR_SRC = None\nput(kit.single_crate, [(13.9, 10.7, 1.5, .25), (15.2, 10.5, 1.3, -.1)])\nactor("monkey_king_m", *ME, .0, face(*ME, 10.6, 4.4))')
    swap('ACTOR = third[third.index("def actor("):third.index("step = lambda")]',
         'ACTOR = third[third.index("def actor("):third.index("step = lambda")].replace("crouch(h.rig, .25)", "crouch(h.rig, .8)")')
    swap('"back": (52, (18.6, -11.9, 2.9), (11.4, -5.6, 2.15))', '"back": (50, (17.0, -14.9, 2.35), (11.6, -4.4, 1.75))')
    swap("V((-.7, .3, -.62))", "V((-.8, .42, -.42))")
    swap("for v in views:\n    fov", "sun.data.energy, sun.data.color, sun.data.angle = 5.5, (1, .86, .68), .012\nsc.view_settings.exposure = .25\nfor v in views:\n    fov")
    swap('lin("dbe6ea"), lin("5f9bd6")', 'lin("e6e0d2"), lin("8fa9bd")')
    swap("yard_{v}.png", "shoulder_{v}.png")
    # a map from straight above, for the corner of the screen
    swap('    print("DONE", v, flush=True)', '''    print("DONE", v, flush=True)
cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale = "ORTHO", "AUTO", 44
cam.location, cam.rotation_euler = (12, -8, 60), (0, 0, 0)
sc.render.resolution_x = sc.render.resolution_y = 400
sc.cycles.samples = 12
sc.render.filepath = f"{out}/shoulder_map.png"
bpy.ops.render.render(write_still=True)''')
else:
    swap("eye, goal = V((11.7, -5.7, 2.95)), V((2.2, -5.0, 1.25))", "eye, goal = V((9.6, -5.35, 2.45)), V((1.6, -5.2, 1.6))")
    swap('{out}/house_{views[0]}.png', '{out}/shoulder_{views[0]}.png')
    swap("exposure = .95", "exposure = .8")
exec(text)
