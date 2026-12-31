"""Animal monsters. Low-polygon CC0 meshes are smoothed, given painted coats and real fur, and moved by gaits written here.
Every beast faces -Y with its feet on z = 0, like the human characters."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, noise

from human import lin, material, mesh, tube

DIR = "/assets/animals"
WOLF_RIG = dict(spine=["Bone", "Bone.005", "Bone.001"], neck=["Neck1", "Neck2", "Neck3"], head="Head", jaw="Jaw2", tail=[f"Tail{i}" for i in range(1, 8)],
                front=["FrontLeg1", "FrontLeg2", "FrontLeg3", "FrontToe"], back=["BackLeg1", "BackLeg2", "BackLeg3", "BackToe"], shoulder="FrontShoulder")


def smooth(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return [p + (q - p) * t for p, q in zip(a, b)]


class Beast:
    """rig: handle turned and scaled by the renderer; arm: the armature, moved inside it by the gaits."""
    cape, edges = None, {}
    lift = 0                                    # degrees a tail is carried above its rest

    def __init__(self, path, mesh_name, turn=0, level=2, islands=0):
        bpy.ops.wm.open_mainfile(filepath=f"{DIR}/{path}", use_scripts=False)
        sc = bpy.context.scene
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        self.body = bpy.data.objects[mesh_name]
        self.arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
        for o in list(bpy.data.objects):
            if o not in (self.body, self.arm):
                bpy.data.objects.remove(o)
        for col in list(bpy.data.collections):
            col.hide_render = col.hide_viewport = False
        for o in (self.body, self.arm):
            if o:
                o.hide_render = o.hide_viewport = False
                o.hide_set(False)
        b = self.body
        for m in list(b.modifiers):
            if m.type != "MIRROR":
                b.modifiers.remove(m)
        if islands:
            self.drop_cards(islands)
        if level:
            s = b.modifiers.new("Smooth", "SUBSURF")
            s.levels = s.render_levels = level
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        world = b.matrix_world.copy()
        b.modifiers.clear()
        b.parent = None
        b.data = me
        spin = Matrix.Rotation(turn, 4, "Z")
        me.transform(spin @ world)
        low = min(v.co.z for v in me.vertices)
        mid = (min(v.co.y for v in me.vertices) + max(v.co.y for v in me.vertices)) / 2
        shift = Matrix.Translation((0, -mid, -low))
        me.transform(shift)
        b.matrix_world = Matrix()
        if self.arm:
            a = self.arm
            a.animation_data_clear() if not self.keeps_actions else None
            a.data.transform(shift @ spin @ a.matrix_world)
            a.matrix_world = Matrix()
            a.data.pose_position = "POSE"
        self.finish(sc)

    keeps_actions = False

    def finish(self, sc):
        self.rig = bpy.data.objects.new("Handle", None)
        sc.collection.objects.link(self.rig)
        for p in self.body.data.polygons:
            p.use_smooth = True
        self.size = [max(v.co[i] for v in self.body.data.vertices) - min(v.co[i] for v in self.body.data.vertices) for i in range(3)]

    def drop_cards(self, limit):
        """Removes flat hair cards; real fur replaces them."""
        bm = bmesh.new()
        bm.from_mesh(self.body.data)
        left = set(bm.faces)
        while left:
            todo, island = [left.pop()], []
            while todo:
                f = todo.pop()
                island.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g in left:
                            left.remove(g)
                            todo.append(g)
            if len(island) <= limit:
                bmesh.ops.delete(bm, geom=island, context="FACES")
        bm.to_mesh(self.body.data)
        bm.free()

    def bind(self):
        a, b = self.arm, self.body
        a.parent = self.rig
        b.parent = a
        m = b.modifiers.new("Armature", "ARMATURE")
        m.object = a
        for p in a.pose.bones:
            p.rotation_mode = "QUATERNION"
        self.rest = {x.name: x.matrix_local.to_quaternion() for x in a.data.bones}

    # ---- looks
    def paint(self, color):
        """color(p, n) -> linear rgb, p in 0..1 across the body: x left-right, y nose-rump, z ground-back."""
        me = self.body.data
        lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
        at = me.color_attributes.new("coat", "BYTE_COLOR", "CORNER")     # the only kind strands can read
        c = []
        for v in me.vertices:
            self.now = v.index                  # for coats that treat some vertices apart
            c.append([*color([(v.co[i] - lo[i]) / self.size[i] for i in range(3)], v.normal, v.co), 1])
        for k in me.loops:
            at.data[k.index].color = c[k.vertex_index]
        me.color_attributes.active_color = at

    def relax(self, y0, y1, top, rounds=500):
        """Smooths a lump out of the back; y and height in 0..1."""
        bm = bmesh.new()
        bm.from_mesh(self.body.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        q = [v for v in bm.verts if y0 < (v.co.y - lo[1]) / self.size[1] < y1 and (v.co.z - lo[2]) / self.size[2] > top]
        for _ in range(rounds):
            bmesh.ops.smooth_vert(bm, verts=q, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.to_mesh(self.body.data)
        bm.free()

    def skin(self, rough=.6):
        m = material("skin", "808080", 0, rough, .3, 60, 0)
        n, l = m.node_tree.nodes, m.node_tree.links
        at = n.new("ShaderNodeAttribute")
        at.attribute_name = "coat"
        b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
        l.new(at.outputs["Color"], b.inputs["Base Color"])
        self.body.data.materials.clear()
        self.body.data.materials.append(m)
        for p in self.body.data.polygons:
            p.material_index = 0

    def fur(self, length, count=26000, rough=.03, seed=1, size=.011, comb=.6):
        """length(p, n) -> strand length in metres."""
        b, me = self.body, self.body.data
        lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
        g, d = b.vertex_groups.new(name="furlen"), b.vertex_groups.new(name="furden")
        L = []
        for v in me.vertices:
            self.now = v.index
            L.append(length([(v.co[i] - lo[i]) / self.size[i] for i in range(3)], v.normal))
        top = max(L)
        for v, k in zip(me.vertices, L):
            g.add([v.index], max(.02, k / top), "REPLACE")
            d.add([v.index], 1 if k > .004 else 0, "REPLACE")
        mod = b.modifiers.new("Fur", "PARTICLE_SYSTEM")
        ps = mod.particle_system
        ps.seed = seed
        s = ps.settings
        s.type, s.count, s.hair_step = "HAIR", count, 4
        s.use_modifier_stack = False
        s.emit_from, s.distribution, s.use_even_distribution = "FACE", "RAND", True
        s.hair_length = top
        s.normal_factor = .012
        s.object_align_factor = (0, comb * .02, -comb * .012)     # hair lies toward the tail and the ground
        s.factor_random = rough * .12
        s.child_type = "INTERPOLATED"
        s.rendered_child_count = 6
        s.child_length = 1
        s.roughness_1, s.roughness_2, s.roughness_endpoint = .012, .012, .02
        s.clump_factor = .35
        s.root_radius, s.tip_radius, s.radius_scale = 1, .15, size
        s.render_step = 3
        ps.vertex_group_length, ps.vertex_group_density = "furlen", "furden"
        b.show_instancer_for_render = True
        s.material = 1

    def on(self, o, bone):
        """Fixes an extra part (already placed in rest pose) to a bone."""
        g = o.vertex_groups.new(name=bone)
        g.add(range(len(o.data.vertices)), 1, "REPLACE")
        m = o.modifiers.new("Armature", "ARMATURE")
        m.object = self.arm
        o.parent = self.arm
        return o

    def side_hit(self, y, z, side):
        """Skin point at a height and distance along the body, seen from one side."""
        ok, at, n, _ = self.body.ray_cast(Vector((side * 5, y, z)), Vector((-side, 0, 0)))
        return (at, n) if ok else (Vector((side * .05, y, z)), Vector((side, 0, 0)))

    def eyes(self, y, z, r, color, bone, glow=1.2):
        m, dark = material("eye", color, 0, .2, 0, 1, .05, emit=glow), material("pupil", "050505", 0, .1)
        for s in (1, -1):
            c, k = min((self.side_hit(y, z, q) for q in (1, -1)), key=lambda h: abs(h[0].x))
            c, k = Vector((abs(c.x) * s, c.y, c.z)), Vector((abs(k.x) * s, k.y, k.z))      # alike on both sides
            for rr, off, mat in ((r, -.35, m), (r * .5, .32, dark)):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=rr, segments=16, ring_count=10, location=c + k * off * r)
                o = bpy.context.object
                o.data.transform(o.matrix_world)
                o.matrix_world = Matrix()
                o.data.materials.append(mat)
                for p in o.data.polygons:
                    p.use_smooth = True
                self.on(o, bone)

    def spike(self, a, b, r, mat, bone, bend=(0, 0, 0)):
        a, b, bend = Vector(a), Vector(b), Vector(bend)
        pts = [a.lerp(b, t / 8) + bend * math.sin(t / 8 * math.pi) for t in range(9)]
        self.on(tube("spike", pts, r, mat, taper=[1.05 - t / 8 for t in range(9)]), bone)

    # ---- motion
    def turn(self, bone, x=0.0, y=0.0, z=0.0):
        """Rotates a bone by degrees about the body axes: x pitches (positive: nose down, foot back), y rolls, z yaws."""
        if bone not in self.rest:
            return
        if bone == "Tail1":
            x += self.lift
        q = Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(x))
        r = self.rest[bone]
        self.arm.pose.bones[bone].rotation_quaternion = r.inverted() @ q @ r

    def legs(self, kind):
        base = self.map[kind]
        return [[b.replace("*", s) if "*" in b else f"{b}_{s}" for b in base] for s in "LR"]

    def ground(self, keep=1.0):
        bpy.context.view_layer.update()
        b = self.arm.pose.bones
        low = min(b[leg[-1]].tail.z for k in ("front", "back") for leg in self.legs(k))
        self.arm.location.z = self.arm.location.z * (1 - keep) + (self.foot - low) * keep

    def pose(self, anim, t):
        m, turn = self.map, self.turn
        for p in self.arm.pose.bones:
            p.rotation_quaternion = (1, 0, 0, 0)
        self.arm.location = (0, 0, 0)
        self.arm.rotation_euler = (0, 0, 0)
        if not hasattr(self, "foot"):
            self.foot = 0
            bpy.context.view_layer.update()
            self.foot = min(self.arm.pose.bones[leg[-1]].tail.z for k in ("front", "back") for leg in self.legs(k))
        w = t * 2 * math.pi
        (fl, fr), (bl, br) = self.legs("front"), self.legs("back")
        tail = [b for b in m["tail"] if b in self.rest]
        head, jaw, neck, spine = m["head"], m["jaw"], m["neck"], m["spine"]
        g = self.gait
        if anim == "idle":
            s = math.sin(w)
            turn(spine[1], x=.8 * s)
            for b in neck:
                turn(b, x=g["neck"] + 1.6 * s)
            turn(head, x=-g["neck"] * .6 - 2 * math.sin(w - .6), z=5 * math.sin(w))
            turn(jaw, x=4 + 3 * math.sin(2 * w))
            for i, b in enumerate(tail):
                turn(b, z=7 * math.sin(w - i * .7), x=-g["tail"] / 2)
        elif anim == "walk":
            A = g["stride"]
            for leg, ph in ((fl, 0), (fr, g["lead"]), (bl, g["rear"]), (br, g["rear"] + g["lead"])):
                front = leg in (fl, fr)
                q = w - ph * 2 * math.pi
                lift = max(0, -math.cos(q)) ** 1.2
                turn(leg[0], x=A * math.sin(q) - (3 if front else 2))
                turn(leg[1], x=(1.25 if front else .95) * A * lift - (0 if front else .25 * A * math.sin(q)))
                turn(leg[2], x=(1.1 * A * lift if front else -1.0 * A * lift + .2 * A * math.sin(q)))
                if len(leg) > 3:
                    turn(leg[3], x=.9 * A * lift)
            s = math.sin(w + .6)
            turn(spine[0], x=-g["flex"] * s)
            turn(spine[1], x=g["flex"] * 1.6 * s)
            turn(spine[2], x=g["flex"] * .5 * s)
            for b in neck:
                turn(b, x=g["neck"] - g["flex"] * .8 * s)
            turn(head, x=-g["neck"] + g["flex"] * .6 * s)
            turn(jaw, x=9)
            for i, b in enumerate(tail):
                turn(b, x=-g["tail"] - 5 * math.sin(w - i * .5), z=3 * math.sin(w - i * .6))
        elif anim == "attack":                  # gather, spring at the target, bite, settle
            load = math.sin(min(1, t / .3) * math.pi / 2) * (1 - smooth(.3, .45, t))
            hit = smooth(.3, .5, t) * (1 - smooth(.62, 1, t))
            for leg in (fl, fr):
                r = 1 if leg is fr else .75
                turn(leg[0], x=(22 * load - 62 * hit * r) * g["rear_up"])
                turn(leg[1], x=(-30 * load + 34 * hit) * g["rear_up"])
                turn(leg[2], x=18 * load - 22 * hit)
            for leg in (bl, br):
                turn(leg[0], x=-20 * load + 26 * hit)
                turn(leg[1], x=30 * load - 12 * hit)
                turn(leg[2], x=-26 * load + 6 * hit)
            turn(spine[0], x=8 * load - 17 * hit * g["rear_up"])
            turn(spine[1], x=3 * load - 8 * hit * g["rear_up"])
            for b in neck:
                turn(b, x=g["neck"] - 7 * load + 7 * hit * g["rear_up"])
            turn(head, x=-6 * load + 12 * hit)
            turn(jaw, x=4 + 34 * max(load, 0) * smooth(.12, .3, t) + 30 * smooth(.3, .4, t) * (1 - smooth(.5, .58, t)))
            for i, b in enumerate(tail):
                turn(b, x=-g["tail"] - 9 * hit + 5 * load)
            self.arm.location.y = .16 * load - .42 * hit
        elif anim == "death":                   # knees give way, then the body rolls onto its side
            k, r = smooth(0, .45, t), smooth(.2, .85, t)
            for leg in (fl, fr, bl, br):
                front = leg in (fl, fr)
                low = leg in (fr, br)
                turn(leg[0], x=(-26 if front else 14) * k * (1.2 if low else .7), y=(-12 if low else 10) * r)
                turn(leg[1], x=(46 if front else 22) * k)
                turn(leg[2], x=(30 if front else -34) * k)
            for b in neck:
                turn(b, x=g["neck"] * (1 - k) + 7 * k, z=-4 * r)
            turn(head, x=-8 * k)
            turn(jaw, x=4 + 16 * r)
            for i, b in enumerate(tail):
                turn(b, x=4 * k, z=-6 * r)
            self.arm.rotation_euler.y = math.radians(86) * r
            half = self.size[0] * .42
            self.ground()
            stand = self.arm.location.z
            self.arm.location.z = stand * (1 - r) + half * math.sin(r * math.pi / 2) + self.size[2] * .0
            self.arm.location.x = -self.size[2] * .5 * r
            return
        self.ground(g.get("hug", .8) if anim == "walk" else 1)


def coat_noise(co, s, seed=0.0):
    return noise.fractal(co * s + Vector((seed, seed * 2, 0)), 1, 2, 4)


def parent_tail(arm, root):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    arm.data.edit_bones["Tail1"].parent = arm.data.edit_bones[root]
    bpy.ops.object.mode_set(mode="OBJECT")


def scaled(b, k):
    """Bakes the working size into the data, so fur lengths are in metres."""
    m = Matrix.Scale(k, 4)
    b.body.data.transform(m)
    b.arm.data.transform(m)
    b.size = [s * k for s in b.size]


def fangs(b, y, z, x, length):
    bone = material("fang", "e6dcc0", 0, .3, .1, 30, .15)
    for s in (1, -1):
        b.spike((s * x, y, z + .02), (s * x * 1.05, y - .015, z - length), .012, bone, "Head", (0, -.01, 0))


def wolf():
    b = Beast("wolf/wolf.blend", "Wolf", islands=5)
    parent_tail(b.arm, "Bone")
    scaled(b, .36)
    b.relax(.22, .5, .7)
    b.map, b.gait = WOLF_RIG, dict(neck=2, tail=9, stride=34, lead=.12, rear=.45, flex=5, rear_up=1, hug=.7)
    b.bind()
    dark, grey, pale, black = lin("23252b")[:3], lin("5d6068")[:3], lin("b9b4a8")[:3], lin("0e0e11")[:3]

    def coat(p, n, co):
        k = coat_noise(co, 6) * .16
        c = mix(pale, grey, max(smooth(.42, .66, p[2] + k + .1 * n.z), .75 * smooth(.42, .3, p[2])))
        c = mix(c, dark, smooth(.72, .92, p[2] + k + .12 * n.z))
        if p[1] < .2:                           # dark mask, pale cheeks
            c = mix(c, dark, smooth(.0, .5, n.z) * .8)
        return mix(c, black, .8 * smooth(.045, .02, p[1]))
    b.paint(coat)
    b.skin()
    b.fur(lambda p, n: .012 if p[1] < .13 or p[2] < .12 else .022 if p[2] < .35 else .03 + .05 * smooth(.16, .3, p[1]) * smooth(.62, .3, p[1]) + .02 * smooth(.45, .8, p[2]) + .06 * smooth(.86, .93, p[1]), 20000)
    b.eyes(-.8, 1.19, .017, "ffc21c", "Head")
    fangs(b, -.92, .97, .045, .06)
    return b


def tiger():
    b = Beast("tiger/tiger.blend", "Tiger", islands=5)
    parent_tail(b.arm, "Bone")
    scaled(b, .37)
    b.relax(.2, .5, .72)
    b.map, b.gait = WOLF_RIG, dict(neck=1, tail=-3, stride=32, lead=.14, rear=.45, flex=5.5, rear_up=1.1, hug=.7)
    b.bind()
    fire, deep, white, black = lin("c8661a")[:3], lin("8c3a0c")[:3], lin("d9d0bd")[:3], lin("0b0908")[:3]

    def coat(p, n, co):
        k = coat_noise(co, 4)
        c = mix(white, fire, smooth(.36, .56, p[2] + .06 * k + .16 * abs(n.x)))
        c = mix(c, deep, smooth(.8, 1, p[2] + .1 * k))
        if p[1] < .16:
            c = mix(c, white, smooth(.25, -.35, n.z) * .9)
        leg = smooth(.42, .3, p[2])
        body = math.sin(p[1] * 66 + 2.6 * coat_noise(co, 2.3, 4) + 2.2 * p[2])
        ring = math.sin(p[2] * 62 + 1.5 * coat_noise(co, 5, 2))
        s = body * (1 - leg) + ring * leg
        cut = .28 + .5 * smooth(.6, .3, p[2]) * (1 - leg) + (.25 if p[1] < .16 else 0)
        c = mix(c, black, smooth(cut, cut + .22, s + .25 * k))
        return mix(c, black, .75 * smooth(.03, .012, p[1]))
    b.paint(coat)
    b.skin()
    b.fur(lambda p, n: .008 if p[1] < .1 or p[2] < .22 else .016 + .022 * smooth(.1, .17, p[1]) * smooth(.3, .2, p[1]) + .012 * smooth(.4, .3, p[2]), 26000, size=.009)
    b.eyes(-1.13, 1.0, .02, "ff9a10", "Head")
    fangs(b, -1.2, .79, .055, .11)
    return b


def tail_part(b):
    """The vertices that follow the tail, and the point it grows from."""
    names = {g.index for g in b.body.vertex_groups if g.name.startswith("Tail")}
    own = {v.index for v in b.body.data.vertices if sum(g.weight for g in v.groups if g.group in names) > .5}
    return own, b.arm.data.bones["Tail1"].head_local.copy()


def fox():
    """A moon fox: silver white, long ears, three heavy tails whose tips burn blue."""
    b = Beast("wolf/wolf.blend", "Wolf", islands=5)
    parent_tail(b.arm, "Bone")
    scaled(b, .36)
    b.relax(.22, .5, .7)
    me = b.body.data
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    own, root = tail_part(b)
    bones = [b.arm.data.bones[f"Tail{i}"] for i in range(1, 8) if f"Tail{i}" in b.arm.data.bones]
    axis = [(x.head_local.copy(), x.tail_local.copy()) for x in bones]
    base = max((v.co.z for v in me.vertices if (v.co.y - lo[1]) / b.size[1] < .2 and abs(v.co.x) < .02), default=1.25)
    for v in me.vertices:
        q = (v.co.y - lo[1]) / b.size[1]
        if v.index in own:                      # a fuller brush, thickest past its middle
            near = min(((h + (t - h) * max(0, min(1, (v.co - h).dot(t - h) / (t - h).length_squared))) for h, t in axis), key=lambda c: (c - v.co).length)
            far = min(1, (near - root).length / (axis[-1][1] - root).length)
            v.co = near + (v.co - near) * (1.1 + 1.0 * math.sin(math.pi * min(1, far * .8 + .1)))
            continue
        v.co.x *= .84                           # a slender body and a narrow face
        if q < .15:
            v.co.x *= 1 - .34 * smooth(.13, .03, q)
        if q < .27 and v.co.z > base:           # ears
            v.co.z = base + (v.co.z - base) * 1.75
            v.co.x *= 1.12
    count = len(me.vertices)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    faces = [f for f in bm.faces if all(v.index in own for v in f.verts)]
    for turn in (-40, 40):                      # two more tails, moved by the same bones
        more = bmesh.ops.duplicate(bm, geom=faces)["geom"]
        vs = [g for g in more if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.rotate(bm, verts=vs, cent=root, matrix=Matrix.Rotation(math.radians(turn), 3, "Y"))
    bm.to_mesh(me)
    bm.free()
    b.size = [max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices) for i in range(3)]
    own |= set(range(count, len(me.vertices)))
    b.lift = 74
    me.update()
    bpy.context.view_layer.update()             # the eyes are placed by looking at this new shape
    ends = [axis[-1][1]]
    b.map, b.gait = WOLF_RIG, dict(neck=2, tail=-8, stride=33, lead=.12, rear=.45, flex=6, rear_up=1, hug=.7)
    b.bind()
    snow, silver, blue, night = lin("e9ecf2")[:3], lin("9fb0c8")[:3], lin("2f7fe0")[:3], lin("223454")[:3]
    reach = (ends[0] - root).length

    def coat(p, n, co):
        k = coat_noise(co, 6) * .14
        c = mix(snow, silver, .75 * smooth(.70, .95, p[2] + k + .10 * n.z) if p[1] > .2 else .35 * smooth(.2, .8, n.z))
        if b.now in own:
            return mix(snow, blue, smooth(.45, .85, (co - root).length / reach + k * .5))
        c = mix(c, night, .85 * smooth(.20, .07, p[2]))          # dark socks
        if p[1] < .27 and co.z > base:
            c = mix(c, blue, .8 * smooth(.02, .14, co.z - base))
        return mix(c, night, smooth(.035, .015, p[1]))
    b.paint(coat)
    b.skin()

    def length(p, n):
        if p[1] < .13:
            return .010
        if b.now in own:
            return .055
        if p[2] < .2:
            return .010
        return .024 + .06 * smooth(.16, .28, p[1]) * smooth(.52, .32, p[1])
    b.fur(length, 30000, size=.011)
    b.eyes(-.8, 1.19, .019, "38b4ff", "Head", 2.2)
    return b


def panther():
    """A shadow panther: ink black with a cold sheen and ember eyes."""
    b = Beast("tiger/tiger.blend", "Tiger", islands=5)
    parent_tail(b.arm, "Bone")
    scaled(b, .37)
    b.relax(.16, .56, .66, 900)
    for v in b.body.data.vertices:
        v.co.x *= .90
    b.size[0] *= .90
    b.body.data.update()
    bpy.context.view_layer.update()
    b.map, b.gait = WOLF_RIG, dict(neck=1, tail=-3, stride=34, lead=.14, rear=.45, flex=6.5, rear_up=1.1, hug=.7)
    b.bind()
    ink, steel = lin("13131a")[:3], lin("343a52")[:3]

    def coat(p, n, co):
        k = coat_noise(co, 4)
        c = mix(ink, steel, .75 * smooth(.62, .98, p[2] + .1 * k + .12 * n.z))
        return mix(c, lin("060608")[:3], .8 * smooth(.03, .012, p[1]))
    b.paint(coat)
    b.skin(.6)
    b.fur(lambda p, n: .006 if p[1] < .1 or p[2] < .22 else .013 + .012 * smooth(.1, .17, p[1]) * smooth(.3, .2, p[1]), 34000, size=.009)
    b.eyes(-1.13, 1.0, .021, "ff5a14", "Head", 2.6)
    fangs(b, -1.2, .79, .055, .11)
    return b


def bear():
    b = Beast("bear/Bear.blend", "Plane", turn=math.pi, level=2)
    k = 1.42 / b.size[2]
    b.body.data.transform(Matrix.Scale(k, 4))
    b.size = [s * k for s in b.size]
    L, H, W = b.size[1], b.size[2], b.size[0]
    y = lambda q: (q - .5) * L                  # 0 nose, 1 rump
    J = {"Bone": (None, (0, y(.86), .66 * H), (0, y(.66), .7 * H)), "Bone.005": ("Bone", (0, y(.66), .7 * H), (0, y(.46), .74 * H)),
         "Bone.001": ("Bone.005", (0, y(.46), .74 * H), (0, y(.32), .74 * H)), "Neck1": ("Bone.001", (0, y(.32), .72 * H), (0, y(.24), .68 * H)),
         "Neck2": ("Neck1", (0, y(.24), .68 * H), (0, y(.17), .64 * H)), "Head": ("Neck2", (0, y(.17), .64 * H), (0, y(0), .5 * H)),
         "Tail1": ("Bone", (0, y(.93), .6 * H), (0, y(1), .5 * H))}
    for s, x in (("L", .3 * W), ("R", -.3 * W)):
        J |= {f"FrontLeg1_{s}": ("Bone.001", (x, y(.33), .62 * H), (x, y(.35), .38 * H)), f"FrontLeg2_{s}": (f"FrontLeg1_{s}", (x, y(.35), .38 * H), (x, y(.34), .13 * H)),
              f"FrontLeg3_{s}": (f"FrontLeg2_{s}", (x, y(.34), .13 * H), (x, y(.25), .03 * H)),
              f"BackLeg1_{s}": ("Bone", (x, y(.8), .55 * H), (x, y(.77), .33 * H)), f"BackLeg2_{s}": (f"BackLeg1_{s}", (x, y(.77), .33 * H), (x, y(.83), .12 * H)),
              f"BackLeg3_{s}": (f"BackLeg2_{s}", (x, y(.83), .12 * H), (x, y(.72), .03 * H))}
    a = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
    bpy.context.scene.collection.objects.link(a)
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, h, t) in J.items():
        e = a.data.edit_bones.new(n)
        e.head, e.tail = h, t
        e.parent = a.data.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode="OBJECT")
    b.arm = a
    b.map = dict(WOLF_RIG, neck=["Neck1", "Neck2"], front=["FrontLeg1", "FrontLeg2", "FrontLeg3"], back=["BackLeg1", "BackLeg2", "BackLeg3"], tail=["Tail1"])
    b.gait = dict(neck=1, tail=0, stride=26, lead=.2, rear=.5, flex=3.5, rear_up=1.1, hug=.85)
    seg = {n: (Vector(h), Vector(t)) for n, (_, h, t) in J.items()}
    groups = {n: b.body.vertex_groups.new(name=n) for n in J}
    leg_z = .5 * H
    for v in b.body.data.vertices:
        w = {}
        for n, (h, t) in seg.items():
            if n[-2:] in ("_L", "_R"):
                if (v.co.x > 0) != (n[-1] == "L"):
                    continue
                if abs(v.co.x) < .1 * W:
                    continue
            if "FrontLeg" in n and v.co.y < y(.2):   # the head never follows a paw
                continue
            d = t - h
            q = max(0, min(1, (v.co - h).dot(d) / d.length_squared))
            r = (v.co - h - d * q).length
            if "Leg" in n:                      # legs own what hangs below the trunk
                r = r * (.55 if v.co.z < leg_z else 1.15) + (0 if v.co.z < .62 * H else (v.co.z - .62 * H) * 2)
            else:
                r = r * (.6 if v.co.z > leg_z else 1.6)
            w[n] = 1 / (r + .02) ** 5
        top = sorted(w.items(), key=lambda q: -q[1])[:4]
        tot = sum(q for _, q in top)
        for n, q in top:
            groups[n].add([v.index], q / tot, "REPLACE")
    b.bind()
    coal, ash, rust = lin("2a1c16")[:3], lin("5a3a28")[:3], lin("8a6240")[:3]

    def coat(p, n, co):
        q = coat_noise(co, 5) * .3
        c = mix(coal, ash, smooth(.55, .95, p[2] + q))
        return mix(c, rust, smooth(.1, .03, p[1]) * .8)
    b.paint(coat)
    b.skin()
    b.fur(lambda p, n: .012 if p[1] < .07 or p[2] < .07 else .035 if p[1] < .17 else .075 + .03 * smooth(.2, .35, p[1]) * smooth(.5, .35, p[1]), 24000, rough=.05, size=.014)
    b.eyes(-1.0, .8, .03, "ff3a10", "Head", 2)
    bone = material("bone", "b9ab8a", 0, .5, .5, 25, .4)
    for i in range(7):                          # bony crest: this one is no ordinary bear
        q = .24 + i * .085
        ok, at, n, _ = b.body.ray_cast(Vector((0, y(q), 9)), Vector((0, 0, -1)))
        if ok:
            k = .16 + .16 * math.sin((i + 1) / 8 * math.pi)
            for s in (1, -1):
                b.spike(at + Vector((s * .07, 0, -.05)), at + Vector((s * (.1 + k * .35), .1 + k * .3, k)), .036, bone, "Neck1" if q < .33 else "Bone.001" if q < .47 else "Bone.005" if q < .67 else "Bone", (0, -.03, .03))
    return b


class Scorpion(Beast):
    keeps_actions = True
    CLIPS = {"idle": "Idle", "walk": "Run", "attack": "Attack.000", "death": "Idle"}

    def pose(self, anim, t):
        a = self.arm
        act = bpy.data.actions[self.CLIPS[anim]]
        a.animation_data_create()
        a.animation_data.action = act
        if getattr(act, "slots", None):
            a.animation_data.action_slot = act.slots[0]
        lo, hi = act.frame_range
        f = lo + (hi - lo) * (t if anim != "death" else 0)
        bpy.context.scene.frame_set(int(f), subframe=f - int(f))
        a.rotation_euler, a.location = (0, 0, 0), (0, 0, 0)
        if anim == "death":
            r = smooth(0, .7, t)
            a.rotation_euler.y = math.radians(168) * r
            a.location.z = self.size[2] * (.62 * math.sin(min(1, r) * math.pi / 2) + .3 * math.sin(r * math.pi))
        elif anim == "attack":
            a.location.y = -.25 * math.sin(t * math.pi)


def scorpion():
    b = Scorpion("alien-bug/bug.blend", "AlienBug", level=1)
    k = 2.5
    b.arm.scale = (k, k, k)
    b.arm.parent = b.rig
    b.body.parent = b.arm
    b.body.modifiers.new("Armature", "ARMATURE").object = b.arm
    b.size = [s * k for s in b.size]
    b.rest = {}
    glow = material("eye", "ff2a10", 0, .2, 0, 1, .05, emit=1.6)
    b.body.data.materials.append(glow)
    bm = bmesh.new()
    bm.from_mesh(b.body.data)
    left = set(bm.verts)
    while left:                                 # the two eyeballs are loose spheres
        todo, isle = [left.pop()], []
        while todo:
            v = todo.pop()
            isle.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.remove(o)
                    todo.append(o)
        dim = [max(v.co[i] for v in isle) - min(v.co[i] for v in isle) for i in range(3)]
        if max(dim) < .09 and max(dim) < 1.5 * min(dim):
            c = sum((v.co for v in isle), Vector()) / len(isle)
            for v in isle:
                v.co = c + (v.co - c) * .72 + Vector((0, .012, 0))
                for f in v.link_faces:
                    f.material_index = 1
    bm.to_mesh(b.body.data)
    bm.free()
    m = b.body.data.materials[0]
    n, l = m.node_tree.nodes, m.node_tree.links
    img = {i.name: i for i in bpy.data.images}
    n.clear()
    out, p = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeBsdfPrincipled")
    tex, norm, nm = n.new("ShaderNodeTexImage"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
    tex.image, norm.image = img["bug-d"], img.get("bug-n.png") or img["bug-norm"]
    norm.image.colorspace_settings.name = "Non-Color"
    hue = n.new("ShaderNodeHueSaturation")
    hue.inputs["Saturation"].default_value, hue.inputs["Value"].default_value = 1.2, .42
    hue.inputs["Hue"].default_value = .455
    l.new(tex.outputs["Color"], hue.inputs["Color"])
    l.new(hue.outputs["Color"], p.inputs["Base Color"])
    l.new(norm.outputs["Color"], nm.inputs["Color"])
    l.new(nm.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = .26
    p.inputs["Metallic"].default_value = .35
    p.inputs["Coat Weight"].default_value = .5
    l.new(p.outputs[0], out.inputs[0])
    return b


BEASTS = {"moon_fox": fox, "shadow_panther": panther, "grey_wolf": wolf, "sand_scorpion": scorpion, "ember_tiger": tiger, "dusk_bear": bear}
