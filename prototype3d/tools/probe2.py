import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/work/prototype3d/assets/hero2/hero.glb")
S, CX, BY = 1.78 / 948, 427, 1099
o = {x.name: x for x in bpy.data.objects if x.type == "MESH"}
def co(n):
    a = np.array([o[n].matrix_world @ v.co for v in o[n].data.vertices]); return a[:, 0] / S + CX, BY - a[:, 2] / S, a[:, 1]
for n in ("b_flap", "b_core", "g_skirt", "b_tail"):
    x, y, d = co(n)
    print("PROBE", n, [(h, *(np.round([d[m].min(), d[m].max()], 3) if (m := (abs(y - h) < 8) & (abs(x - 420) < 16)).any() else (None,))) for h in range(600, 900, 20)])
x, y, d = co("b_flap"); m = (d > .0) & (abs(x - CX) < 40); print("PROBE hem back", np.percentile(y[m], [90, 97, 100]).round())
