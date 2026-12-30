"""Playable classes and townsfolk, posed procedurally so every animation has 8 directions."""
import math

from sculpt import Sculpt

SIZE, AX, AY = 112, 56, 88
SKIN = "e6b48c"

LOOKS = {
    "warrior": dict(cloth="7e2430", trim="d8a444", metal="8e9aa8", hair="231c22", cape="a32a34", long=False),
    "archer": dict(cloth="2f6b4a", trim="d9c07a", metal="7a5636", hair="4a2d20", cape="24513c", long=False),
    "mage": dict(cloth="3b55a8", trim="e6d6a0", metal="c9a24a", hair="d8dce8", cape=None, long=True),
    "assassin": dict(cloth="2c2a38", trim="8a3fb0", metal="4a4a5c", hair="17141c", cape=None, long=False),
}


def hero(kind, anim="idle", phase=0.0, yaw=0.0, look=None):
    L = dict(LOOKS.get(kind, LOOKS["mage"]))
    L.update(look or {})
    sn, tau = math.sin, 2 * math.pi
    bob = pitch = lean = 0.0
    legs = [0.0, 0.0]
    arm_r, arm_l = [8, 2, -17], [-8, 2, -17]  # hand relative to the shoulder (outwards x)
    aim = None
    if anim == "idle":
        bob = .8 * sn(phase * tau)
    elif anim == "walk":
        w = sn(phase * tau)
        legs, bob = [9 * w, -9 * w], 1.3 * abs(math.cos(phase * tau))
        arm_r[1], arm_l[1], lean = -8 * w, 8 * w, 2
    elif anim == "attack":
        t = phase
        swing = -1.0 + 2.6 * max(0, min(1, (t - .3) / .35))
        legs, lean = [5, -5], 3 * swing
        if kind == "archer":
            arm_l, arm_r, aim = [-1, 16, -2], [2, 12 - 13 * min(1, t * 2), -1], 1
        else:
            arm_r = [4, 13 * math.cos(swing * .9), -13 * sn(swing * .9)]
            if kind == "assassin":
                arm_l = [-4, 13 * math.cos(swing * .9 - .7), -13 * sn(swing * .9 - .7)]
    elif anim == "hit":
        lean, arm_r, arm_l = -5 * sn(phase * math.pi), [11, -3, -12], [-11, -3, -12]
    elif anim == "death":
        pitch = math.radians(88) * min(1, phase * 1.15) ** 1.6
        arm_r, arm_l = [13, 0, -8], [-13, 0, -8]
    S = Sculpt(SIZE, SIZE, AX, AY, yaw, pitch)
    c, tr, met = L["cloth"], L["trim"], L["metal"]
    hip, sh = 29 + bob, 46 + bob
    up = lambda z: lean * max(0, (z - 28) / 20)

    # legs
    for side, sw in ((1, legs[0]), (-1, legs[1])):
        lift = max(0, sw) * .22
        knee = (side * 3.6, sw * .55 + 1.5, 15 + lift)
        foot = (side * 3.8, sw, 3 + lift)
        S.limb((side * 3.2, 0, hip), knee, 3.6, 3, L.get("pants", "3a3440"))
        S.limb(knee, foot, 3, 2.6, "4a3026")
        S.limb(foot, (side * 3.8, sw + 4, 2 + lift), 2.6, 2, "3a251e")
        S.ball((side * 3.6, sw * .55 + 2.6, 15 + lift), 2.6, met if kind == "warrior" else "5c3d2e")
    # robe / coat skirts
    drag = -abs(legs[0]) * .35
    end, rad = (5, 8.6) if L["long"] else (17, 7.4)
    S.limb((0, 0, hip + 2), (0, drag, end), 5.4, rad, c)
    for i in range(18):
        a = i / 18 * tau
        S.ball((math.cos(a) * rad * .93, drag + math.sin(a) * rad * .93, end - rad * .45), 1.3, tr)
    if L["long"]:
        S.path([(0, 6, hip), (0, 8 + drag, 16), (0, 9.4 + drag, 6)], 1.5, 1.7, tr)
    else:
        S.quad([(-2.6, 7, hip), (2.6, 7, hip), (3, 9, 13), (-3, 9, 13)], tr)
    # torso
    S.limb((0, 0, hip + 2), (0, up(40), 39 + bob), 5.6, 6.8, c)
    S.limb((-4.4, up(44), 43 + bob), (4.4, up(44), 43 + bob), 5, 5, c)
    for i in range(16):
        a = i / 16 * tau
        S.ball((math.cos(a) * 5.7, math.sin(a) * 5.7, hip + 3), 1.4, tr)
    S.ball((0, 6.8, hip + 3), 2, "ffe08a")
    for s in (-1, 1):  # crossed collar
        S.limb((s * 4.5, 3.6 + up(47), sh + 1), (-s * 1.5, 6.3 + up(38), 37 + bob), 1, 1, tr)
    if kind == "warrior":
        S.limb((0, 2.4 + up(42), 42 + bob), (0, 2.4 + up(36), 36 + bob), 5.8, 4.8, met)
        S.ball((0, 7.6 + up(41), 41 + bob), 2, "ffd36a")
    # arms
    for side, h, out in ((1, arm_r, 1), (-1, arm_l, -1)):
        s = (side * 8, up(sh), sh)
        hand = (s[0] + h[0] * .45, s[1] + h[1], s[2] + h[2])
        el = ((s[0] + hand[0]) / 2 + out * 2.2, (s[1] + hand[1]) / 2 - 1.8, (s[2] + hand[2]) / 2 - .5)
        S.limb(s, el, 3.3, 2.7, c)
        S.limb(el, hand, 2.7 if not L["long"] else 3, 2.2 if not L["long"] else 3.7, c if L["long"] else met)
        S.ball(hand, 2.2, SKIN)
        if kind == "warrior":
            S.ball((s[0] + side, s[1], s[2] + 1.5), 5, met)
            S.ball((s[0] + side * 2.4, s[1], s[2] - 1.6), 3.8, met)
            S.ball((s[0] + side * 1.6, s[1] + 1, s[2] + 5.4), 1.4, tr)
        elif kind != "villager":
            S.ball((s[0] + side * .8, s[1], s[2] + .6), 3.9, tr if kind == "assassin" else c)
        if side == 1:
            hr = hand
        else:
            hl = hand
    # head
    hx, hy, hz = 0, up(58) + .6, 57 + bob
    S.limb((0, up(48), 48 + bob), (0, hy, hz - 3), 2.5, 2.4, SKIN)
    S.ball((hx, hy, hz), 5.5, SKIN)
    S.ball((hx, hy + .8, hz - 2.4), 4.2, SKIN)
    for s in (-1, 1):
        S.ball((s * 2.2, hy + 5.4, hz - .2), .8, "1d1418")
    hair = L["hair"]
    S.ball((0, hy - 1.5, hz + 1.7), 6, hair)
    S.limb((-3.2, hy + 2.6, hz + 4), (3.2, hy + 2.6, hz + 4), 2.2, 2.2, hair)
    sway = -legs[0] * .2
    if L.get("hood"):
        S.ball((0, hy - 1.3, hz + 1.4), 6.7, c)
    if kind == "assassin":
        S.limb((-3, hy + 3, hz - 3), (3, hy + 3, hz - 3), 2.9, 2.9, tr)
        S.path([(2, hy - 5, hz), (4 + sway, hy - 12, hz - 4), (3 + sway, hy - 17, hz - 11)], 1.8, .9, tr)
    if kind != "villager":
        S.ball((0, hy - 2, hz + 8.2), 2.7, hair)
        S.ball((0, hy - 2, hz + 6), 1.9, tr)
    if L.get("loose") or kind == "mage":
        S.path([(0, hy - 5, hz + 1), (sway, hy - 7.5, hz - 9), (sway, hy - 7.5, hz - 20)], 4.6, 2, hair)
    if L.get("beard"):
        S.limb((0, hy + 4, hz - 4), (0, hy + 5.5, hz - 13), 3, 1, L["beard"])
    # cape
    if L["cape"]:
        flow = 4 + abs(legs[0]) * .7 + (1.2 * sn(phase * tau) if anim == "idle" else 0)
        rows = [(-6 + up(47), sh + 1, 7.5), (-9.5 - flow * .4, 34, 9.5), (-11 - flow, 20, 11.5), (-11.5 - flow * 1.7, 7, 13)]
        for (y0, z0, w0), (y1, z1, w1) in zip(rows, rows[1:]):
            for i in range(4):
                a, b = i / 2 - 1, (i + 1) / 2 - 1
                f = lambda k: 1.8 * (i % 2 if k == a else (i + 1) % 2)
                S.quad([(a * w0, y0 + f(a), z0), (b * w0, y0 + f(b), z0), (b * w1, y1 + f(b), z1), (a * w1, y1 + f(a), z1)], L["cape"])
        S.limb((-13, rows[3][0], 7), (13, rows[3][0], 7), .9, .9, tr)
    # weapons
    x, y, z = hr
    att = anim == "attack"
    if kind == "warrior":
        d = (.12, .75, .66) if not att else (0, math.cos(swing * .75 - .5), -math.sin(swing * .75 - .5))
        tip = lambda k: (x + d[0] * k, y + d[1] * k, z + d[2] * k)
        S.limb(tip(-4), tip(3), 1.2, 1.2, "5a3826")
        S.limb((x - 4, tip(4)[1], tip(4)[2]), (x + 4, tip(4)[1], tip(4)[2]), 1.4, 1.4, tr)
        S.limb(tip(5), tip(28), 1.9, 1.6, "dfe8f0")
        S.limb(tip(28), tip(32), 1.5, .6, "ffffff")
        if L.get("flame"):
            for k in range(6, 32, 2):
                q = tip(k)
                S.ball((q[0] + 1.8 * sn(k), q[1], q[2] + 1.8), 1.9 - k * .02, ("ff7a28", "ffb648", "ffe08a")[k // 2 % 3], True)
        a, b, e = hl
        n = 10
        for r, col in ((8.6, tr), (7.2, L["cape"])):
            for i in range(n * 2):
                t = i / n / 2 * tau
                S.ball((a - 2 - (0 if r > 8 else .9), b + math.cos(t) * r * .92, e + 3 + math.sin(t) * r), 1.7, col)
        for r in (5, 2.6, 0):
            for i in range(14):
                t = i / 14 * tau
                S.ball((a - 3, b + math.cos(t) * r, e + 3 + math.sin(t) * r), 2, L["cape"] if r else "ffd36a")
    elif kind == "archer":
        a, b, e = hl
        pts = [(a, b + 6 * math.cos(t / 6 * 1.45), e + 20 * math.sin(t / 6 * 1.45)) for t in range(-6, 7)]
        S.path(pts, 1.4, 1.4, "9a5f2e")
        nock = hr if aim else (a, b + .7, e)
        S.limb(pts[0], nock, .5, .5, "f3ead0")
        S.limb(nock, pts[-1], .5, .5, "f3ead0")
        if aim and phase < .75:
            S.limb(hr, (a, b + 12, e), .7, .7, "f3ead0")
        S.limb((5, -8, 32), (-3, -8, 48), 3, 3, "6d4329")
        for i in range(3):
            S.limb((-3 + i, -8, 49), (-5 + i * 1.5, -8, 55), .6, .9, ("f2f2f2", "d85a4a", "f2f2f2")[i])
    elif kind == "mage" or L.get("staff"):
        S.limb((x, y + 1, max(1, z - 28)), (x, y + 1, z + 25), 1.2, 1.2, "7d5030")
        for i in range(12):
            t = i / 12 * tau
            S.ball((x + 4.4 * math.cos(t), y + 1, z + 30 + 4.4 * math.sin(t)), 1.1, "e2b04c")
        if not L.get("staff"):
            S.ball((x, y + 1, z + 30), 3.3 if not att else 4.6, "7fe9ff", True)
            S.ball((x - 1, y + 2, z + 31), 1.4, "ffffff", True)
    elif kind == "assassin":
        for (x, y, z), s in ((hr, 1), (hl, -1)):
            S.limb((x, y - 2, z), (x, y + 3, z), 1.2, 1.2, "3a2a30")
            S.path([(x, y + 3, z), (x + s, y + 10, z + 2), (x + s * 2, y + 16, z + 6)], 1.7, .6, "e4ecf4")
    return S.image()
