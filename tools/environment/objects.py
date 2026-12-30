"""blender -b --python objects.py -- OUT_DIR SAMPLES NAME..."""
import sys

sys.path[:0] = ["/work/tools/environment", "/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import kit  # noqa: E402
import scene  # noqa: E402

out, samples, *names = sys.argv[sys.argv.index("--") + 1:]
for name in names:
    human.reset()
    kit.init()
    big = name.startswith(("hall", "pond"))
    w, h, a = (1900, 1500, (950, 1010)) if big else (900, 1000, (450, 760))
    root = scene.setup(w, h, a, int(samples))
    keep = set(bpy.context.scene.collection.objects)
    kit.OBJECTS[name]()
    for o in bpy.context.scene.collection.objects:
        if o not in keep and o.parent is None:
            o.parent = root
    bpy.context.scene.render.filepath = f"{out}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", name)
