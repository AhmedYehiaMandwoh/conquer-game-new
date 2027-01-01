# runs inside hero.py: the finer head takes the place of the body's own
def tidy(o, verts_gone):
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.where(verts_gone)[0]], context="VERTS")
    b.to_mesh(o.data); b.free()


def coords(o):
    c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c)
    return c.reshape(-1, 3)


b0 = coords(body)
bx, by = b0[:, 0] / S + 443, 1085 - b0[:, 2] / S
neck = b0[(np.abs(bx - 443) < 30) & (by > 385) & (by < 400)]
ndepth = (neck[:, 1].min() + neck[:, 1].max()) / 2
tidy(body, (by < 388) & (np.abs(bx - 443) < 74))
HB = (HB[0], HB[1], HB[2], HB[3] - .06 * (HB[3] - HB[1]))        # its floor was cut a little higher
bpy.ops.wm.ply_import(filepath=ply.replace("body_a", "head_solid"))
hd_ = bpy.context.view_layer.objects.active
c = coords(hd_)
lo, hi = c.min(0), c.max(0)
kz, kx = (HB[3] - HB[1]) * S / (hi[1] - lo[1]), (HB[2] - HB[0]) * S / (hi[0] - lo[0])
print("INFO: head scale %.3f %.3f" % (kz, kx), flush=True)
hn = np.stack([(c[:, 0] - lo[0]) * kx + (HB[0] - 443) * S, -c[:, 2] * kz, (c[:, 1] - lo[1]) * kz + (1085 - HB[3]) * S], 1)
hx, hy_ = hn[:, 0] / S + 443, 1085 - hn[:, 2] / S
core = (np.abs(hx - 443) < 55) & (hy_ > 300) & (hy_ < 350)
f0, f1 = np.percentile(hn[core, 1], [1, 99])
low_ = (np.abs(hx - 443) < 45) & (hy_ > 372) & (hy_ < 384)
hn[:, 1] += ndepth - np.percentile(hn[low_, 1], [2, 98]).mean()
f0, f1 = np.percentile(hn[core, 1], [1, 99])
hd_.data.vertices.foreach_set("co", hn.astype(np.float32).ravel()); hd_.data.update()
outward(hd_)
tidy(hd_, (hy_ > 398) | ((hy_ > 372) & (np.abs(hx - 443) > 52)))
print("INFO: head", len(hd_.data.polygons), "depth %.2f..%.2f" % (f0, f1), flush=True)
hd_.data.materials.clear()
# the standing collar with its open front, which the converter left out
from mathutils.bvhtree import BVHTree as _B  # noqa: E402
bt = _B.FromPolygons([tuple(v.co) for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])


def on_body(x, y, sg, fall):
    h_ = bt.ray_cast(P(x, y, sg * 3), Vector((0, -sg, 0)))[0]
    return h_.y if h_ else fall


def collar(u, v):
    a = u * 2 * math.pi
    c, s_ = math.cos(a), math.sin(a)
    f = max(0, c)
    top = (443 + s_ * (56 - 8 * f), 366 + 80 * f ** 1.7)
    bot = (443 + s_ * (82 - 14 * f), 408 + 62 * f ** 1.4)
    dt = ndepth - c * (.115 if c > 0 else .10)
    db = on_body(bot[0], bot[1], -1, ndepth - .12) - .006 if c > .15 else (on_body(bot[0], bot[1], 1, ndepth + .12) + .006 if c < -.35 else ndepth - c * .12)
    p, q = P(*top, dt), P(*bot, db)
    m_ = p.lerp(q, v)
    return m_ + Vector((s_, -c, 0)) * -.010 * math.sin(v * math.pi)


co_ = human.grid("collar", collar, 96, 14, bpy.data.materials.new("c"), closed=True, thick=.009, sub=1)
bpy.ops.object.select_all(action="DESELECT")
co_.select_set(True); bpy.context.view_layer.objects.active = co_
bpy.ops.object.convert(target="MESH")
co_.data.materials.clear()
bpy.ops.object.select_all(action="DESELECT")
co_.select_set(True)
hd_.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
me = body.data
