"""Renders sprite frames. blender -b --python render.py -- CHARACTER OUT_DIR [dirs] [anims] """
import json
import math
import os
import sys

sys.path.insert(0, "/work/tools/characters")
import bpy  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
from stage import stage  # noqa: E402

PX = 112
# name: library, clip, frames, looped, portion of the clip, cape flow, seconds (None: as recorded)
IDLE, RUN = (1, "Idle_Loop", 16, True, (0, 1), .16, None), (1, "Jog_Fwd_Loop", 16, True, (0, 1), .8, None)
HIT, DEATH = (1, "Hit_Chest", 4, False, (0, .7), .3, None), (1, "Death01", 10, False, (0, 1), .1, 1.6)
SETS = {
    "blade": {"idle": IDLE, "walk": RUN, "attack": (2, "Sword_Regular_A", 10, False, (0, 1), .4, .5), "hit": HIT, "death": DEATH},
    "pole": {"idle": IDLE, "walk": RUN, "attack": (2, "Sword_Regular_A", 12, False, (0, 1), .4, .62), "hit": HIT, "death": DEATH},
    "staff": {"idle": IDLE, "walk": RUN, "attack": (1, "Idle_Loop", 12, False, (0, .2), .5, .7), "hit": HIT, "death": DEATH},
    "monster": {"idle": (*IDLE[:2], 10, *IDLE[3:]), "walk": (*RUN[:2], 12, *RUN[3:]), "attack": (2, "Sword_Regular_A", 9, False, (0, 1), .4, .6), "death": DEATH},
}
# character: animation set, body scale, frame size, anchor (the point between the feet)
CAST = {
    "warrior_m": ("pole", 1, 660, (330, 440)), "warrior_f": ("blade", 1, 560, (280, 380)),
    "mage_m": ("staff", 1, 620, (310, 420)), "mage_f": ("staff", 1, 620, (310, 420)),
    "reed_bandit": ("monster", 1, 460, (230, 310)), "moss_ogre": ("monster", 1.2, 860, (430, 550)), "ashen_captain": ("monster", 1.12, 820, (410, 530)),
}
REACH = {"walk": .6}  # the jog clip crouches deeply; run taller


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


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    name, out = args[:2]
    dirs = [int(d) for d in args[2].split(",")] if len(args) > 2 else range(8)
    human.reset()
    h = human.CHARACTERS[name]()
    lib = motion.Library(h.rig)
    style, scale, size, anchor = CAST[name]
    stage(size, PX, anchor, 18)
    h.rig.scale = [k * scale for k in h.rig.scale]
    clips = SETS[style]
    if len(args) > 3:
        clips = {k: clips[k] for k in args[3].split(",")}
    os.makedirs(f"{out}/{name}", exist_ok=True)
    meta = {"size": size, "anchor": anchor, "scale": scale, "anims": {}}
    for anim, (n, clip, count, loop, (a, b), cape, seconds) in clips.items():
        src = lib.load(n)
        meta["anims"][anim] = {"frames": count, "loop": loop, "seconds": seconds or round(motion.duration(src, clip) * (b - a), 3)}
        for f in range(count):
            t = f / count if loop else f / (count - 1)
            lib.pose(n, clip, a + (b - a) * t, anim != "death", REACH.get(anim, 1))
            if style in ("pole", "staff"):
                hold(h.rig, anim, t, style == "staff")
            motion.flow(h.cape, t if loop else t * .7, cape)
            for d in dirs:
                # row 0 faces the camera and rows go clockwise on screen, as the client expects
                h.rig.rotation_euler.z = -d * math.pi / 4
                bpy.context.scene.render.filepath = f"{out}/{name}/{anim}_{d}_{f:02}.png"
                bpy.ops.render.render(write_still=True)
    json.dump(meta, open(f"{out}/{name}/meta_{dirs[0]}.json", "w"))
    print("DONE", name, meta)
