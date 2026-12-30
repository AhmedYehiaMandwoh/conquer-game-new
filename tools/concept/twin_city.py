"""Concept art for Twin City. Usage: python twin_city.py OUTPUT.png"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art"))
from heroes import AX, AY, hero  # noqa: E402
from isokit import *  # noqa: E402,F403
from sculpt import Sculpt  # noqa: E402

GRAY = ["6d6e78", "7b7c84", "8a8a8f", "9a999b", "a8a6a5"]
SLATE = ["26344a", "2e3f58", "384c68", "455c79", "56708c"]
JADE = ["1f4a48", "28594f", "336b5c", "41806a", "57967a"]
GLOWS = []


def ground():
    u, v = (XX - OX) / 32, (YY - OY) / 16
    x, y = (u + v) / 2, (v - u) / 2
    n = noise(x * 1.3, y * 1.3, 1) * .6 + noise(x * 5, y * 5, 2) * .4
    g = ramp(["35592f", "3f6835", "4b783b", "598842", "6b9a4b"], n * .8 + h2(XX, YY // 2, 1) * .22)
    g = np.where((h2(XX // 2, YY // 2, 6) > .985)[..., None], ramp(["f4b6c6", "e491ae", "fddbe0"], h2(XX // 2, YY // 2, 8)), g)
    bx = np.floor(x * 1.25)
    yy = (y + (bx % 2) * .55) * .9
    by = np.floor(yy)
    fx, fy = x * 1.25 - bx, yy - by
    sl = ramp(["857d76", "908880", "9a928a", "a59d93", "afa79c"], h2(bx, by, 3) * .42 + noise(x * 5, y * 5, 4) * .38 + h2(XX, YY, 2) * .2)
    sl = np.where(((fx < .035) | (fy < .035))[..., None], sl * .6, np.where(((fx < .075) | (fy < .07))[..., None], sl * 1.1, sl))
    crack = np.abs(noise(x * 2.2, y * 2.2, 21) - .5) < .012
    sl = np.where((crack & (h2(bx, by, 14) > .6))[..., None], sl * .74, sl)
    sl = np.where(((noise(x * 1.1, y * 1.1, 31) > .7) & (h2(XX // 2, YY, 5) > .55) & ((fx < .1) | (fy < .1)))[..., None], C("5f7a48"), sl)
    m = np.maximum(np.abs(x), np.abs(y))
    band = (m > 2.95) & (m < 3.35)
    sl = np.where(band[..., None], ramp(["5d6470", "69707b", "757b85"], h2(np.floor(x * 2.5), np.floor(y * 2.5), 2)) * np.where((m < 3.0) | (m > 3.3), .62, 1)[..., None], sl)
    wob = (noise(x * 2.4, y * 2.4, 12) - .5) * .8
    lawn = (x + wob > 7.6) & (np.abs(y) + wob > 1.9) | (y + wob > 7.9) & (np.abs(x - .6) + wob > 1.8) | (x < -7.4) | (y < -7.4)
    lawn |= (np.hypot(x + 6.2, y - 2.9) + wob * .7 < 1.25) | (np.hypot(x - 3.1, y + 6.1) + wob * .7 < 1.15)
    col = np.where(lawn[..., None], g, sl)
    wat = (x > 9.2) & (x < 11.8)
    w = ramp(["1d5464", "236677", "2a7a87", "3b939a"], noise(x * 2, y * 3, 5) * .7 + h2(XX // 4, YY, 2) * .3)
    w = np.where((np.sin(y * 9 + noise(x * 4, y * 4, 3) * 7 + x * 3) > .88)[..., None], C("9adcd4"), w)
    col = np.where(wat[..., None], np.where((x < 9.8)[..., None], w * .7, w), col)
    edge = (x > 8.8) & (x <= 9.2)
    e = ramp(["96908b", "a8a19a", "b9b2a9"], h2(np.floor(y * 1.6), 1)) * np.where((y * 1.6 % 1) < .06, .6, 1)[..., None]
    img[:] = np.where(edge[..., None], e, col)
    # drifting petals
    for _ in range(420):
        a, b = rng.randrange(W), rng.randrange(H)
        img[b, a:a + rng.choice((1, 2))] = C(rng.choice(("f4b6c6", "e491ae", "fddbe0")))


def shadow(x0, y0, x1, y1, l):
    darken(polymask([proj(*p) for p in [(x0, y0), (x0 + l, y0 - l * .15), (x1 + l, y0 - l * .15), (x1 + l, y1 - l * .15), (x1, y1), (x0, y1)]]), .62)


def oval(x, y, rx, k=.6):
    sx, sy = proj(x, y)
    darken(((XX - sx) / rx) ** 2 + ((YY - sy) / (rx / 2)) ** 2 < 1, k)


def eaves(x0, y0, x1, y1, z, rise, cols, over=.62, lift=.5):
    """Sweeping hip-and-ridge roof: concave slopes and upturned corners."""
    t = roof(cols)
    ax, ay = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 + over, (y1 - y0) / 2 + over
    rl = max(.12, hx - hy + .15) if hx > hy else .12
    rw = max(.12, hy - hx + .15) if hy > hx else .12

    def pt(side, s, k):
        ex, ey = hx + (rl - hx) * k, hy + (rw - hy) * k
        zz = z - .12 + rise * (k ** 1.55 * .72 + k * .28) + lift * abs(s) ** 5 * (1 - k) ** 2.2
        flare = 1 + .05 * abs(s) ** 6 * (1 - k) ** 3
        return {"n": (ax + s * ex * flare, ay - ey * flare, zz), "s": (ax + s * ex * flare, ay + ey * flare, zz),
                "w": (ax - ex * flare, ay + s * ey * flare, zz), "e": (ax + ex * flare, ay - s * ey * flare, zz)}[side]
    N, K = 14, 9
    for side, sh in (("n", 1.05), ("w", 1.18), ("s", 1.05), ("e", .7)):
        half = hx if side in "ns" else hy
        slope = math.hypot(hy if side in "ns" else hx, rise)
        for j in range(K):
            for i in range(N):
                a, b, c, d = i / N * 2 - 1, (i + 1) / N * 2 - 1, j / K, (j + 1) / K
                face([pt(side, a, c), pt(side, b, c), pt(side, b, d), pt(side, a, d)],
                     [(a * half, c * slope), (b * half, c * slope), (b * half, d * slope)], t, sh * (.9 + .16 * c), None)
        rim = [proj(*pt(side, i / 24 * 2 - 1, 0)) for i in range(25)]
        if side in "se":
            for o, col in ((3, "231a22"), (2, "7d2f2a"), (1, "b04a38" if side == "s" else "8a382e"), (0, "d6a850" if side == "s" else "a37a3a")):
                line([(a, b + o) for a, b in rim], col)
        else:
            line(rim, "1c2434")
    for s, side in ((-1, "n"), (1, "n"), (-1, "s"), (1, "s")):
        hip = [proj(*pt(side, s, k / 12)) for k in range(13)]
        line([(a, b - 1) for a, b in hip], "1a2030", 5)
        line([(a, b - 2) for a, b in hip], C2[1], 3)
        line([(a - 1, b - 3) for a, b in hip], C2[0], 1)
        a, b = hip[0]
        d = 1 if a > proj(ax, ay)[0] else -1
        line([(a, b - 2), (a + 3 * d, b - 7), (a + 2 * d, b - 11)], "1a2030", 4)
        line([(a, b - 2), (a + 3 * d, b - 7), (a + 2 * d, b - 10)], "d6a850", 2)
    zt = z - .12 + rise
    A, B = ((ax - rl, ay, zt), (ax + rl, ay, zt)) if hx >= hy else ((ax, ay - rw, zt), (ax, ay + rw, zt))
    a, b = proj(*A), proj(*B)
    line([(a[0], a[1] - 2), (b[0], b[1] - 2)], "1a2030", 8)
    line([(a[0], a[1] - 3), (b[0], b[1] - 3)], C2[1], 5)
    line([(a[0], a[1] - 5), (b[0], b[1] - 5)], C2[0], 1)
    for (p, q), d in ((a, -1), (b, 1)):
        line([(p, q - 2), (p + 4 * d, q - 9), (p + 1 * d, q - 14)], "1a2030", 6)
        line([(p, q - 2), (p + 4 * d, q - 9), (p + 1 * d, q - 13)], "d6a850", 3)


C2 = ("a9b8c6", "6d8096")


def pavilion_wall(w, h, door):
    def t(u, v):
        U, V = np.floor(u * 32), np.floor(v * 32)
        WW, HH = int(w * 32), int(h * 32)
        n = max(3, round(w / 1.05)) | 1
        bay = WW / n
        i, lx = np.floor(U / bay), U % bay
        col = ramp(["5a2620", "682d24", "76342a"], h2(np.floor(U / 4), 3) * .7 + h2(U, V) * .3)
        lat = (lx > 6) & (lx < bay - 4) & (V > 17) & (V < HH - 17)
        lit = ramp(["b8702e", "e0a045", "f6c768", "ffe3a0"], (V - 17) / (HH - 30) * .55 + noise(U / 9, V / 9, 3) * .5)
        g = ((U + V) % 8 < 1.5) | ((U - V) % 8 < 1.5) | (V % 16 < 1.5)
        col = np.where(lat[:, None], np.where(g[:, None], C("4a1f1a"), lit), col)
        if door:
            dm = np.abs(i - n // 2) < 1
            dr = ramp(["4a2a1e", "5a3424", "6a402c"], h2(np.floor(lx / 4), 5))
            dr = np.where(((V % 18 < 1.5) | (np.abs(lx - bay / 2) < 1.2))[:, None], dr * .55, dr)
            dr = np.where((((lx - bay / 2) ** 2 + (V - 30) ** 2 > 9) & ((lx - bay / 2) ** 2 + (V - 30) ** 2 < 22))[:, None], C("e0b04a"), dr)
            col = np.where((dm & (V < HH - 17) & (lx > 5))[:, None], dr, col)
        pil = (lx < 5) | (U > WW - 6)
        pc = np.where((U > WW - 6), U - WW + 6, lx)
        col = np.where(pil[:, None], np.array([C("d8584a"), C("c23c34"), C("a52f2c"), C("8a2626"), C("6d1f22"), C("6d1f22")])[np.clip(pc.astype(int), 0, 5)], col)
        col = np.where((pil & (V < 6))[:, None], C("b9b2a9"), col)
        fr = V > HH - 13
        pat = ramp(["1f5a6a", "2b7a80", "d6a850", "a8342e"], h2(np.floor(U / 5), np.floor(V / 4), 6))
        col = np.where(fr[:, None], np.where((V % 12 < 2)[:, None], C("d6a850"), pat), col)
        return col * np.where(V > HH - 9, .62, np.where(V > HH - 15, .82, 1))[:, None]
    return t


def steps(x0, x1, y, z, n=4, axis="s"):
    st = stone(["98918b", "a8a099", "b8b0a7"], 18, 9)
    for i in range(n):
        k = z * (n - i) / n
        if axis == "s":
            box(x0, y, x1, y + .28 * (i + 1), 0, k, st) if 0 else None
    for i in range(n):
        a = y + .28 * i
        k = z * (n - i) / (n + 1)
        if axis == "s":
            box(x0, a, x1, a + .28, 0, k, st)
        else:
            box(a, x0, a + .28, x1, 0, k, st)


def rail(a, b, z=0.0, hgt=.42):
    """Stone balustrade between two ground points along an axis."""
    st = stone(["9c958e", "aca59d", "bcb4ab"], 12, 6)
    x0, y0 = min(a[0], b[0]) - .06, min(a[1], b[1]) - .06
    x1, y1 = max(a[0], b[0]) + .06, max(a[1], b[1]) + .06
    L = max(x1 - x0, y1 - y0)

    def panel(u, v):
        U, V = np.floor(u * 32), np.floor(v * 32)
        hole = (U % 14 > 3) & (U % 14 < 12) & (V > 3) & (V < 9)
        return np.where(hole[:, None], C("5a5a62"), st(u, v))
    box(x0, y0, x1, y1, z, z + hgt, panel, st)
    n = max(1, round(L / 1.1))
    for i in range(n + 1):
        px, py = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
        box(px - .11, py - .11, px + .11, py + .11, z, z + hgt + .14, st)
        sx, sy = proj(px, py, z + hgt + .2)
        blob(sx, sy, 3.4, ["6d6a6c", "9c958e", "c4bcb2", "ded7cc"], int(sx))


def lantern(x, y, z, r=6):
    sx, sy = proj(x, y, z)
    line([(sx, sy - r - 7), (sx, sy)], "2a1d24")
    e = ((XX - sx) / r) ** 2 + ((YY - sy) / (r * .92)) ** 2
    m = e < 1
    rib = np.abs(np.sin((XX - sx) / r * 4.2))
    img[e < 1.45] = C("3a1216")
    img[m] = ramp(["a81e22", "d83a2c", "f4683a", "ffb060"], (1 - e) * .75 + rib * .2)[m]
    for d in (-r, r - 1):
        img[int(sy + d):int(sy + d) + 2, int(sx) - 3:int(sx) + 4] = C("e0b04a")
    img[int(sy + r + 1):int(sy + r + 7), int(sx)] = C("e8b84a")
    GLOWS.append((sx, sy, 30, "ff6a30", .38))


def hall(x0, y0, x1, y1, h, rise, plat, cols, side, sign=None, tier=0):
    st = stone(["8a847f", "99928b", "a8a199"], 16, 8)
    shadow(x0 - .4, y0 - .4, x1 + .5, y1 + .5, 1.2)
    o = .5
    box(x0 - o, y0 - o, x1 + o, y1 + o, 0, plat, st, stone(["a39c94", "b0a9a0", "bdb5ab"], 22, 12))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if side == "s":
        steps(mx - .7, mx + .7, y1 + o, plat)
    else:
        steps(my - .7, my + .7, x1 + o, plat, axis="e")
    a, b = x1 - x0, y1 - y0
    z = plat + h
    walls(x0, y0, x1, y1, plat, z, pavilion_wall(a, h, side == "s"), pavilion_wall(b, h, side == "e"))
    eaves(x0, y0, x1, y1, z, rise, cols)
    if tier:
        k = .24
        X0, X1, Y0, Y1 = x0 + a * k, x1 - a * k, y0 + b * k, y1 - b * k
        z2 = z + rise * .42
        walls(X0, Y0, X1, Y1, z2, z2 + tier, pavilion_wall(X1 - X0, tier, False), pavilion_wall(Y1 - Y0, tier, False))
        eaves(X0, Y0, X1, Y1, z2 + tier, rise * .8, cols, .55, .48)
    for k in (.06, .94):
        lantern(x0 + a * k, y1 + .62, z - .42)
        lantern(x1 + .62, y0 + b * k, z - .42)
    if sign:
        p = (mx, y1 + .66, z - .3) if side == "s" else (x1 + .66, my, z - .3)
        sx, sy = map(int, proj(*p))
        d = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
        q = ImageDraw.Draw(d)
        q.rectangle((sx - 15, sy - 10, sx + 15, sy + 10), fill="#7a1f22", outline="#241614")
        q.rectangle((sx - 13, sy - 8, sx + 13, sy + 8), outline="#e0b04a")
        icon(q, sign, sx, sy)
        img[:] = np.array(d, np.float32)


def icon(q, kind, x, y):
    if kind == "sword":
        q.line((x - 6, y + 4, x + 6, y - 5), fill="#f0f4f6", width=2)
        q.line((x - 6, y, x - 2, y + 5), fill="#e0a83c", width=2)
    elif kind == "shield":
        q.polygon((x - 5, y - 5, x + 5, y - 5, x + 5, y + 1, x, y + 6, x - 5, y + 1), fill="#5fa3b5", outline="#f0e2b0")
    elif kind == "potion":
        q.ellipse((x - 4, y - 2, x + 4, y + 6), fill="#e0506a", outline="#ffe0e0")
        q.rectangle((x - 1, y - 6, x + 1, y - 2), fill="#f0e2b0")
    elif kind == "chest":
        q.rectangle((x - 6, y - 4, x + 6, y + 5), fill="#a8692f", outline="#ffd97a")
        q.rectangle((x - 1, y - 1, x + 1, y + 2), fill="#ffe9a0")


def stall(x, y, c1, c2, seed):
    oval(x + .2, y, 56, .66)
    box(x - .8, y - .5, x + .8, y + .5, 0, .75, PLANK)
    for i in range(9):
        for j in range(4):
            sx, sy = proj(x - .68 + i * .17, y - .36 + j * .24, .8)
            blob(sx, sy, 3.6, [["5d1f24", "b5353a", "e8644f"], ["6a4a14", "d59a2c", "ffd866"], ["274d22", "5c9a3a", "a7d35c"]][(i // 3 + seed) % 3], seed + i)
    for px, py in ((-.85, -.6), (.85, -.6), (-.85, .6), (.85, .6)):
        a, b = proj(x + px, y + py), proj(x + px, y + py, 1.85)
        line([a, b], "3d261f", 3)
    st = lambda u, v: np.where((np.floor(u * 4.4) % 2 == 0)[:, None], C(c1), C(c2)) * (1 - .12 * h2(np.floor(u * 32), np.floor(v * 32)))[:, None]
    A, B, o = 1.02, .8, 2.3
    face([(x - A, y - B, 1.8), (x + A, y - B, 1.8), (x + A, y, o), (x - A, y, o)], [(0, 0), (2 * A, 0), (2 * A, 1)], st, .9)
    face([(x - A, y + B, 1.8), (x + A, y + B, 1.8), (x + A, y, o), (x - A, y, o)], [(0, 0), (2 * A, 0), (2 * A, 1)], st, 1.05)
    face([(x + A, y + B, 1.8), (x + A, y - B, 1.8), (x + A, y, o)], [(0, 0), (1.6, 0), (.8, .5)], flat([c2, c2]), .7)
    face([(x - A, y + B, 1.62), (x + A, y + B, 1.62), (x + A, y + B, 1.8), (x - A, y + B, 1.8)], [(0, 0), (2 * A, 0), (2 * A, .2)], st, .84)


def barrel(x, y):
    oval(x + .08, y, 13)
    revolve(x, y, 0, [.2 + .05 * math.sin(i / 21 * math.pi) for i in range(22)],
            lambda u, v: np.where((np.floor(v * 32) % 9 == 3)[:, None], C("4a464c"), ramp(["6d4327", "81522f", "946238"], h2(np.floor(u * 14), 1))),
            flat(["8a5b35", "9c6b40"]))


def crate(x, y, s=.42, z=0):
    if not z:
        oval(x + .1, y, 20)
    box(x - s / 2, y - s / 2, x + s / 2, y + s / 2, z, z + s, PLANK)


def city_wall():
    t = stone(GRAY, 16, 9)
    for i in range(2):
        def b(a0, a1, z0, z1, d0=-8.4, d1=-7.6, tex=t):
            box(*((a0, d0, a1, d1) if i else (d0, a0, d1, a1)), z0, z1, tex)
        b(-7.6, 18, 0, 2.3)
        b(-7.6, 18, 2.3, 2.5, -8.5, -7.45, stone(["6d2a28", "7d322c", "8d3c32"], 24, 6))
        a0 = -7.6
        r = roof(SLATE)
        if i:
            face([(a0, -7.3, 2.45), (18, -7.3, 2.45), (18, -8, 2.95), (a0, -8, 2.95)], [(0, 0), (25.6, 0), (25.6, .8)], r)
        else:
            face([(-7.3, 18, 2.45), (-7.3, a0, 2.45), (-8, a0, 2.95), (-8, 18, 2.95)], [(0, 0), (25.6, 0), (25.6, .8)], r, .72)
        p = [proj(a0, -8, 2.97), proj(18, -8, 2.97)] if i else [proj(-8, a0, 2.97), proj(-8, 18, 2.97)]
        line(p, "1a2030", 5)
        line([(a, b - 1) for a, b in p], C2[1], 3)


def pond():
    x = 2.45
    st = stone(["98918b", "a8a099", "b8b0a7"], 18, 9)
    shadow(-x, -x, x, x, .5)
    box(-x, -x, x, x, 0, .16, st)
    water = lambda u, v: np.where((np.sin(np.hypot(u - 3.5, v - 1.5) * 15 + noise(u * 3, v * 3) * 5) > .9)[:, None], C("8fdccb"),
                                  ramp(["15504f", "1b625d", "22766c", "2f8c7c", "46a390"], noise(u * 1.6, v * 1.6, 3) * .75 + noise(u * 7, v * 7, 4) * .25))
    q = 2.2
    face([(-q, -q, .16), (q, -q, .16), (q, q, .16), (-q, q, .16)], [(0, 0), (2 * q, 0), (2 * q, 2 * q)], water)
    rail((-2.32, -2.32), (2.32, -2.32), .16)
    rail((-2.32, -2.32), (-2.32, 2.32), .16)
    r = random.Random(5)
    for a, b, f in ((-1.7, .5, 1), (-1.5, 1.4, 0), (-.7, 1.75, 1), (.5, 1.8, 0), (1.5, 1.6, 1), (1.85, .8, 0), (-1.8, -.6, 0), (-.2, 1.9, 0), (1.9, -1.8, 1), (.3, -1.9, 0), (-1.2, 1.8, 0)):
        sx, sy = proj(a, b, .18)
        w = r.randint(8, 12)
        d = np.hypot((XX - sx) / w, (YY - sy) / (w * .5))
        an = np.arctan2(YY - sy, XX - sx)
        m = (d < 1) & (np.abs(an - .6) > .3)
        img[(d < 1.18) & ~m] *= .75
        img[m] = ramp(["2c6a35", "3b8040", "55994a", "7ab85a"], .9 - d * .5 - (np.abs(np.sin(an * 4)) < .16) * .4)[m]
        if f:
            for k, (n, rr, c) in enumerate(((9, 7, "d8638f"), (7, 5, "ee92b4"), (5, 3, "ffd3e0"))):
                for i in range(n):
                    t = i / n * 2 * math.pi
                    blob(sx + math.cos(t) * rr, sy - 4 - k * 1.5 + math.sin(t) * rr * .45 - rr * .15, 2.7, [c, c, "fff0f4"], i)
            blob(sx, sy - 7, 1.9, ["f0c040", "ffe890"], 1)
    dragon()
    rail((-2.32, 2.32), (2.32, 2.32), .16)
    rail((2.32, 2.32), (2.32, -2.32), .16)


def dragon():
    """Coiled stone dragon, sculpted from spheres along one spline."""
    ST, DK, LT = "9d9b98", "6f6e72", "c9c4ba"
    S = Sculpt(260, 240, 130, 190)
    # Sculpt space with yaw 0: -X is screen right, Y is toward the viewer.
    for i, (rr, z) in enumerate(((33, 0), (33, 6), (28, 10))):
        for k in range(110):
            t = k / 110 * 2 * math.pi
            for q in (1, .7, .35, 0):
                S.ball((math.cos(t) * rr * q, math.sin(t) * rr * q, z), 5, ("7b797c", "8a888a", "97948f")[(i + k // 9) % 3])
    ctl = [(44, -8, 17), (34, 18, 15)]
    for k in range(17):
        t = 1.0 + k / 16 * 2.35 * math.pi
        ctl.append((math.cos(t) * (27 - k * .55), math.sin(t) * (25 - k * .55), 20 + k * 1.75))
    ctl += [(24, -8, 58), (22, 2, 74), (10, 6, 90), (-6, 6, 100), (-20, 7, 103)]
    P = [np.array(p, float) for p in ctl]
    pts = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(14):
            t = j / 14
            pts.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    n = len(pts)
    for i, p in enumerate(pts):
        k = i / n
        r = 3 + 8.2 * min(1, k * 3.2) - 2.4 * max(0, k - .75) * 4
        S.ball(p, r, ST if i % 5 else DK)
        nx = pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]
        nx = nx / (np.linalg.norm(nx) + 1e-6)
        if i % 5 == 2:  # scale rows
            side = np.cross(nx, [0, 0, 1])
            side /= np.linalg.norm(side) + 1e-6
            up = np.cross(side, nx)
            for q in range(-4, 5):
                o = side * math.sin(q * .42) + up * math.cos(q * .42)
                S.ball(p + o * r * .93, 1.9, LT if q % 2 else ST)
        if i % 9 == 0 and k > .08:  # dorsal spikes
            up = np.array([0, 0, 1.0]) if k < .72 else np.array([.75, -.2, .62])
            S.limb(p + up * r * .8, p + up * (r + 8) - nx * 3, 2.6, .6, LT)
    # head, looking screen-right
    h = np.array([-26, 8, 103.])
    a = lambda x, y, z: tuple(h + np.array([-x, y, z]))
    S.ball(a(0, 0, 0), 10, ST)
    S.limb(a(4, 0, 3), a(25, 0, 0), 7.5, 4.6, ST)
    S.ball(a(27, 0, 2.5), 4.4, LT)
    S.limb(a(3, 0, -7), a(20, 0, -14), 5, 2.8, ST)
    S.limb(a(9, 0, -4), a(19, 0, -9), 3.4, 2, "7a2f34")
    for s in (-1, 1):
        S.limb(a(23, s * 4, -2), a(23, s * 4, -8), 1.5, .5, "f4efe2")
        S.limb(a(14, s * 4.6, -2), a(14, s * 4.6, -6), 1.2, .5, "f4efe2")
        S.ball(a(8, s * 6, 7), 3.6, LT)
        S.ball(a(9.5, s * 7.6, 6), 1.7, "ffcf5a", True)
        S.path([a(-2, s * 5, 8), a(-12, s * 8, 17), a(-24, s * 9, 20), a(-33, s * 9, 29)], 3, .7, LT)
        S.limb(a(-13, s * 8, 17), a(-17, s * 9, 28), 1.8, .6, LT)
        S.path([a(26, s * 4, 1), a(35, s * 9, 6), a(41, s * 11, -2), a(48, s * 13, 3)], 1.2, .6, LT)
        for q in range(5):
            S.path([a(-4, s * 7, 4 - q * 4), a(-15, s * 11, 5 - q * 5.5), a(-24 + q * 2, s * 12, 2 - q * 7)], 3, .7, ST if q % 2 else LT)
    S.path([a(6, 0, -13), a(6, 1, -22), a(0, 2, -28)], 2.8, .6, LT)
    # forelegs and claws
    for s, y in ((1, 24), (-1, 20)):
        S.path([(s * 18, y - 6, 40), (s * 27, y + 5, 34), (s * 27, y + 9, 20)], 5, 3.4, ST)
        for q in (-1, 0, 1):
            S.limb((s * 27 + q * 3, y + 10, 18), (s * 27 + q * 5, y + 16, 13), 1.9, .6, LT)
    im = S.image()
    sx, sy = proj(-.15, -.15, .2)
    sx, sy = int(sx) - 130, int(sy) - 190
    m = im[..., 3] > 0
    img[sy:sy + 240, sx:sx + 260][m] = im[..., :3][m]
    # water arc from the mouth
    px, py = sx + 130 + 46, sy + 190 - 88
    r = random.Random(2)
    for k in range(260):
        t = k / 259
        X, Y = px + 40 * t ** .62, py + 99 * t ** 1.75
        w = 3 + 5 * t
        for o in range(int(-w), int(w) + 1):
            c = "f2ffff" if r.random() < .3 else ("a8e8f0" if o < w * .3 else "5fc0d8")
            if r.random() < .93:
                img[int(Y), int(X + o)] = C(c) * .85 + img[int(Y), int(X + o)] * .15
    fx, fy = px + 40, py + 99
    d = np.hypot((XX - fx) / 26, (YY - fy) / 12)
    m = (np.abs(np.sin(d * 7)) > .72) & (d < 1)
    img[m] = C("d8f8f4")
    for _ in range(80):
        img[int(fy - abs(r.gauss(0, 6))), int(fx + r.gauss(0, 11))] = C("ffffff")


def portal(x, y):
    st = stone(["6d6a84", "7c7993", "8d8aa3"], 10, 5)
    oval(x, y, 58, .7)
    revolve(x, y, 0, [1.0] * 6, st, flat(["8d8aa3", "9c99b0"]))
    revolve(x, y, .19, [.78] * 5, st, flat(["57d0d8", "7fe6e4", "49b9cf"]))
    sx, sy = proj(x, y, .3)
    cy = sy - 32
    d, a = np.hypot((XX - sx) / 21, (YY - cy) / 33), np.arctan2(YY - cy, XX - sx)
    core = d < .86
    img[core] = ramp(["2b2f7a", "3a55b0", "3f8fd0", "56cfe0", "b6fbf2"], (np.sin(a * 3 + d * 13) * .5 + .5) * .7 + (1 - d) * .4)[core]
    m = (d >= .86) & (d < 1.14)
    img[m] = ramp(["4b4862", "6d6a84", "8d8aa3", "aeabc0"], .55 - (XX - sx) / 60 - (YY - cy) / 90 + (h2(np.floor(a * 4), 1) - .5) * .3)[m]
    img[m & (np.abs((a * 4) % 1) < .12)] = C("2f2c42")
    GLOWS.append((sx, cy, 72, "3fb8e0", .5))


def post(x, y):
    """Stone garden lantern."""
    oval(x, y, 13)
    st = stone(["7d7a7a", "8f8b88", "a19c97"], 8, 5)
    revolve(x, y, 0, [.24] * 5 + [.11] * 22 + [.22] * 4, st, flat(["a19c97", "b3aea8"]))
    sx, sy = map(int, proj(x, y, .97))
    img[sy - 13:sy + 1, sx - 6:sx + 7] = C("5a5658")
    img[sy - 11:sy - 1, sx - 4:sx + 5] = C("ffd27a")
    img[sy - 11:sy - 1, sx] = C("5a5658")
    revolve(x, y, 1.36, [.34, .33, .28, .22, .17, .12, .08, .06, .06, .04], flat(["6d6a6c", "8a8683"]))
    GLOWS.append((sx, sy - 6, 40, "ffb050", .4))


def bridge():
    t = stone(["9c948c", "aba298", "bab1a5"], 14, 7)
    box(8.4, -1.4, 12.2, 1.4, -.2, .4, t, stone(["9a938b", "a8a097", "b5ada3"], 20, 11))
    rail((8.5, -1.3), (12.1, -1.3), .4)
    return lambda: rail((8.5, 1.3), (12.1, 1.3), .4)


def aura(x, y, col, r=30):
    sx, sy = proj(x, y)
    d, a = np.hypot(XX - sx, (YY - sy) * 2), np.arctan2((YY - sy) * 2, XX - sx)
    for R, w in ((r, 1.7), (r * .74, 1.1)):
        img[np.abs(d - R) < w] = C(col)
    img[(np.abs(d - r * .87) < 2.2) & ((a * 12 / math.pi) % 2 < .8)] = C("ffffff")
    GLOWS.append((sx, sy, r * 1.6, col, .5))


def person(x, y, kind, yaw, look=None, ring=None, anim="idle", phase=0):
    oval(x, y, 17, .55)
    if ring:
        aura(x, y, ring)
    a = hero(kind, anim, phase, yaw, look)
    sx, sy = proj(x, y)
    sx, sy = int(sx) - AX, int(sy) - AY
    m = a[..., 3] > 0
    ys, xs = np.nonzero(m)
    ok = (ys + sy >= 0) & (ys + sy < H) & (xs + sx >= 0) & (xs + sx < W)
    img[ys[ok] + sy, xs[ok] + sx] = a[ys[ok], xs[ok], :3]


NPC = dict(long=True, loose=False)
SELF = "#6fc4ff"
PEOPLE = [  # x, y, name, colour, kind, yaw, look, ring, anim, phase
    (3.75, 3.55, "Valtronic", SELF, "warrior", .6, dict(cloth="24458a", cape="2c5cc0", trim="e0c070", metal="aebccc"), "58b8ff", "idle", 0),
    (4.15, -.35, "Seraphine", "#ffffff", "mage", .5, dict(cloth="8a4ab0", hair="2a1c30", trim="f0d8f0", loose=True), None, "idle", 0),
    (-.9, 3.75, "Kestrel", "#ffffff", "archer", -.8, None, None, "walk", .25),
    (6.55, 3.0, "Nightveil", "#ffffff", "assassin", .8, None, None, "walk", .25),
    (2.6, 5.3, "Roderic", "#ffffff", "warrior", 3.6, dict(flame=True), None, "walk", .25),
    (-2.75, .9, "Guild Master", "#6dff7c", "villager", -.6, dict(NPC, cloth="3558b0", trim="f0f0f0"), None, "idle", 0),
    (-1.95, 5.75, "Blacksmith", "#6dff7c", "villager", -.5, dict(cloth="7a4a2c", trim="3a2a24", hair="3a2a22", cape=None, long=False), None, "idle", 0),
    (1.15, -2.95, "Warehouse", "#6dff7c", "villager", .2, dict(NPC, cloth="2f7a62", trim="e8d8a0", hair="2a2024"), None, "idle", 0),
    (6.35, -1.55, "Quest Elder", "#6dff7c", "villager", .6, dict(NPC, cloth="8a5a34", trim="efe0bc", hair="eceae4", beard="f2f0ea", staff=True), None, "idle", 0),
]


def scene():
    ground()
    city_wall()
    near = bridge()
    objs = []
    add = lambda d, f, *a, **kw: objs.append((d, lambda: f(*a, **kw)))
    add(-6, hall, -6.7, -3.5, -4.0, -.3, 1.75, 1.25, .5, SLATE, "e", None, .8)
    add(-5.9, hall, -2.2, -6.5, 1.5, -4.2, 1.75, 1.35, .3, SLATE, "s", "chest")
    add(-.6, hall, -6.5, 4.7, -3.7, 6.9, 1.7, 1.25, .3, SLATE, "e", "sword")
    add(-.7, hall, 4.6, -6.4, 7.3, -3.7, 1.7, 1.25, .3, JADE, "s", "shield")
    B, P = GREEN, BLOSSOM
    for i, (x, y, s, c) in enumerate([(-6.2, 2.9, 1.0, P), (-5.7, 9.4, 1.2, B), (-3.9, 9.6, 1.1, P), (-2.5, 9.0, .9, B), (3.1, -6.2, 1.05, P), (8.6, -5.7, 1.2, B), (9.0, -3.2, .9, P),
                                      (-1.0, 9.9, 1.2, P), (3.2, 9.6, 1.0, B), (12.7, -2.9, 1.2, P), (12.6, 2.6, 1.15, P), (13.5, .9, 1.1, B), (11.9, 4.2, 1.0, B), (8.0, 3.2, .75, P), (-6.9, -5.6, 1.1, B), (-4.6, -6.6, 1.1, P)]):
        add(x + y, oval, x + .25, y, 34 * s)
        add(x + y + .01, tree, x, y, s, c, 20 + i)
    add(0, pond)
    add(6.2, portal, 6.3, .7)
    add(5.2, stall, -.2, 6.0, "d8a05a", "e6b878", 0)
    add(8.9, stall, 1.5, 7.2, "3a55a8", "4a68bc", 1)
    for x, y in ((-2.4, 7.0), (-2.9, 6.9), (5.0, -2.7), (.3, 7.4)):
        add(x + y, barrel, x, y)
    for x, y in ((-2.1, 6.6), (4.6, -2.5), (-1.6, 6.9)):
        add(x + y, crate, x, y)
    for x, y in ((-3.1, 3.1), (3.1, -3.1), (3.2, 3.2), (-3.1, -3.1), (8.2, 1.7), (8.2, -1.7)):
        add(x + y, post, x, y)
    for x, y, _, _, *r in PEOPLE:
        add(x + y, person, x, y, *r)
    add(11, near)
    for _, f in sorted(objs, key=lambda o: o[0]):
        f()


# ---------------------------------------------------------------- HUD
def hud(im):
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    f = ImageFont.truetype("tahoma.ttf", 11)
    fb = ImageFont.truetype("tahomabd.ttf", 11)

    def text(x, y, s, col="#f3e6c8", font=f, anchor="la", edge="#120c12"):
        d.text((x, y), s, col, font, anchor, stroke_width=1 if edge else 0, stroke_fill=edge)

    def panel(x0, y0, x1, y1, alpha=205, title=None):
        o = Image.new("RGB", (x1 - x0, y1 - y0), "#1c1721")
        im.paste(Image.blend(im.crop((x0, y0, x1, y1)), o, alpha / 255), (x0, y0))
        d.rectangle((x0, y0, x1 - 1, y1 - 1), outline="#120c12")
        d.rectangle((x0 + 1, y0 + 1, x1 - 2, y1 - 2), outline="#a87b38")
        d.rectangle((x0 + 2, y0 + 2, x1 - 3, y1 - 3), outline="#4a3420")
        for a, b in ((x0, y0), (x1 - 5, y0), (x0, y1 - 5), (x1 - 5, y1 - 5)):
            d.rectangle((a, b, a + 4, b + 4), fill="#e0b04a", outline="#5a3a1a")
        if title:
            d.rectangle((x0 + 5, y0 + 4, x1 - 6, y0 + 17), fill="#3a2a30")
            text((x0 + x1) // 2, y0 + 5, title, "#ffd97a", fb, "ma")

    def bar(x0, y0, w, h, k, a, b, s=None):
        d.rectangle((x0, y0, x0 + w, y0 + h), fill="#140e14", outline="#6b4c28")
        d.rectangle((x0 + 1, y0 + 1, x0 + 1 + int((w - 2) * k), y0 + h - 1), fill=b)
        d.rectangle((x0 + 1, y0 + 1, x0 + 1 + int((w - 2) * k), y0 + h // 2 - 1), fill=a)
        if s:
            text(x0 + w // 2, y0 + h // 2, s, "#ffffff", f, "mm")

    for p in PEOPLE:
        sx, sy = proj(p[0], p[1])
        text(int(sx), int(sy) - 87, p[2], p[3], fb, "ma")

    # player frame with a round portrait
    panel(44, 10, 226, 66)
    text(80, 15, "Valtronic", "#ffffff", fb)
    text(218, 15, "Lv.24", "#ffd97a", fb, "ra")
    bar(76, 30, 143, 13, .82, "#e8564a", "#a82c30", "HP 1148 / 1400")
    bar(76, 46, 143, 13, .64, "#4a9ae0", "#2560a8", "MP 205 / 320")
    d.ellipse((6, 4, 76, 74), fill="#120c12")
    d.ellipse((7, 5, 75, 73), fill="#a87b38")
    d.ellipse((9, 7, 73, 71), fill="#e0b04a")
    m = Image.new("1", (60, 60))
    ImageDraw.Draw(m).ellipse((0, 0, 59, 59), fill=1)
    im.paste(PORTRAIT, (11, 9), m)
    d.ellipse((11, 9, 71, 69), outline="#3a2418", width=2)

    # minimap
    src = im.copy()
    panel(812, 8, 952, 134, title="Twin City")
    mm = src.crop((235, 80, 810, 498)).resize((128, 93), Image.BILINEAR).quantize(32).convert("RGB")
    im.paste(mm, (818, 27))
    for i, p in enumerate(PEOPLE):
        sx, sy = proj(p[0], p[1])
        a, b = 818 + (sx - 235) * 128 / 575, 27 + (sy - 80) * 93 / 418
        c = "#6fc4ff" if i == 0 else "#6dff7c" if p[4] == "villager" else "#ffffff"
        d.rectangle((a - 1, b - 1, a + 1, b + 1), fill=c, outline="#120c12")
    text(882, 121, "(212, 187)", "#d8ccb4", f, "ms")

    # quest tracker
    panel(790, 142, 952, 226, 170, "Quests")
    text(798, 162, "Wolves at the Gate", "#ffd97a", fb)
    text(804, 175, "Wild Wolf slain  7 / 10")
    text(798, 192, "The Silent Forge", "#ffd97a", fb)
    text(804, 205, "Speak with Borin", "#a8f0a0")

    # chat
    panel(8, 406, 298, 532, 190)
    for i, (n, c) in enumerate((("All", "#ffd97a"), ("Local", "#b8a890"), ("Party", "#b8a890"), ("Guild", "#b8a890"), ("Whisper", "#b8a890"))):
        text(18 + i * 52, 411, n, c, fb if i == 0 else f)
    d.line((12, 426, 293, 426), fill="#6b4c28")
    for i, (t, c) in enumerate((("[System] Welcome to Twin City.", "#ffd45e"), ("[Global] Seraphine: LF2M Ancient Ruins", "#ffb070"), ("[Local] Kestrel: selling Oak Longbow", "#f3e6c8"),
                                ("[Party] Roderic: meet at the portal", "#8fd0ff"), ("[Local] Finn: where is the trainer?", "#f3e6c8"))):
        text(16, 430 + i * 15, t, c)
    d.rectangle((14, 510, 291, 525), fill="#120c12", outline="#6b4c28")
    text(19, 511, "Press Enter to chat...", "#8a7c6a", edge=None)

    # hotbar
    panel(316, 470, 664, 532, 225)
    bar(324, 520, 332, 6, .47, "#f0c850", "#b08020")
    for i in range(8):
        x = 326 + i * 41
        d.rectangle((x, 478, x + 36, 514), fill="#2a2230", outline="#c08c40")
        d.rectangle((x + 2, 480, x + 34, 512), fill=["#5a2420", "#5a3a1c", "#234a5a", "#4a2a5a", "#5a2420", "#5a1f2a", "#1f3a5a", "#241d29"][i])
        X, Y = x + 18, 497
        if i == 0:
            d.line((X - 10, Y + 10, X + 10, Y - 10), fill="#f0f4f6", width=3); d.line((X - 10, Y + 2, X - 2, Y + 10), fill="#e0a83c", width=3)
        elif i == 1:
            for k in (0, 5, 10):
                d.arc((X - 14 + k, Y - 12, X + 8 + k, Y + 12), 280, 80, fill=["#ff8a3c", "#ffc05a", "#fff0b0"][k // 5], width=2)
        elif i == 2:
            d.polygon((X - 10, Y - 10, X + 10, Y - 10, X + 10, Y + 1, X, Y + 12, X - 10, Y + 1), fill="#5fb3c5", outline="#e8f8f8")
        elif i == 3:
            for k in range(8):
                d.line((X, Y, X + 12 * math.cos(k * .785), Y + 12 * math.sin(k * .785)), fill="#e0a0ff", width=2)
            d.ellipse((X - 4, Y - 4, X + 4, Y + 4), fill="#ffffff")
        elif i == 4:
            d.polygon((X, Y - 13, X + 9, Y + 3, X + 5, Y + 11, X - 5, Y + 11, X - 9, Y + 3), fill="#f07030"); d.polygon((X, Y - 3, X + 4, Y + 5, X, Y + 11, X - 4, Y + 5), fill="#ffe080")
        elif i in (5, 6):
            d.ellipse((X - 9, Y - 4, X + 9, Y + 13), fill=["#e0405a", "#3f8ae0"][i - 5], outline="#f0f0f0"); d.rectangle((X - 3, Y - 12, X + 3, Y - 4), fill="#d8c8a0"); d.rectangle((X - 5, Y, X - 3, Y + 4), fill="#ffffff")
            text(x + 34, 502, ["15", "9"][i - 5], "#ffffff", f, "ra")
        text(x + 4, 479, str(i + 1), "#ffe9a0", f)
    # round menu buttons
    names = ("Bag", "Skills", "Hero", "Party", "Guild", "Menu")
    for i, n in enumerate(names):
        x, y = 698 + i * 46, 503
        d.ellipse((x - 20, y - 20, x + 20, y + 20), fill="#120c12")
        d.ellipse((x - 19, y - 19, x + 19, y + 19), fill="#c08c40")
        d.ellipse((x - 16, y - 16, x + 16, y + 16), fill="#2c2230", outline="#4a3420")
        if n == "Bag":
            d.ellipse((x - 9, y - 6, x + 9, y + 10), fill="#9a6234", outline="#4a2a18"); d.rectangle((x - 5, y - 10, x + 5, y - 5), fill="#7a4a28", outline="#4a2a18"); d.rectangle((x - 2, y - 1, x + 2, y + 4), fill="#f0c050")
        elif n == "Skills":
            d.polygon((x - 11, y - 7, x, y - 4, x, y + 9, x - 11, y + 6), fill="#f0e4c4", outline="#6a4a2a"); d.polygon((x + 11, y - 7, x, y - 4, x, y + 9, x + 11, y + 6), fill="#d8c69c", outline="#6a4a2a"); d.line((x - 8, y - 2, x - 3, y), fill="#8a6a4a"); d.line((x - 8, y + 2, x - 3, y + 4), fill="#8a6a4a")
        elif n == "Hero":
            d.pieslice((x - 10, y - 12, x + 10, y + 10), 180, 360, fill="#b4c0cc", outline="#4a5058"); d.rectangle((x - 10, y - 1, x + 10, y + 8), fill="#8a98a6"); d.rectangle((x - 6, y, x + 6, y + 2), fill="#1a1620"); d.line((x, y - 14, x, y - 8), fill="#e0503c", width=3)
        elif n == "Party":
            for o, c in ((-5, "#5a8ad0"), (5, "#d07a4a")):
                d.ellipse((x + o - 4, y - 9, x + o + 4, y - 1), fill="#ecc09a"); d.pieslice((x + o - 7, y, x + o + 7, y + 16), 180, 360, fill=c)
        elif n == "Guild":
            d.polygon((x - 8, y - 10, x + 8, y - 10, x + 8, y + 7, x, y + 12, x - 8, y + 7), fill="#b8302c", outline="#f0c050"); d.ellipse((x - 4, y - 4, x + 4, y + 4), fill="#f0c050")
        else:
            for k in range(8):
                d.line((x, y, x + 12 * math.cos(k * .785), y + 12 * math.sin(k * .785)), fill="#c8b48c", width=4)
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill="#c8b48c"); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#2c2230")
        text(x, y + 20, n, "#ffe9c0", fb, "ma")


def portrait():
    """Close-up bust drawn at 60x60."""
    p = Image.new("RGB", (60, 60), "#33506e")
    d = ImageDraw.Draw(p)
    for r, c in ((30, "#3d6080"), (22, "#4a7494")):
        d.ellipse((30 - r, 26 - r, 30 + r, 26 + r), fill=c)
    d.polygon((18, 12, 42, 12, 47, 46, 13, 46), fill="#17131c")
    d.ellipse((24, 0, 36, 12), fill="#17131c"); d.rectangle((25, 9, 35, 12), fill="#e0b04a")
    d.polygon((4, 60, 9, 46, 24, 41, 36, 41, 51, 46, 56, 60), fill="#24458a", outline="#121424")
    d.polygon((4, 60, 7, 45, 19, 43, 19, 54), fill="#b8c6d4", outline="#4a5666")
    d.polygon((56, 60, 53, 45, 41, 43, 41, 54), fill="#8494a6", outline="#4a5666")
    d.polygon((25, 36, 35, 36, 36, 46, 30, 53, 24, 46), fill="#c98f68")
    d.polygon((23, 44, 30, 54, 37, 44, 39, 47, 30, 60, 21, 47), fill="#e6d6a0")
    d.polygon((20, 17, 40, 17, 41, 30, 37, 38, 31, 42, 29, 42, 23, 38, 19, 30), fill="#eabb92")
    d.polygon((35, 17, 40, 17, 41, 30, 37, 38, 31, 42, 35, 34), fill="#cf9870")
    d.polygon((18, 24, 19, 12, 30, 9, 41, 12, 42, 25, 38, 19, 33, 16, 28, 20, 23, 18), fill="#241d2a")
    d.line((22, 13, 28, 11), fill="#5a5270")
    d.line((22, 24, 27, 25), fill="#17131c", width=2); d.line((33, 25, 38, 24), fill="#17131c", width=2)
    for x in (23, 33):
        d.rectangle((x, 27, x + 4, 29), fill="#f6f0ea"); d.rectangle((x + 1, 27, x + 3, 29), fill="#2f5a8a"); d.line((x, 26, x + 4, 26), fill="#17131c")
    d.line((30, 28, 29, 33), fill="#b57e5a"); d.line((29, 33, 31, 33), fill="#a86e4e"); d.line((27, 37, 33, 37), fill="#a8584a")
    return p


def render(hud_on=True):
    global PORTRAIT
    GLOWS.clear()
    scene()
    for g_ in GLOWS:
        glow(*g_)
    # warm key light from the upper left, cooler lower right, light vignette
    t = np.clip((XX / W + YY / H) / 2, 0, 1)[..., None]
    img[:] *= (1 - t) * np.array([1.12, 1.05, .93]) + t * np.array([.96, .95, 1.03])
    img[:] *= (1 - .22 * np.clip(np.hypot((XX - W / 2) / W, (YY - H / 2) / H) * 1.6 - .35, 0, 1))[..., None]
    pic = Image.fromarray(img.clip(0, 255).astype("uint8")).quantize(160, dither=Image.Dither.NONE).convert("RGB")
    if hud_on:
        PORTRAIT = portrait()
        hud(pic)
    return pic


if __name__ == "__main__":
    render().resize((W * SCALE, H * SCALE), Image.NEAREST).save(sys.argv[1])
