import bpy, math, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
files=sys.argv[sys.argv.index("--")+1:]
m=bpy.data.materials.new("clay"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(.5,.47,.43,1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.5
for i,f in enumerate(files):
    bpy.ops.wm.ply_import(filepath=f); o=bpy.context.view_layer.objects.active
    o.data.materials.append(m); o.data.shade_smooth()
    for k,a in enumerate((0,-.8,-1.57,3.14)):
        q=o if k==0 else o.copy()
        if k: sc.collection.objects.link(q)
        q.rotation_mode="XYZ"; q.rotation_euler=(math.pi/2,0,a)
        q.location=(k*(1.0 if "body" in f else 1.35),0,-i*2.1)
for e,r in ((3,(.7,.35,.2)),(1.2,(1.0,-.9,0))):
    s=bpy.data.objects.new("s",bpy.data.lights.new("s","SUN")); s.data.energy=e; s.rotation_euler=r; sc.collection.objects.link(s)
sc.world=bpy.data.worlds.new("w"); sc.world.use_nodes=True; sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.25,.28,.32,1)
c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera=c; c.data.type="ORTHO"
n=len(files); w=4.2 if "body" in files[0] else 5.6
c.data.ortho_scale=max(w,2.1*n); c.location=(w/2-.65,-20,-(n-1)*1.05); c.rotation_euler=(math.pi/2,0,0)
sc.render.engine="CYCLES"; sc.cycles.samples=16; sc.cycles.use_denoising=False
p=bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type="OPTIX"; p.get_devices()
for d in p.devices: d.use=True
sc.cycles.device="GPU"
sc.render.resolution_x=1900; sc.render.resolution_y=int(1900*2.1*n/max(w,2.1*n)); sc.render.filepath="/work/prototype3d/shots/clay"+("" if "body" in files[0] else "_h")+".png"
bpy.ops.render.render(write_still=True)
