"""Renders fighters in skill poses on black; skin.py turns them into glowing skill icons.
blender -b --python skills.py -- OUT_DIR [MODEL...]"""
import math
import sys

sys.path[:0] = ["/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402
import stage  # noqa: E402
from mathutils import Vector as V  # noqa: E402

out, *only = sys.argv[sys.argv.index("--") + 1:]
# model: {skill: (library, clip, moment, turn, camera height, camera size, pose)}
POSES = {
    "warrior_m": {"dragon_leap": (2, "NinjaJump_Start", .85, -40, 1.0, 2.3, 0), "whirl": (2, "Sword_Regular_B", .45, 30, .95, 2.4, 0), "fire_wave": (2, "Sword_Regular_C", .42, -50, .95, 2.3, 0),
                  "iron_wall": (2, "Sword_Block", .5, -20, 1.2, 1.6, 0), "war_spirit": (1, "Spell_Simple_Idle_Loop", .3, 0, 1.1, 2.0, 0), "ember_cut": (2, "Sword_Regular_A", .4, -60, .95, 2.3, 0)},
    "mage_f": {"spirit_bolt": (1, "Spell_Simple_Shoot", .3, -60, 1.15, 1.8, 0), "flame_burst": (1, "Spell_Simple_Shoot", .5, 45, 1.1, 1.9, 0), "frost_ring": (1, "Spell_Simple_Enter", .9, 0, 1.0, 2.1, 0),
               "mend": (1, "Spell_Simple_Idle_Loop", .5, 10, 1.25, 1.5, 0), "ward": (1, "Idle_Loop", .1, 0, 1.0, 2.2, "staff"), "star_fall": (1, "Idle_Loop", .12, -25, 1.25, 2.3, "raise")},
    "archer_m": {"piercing_shot": (1, "Idle_Loop", .4, -75, 1.25, 1.7, "bow"), "arrow_rain": (1, "Idle_Loop", .4, 60, 1.1, 2.0, "bow"), "fire_arrow": (1, "Idle_Loop", .3, -40, 1.3, 1.5, "bow"),
                 "swift_wind": (1, "Sprint_Loop", .3, -80, .95, 2.0, 0), "hawk_eye": (1, "Idle_Loop", .4, -20, 1.5, 1.0, "bow"), "storm_volley": (1, "Idle_Loop", .4, -110, 1.1, 2.1, "bow")},
    "assassin_f": {"twin_fang": (2, "Sword_Regular_A", .4, -50, 1.05, 2.0, 0), "shadow_step": (2, "Sword_Dash_RM", .4, -75, .9, 2.1, 0), "blade_storm": (2, "Sword_Regular_B", .5, 40, 1.0, 2.0, 0),
                   "night_veil": (1, "Crouch_Fwd_Loop", .3, -60, .8, 1.8, 0), "killer_focus": (1, "Sword_Idle", .2, -15, 1.4, 1.1, 0), "execution": (2, "Sword_Regular_C", .4, -30, 1.05, 2.0, 0)},
    "monkey_king_m": {"staff_jab": (2, "Sword_Regular_A", .36, -70, .95, 2.5, 0), "staff_grow": (1, "Sword_Idle", 0, -20, 1.5, 3.0, "raise"), "pillar_slam": (1, "Sword_Idle", 0, -25, 2.3, 4.6, "top"),
                      "clone_call": (1, "Sword_Idle", .3, -20, 1.05, 2.9, "look"), "sweeping_staff": (2, "Sword_Regular_B", .45, 30, .95, 2.5, 0), "heaven_pillar": (1, "Sword_Idle", 0, -50, 1.7, 4.4, "drop")},
}
for model, poses in POSES.items():
    if only and model not in only:
        continue
    human.reset()
    h = human.CHARACTERS[model]()
    lib = motion.Library(h.rig)
    stage.stage(256, 128, (128, 128), 24)
    cam = bpy.context.scene.camera
    for skill, (n, clip, t, turn, z, size, how) in poses.items():
        lib.pose(n, clip, t)
        if how == "bow":
            render.draw_bow(h.rig, "attack", .42)
        elif how == "staff":
            render.hold(h.rig, "idle", 0, True)
        elif how == "raise":
            motion.carry(h.rig, forward=.12, height=.6, lean=(-.2, .06))
        elif how == "look":
            render.monkey(h, lib, "look", .3)
        elif how in ("top", "drop"):
            render.slam(h, lib, .5 if how == "top" else .88)
        if how not in ("top", "drop"):
            for q in h.hidden:
                q.hide_render = True
            for q in h.held:
                q.hide_render = False
        motion.flow(h.cape, .3, .9)
        h.rig.location = (0, 0, 0)
        h.rig.rotation_euler.z = math.radians(turn)
        bpy.context.view_layer.update()
        p = h.rig.matrix_world @ h.rig.pose.bones["pelvis"].head
        cam.data.ortho_scale = size
        cam.rotation_euler = (math.pi / 2 - .1, 0, 0)
        cam.location = V((p.x, p.y - 20, z + 2))
        bpy.context.scene.render.filepath = f"{out}/{skill}.png"
        bpy.ops.render.render(write_still=True)
        print("DONE", skill)
