"""Renders sprite frames. blender -b --python render.py -- CHARACTER OUT_DIR [dirs] [anims|combo]
combo renders only the three attacks, into CHARACTER_combo; pack.py joins both parts.
combo:attack3 repeats one of them in a still larger frame, into CHARACTER_combo_wide, where pack.py said "clipped".
step renders the walk and a gait halfway to the run, into CHARACTER_step, all starting on the same foot.
roots renders nothing: it writes how far the body travels during the attacks, for pack.py to rein in."""
import json
import math
import os
import sys

sys.path.insert(0, "/work/tools/characters")
import bpy  # noqa: E402
import beast  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
from stage import ELEV, stage  # noqa: E402

PX = 112
# name: library, clip, frames, looped, portion of the clip, cape flow, seconds (None: as recorded)
IDLE, RUN = (1, "Idle_Loop", 16, True, (0, 1), .16, None), (1, "Jog_Fwd_Loop", 16, True, (0, 1), .8, None)
HIT, DEATH = (1, "Hit_Chest", 4, False, (0, .7), .3, None), (1, "Death01", 10, False, (0, 1), .1, 1.6)
SETS = {
    "blade": {"idle": IDLE, "walk": RUN, "attack": (2, "Sword_Regular_A", 10, False, (0, 1), .4, .5), "hit": HIT, "death": DEATH},
    "pole": {"idle": IDLE, "walk": RUN, "attack": (2, "Sword_Regular_A", 12, False, (0, 1), .4, .62), "hit": HIT, "death": DEATH},
    "staff": {"idle": IDLE, "walk": RUN, "attack": (1, "Idle_Loop", 12, False, (0, .2), .5, .7), "hit": HIT, "death": DEATH},
    "bow": {"idle": IDLE, "walk": RUN, "attack": (1, "Idle_Loop", 12, False, (0, .2), .3, .75), "hit": HIT, "death": DEATH},
    "twin": {"idle": IDLE, "walk": RUN, "attack": (2, "Sword_Regular_A", 10, False, (0, 1), .4, .42), "hit": HIT, "death": DEATH},
    # frames, looped, seconds; beasts pose themselves
    "beast": {"idle": (10, True, 2.6), "walk": (12, True, .62), "attack": (10, False, .7), "death": (10, False, 1.3)},
}
SETS["dummy"] = {"idle": (1, True, 1), "hit": (7, False, .45), "death": (8, False, .7)}
SETS["town"] = {"idle": (*IDLE[:2], 12, *IDLE[3:]), "walk": (1, "Walk_Loop", 14, True, (0, 1), .3, None)}
# The Monkey King poses himself on top of these clips, see monkey(). Two animations are his alone:
# "slam_windup": the staff is planted, he climbs it and looks out from its top, as long as the warning lasts.
# "slam": he comes down with it; "hit" is the part that has passed when the staff meets the ground.
# "look": a hand over the brow while he scans the distance; for a client that plays it when he has stood for a while.
SETS["pillar"] = {"idle": (1, "Sword_Idle", 14, True, (0, 1), .2, 2.4), "walk": RUN,
                  "attack": (2, "Sword_Regular_A", 12, False, (0, 1), .4, .62),
                  "slam_windup": (1, "Sword_Idle", 12, False, (0, 1), .5, 1.2),
                  "slam": (1, "Sword_Idle", 9, False, (0, 1), .8, .45),
                  "look": (1, "Sword_Idle", 12, False, (0, 1), .2, 2.2),
                  "sweep": (1, "Sword_Idle", 14, False, (0, .1), .8, .6),
                  "hit": HIT, "death": DEATH}
LANDS = {"slam": .75, "sweep": .5}     # like the hit of the combo, for blows outside it
# Three attacks that flow into each other: a wide cut, a full spin, a leaping blow.
# library, clip, frames, portion, cape flow, full turn during (start, end), hop in metres, moment of impact
COMBO = {
    "pole": ((2, "Sword_Regular_A", 18, (0, 1), .4, None, 0, .55), (2, "Sword_Regular_B", 20, (0, 1), .5, (.05, .8), 0, .5), (2, "Sword_Regular_C", 22, (0, .74), .5, None, 0, .6)),
    "twin": ((2, "Sword_Regular_A", 14, (0, 1), .4, None, 0, .55), (2, "Sword_Regular_B", 16, (0, 1), .5, (.05, .8), 0, .5), (2, "Sword_Regular_C", 18, (0, .74), .5, None, 0, .6)),
    "staff": ((1, "Idle_Loop", 14, (0, .2), .5, None, 0, .45), (1, "Idle_Loop", 16, (0, .2), .6, (0, .42), 0, .45), (2, "Sword_Regular_C", 18, (0, .74), .5, None, 0, .6)),
    "bow": ((1, "Idle_Loop", 14, (0, .2), .3, None, 0, .46), (1, "Idle_Loop", 16, (0, .2), .5, (0, .4), 0, .46), (1, "Jump_Loop", 16, (0, .6), .6, None, .55, .46)),
}
COMBO["blade"] = COMBO["pole"]
COMBO["pillar"] = ((2, "Sword_Regular_A", 14, (0, 1), .4, None, 0, .5), (2, "Sword_Regular_B", 16, (0, 1), .6, (.05, .8), .12, .5),
                   (2, "Sword_Regular_C", 18, (0, .74), .6, None, .45, .6))
WIDE = 100
MARGIN = 110  # the leaps reach further than the frame of the other movements
JUMP = (1, "Jump_Loop", 12, False, (0, 1), .7, .9)      # the client spreads it over the time in the air
# part of the jump until which it lasts: clip, from, to
FLIGHT = {"tall": (1, ((.12, "Jump_Start", 0, .16), (.58, "Jump_Start", .16, .72), (.86, "Jump_Loop", 0, .5), (1.01, "Jump_Land", 0, .27))),
          "tucked": (2, ((.12, "NinjaJump_Start", 0, .16), (.50, "NinjaJump_Start", .16, .9), (.84, "NinjaJump_Idle_Loop", 0, .5), (1.01, "NinjaJump_Land", 0, .27)))}
for k in ("blade", "pole", "staff", "bow", "twin", "pillar"):
    SETS[k]["jump"] = JUMP
# character: animation set, body scale, frame size, anchor (the point between the feet), extra client fields
CAST = {
    "warrior_m": ("pole", 1, 660, (330, 440)), "warrior_f": ("blade", 1, 560, (280, 380)),
    "mage_m": ("staff", 1, 620, (310, 420)), "mage_f": ("staff", 1, 620, (310, 420)),
    "archer_m": ("bow", 1, 560, (280, 380)), "archer_f": ("bow", 1, 560, (280, 380)),
    "assassin_f": ("twin", 1, 520, (260, 350)),
    "monkey_king_m": ("pillar", 1, 900, (450, 560)), "monkey_king_f": ("pillar", 1, 900, (450, 560)),
    "monkey_king_m_long": ("pillar", 1, 1000, (500, 640)), "monkey_king_f_long": ("pillar", 1, 1000, (500, 640)),
    "warrior_m_helm": ("pole", 1, 660, (330, 440)), "warrior_f_helm": ("blade", 1, 560, (280, 380)),
    **{n: ("town", 1, 380, (190, 290)) for n in human.TOWN}, "training_dummy": ("dummy", 1, 560, (280, 330)),
    "moon_fox": ("beast", .92, 560, (280, 330), .74, 66), "shadow_panther": ("beast", 1.12, 660, (330, 390), .78, 84), "grey_wolf": ("beast", 1.12, 560, (280, 330), .84, 74), "sand_scorpion": ("beast", .95, 640, (320, 370), .8, 92),
    "ember_tiger": ("beast", 1.25, 720, (360, 420), .86, 92), "dusk_bear": ("beast", 1.45, 900, (450, 530), 1.3, 120),
}
REACH = {"walk": .6}  # the jog clip crouches deeply; run taller


def draw_bow(rig, anim, t):
    """Left hand carries the bow; to shoot it is raised toward the target while the right hand pulls and lets go."""
    if anim == "attack":
        up = min(1, t / .25) if t < .75 else max(0, 1 - (t - .75) / .25)
        up = up * up * (3 - 2 * up)
        pull = min(1, max(0, (t - .15) / .27)) * (0 if t > .46 else 1)
        motion.carry(rig, forward=.2 + .42 * up, side=.34 - .2 * up, height=.02 + .42 * up, lean=(.12 - .12 * up, .1 - .1 * up), hand="l")
        motion.carry(rig, forward=.44 - .4 * pull, side=.05 + .12 * pull, height=.44 + .04 * pull, lean=(0, 0), weight=up, hand="r")
    elif anim == "death":
        motion.carry(rig, weight=max(0, 1 - t * 4), hand="l")
    else:
        motion.carry(rig, forward=.2, side=.34, height=.0 if anim != "walk" else .1, lean=(.35, .12), weight=.9, hand="l")


def hold(rig, anim, t, casting):
    """Keeps a pole upright, letting go of that pose while swinging or falling."""
    if anim == "walk":
        motion.carry(rig, height=.18, lean=(-.35, .1))
    elif anim == "death":
        motion.carry(rig, weight=max(0, 1 - t * 4))
    elif anim == "attack" and casting:       # raise the staff, then thrust it at the target
        up = math.sin(min(1, t / .3) * math.pi / 2) if t < .3 else max(0, 1 - (t - .3) / .15)
        out = 0 if t < .3 else min(1, (t - .3) / .15) if t < .6 else 1 - (t - .6) / .4
        motion.carry(rig, forward=.24 + .3 * out - .1 * up, height=.06 + .5 * up + .22 * out, lean=(.1 + .75 * out - .3 * up, .06))
    elif anim == "attack":
        motion.carry(rig, weight=max(0, 1 - t * 5, (t - .8) * 5))
    else:
        motion.carry(rig)


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def shift(rig, dy=0.0, dz=0.0):
    """Moves the body, but not a planted staff, which hangs on the root."""
    rest = rig.data.bones["pelvis"].matrix_local.to_quaternion()
    rig.pose.bones["pelvis"].location += rest.inverted() @ motion.Vector((0, dy, dz))
    bpy.context.view_layer.update()


def bend(rig, name, axis, degrees):
    """Turns one bone about an axis of the character."""
    bpy.context.view_layer.update()
    b = rig.pose.bones[name]
    q = motion.Quaternion(axis, math.radians(degrees))
    b.matrix = motion.Matrix.LocRotScale(b.head.copy(), q @ b.matrix.to_quaternion(), None)
    bpy.context.view_layer.update()


def crouch(rig, k):
    """Knees out and hips low, feet staying on the ground: the stance of a monkey."""
    bpy.context.view_layer.update()        # measure this pose, not the one before it
    low = min(rig.pose.bones[f"foot_{s}"].head.z for s in "lr")
    for s in "lr":
        x = 1 if rig.data.bones[f"thigh_{s}"].head_local.x > 0 else -1
        bend(rig, f"thigh_{s}", (1, 0, 0), -34 * k)
        bend(rig, f"thigh_{s}", (0, 1, 0), -x * 20 * k)
        bend(rig, f"calf_{s}", (1, 0, 0), 52 * k)
        bend(rig, f"foot_{s}", (1, 0, 0), -18 * k)
    shift(rig, 0, low - min(rig.pose.bones[f"foot_{s}"].head.z for s in "lr"))


def look_out(rig, k):
    """The left hand lies flat over the brow, wherever the head is and however it is turned."""
    if k > 0:
        bpy.context.view_layer.update()
        head, hip = rig.pose.bones["head"], rig.pose.bones["pelvis"].head
        turn = head.matrix.to_quaternion() @ rig.data.bones["head"].matrix_local.to_quaternion().inverted()
        s = 1 if rig.data.bones["hand_l"].head_local.x > 0 else -1
        at = head.head + turn @ motion.Vector((s * .135, -.165, .205)) - hip
        motion.carry(rig, forward=-at.y, side=s * at.x, height=at.z, lean=(3, 0), weight=k, hand="l", bow=(1, -.1, -.35))


def shoulder(rig, k=1.0, sway=0.0):
    """The staff lies slanting behind the back, held at the right shoulder."""
    motion.carry(rig, forward=-.10, side=.40, height=.30 + sway, lean=(-.10, -1.15), weight=k)


def monkey(h, lib, anim, t):
    rig = h.rig
    if anim in ("idle", "look"):
        wave = math.sin(2 * math.pi * t)
        crouch(rig, .62 + .05 * wave)
        shoulder(rig, 1, .012 * wave)
        if anim == "look":
            k = ease(t / .22) * ease((1 - t) / .22)
            bend(rig, "neck_01", (0, 0, 1), 24 * math.sin((t - .2) / .6 * 2 * math.pi) * k)
            look_out(rig, k)
    elif anim == "walk":
        shoulder(rig, 1, .03 * math.cos(4 * math.pi * t))
    elif anim == "death":
        motion.carry(rig, weight=max(0, 1 - t * 4))
    elif anim == "sweep":
        sweep(rig, t)
    elif anim == "slam_windup":
        slam(h, lib, .69 * t)
    elif anim == "slam":
        slam(h, lib, .70 + .30 * min(1, t / LANDS["slam"]))


def jump(lib, style, t):
    """Knees bent, a push, the flight, and knees that take the landing. The height itself is the client's."""
    n, parts = FLIGHT["tucked" if style in ("pillar", "twin") else "tall"]
    since = 0
    for until, clip, a, b in parts:
        if t < until:
            return lib.pose(n, clip, a + (b - a) * (t - since) / (until - since))
        since = until


def sweep(rig, t):
    """One level swing of the whole staff, from far right to far left, over everyone in front of him."""
    turn = math.radians(-118 + 236 * ease((t - .18) / .60))       # right is negative here; it passes the front at .48
    crouch(rig, .75 + .35 * math.sin(math.pi * t))
    for b, k in (("pelvis", .16), ("spine_01", .16), ("spine_02", .16)):
        bend(rig, b, (0, 0, 1), math.degrees(turn) * k)
    motion.carry(rig, forward=.10 + .40 * max(0, math.cos(turn)), side=.10 - .36 * math.sin(turn), height=.30 + .10 * abs(math.sin(turn)),
                 lean=(9 * math.cos(turn), -9 * math.sin(turn)), hand="r")
    motion.carry(rig, forward=.02 + .34 * max(0, math.cos(turn)), side=.18 + .30 * math.sin(turn), height=.36, lean=(0, 0), weight=.8, hand="l")


def slam(h, lib, t):
    """0 to .3 climbs the planted staff, .3 to .68 balances on its top with a hand over the brow, while the client
    draws the warning circle, then he falls with the staff over his head; the blow lands on the last frame."""
    rig, top = h.rig, h.staff_top
    high = t < .70
    for q in h.held:
        q.hide_render = high
    for q in h.hidden:
        q.hide_render = not high
    if high:
        up = ease(t / .30)
        lib.pose(1, "Sword_Idle", (t * 1.4) % 1)
        crouch(rig, 1.25 - .35 * up + .25 * math.sin(up * math.pi))
        bend(rig, "calf_r", (1, 0, 0), 60 * up)                 # one foot on the tip, the other tucked up
        bend(rig, "thigh_r", (1, 0, 0), -52 * up)
        foot = min((rig.pose.bones[f"ball_{s}"].head for s in "lr"), key=lambda p: p.z).copy()
        # climbing he hangs behind the staff; at the top the standing foot is on its tip
        rest = rig.data.bones["pelvis"].matrix_local.to_quaternion()
        rig.pose.bones["pelvis"].location += rest.inverted() @ motion.Vector((-foot.x * up, (1 - up) * .30 - foot.y * up, up * top - foot.z + .02))
        bpy.context.view_layer.update()
        grab = 1 - ease((t - .20) / .10)
        motion.carry(rig, forward=.30, side=.02, height=.42, lean=(0, 0), weight=grab, hand="r")
        motion.carry(rig, forward=.30, side=.02, height=.62, lean=(0, 0), weight=grab, hand="l")
        if grab < 1:
            motion.carry(rig, forward=.05, side=.55, height=.55, lean=(0, .4), weight=1 - grab, hand="r")
            look_out(rig, 1 - grab)
    else:
        u = (t - .70) / .30
        lib.pose(1, "Sword_Idle", 0)
        shift(rig, 0, top * (1 - u * u))
        crouch(rig, .7 + .6 * u)
        down = ease((u - .35) / .65)                            # from over the head to flat before his feet
        bend(rig, "spine_01", (1, 0, 0), -14 + 46 * down)
        motion.carry(rig, forward=.10 + .42 * down, side=.12, height=.78 - .72 * down, lean=(-1.2 + 7 * down ** 2, 0), hand="r")
        motion.carry(rig, forward=.12 + .34 * down, side=.10, height=.70 - .62 * down, lean=(0, 0), hand="l")


def gait(lib, n, clip, reach):
    """Where in the clip the left foot is furthest forward, and the metres one cycle covers.
    A planted foot moves backwards exactly as fast as the body moves forwards."""
    N, feet = 48, {"l": [], "r": []}
    for i in range(N):
        lib.pose(n, clip, i / N, True, reach)
        bpy.context.view_layer.update()
        for s in "lr":
            p = lib.rig.matrix_world @ lib.rig.pose.bones[f"ball_{s}"].head
            feet[s].append((p.y, p.z))
    start = min(range(N), key=lambda i: feet["l"][i][0]) / N        # characters face -Y
    speeds = []
    for f in feet.values():
        low = min(z for _, z in f)
        speeds += [f[(i + 1) % N][0] - f[i][0] for i in range(N) if f[i][1] < low + .025 and f[(i + 1) % N][1] < low + .025]
    speeds.sort()
    return start, speeds[len(speeds) // 2] * N


def swing_arm(rig, style, t, strong):
    """The weapon hand moves with the opposite leg, only less than an empty one would."""
    s = math.cos(2 * math.pi * t)
    if style == "pillar":           # on the shoulder, dipping with the steps
        shoulder(rig, 1, .25 * strong * s)
    if style in ("pole", "staff"):
        motion.carry(rig, forward=.24 + strong * s, height=.1 + strong * .3 * s, lean=(-.18 - strong * 1.6 * s, .08), weight=.85)
    if style == "bow":
        motion.carry(rig, forward=.2 - strong * s, side=.34, height=.05, lean=(.35 - strong * s, .12), weight=.8, hand="l")


def edge(h, hand):
    """Pixels, relative to the feet, of a weapon's root and tip; the client hangs fire and trails there."""
    bpy.context.view_layer.update()
    b = f"hand_{hand}"
    m = h.rig.matrix_world @ h.rig.pose.bones[b].matrix @ h.rig.data.bones[b].matrix_local.inverted()
    out, ends = [], h.edges[hand]
    if getattr(h, "hidden", ()) and not h.hidden[0].hide_render:      # the staff stands on the ground now
        m, ends = h.rig.matrix_world, h.standing
    for p in ends:
        q = m @ p
        out += [round(q.x * PX), round(-(q.z * math.cos(ELEV) + q.y * math.sin(ELEV)) * PX)]
    return out


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    name, out = args[:2]
    dirs = [int(d) for d in args[2].split(",")] if len(args) > 2 else range(8)
    style, scale, size, anchor, *looks = CAST[name]
    human.reset()
    h = (beast.BEASTS if style == "beast" else human.CHARACTERS)[name]()
    posed = style in ("beast", "dummy")      # these move themselves
    lib = None if posed else motion.Library(h.rig)
    h.rig.scale = [k * scale for k in h.rig.scale]
    clips = SETS[style]
    for q in getattr(h, "hidden", ()):
        q.hide_render = True
    roots = {} if len(args) > 3 and args[3] == "roots" else None
    if roots is not None:
        args[3] = "combo"
    combo = len(args) > 3 and args[3].startswith("combo")
    only = args[3][6:] if combo else ""
    if combo:
        clips, out_name = {}, f"{name}_combo"
        size, anchor = size + 2 * MARGIN, (anchor[0] + MARGIN, anchor[1] + MARGIN)
        if only:
            out_name, size, anchor = out_name + "_wide", size + 2 * WIDE, (anchor[0] + WIDE, anchor[1] + WIDE)
    else:
        out_name = name
    step = len(args) > 3 and args[3] == "step"
    if step:
        clips, out_name = {}, f"{name}_step"
    elif len(args) > 3 and not combo:
        clips = {k: clips[k] for k in args[3].split(",")}
    stage(size, PX, anchor, 18)
    os.makedirs(f"{out}/{out_name}", exist_ok=True)
    meta = {"size": size, "anchor": anchor, "scale": scale, "anims": {}}
    if looks:       # height of the name tag and half width of the clickable area
        meta["tall"], meta["half"] = looks

    def shoot(anim, f, turn=0.0):
        for d in dirs:
            # row 0 faces the camera and rows go clockwise on screen, as the client expects
            h.rig.rotation_euler.z = -d * math.pi / 4 + turn
            if roots is not None:
                bpy.context.view_layer.update()
                p = h.rig.matrix_world @ h.rig.pose.bones["pelvis"].head
                roots.setdefault(f"{anim}_{d}", []).append([round(p.x, 3), round(p.y, 3)])
                continue
            bpy.context.scene.render.filepath = f"{out}/{out_name}/{anim}_{d}_{f:02}.png"
            bpy.ops.render.render(write_still=True)
            if h.edges:
                meta.setdefault("edges", {}).setdefault(f"{anim}_{d}", []).append([edge(h, k) for k in sorted(h.edges, reverse=True)])
    if posed:
        for anim, (count, loop, seconds) in clips.items():
            meta["anims"][anim] = {"frames": count, "loop": loop, "seconds": seconds}
            for f in range(count):
                h.pose(anim, f / count if loop else f / (count - 1))
                shoot(anim, f)
        clips = {}
    for anim, (n, clip, count, loop, (a, b), cape, seconds) in clips.items():
        src = lib.load(n)
        meta["anims"][anim] = {"frames": count, "loop": loop, "seconds": seconds or round(motion.duration(src, clip) * (b - a), 3)}
        if anim in LANDS:
            meta["anims"][anim]["hit"] = LANDS[anim]
        for q in getattr(h, "held", ()):
            q.hide_render = False
        for q in getattr(h, "hidden", ()):
            q.hide_render = True
        for f in range(count):
            t = f / count if loop else f / max(1, count - 1)
            if anim == "jump" and style != "town":
                jump(lib, style, t)
            else:
                lib.pose(n, clip, a + (b - a) * t, anim != "death", REACH.get(anim, 1))
            if style in ("pole", "staff") and anim != "jump":
                hold(h.rig, anim, t, style == "staff")
            if style == "pillar":
                monkey(h, lib, anim, t)
            if style == "bow":
                draw_bow(h.rig, anim, t)
            motion.flow(h.cape, t if loop else t * .7, cape)
            shoot(anim, f)
    if step:
        lib.load(1)
        bones = h.rig.pose.bones
        kinds = {"walk": ("Walk_Loop", 1), "run": ("Jog_Fwd_Loop", .6)}
        starts = {}
        for k, (clip, reach) in kinds.items():
            starts[k], metres = gait(lib, 1, clip, reach)
            meta["anims"][k] = {"frames": 16, "loop": True, "seconds": round(motion.duration(lib.src[1], clip), 3), "start": round(starts[k], 3), "metres": round(metres, 3)}
        w, r = meta["anims"]["walk"], meta["anims"]["run"]
        meta["anims"]["brisk"] = {"frames": 16, "loop": True, "seconds": round((w["seconds"] + r["seconds"]) / 2, 3), "metres": round((w["metres"] + r["metres"]) / 2, 3)}
        print("GAIT", name, meta["anims"])
        for f in range(16):
            t, pose = f / 16, {}
            for k, (clip, reach) in kinds.items():
                lib.pose(1, clip, (t + starts[k]) % 1, True, reach)
                pose[k] = {b: bones[b].rotation_quaternion.copy() for b in motion.BONES}, bones["pelvis"].location.copy(), lib.foot()
            for k, mix, cape in (("walk", 0, .25), ("brisk", .5, .5)):
                (qa, la, fa), (qb, lb, fb) = pose["walk"], pose["run"]
                for b in motion.BONES:
                    bones[b].rotation_quaternion = qa[b].slerp(qb[b], mix)
                bones["pelvis"].location = la.lerp(lb, mix)
                rise = fa + (fb - fa) * mix - lib.foot()
                bones["pelvis"].location += lib.rest["pelvis"].inverted() @ motion.Vector((0, 0, rise))
                swing_arm(h.rig, style, t, .06 + .05 * mix)
                motion.flow(h.cape, t, cape)
                shoot(k, f)
    for k, (n, clip, count, (a, b), cape, spin, hop, hit) in enumerate(COMBO[style] if combo else ()):
        anim = f"attack{k + 1 if k else ''}"
        if only and anim != only:
            continue
        lib.load(n)
        meta["anims"][anim] = {"frames": count, "loop": False, "seconds": count / 24, "hit": hit}
        for f in range(count):
            t = f / (count - 1)
            lib.pose(n, clip, a + (b - a) * t)
            if style == "staff" and k < 2:
                hold(h.rig, "attack", t, True)
            if style == "bow":
                draw_bow(h.rig, "attack", t)
            motion.flow(h.cape, t * .7, cape)
            h.rig.location.z = hop * math.sin(math.pi * t)
            u = min(1, max(0, (t - spin[0]) / (spin[1] - spin[0]))) if spin else 0
            shoot(anim, f, -2 * math.pi * u * u * (3 - 2 * u))
    if roots is not None:
        json.dump(roots, open(f"{out}/{out_name}/roots.json", "w"))
        sys.exit()
    json.dump(meta, open(f"{out}/{out_name}/meta_{dirs[0]}.json", "w"))
    print("DONE", name, meta)
