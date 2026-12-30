"""Shared camera and sun: 128x64 pixels per tile."""
import math
import sys

sys.path.insert(0, "/work/tools/characters")
import bpy  # noqa: E402
import stage as chars  # noqa: E402
from mathutils import Vector  # noqa: E402

PX = 128 / math.sqrt(2)      # pixels per tile edge


def setup(w, h, anchor, samples):
    """anchor: pixel where the world origin lands"""
    chars.stage(max(w, h), PX, (max(w, h) / 2,) * 2, samples)
    sc = bpy.context.scene
    for o in [o for o in sc.collection.objects if o.type == "LIGHT" and o.data.type == "AREA"]:
        bpy.data.objects.remove(o)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam = sc.camera
    cam.data.clip_end = 400
    e = chars.ELEV
    back, up = Vector((0, -math.cos(e), math.sin(e))), Vector((0, math.sin(e), math.cos(e)))
    cam.location = back * 150 + up * ((anchor[1] - h / 2) / PX) - Vector((1, 0, 0)) * ((anchor[0] - w / 2) / PX)
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.angle, d.color = 4.2, math.radians(2.5), (1, .9, .76)
    o = bpy.data.objects.new("Sun", d)
    o.rotation_euler = Vector((.62, .42, -.85)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.52, .66, .95, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    root = bpy.data.objects.new("Root", None)
    root.rotation_euler.z = -math.pi / 4
    sc.collection.objects.link(root)
    return root
