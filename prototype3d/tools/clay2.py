"""Grey pictures of any meshes: four sides each, one row a mesh. clay2.py OUT.png FILE.ply ..."""
import bpy, math, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
out, *files = sys.argv[sys.argv.index("--") + 1:]
m = bpy.data.materials.new("clay"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = (.5, .48, .45, 1); b.inputs["Roughness"].default_value = .5
cols = 2 if len(files) > 4 else 1
for i, f in enumerate(files):
    bpy.ops.wm.ply_import(filepath=f); o = bpy.context.view_layer.objects.active
    o.data.materials.append(m); o.data.shade_smooth()
    for k, a in enumerate((0, -.8, -1.57, 3.14)):
        q = o if k == 0 else o.copy()
        if k: sc.collection.objects.link(q)
        q.rotation_mode = "XYZ"; q.rotation_euler = (math.pi / 2, 0, a)
        q.location = (k * 1.9 + (i % cols) * 7.8, 0, -(i // cols) * 2.05)
rows = -(-len(files) // cols)
for e, r in ((3, (.7, .35, .2)), (1.0, (1.0, -.9, 0))):
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = e; s.rotation_euler = r; sc.collection.objects.link(s)
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.22, .25, .3, 1)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"
w, h = 7.8 * cols, 2.05 * rows
c.data.ortho_scale = max(w, h); c.location = (w / 2 - 1.0, -20, -(rows - 1) * 1.025); c.rotation_euler = (math.pi / 2, 0, 0)
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices()
for d in p.devices: d.use = True
sc.cycles.device = "GPU"
sc.render.resolution_x = 1950; sc.render.resolution_y = int(1950 * h / w); sc.render.filepath = out
bpy.ops.render.render(write_still=True)
