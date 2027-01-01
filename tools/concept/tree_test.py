"""The kit's trees beside the new ones. blender -b --python tree_test.py -- OUT_DIR SAMPLES trees"""
plaza = open("/work/tools/concept/dragon_plaza.py").read()
exec(plaza.split("def B(b, mat")[0])
exec(plaza[plaza.index("def flat("):plaza.index("def cap(")])
old = dict(kit.OBJECTS)
exec(open("/work/tools/concept/realtree.py").read())
flat("grass", -80, -80, 80, 80, -.02, M["soil"])
for f, x, y in ((old["tree_green"], -6.4, 0), (old["tree_blossom"], -2.6, 2.2), (old["bush"], -4.4, -2.4), (kit.OBJECTS["tree_green"], 2.6, 0), (kit.OBJECTS["tree_blossom"], 6.8, 2.2), (kit.OBJECTS["bush"], 4.6, -2.4)):
    put(f, [(x, -y, 1, 0)])
for o in col.objects:
    if o not in fixed and o.parent is None:
        o.parent = root
root.rotation_euler.z = 0
cam = sc.camera
cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(38)
eye, goal = V((.2, -13.5, 2.2)), V((.2, 0, 2.75))
cam.location, cam.rotation_euler = eye, (goal - eye).to_track_quat("-Z", "Y").to_euler()
sc.render.film_transparent = False
sc.render.filepath = f"{out}/{views[0]}.png"
print("LEAVES", sum(len(o.data.polygons) for c in bpy.data.collections for o in c.objects if o.type == "MESH"), flush=True)
bpy.ops.render.render(write_still=True)
print("DONE", views[0], flush=True)
