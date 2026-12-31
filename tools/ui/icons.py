"""Renders item and menu icons from the real weapon models: blender -b --python icons.py -- OUT_DIR [NAME...]"""
import math
import sys

sys.path[:0] = ["/work/tools/characters"]
import bpy  # noqa: E402
import human  # noqa: E402
import stage  # noqa: E402
from human import grid, material, mesh, tube  # noqa: E402
from mathutils import Vector as V  # noqa: E402

out, *only = sys.argv[sys.argv.index("--") + 1:]
SIZE = 192


class Fist:
    """Stands in for a character: a hand at the origin whose grip points straight up."""

    def __init__(self):
        self.edges, self.cape, self.objects = {}, None, []

    def bone(self, name):
        p = {"middle": V((.0327, 0, 0)), "index": V((.0327, 0, .02)), "pinky": V((.0327, 0, -.02)), "thumb": V((.05, .05, 0)), "head": V((0, 0, 0))}.get(name.split("_")[0], V((0, 0, 0)))
        return p, p + V((0, .001, .1))

    def rigid(self, o, _bone):
        self.objects.append(o)
        return o

    attach = rigid


def lathe(prof, mat, seg=32, at=(0, 0, 0)):
    return grid("lathe", lambda u, v: V(at) + V((math.sin(u * 6.28318) * prof[round(v * (len(prof) - 1))][1], -math.cos(u * 6.28318) * prof[round(v * (len(prof) - 1))][1], prof[round(v * (len(prof) - 1))][0])), seg, len(prof) - 1, mat, closed=True)


def ring(r, z, thick, mat, tilt=0.0, wave=0.0):
    return tube("ring", [(math.sin(a) * r, -math.cos(a) * r * math.cos(tilt), z + math.cos(a) * r * math.sin(tilt) + wave * math.sin(a * 8)) for a in [i / 48 * 6.28318 for i in range(49)]], thick, mat)


gold = lambda: material("gold", "d8a038", 1, .22, .2, 40, .25)
steel = lambda c="aeb8c4": material("steel", c, 1, .25, .2, 30, .25)
hide = lambda c="5a3b24": material("hide", c, 0, .55, .5, 45, .3)


def weapon(kind, tier):
    f = Fist()
    trim = material("trim", ["8a8f98", "c8963c", "f0c050"][tier], 1, .25, .2, 40, .25)
    if kind == "glaive":
        p = human.pole_mats()
        human.glaive(f, p["dark"], p["edge"], trim, material("shaft", ["4a3020", "241a18", "5c1a14"][tier], .1, .45, .4, 60, .3))
        turn = -.8
    elif kind == "staff":
        human.staff(f, material("silver", ["8a7a62", "a4acb8", "dcc06a"][tier], [.2, 1, 1][tier], .34, .35, 45, .4), material("lacquer", ["4a3020", "5c1a14", "1c2c6a"][tier], .05, .28, .25, 50, .3), trim)
        turn = 0
    elif kind == "pole":                        # bamboo, ironwood, and the banded iron of the Monkey King
        if tier < 2:
            P = human.grip_frame(f)
            wood = material("wood", ["6f8f3a", "4a2a1a"][tier], 0, .42, .4, 50, .3)
            f.objects.append(human.turned(P, [(-.7 + i / 40 * 2.1, .034 if i % 8 else .040) for i in range(41)] if tier == 0 else [(-.7 + i / 40 * 2.1, .032) for i in range(41)], wood))
            for x in (1.36, 1.0) if tier else (1.38,):
                f.objects.append(human.turned(P, [(x - .05, .033), (x - .045, .043), (x, .046), (x + .045, .043), (x + .05, .001 if x > 1.3 else .033)], trim))
        else:
            parts, _ = human.staff_body(human.grip_frame(f), gold(), material("iron", "17151a", .7, .3, .3, 50, .35))
            f.objects += parts
        turn = 0
    elif kind == "bow":
        human.bow(f, material("yew", ["7a5a34", "6e3218", "2a4a6a"][tier], 0, .35, .4, 60, .35), trim, material("string", "e8e0cc", 0, .7))
        turn = 0
    else:
        human.sword(f, steel(["9aa0a8", "6a6478", "cfe0ff"][tier]), trim, hide("201a1e"), .62, .04)
        turn = 0
    objs = f.objects
    if kind == "blades":
        g = Fist()
        human.sword(g, steel(["9aa0a8", "6a6478", "cfe0ff"][tier]), trim, hide("201a1e"), .62, .04)
        spin(objs, turn, .62)
        spin(g.objects, turn, -.62)
        return
    spin(objs, turn, .72)


def spin(objs, turn, lean):
    from mathutils import Matrix
    m = Matrix.Rotation(lean, 4, "Y") @ Matrix.Rotation(turn, 4, "Z")
    for o in objs:
        o.matrix_world = m @ o.matrix_world


def helmet(plumed, tone="8d97a4"):
    f = Fist()
    human.crown = lambda _h: .2
    human.helmet(f, steel(tone), gold() if plumed else steel("6d5a3c"), material("plume", "a81c1c", 0, .7, 0, 40, .4))
    if not plumed:
        for o in [o for o in f.objects if o.name.startswith("plume")]:
            bpy.data.objects.remove(o)
    from mathutils import Matrix
    for o in bpy.context.scene.collection.objects:
        if o.type == "MESH":
            o.matrix_world = Matrix.Rotation(-.5, 4, "Z") @ o.matrix_world


def potion(color, big):
    k = 1.25 if big else 1
    glass = material("glass", color, 0, .06, 0, 40, .12, emit=.12)
    lathe([(0, .001), (.005, .2 * k), (.05, .3 * k), (.18, .36 * k), (.32, .35 * k), (.44, .26 * k), (.52, .13), (.56, .1), (.72, .1), (.73, .001)], glass, 40)
    lathe([(.7, .001), (.7, .135), (.75, .14), (.78, .12), (.78, .001)], gold())
    lathe([(.78, .001), (.78, .09), (.9, .105), (.92, .09), (.92, .001)], material("cork", "a8743c", 0, .9, .8, 60, .3))
    ring(.365 * k, .2, .016, gold())
    if big:
        ring(.31 * k, .42, .014, gold())


def torso(scale):
    m = material("plates", "8a2a1c" if scale else "6a4a30", .3 if scale else 0, .35 if scale else .8, 1.0, 26 if scale else 14, .3, kind="scales" if scale else "weave")

    def f(u, v):
        a = u * 6.28318
        w = (.36 + .12 * v ** .8 - .05 * math.sin(v * 3.1)) * (1 - .62 * max(0, (v - .72) / .28) ** 1.5)
        return V((math.sin(a) * w, -math.cos(a) * w * .58, v * .85))
    grid("torso", f, 40, 14, m, closed=True, thick=.02, sub=1)
    t = gold() if scale else hide()
    for v in (0, .3, 1):
        tube("rim", [f(i / 40, v) for i in range(41)], .022, t)
    for s in (-1, 1):
        for k in range(3):
            c = V((s * (.36 + k * .07), 0, .66 - k * .12))
            grid("shoulder", lambda u, v: c + V((s * math.sin(v * 1.5) * .24, -math.cos(u * 3.14159) * .26 * math.sin(v * 1.5 + .2), math.sin(u * 3.14159) * .2 * math.cos(v * 1.1))), 16, 8, m if not scale else steel("9aa0a8"), thick=.02, sub=1)
    tube("clasp", [(0, -.29, .1), (0, -.27, .66)], .018, t)


def boots(wind):
    m, t = hide("5a3b24" if not wind else "2c4a66"), hide("2a1c12") if not wind else gold()
    for s in (-1, 1):
        x = s * .24
        grid("shaft", lambda u, v: V((x + math.sin(u * 6.28318) * (.15 + .035 * v), .12 - math.cos(u * 6.28318) * (.16 + .04 * v), .16 + v * .62)), 28, 8, m, closed=True, thick=.025, sub=1)
        grid("foot", lambda u, v: V((x + math.sin(u * 6.28318) * .165 * math.sin(v * 3.14159) ** .6, .24 - v * .72, max(0, .14 + math.cos(u * 6.28318) * .15 * math.sin(v * 3.14159) ** .6 * (1 - .35 * v)))), 24, 14, m, closed=True, sub=1)
        for z in (.2, .5, .79):
            tube("strap", [(x + math.sin(i / 24 * 6.28318) * (.165 + .04 * z), .12 - math.cos(i / 24 * 6.28318) * (.175 + .045 * z), z) for i in range(25)], .024, t)
        if wind:
            for k in range(3):
                mesh("wing", [(x + s * .2, .15, .6 + k * .09), (x + s * (.48 - k * .05), .3, .82 + k * .1), (x + s * .2, .2, .72 + k * .09)], [(0, 1, 2)], material("wing", "dfe8f4", 0, .6, 0, 40, .1), thick=.015)


def band(kind):
    m = {"bone": material("bone", "d8ccb0", 0, .6, .4, 40, .2), "jade": gold(), "ember": gold()}[kind]
    ring(.34, 0, .062, m, 1.0)
    gem = {"bone": "8a7a5c", "jade": "2fae6a", "ember": "ff5a1a"}[kind]
    top = V((0, -.34 * math.cos(1.0), .34 * math.sin(1.0) + .05))
    lathe([(-.06, .1), (0, .15), (.05, .13)], m, 24, top)
    lathe([(.03, .12), (.09, .13), (.17, .07), (.19, .001)], material("gem", gem, .1, .08, 0, 40, .1, emit=.6 if kind != "bone" else 0), 8, top)


def necklace(jade):
    m = gold() if jade else hide()
    pts = [(math.sin(a) * .42, 0, .5 - math.cos(a) * -.42 + .1 * math.cos(a)) for a in [i / 40 * 5.0 + .64 for i in range(41)]]
    pts = [(math.sin(a) * .42, 0, .45 + math.cos(a) * .42) for a in [i / 40 * 6.28318 for i in range(41)]]
    tube("cord", pts, .022, m)
    for i in range(14):
        a = math.pi + (i - 6.5) * .17
        lathe([(-.035, .001), (-.02, .035), (.02, .035), (.035, .001)], m if jade else material("bead", "8a6a3a", 0, .6), 12, (math.sin(a) * .42, 0, .45 + math.cos(a) * .42))
    if jade:
        lathe([(-.2, .001), (-.16, .1), (-.06, .15), (.05, .1), (.1, .03)], material("gem", "2fae6a", .1, .08, 0, 40, .1, emit=.5), 8, (0, -.02, -.07))
        ring(.05, .06, .016, m)
    else:
        for k in (-1, 0, 1):
            tube("fang", [(k * .14 + k * .02 * t, -.02, .02 + abs(k) * .03 - .3 * t * (1 - .3 * abs(k))) for t in [i / 8 for i in range(9)]], .045, material("fang", "e8e0cc", 0, .35), taper=[1 - i / 8 * .95 for i in range(9)])


def coins():
    import random
    r = random.Random(4)
    for i in range(16):
        a, d = r.random() * 6.28, r.random() ** .6 * .36
        x, y, z = math.cos(a) * d, math.sin(a) * d, max(0, .28 - d * .7) * r.random() + .03
        o = lathe([(-.02, .001), (-.02, .12), (.02, .12), (.02, .001)], gold(), 24)
        o.location, o.rotation_euler = (x, y, z), (r.uniform(-.5, .5), r.uniform(-.5, .5), 0)


def bag():
    m = hide("8a5a2c")
    grid("sack", lambda u, v: V((math.sin(u * 6.28318) * .42 * math.sin(.35 + v * 2.2) ** .7, -math.cos(u * 6.28318) * .26 * math.sin(.35 + v * 2.2) ** .7, v * .72)), 32, 14, m, closed=True, thick=.02, sub=1)
    mesh("flap", [(-.36, -.2, .7), (.36, -.2, .7), (.33, -.33, .34), (0, -.35, .24), (-.33, -.33, .34)], [(0, 1, 2, 3, 4)], hide("a8743a"), thick=.03, bevel=.012)
    lathe([(0, .001), (0, .065), (.03, .065), (.03, .001)], gold(), 20).matrix_world = __import__("mathutils").Matrix.Translation((0, -.36, .34)) @ __import__("mathutils").Matrix.Rotation(1.57, 4, "X")
    tube("handle", [(math.sin(a) * .2, 0, .74 + math.cos(a) * .2) for a in [i / 16 * 3.1416 - 1.57 for i in range(17)]], .03, hide("5a3b24"))


def scroll(n=1, seal=True):
    paper, rod = material("paper", "e4cf98", 0, .85, .3, 30, .15), gold()
    for k in range(n):
        dx, dz, lean = k * .2 - .1 * (n - 1), k * .06, .35 - k * .5
        from mathutils import Matrix
        o = [grid("sheet", lambda u, v: V(((u - .5) * .62, .03 * math.sin(v * 9), v * .72 - .36)), 6, 24, paper, thick=.012)]
        for z in (-.38, .38):
            o += [tube("roll", [(-.31, -.03, z), (.31, -.03, z)], .075, paper), tube("rod", [(-.4, -.03, z), (.4, -.03, z)], .035, rod)]
        if seal:
            for i in range(4):
                o.append(tube("ink", [(-.2, -.045, .2 - i * .12), (.2 - .1 * (i % 2), -.045, .2 - i * .12)], .012, material("ink", "3a2416", 0, .8)))
        for q in o:
            q.matrix_world = Matrix.Translation((dx, k * .15, dz)) @ Matrix.Rotation(lean if n > 1 else .12, 4, "Y") @ q.matrix_world


def banner():
    tube("pole", [(-.38, 0, .42), (.38, 0, .42)], .035, gold())
    grid("cloth", lambda u, v: V(((u - .5) * .6, .04 * math.sin(u * 7 + v * 3), .4 - v * (.78 - .2 * abs(u - .5) * 2))), 16, 12, material("cloth", "8a241c", 0, .75, .3, 60, .2), thick=.015)
    lathe([(0, .001), (0, .14), (.03, .1), (.04, .001)], gold(), 6).matrix_world = __import__("mathutils").Matrix.Translation((0, -.07, .1)) @ __import__("mathutils").Matrix.Rotation(1.57, 4, "X")


def party():
    """Three companions shoulder to shoulder, the leader in gold."""
    bust = [(0, .001), (.002, .30), (.05, .31), (.12, .29), (.20, .21), (.25, .11), (.28, .085), (.32, .085)]
    head = [(.45 - math.cos(i / 14 * math.pi) * .155, max(.001, math.sin(i / 14 * math.pi) * .14)) for i in range(15)]
    for x, y, z, mat in ((-.27, .3, .07, material("red", "8e1c1c", .7, .35, .2, 40, .3)), (.27, .3, .07, material("red", "8e1c1c", .7, .35, .2, 40, .3)), (0, -.1, 0, gold())):
        lathe(bust, mat, 40, (x, y, z))
        lathe(head, mat, 32, (x, y, z))
    ring(.30, .035, .018, gold())


def gear():
    N, m = 96, gold()
    r = lambda i: .43 if (i * 8 // N * 2 + (1 if (i % 12) >= 6 else 0)) % 2 else .33
    vs = [(math.sin(i / N * 6.28318) * q, y, math.cos(i / N * 6.28318) * q) for y in (-.08, .08) for q0 in (0, 1) for i in range(N) for q in [(r(i) if q0 else .17)]]
    fs = []
    for i in range(N):
        j = (i + 1) % N
        fs += [(i, j, N + j, N + i), (2 * N + i, 3 * N + i, 3 * N + j, 2 * N + j), (N + i, N + j, 3 * N + j, 3 * N + i), (i, 2 * N + i, 2 * N + j, j)]
    o = mesh("gear", vs, fs, m, bevel=.012)
    for p in o.data.polygons:
        p.use_smooth = False


def ore():
    """A lump of fallen iron with glowing crystal points."""
    import random
    r = random.Random(7)
    rock, glow = material("rock", "4a4f5c", .7, .42, .8, 14, .8), material("glow", "f06a10", .1, .2, .2, 20, .1)
    glow.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .16, .01, 1)
    glow.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .55
    bump = lambda a, b: 1 + .16 * math.sin(a * 3 + b * 2) + .1 * math.sin(a * 5 - b * 4)
    grid("lump", lambda u, v: V((math.sin(u * 6.28318) * math.sin(v * 3.1416) * .42, -math.cos(u * 6.28318) * math.sin(v * 3.1416) * .36, .3 - math.cos(v * 3.1416) * .28)) * bump(u * 6.28318, v * 3.1416), 14, 9, rock, closed=True)
    for x, z, h, lean in ((-.16, .42, .5, -.3), (.05, .48, .66, .05), (.22, .38, .44, .42), (-.02, .3, .4, -.05)):
        w = .1 + h * .05
        o = lathe([(0, .001), (0, w), (h * .7, w * .8), (h, .001)], glow, 6)
        o.location, o.rotation_euler = (x, -.12 - r.random() * .1, z - .12), (.25, lean, 0)


ICONS = {f"{k}_{i + 1}": (lambda k=k, i=i: weapon(k, i)) for k in ("glaive", "staff", "bow", "blades", "pole") for i in range(3)}
ICONS |= {"helmet_iron": lambda: helmet(False), "helmet_plumed": lambda: helmet(True), "armor_padded": lambda: torso(False), "armor_scale": lambda: torso(True),
          "boots_hide": lambda: boots(False), "boots_wind": lambda: boots(True), "ring_bone": lambda: band("bone"), "ring_jade": lambda: band("jade"), "ring_ember": lambda: band("ember"),
          "necklace_fang": lambda: necklace(False), "necklace_jade": lambda: necklace(True), "potion_hp": lambda: potion("c8141c", False), "potion_mp": lambda: potion("1c58d8", False),
          "potion_hp2": lambda: potion("e0301c", True), "potion_mp2": lambda: potion("2a7af0", True), "gold": coins, "star_iron": ore,
          "menu_character": lambda: helmet(False, "d8a038"), "menu_skills": lambda: scroll(3, False), "menu_inventory": bag, "menu_quest": scroll, "menu_guild": banner, "menu_party": party, "menu_system": gear}
for name in only or ICONS:
    human.reset()
    before = set(bpy.data.objects)
    ICONS[name]()
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.context.view_layer.update()
    stage.stage(SIZE, 100, (SIZE / 2, SIZE / 2), 48)
    cam = bpy.context.scene.camera
    bpy.context.view_layer.update()
    inv = cam.matrix_world.to_3x3().inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [inv @ (o.matrix_world @ v.co) for o in objs for v in o.evaluated_get(dg).data.vertices]
    if name.startswith(("glaive", "staff", "pole")):      # the business end tells them apart
        top = max(p[1] for p in pts)
        pts = [p for p in pts if p[1] > top - (.62 if name[0] == "g" else .5)]
    lo, hi = [min(p[i] for p in pts) for i in (0, 1)], [max(p[i] for p in pts) for i in (0, 1)]
    span = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.06
    mid = cam.matrix_world.to_3x3() @ V(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    k = span / 1.9                              # the lights are placed for a person
    e = bpy.data.objects.new("e", None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        w = o.matrix_world.copy()
        o.parent = e
        o.matrix_world = w
    e.scale = (1 / k,) * 3
    e.location = V((0, 0, 1)) - mid / k
    cam.data.ortho_scale = 1.9
    cam.location = V((0, 0, 1)) + cam.matrix_world.to_3x3() @ V((0, 0, 20))
    bpy.context.scene.view_settings.exposure = .25
    bpy.context.scene.render.filepath = f"{out}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", name)
