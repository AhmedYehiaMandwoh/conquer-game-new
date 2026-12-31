"""Transfers CC0 motion clips (Quaternius Universal Animation Library) onto MakeHuman rigs."""
import glob
import math
import re

import bpy
from mathutils import Matrix, Quaternion, Vector

FILES = {1: "/assets/anim/universal_animation_librarystandard/**/AnimationLibrary_Godot_Standard.glb",
         2: "/assets/anim/universal_animation_library_2standard/**/UAL2_Standard.glb"}
FINGERS = [f"{f}_0{i}" for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)]
CORE = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"]
SIDE = ["clavicle", "upperarm", "lowerarm", "hand", *FINGERS, "thigh", "calf", "foot", "ball"]
BONES = CORE + [f"{b}_{s}" for s in "lr" for b in SIDE]
# bones whose rest direction is matched through the joint that follows them
NEXT = {"clavicle": "upperarm", "upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}
for f_ in ("thumb", "index", "middle", "ring", "pinky"):
    NEXT[f_ + "_01"], NEXT[f_ + "_02"] = f_ + "_02", f_ + "_03"
DEF = {"pelvis": "DEF-hips", "spine_01": "DEF-spine.001", "spine_02": "DEF-spine.002", "spine_03": "DEF-spine.003", "neck_01": "DEF-neck", "head": "DEF-head"}
for s_ in "lr":
    for a_, b_ in {"clavicle": "shoulder", "upperarm": "upper_arm", "lowerarm": "forearm", "hand": "hand", "thigh": "thigh", "calf": "shin", "foot": "foot", "ball": "toe"}.items():
        DEF[f"{a_}_{s_}"] = f"DEF-{b_}.{s_.upper()}"
    for f_ in ("thumb", "index", "middle", "ring", "pinky"):
        for i_ in (1, 2, 3):
            DEF[f"{f_}_0{i_}_{s_}"] = f"DEF-{'' if f_ == 'thumb' else 'f_'}{f_}.0{i_}.{s_.upper()}"


# seen from above, clips look hunched: open the chest and raise the chin (degrees)
LIFT = {"spine_02": -4, "spine_03": -6, "neck_01": -8, "head": -14}


def frame_of(a, b, c):
    """Rotation whose Y runs a->b and whose X leans toward c."""
    y = (b - a).normalized()
    z = c.cross(y).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()


class Library:
    def __init__(self, target):
        self.rig = target
        self.src = {}
        t = target.data.bones
        self.rest_hip = t["pelvis"].head_local.z
        self.rest = {b: t[b].matrix_local.to_quaternion() for b in BONES}
        self.head = {b: t[b].head_local.copy() for b in BONES}
        self.parent = {b: t[b].parent.name if t[b].parent and t[b].parent.name in self.rest else None for b in BONES}

    def load(self, n):
        if n in self.src:
            return self.src[n]
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=glob.glob(FILES[n], recursive=True)[0])
        new = [o for o in bpy.data.objects if o not in before]
        rig = next(o for o in new if o.type == "ARMATURE")
        for o in new:
            o.hide_render = True
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)
        names = {b: (DEF[b] if n == 1 else {"head": "Head"}.get(b, b)) for b in BONES}
        w = rig.matrix_world
        rest = {b: (w @ rig.data.bones[names[b]].matrix_local).to_quaternion() for b in BONES}
        head = {b: w @ rig.data.bones[names[b]].head_local for b in BONES}
        align = {}
        for b in BONES:
            base, s = (b[:-2], b[-2:]) if b[-2:] in ("_l", "_r") else (b, "")
            if base in NEXT:
                c = NEXT[base] + s
                align[b] = (self.head[c] - self.head[b]).rotation_difference(head[c] - head[b])
            elif base == "hand":
                k = lambda h: frame_of(h[b], h["middle_01" + s], h["index_01" + s] - h["pinky_01" + s])
                align[b] = k(head) @ k(self.head).inverted()
            elif base.endswith("_03") and base in FINGERS:
                align[b] = align[base[:-1] + "2" + s]
            else:
                align[b] = Quaternion()
        clips = {re.sub(r"\.\d{3}$", "", a.name.split("|")[-1]): a for a in bpy.data.actions if a not in acts}
        self.src[n] = dict(rig=rig, names=names, rest=rest, head=head, align=align, clips=clips, scale=self.head["pelvis"].z / head["pelvis"].z)
        return self.src[n]

    def foot(self):
        """Height of the lowest foot joint in the current pose."""
        bpy.context.view_layer.update()
        b = self.rig.pose.bones
        return min(min(b[n].head.z, b[n].tail.z) for n in ("foot_l", "foot_r", "ball_l", "ball_r"))

    def pose(self, lib, clip, t, upright=True, reach=1.0):
        """Poses the target rig in place at t in 0..1. reach < 1 shortens strides and stands taller."""
        s = self.load(lib)
        rig, act = s["rig"], s["clips"][clip]
        rig.animation_data.action = act
        if getattr(act, "slots", None):
            rig.animation_data.action_slot = act.slots[0]
        a, b = act.frame_range
        f = a + (b - a) * t
        bpy.context.scene.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
        w = rig.matrix_world
        done = {}
        for b in BONES:
            m = w @ rig.pose.bones[s["names"][b]].matrix
            want = (m.to_quaternion() @ s["rest"][b].inverted()) @ s["align"][b] @ self.rest[b]
            if b in LIFT and upright:
                side = done["pelvis"] @ self.rest["pelvis"].inverted() @ Vector((1, 0, 0))
                want = Quaternion(side, math.radians(LIFT[b])) @ want
            p = self.parent[b]
            carried = done[p] @ self.rest[p].inverted() @ self.rest[b] if p else self.rest[b]
            pb = self.rig.pose.bones[b]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = carried.inverted() @ want
            done[b] = want
            if b == "pelvis":
                pb.location = self.rest[b].inverted() @ ((m.translation - s["head"][b]) * s["scale"])
        if reach < 1:
            low, pb = self.foot(), self.rig.pose.bones
            for b in ("thigh_l", "thigh_r", "calf_l", "calf_r", "pelvis", "spine_01"):
                pb[b].rotation_quaternion = Quaternion().slerp(pb[b].rotation_quaternion, reach)
            up = self.rest["pelvis"].inverted() @ Vector((0, 0, low - self.foot()))
            pb["pelvis"].location += up
            bpy.context.view_layer.update()        # and bounce less
            pb["pelvis"].location += self.rest["pelvis"].inverted() @ Vector((0, 0, (self.rest_hip - pb["pelvis"].head.z) * .4))


def carry(rig, forward=.24, side=.42, height=.06, lean=(.1, .06), weight=1.0, hand="r", bow=(.6, .55, -.6)):
    """Holds a pole (or bow) upright in one hand: the arm follows by two-bone IK. Character faces -Y.
    weight blends from the clip (0) to the carried pose (1); bow is where the elbow points: out, back, up."""
    view = bpy.context.view_layer
    b, rest = rig.pose.bones, rig.data.bones
    view.update()
    sgn = 1 if rest[f"hand_{hand}"].head_local.x > 0 else -1
    hip = b["pelvis"].head
    shoulder = b[f"upperarm_{hand}"].head.copy()
    goal = Vector((hip.x + sgn * side, hip.y - forward, hip.z + height))
    clip = {n: b[n].rotation_quaternion.copy() for n in (f"upperarm_{hand}", f"lowerarm_{hand}", f"hand_{hand}")}
    l1 = (rest[f"lowerarm_{hand}"].head_local - rest[f"upperarm_{hand}"].head_local).length
    l2 = (rest[f"hand_{hand}"].head_local - rest[f"lowerarm_{hand}"].head_local).length
    d = goal - shoulder
    L = min(d.length, (l1 + l2) * .995)
    d.normalize()
    pole = Vector((sgn * bow[0], bow[1], bow[2]))
    pole = (pole - d * pole.dot(d)).normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    elbow = shoulder + d * x + pole * math.sqrt(max(0, l1 * l1 - x * x))
    wrist = shoulder + d * L

    def point(name, child, to):
        view.update()
        pb = b[name]
        turn = (b[child].head - pb.head).rotation_difference(to - pb.head)
        pb.matrix = Matrix.LocRotScale(pb.head.copy(), turn @ pb.matrix.to_quaternion(), None)
    point(f"upperarm_{hand}", f"lowerarm_{hand}", elbow)
    point(f"lowerarm_{hand}", f"hand_{hand}", wrist)
    view.update()
    r = {n: rest[n].head_local for n in (f"hand_{hand}", f"middle_01_{hand}", f"index_01_{hand}", f"pinky_01_{hand}")}
    up0, palm0 = (r[f"index_01_{hand}"] - r[f"pinky_01_{hand}"]).normalized(), (r[f"middle_01_{hand}"] - r[f"hand_{hand}"]).normalized()
    up1 = Vector((sgn * lean[1], -lean[0], 1)).normalized()
    palm1 = (wrist - elbow).normalized()
    m0, m1 = frame_of(Vector(), up0, palm0), frame_of(Vector(), up1, palm1)
    fist = b[f"hand_{hand}"]
    fist.matrix = Matrix.LocRotScale(fist.head.copy(), m1 @ m0.inverted() @ rest[f"hand_{hand}"].matrix_local.to_quaternion(), None)
    view.update()
    for n, q in clip.items():
        b[n].rotation_quaternion = q.slerp(b[n].rotation_quaternion, weight)


def flow(cape, t, amount):
    """Cyclic cape movement; t in turns."""
    if cape is None:
        return
    for i, k in enumerate(("flowA", "flowB", "flowC")):
        cape.data.shape_keys.key_blocks[k].value = amount * (1 + math.cos((t - i / 3) * 2 * math.pi)) / 3


def duration(lib, clip):
    a, b = lib["clips"][clip].frame_range
    return (b - a) / bpy.context.scene.render.fps
