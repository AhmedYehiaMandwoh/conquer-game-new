"""Camera, light and renderer shared by every sprite: 2:1 isometric, light from the upper left."""
import math

import bpy
from mathutils import Vector

ELEV = math.radians(30)


def stage(size, px_per_m, anchor, samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "CUDA"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "CUDA"
    sc.cycles.device = "GPU" if any(d.use for d in p.devices) else "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoising_use_gpu = True
    sc.cycles.max_bounces = 5
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = .3
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size / px_per_m
    cam.data.clip_end = 100
    cam.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
    back = Vector((0, -math.cos(ELEV), math.sin(ELEV)))
    up = Vector((0, math.sin(ELEV), math.cos(ELEV)))
    # the world origin (between the feet) lands on the anchor pixel
    cam.location = back * 20 + up * ((anchor[1] - size / 2) / px_per_m) - Vector((1, 0, 0)) * ((anchor[0] - size / 2) / px_per_m)
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.5, .6, .8, 1), .55

    def area(loc, energy, size_, col):
        d = bpy.data.lights.new("L", "AREA")
        d.energy, d.size, d.color = energy, size_, col
        o = bpy.data.objects.new("L", d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    area((-3.2, -3.4, 5), 520, 1.6, (1, .93, .82))   # warm key
    area((3.6, -2.4, 2.4), 90, 3, (.65, .78, 1))     # cool fill
    area((2.2, 3.6, 4), 230, 1.4, (.85, .92, 1))     # rim separates figure from ground
    area((-3, 3.2, 3), 90, 1.4, (1, .9, .8))
