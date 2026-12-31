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
# The Monkey King: a staff thrust, then the slam. The slam is the only animation no other class has:
# the staff is planted, he climbs it, stands at the top and drives it down. plant() poses it.
SETS["pillar"] = {"idle": IDLE, "walk": RUN,
                  "attack": (2, "Sword_Regular_A", 12, False, (0, 1), .4, .62),
                  "slam": (1, "Idle_Loop", 18, False, (0, .2), .5, 1.4),
                  "hit": HIT, "death": DEATH}
# Three attacks that flow into each other: a wide cut, a full spin, a leaping blow.
# library, clip, frames, portion, cape flow, full turn during (start, end), hop in metres, moment of impact
COMBO = {
    "pole": ((2, "Sword_Regular_A", 18, (0, 1), .4, None, 0, .55), (2, "Sword_Regular_B", 20, (0, 1), .5, (.05, .8), 0, .5), (2, "Sword_Regular_C", 22, (0, .74), .5, None, 0, .6)),
    "twin": ((2, "Sword_Regular_A", 14, (0, 1), .4, None, 0, .55), (2, "Sword_Regular_B", 16, (0, 1), .5, (.05, .8), 0, .5), (2, "Sword_Regular_C", 18, (0, .74), .5, None, 0, .6)),
    "staff": ((1, "Idle_Loop", 14, (0, .2), .5, None, 0, .45), (1, "Idle_Loop", 16, (0, .2), .6, (0, .42), 0, .45), (2, "Sword_Regular_C", 18, (0, .74), .5, None, 0, .6)),
    "bow": ((1, "Idle_Loop", 14, (0, .2), .3, None, 0, .46), (1, "Idle_Loop", 16, (0, .2), .5, (0, .4), 0, .46), (1, "Jump_Loop", 16, (0, .6), .6, None, .55, .46)),
}
COMBO["blade"] = COMBO["pole"]
COMBO["pillar"] = COMBO["pole"]      # the same three blows, with the staff in both hands
WIDE = 100
MARGIN = 110  # the leaps reach further than the frame of the other movements
JUMP = (1, "Jump_Loop", 1, False, (0, .01), .9, .4)
for k in ("blade", "pole", "staff", "bow", "twin", "pillar"):
    SETS[k]["jump"] = JUMP
# character: animation set, body scale, frame size, anchor (the point between the feet), extra client fields
CAST = {
    "warrior_m": ("pole", 1, 660, (330, 440)), "warrior_f": ("blade", 1, 560, (280, 380)),
    "mage_m": ("staff", 1, 620, (310, 420)), "mage_f": ("staff", 1, 620, (310, 420)),
    "archer_m": ("bow", 1, 560, (280, 380)), "archer_f": ("bow", 1, 560, (280, 380)),
    "assassin_m": ("twin", 1, 520, (260, 350)), "assassin_f": ("twin", 1, 520, (260, 350)),
    "monkey_king_m": ("pillar", 1, 900, (450, 560)), "monkey_king_f": ("pillar", 1, 900, (450, 560)),
    "monkey_king_m_long": ("pillar", 1, 1000, (500, 640)), "monkey_king_f_long": ("pillar", 1, 1000, (500, 640)),
    "warrior_m_helm": ("pole", 1, 660, (330, 440)), "warrior_f_helm": ("blade", 1, 560, (280, 380)),
    **{n: ("town", 1, 380, (190, 290)) for n in human.TOWN}, "training_dummy": ("dummy", 1, 560, (280, 330)),
    "thorn_boar": ("beast", 1.05, 480, (240, 290), .72, 70), "grey_wolf": ("beast", 1.12, 560, (280, 330), .84, 74), "sand_scorpion": ("beast", .95, 640, (320, 370), .8, 92),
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


def plant(h, anim, t):
    """The Monkey King's slam: the staff stands on the ground, he climbs it, and comes down with it.

    t 0 to .45 climbs, .45 to .62 stands at the top (the client draws its warning circle here),
    .62 to 1 drives the staff down. These numbers are a first guess and want a render to tune.
    """
    if anim != "slam":
        return
    rig, top = h.rig, getattr(h, "staff_top", 1.7)
    if t < .45:
        u = t / .45
        rig.location.z, down = top * u * u * (3 - 2 * u), 1 - u
    elif t < .62:
        rig.location.z, down = top, 0.0
    else:
        u = (t - .62) / .38
        rig.location.z, down = top * (1 - u * u), u
    # both hands on the shaft, the body straight above it
    motion.carry(rig, forward=.12, side=-.04, height=.1 - .5 * down - .12 * rig.location.z, lean=(.5, .06), weight=1, hand="r")
    motion.carry(rig, forward=.18, side=.14, height=.05 - .45 * down - .1 * rig.location.z, lean=(.45, .04), weight=.9, hand="l")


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
    if style in ("pole", "staff", "pillar"):
        motion.carry(rig, forward=.24 + strong * s, height=.1 + strong * .3 * s, lean=(-.18 - strong * 1.6 * s, .08), weight=.85)
    if style == "bow":
        motion.carry(rig, forward=.2 - strong * s, side=.34, height=.05, lean=(.35 - strong * s, .12), weight=.8, hand="l")


def edge(h, hand):
    """Pixels, relative to the feet, of a weapon's root and tip; the client hangs fire and trails there."""
    bpy.context.view_layer.update()
    b = f"hand_{hand}"
    m = h.rig.matrix_world @ h.rig.pose.bones[b].matrix @ h.rig.data.bones[b].matrix_local.inverted()
    out = []
    for p in h.edges[hand]:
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
        for q in getattr(h, "held", ()):      # the planted staff takes over during the slam
            q.hide_render = anim == "slam"
        for q in getattr(h, "hidden", ()):
            q.hide_render = anim != "slam"
        for f in range(count):
            t = f / count if loop else f / max(1, count - 1)
            lib.pose(n, clip, a + (b - a) * t, anim != "death", REACH.get(anim, 1))
            if style in ("pole", "staff", "pillar"):
                hold(h.rig, anim, t, style in ("staff", "pillar"))
            if style == "pillar":
                h.rig.location.z = 0.0
                plant(h, anim, t)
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
        for q in getattr(h, "hidden", ()):
            q.hide_render = True
        for f in range(count):
            t = f / (count - 1)
            lib.pose(n, clip, a + (b - a) * t)
            if style in ("staff", "pillar") and k < 2:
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
