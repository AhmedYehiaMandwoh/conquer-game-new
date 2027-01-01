"""Concept pictures: one yard as a full 3D world, seen by a high camera and by one behind the player.
blender -b --python yard_3d.py -- OUT_DIR SAMPLES high back"""
src = open("/work/tools/concept/inn.py").read()


def sub(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a)
    src = src.replace(a, b)


sub('flat("grass", -40, -40, 60, 60, -.03, M["soil"])', 'flat("grass", -260, -260, 200, 200, -.03, M["soil"])')
sub("(r.uniform(-14, 40), r.uniform(-20, 34))", "(r.uniform(-34, 32), r.uniform(-40, 26))")
sub('"range(5200)"', '"range(8000)"')
sub('and "5200" in grass', 'and "8000" in grass')
i, j = src.index("for o in col.objects:\n    if o not in fixed and o.parent is None:"), src.index("cam, e = sc.camera")
third = open("/work/tools/concept/house_third.py").read()
ACTOR = third[third.index("def actor("):third.index("step = lambda")]
src = src[:i] + "import motion\nimport render\nfrom bpy_extras.object_utils import world_to_camera_view\n" + ACTOR + '''
face = lambda x, y, a, c: math.degrees(math.atan2(a - x, c - y))
ME, DOOR, WINDOW, FOE = (14.0, 8.4), (12.1, 4.0), (9.75, 3.75), (5.2, 10.9)
actor("monkey_king_m", *ME, .0, face(*ME, 10.6, 4.4), "walk", .3)
actor("warrior_m", *DOOR, .0, face(*DOOR, *ME))
actor("archer_f", *WINDOW, H + .14, face(*WINDOW, *ME))
actor("assassin_f", *FOE, .0, face(*FOE, *ME), "walk", .3)
far, t = random.Random(8), []
while len(t) < 90:
    x, y = far.uniform(-75, 24), far.uniform(-80, 24)
    if (-6 < x < 26 and -14 < y < 24) or any(math.hypot(x - q[0], y - q[1]) < 4 for q in t):
        continue
    t.append((x, y, far.uniform(.9, 1.5), far.uniform(0, 6)))
for q, n in enumerate(("tree_green", "tree_green2", "tree_blossom")):
    put(kit.OBJECTS[n], t[q::3])
''' + src[i:j] + '''
root.rotation_euler.z = 0
sun = next(o for o in col.objects if o.type == "LIGHT" and o.data.type == "SUN")
sun.rotation_euler = V((-.7, .3, -.62)).to_track_quat("-Z", "Y").to_euler()
n, l = sc.world.node_tree.nodes, sc.world.node_tree.links                 # a sky for the camera only
old, wo = n["Background"], next(q for q in n if q.type == "OUTPUT_WORLD")
sky, mix, ray, geo, sep, ramp = (n.new(q) for q in ("ShaderNodeBackground", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = lin("dbe6ea"), lin("5f9bd6")
ramp.color_ramp.elements[1].position = .45
l.new(geo.outputs["Generated"], sep.inputs[0])
l.new(sep.outputs["Z"], ramp.inputs[0])
l.new(ramp.outputs[0], sky.inputs[0])
l.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
l.new(old.outputs[0], mix.inputs[1])
l.new(sky.outputs[0], mix.inputs[2])
l.new(mix.outputs[0], wo.inputs[0])
cam = sc.camera
cam.data.type, cam.data.sensor_fit, cam.data.clip_end, cam.data.clip_start = "PERSP", "VERTICAL", 600, .1
sc.render.film_transparent = False
for v in views:
    fov, eye, goal = {"high": (30, (30.5, -26.5, 19.5), (11.2, -7.2, 1.2)), "back": (52, (18.6, -11.9, 2.9), (11.4, -5.6, 2.15))}[v]
    cam.data.angle = math.radians(fov)
    cam.location, cam.rotation_euler = V(eye), (V(goal) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    for who, p, z in (("me", ME, 2.75), ("door", DOOR, 2.6), ("window", WINDOW, H + 2.4), ("foe", FOE, 2.4)):
        q = world_to_camera_view(sc, cam, V((p[0], -p[1], z)))
        print("AT", v, who, round(q.x * 1920), round((1 - q.y) * 1080), flush=True)
    sc.render.filepath = f"{out}/yard_{v}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", v, flush=True)
'''
exec(src)
