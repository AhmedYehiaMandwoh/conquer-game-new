import math
import sys

sys.path.insert(0, "/work/tools/characters")
import bpy  # noqa: E402
import human  # noqa: E402
from stage import stage  # noqa: E402

name, out = sys.argv[sys.argv.index("--") + 1:][:2]
human.reset()
h = human.CHARACTERS[name]()
for q in h.hidden if hasattr(h, "hidden") else ():
    q.hide_render = True
stage(900, 420, (450, 830), 64)
for yaw in (25, 205):
    h.rig.rotation_euler.z = math.radians(yaw)
    bpy.context.scene.render.filepath = f"{out}/{name}_{yaw}.png"
    bpy.ops.render.render(write_still=True)
print("BONES", [b.name for b in h.rig.data.bones])
print("HEIGHT", h.bone("head")[1], "SCALE", h.rig.scale)
