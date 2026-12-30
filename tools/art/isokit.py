"""Isometric pixel-art drawing kit (original art, no external assets).

World axes: +x runs down-right on screen, +y down-left, +z up. 1 unit = 1 tile.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, SCALE = 960, 540, 2
OX, OY, Z = 480, 290, 32
rng = random.Random(7)
img = np.zeros((H, W, 3), np.float32)
YY, XX = np.mgrid[0:H, 0:W]


# ---------------------------------------------------------------- helpers
def proj(x, y, z=0.0):
    return OX + (x - y) * 32, OY + (x + y) * 16 - z * Z


def h2(a, b, s=0):
    v = np.sin(np.asarray(a) * 127.1 + np.asarray(b) * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)


def noise(x, y, s=0):
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return ((h2(xi, yi, s) * (1 - fx) + h2(xi + 1, yi, s) * fx) * (1 - fy)
            + (h2(xi, yi + 1, s) * (1 - fx) + h2(xi + 1, yi + 1, s) * fx) * fy)


def C(s):
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def ramp(cols, t):
    cols = np.array([C(c) for c in cols])
    return cols[np.clip((np.asarray(t) * len(cols)).astype(int), 0, len(cols) - 1)]


def polymask(pts):
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).polygon([(round(a), round(b)) for a, b in pts], fill=1)
    return np.array(m)


def line(pts, col, width=1):
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).line([(round(a), round(b)) for a, b in pts], fill=1, width=width)
    img[np.array(m)] = C(col)


def face(p3, uv, tex, shade=1.0, outline="2a1d24"):
    """Textured planar polygon. The projection is affine, so 3 points give uv."""
    p = [proj(*q) for q in p3]
    x0, y0 = int(max(0, min(a for a, _ in p) - 1)), int(max(0, min(b for _, b in p) - 1))
    x1, y1 = int(min(W, max(a for a, _ in p) + 2)), int(min(H, max(b for _, b in p) + 2))
    if x0 >= x1 or y0 >= y1:
        return
    m = Image.new("1", (x1 - x0, y1 - y0))
    ImageDraw.Draw(m).polygon([(round(a) - x0, round(b) - y0) for a, b in p], fill=1)
    ys, xs = np.nonzero(np.array(m))
    ys, xs = ys + y0, xs + x0
    A = np.array([[*p[i], 1] for i in range(3)])
    if len(ys) and abs(np.linalg.det(A)) > 1e-6:
        q = np.stack([xs, ys, np.ones(len(xs))], 1) @ np.linalg.solve(A, np.array(uv[:3], float))
        img[ys, xs] = tex(q[:, 0], q[:, 1]) * shade
    if outline:
        line(p + [p[0]], outline)


def darken(mask, k):
    img[mask] *= np.array([k, k, min(1, k * 1.12)], np.float32)


def glow(x, y, r, col, k):
    d = np.clip(1 - np.hypot(XX - x, (YY - y) * 1.15) / r, 0, 1)[..., None]
    img[:] = np.minimum(255, img + C(col) * (np.floor(d * 7) / 7) ** 1.7 * k)


# ---------------------------------------------------------------- textures
def stone(cols, bw=12, bh=7):
    def t(u, v):
        U, V = np.floor(u * 32), np.floor(v * 32)
        r = np.floor(V / bh)
        o = U + (r % 2) * bw / 2
        c = np.floor(o / bw)
        col = ramp(cols, h2(r, c, 3) * .75 + noise(U / 5, V / 4) * .25)
        lx, ly = o % bw, V % bh
        col = np.where(((ly == bh - 1) | (lx == 1))[:, None], col * 1.13, col)
        return np.where(((ly == 0) | (lx == 0))[:, None], col * .62, col)
    return t


def roof(cols):
    def t(u, v):
        U, V = np.floor(u * 32), np.floor(v * 32)
        r = np.floor(V / 6)
        o = U + (r % 2) * 4
        c = np.floor(o / 8)
        lx, ly = o % 8, V % 6
        col = ramp(cols, h2(r, c, 5) * .55 + noise(U / 16, V / 12, 4) * .45)
        col = np.where((ly >= 4)[:, None], col * .86, col)
        col = np.where(((ly == 1) & (lx > 1) & (lx < 6))[:, None], col * 1.22, col)
        return np.where(((ly == 0) | ((lx == 0) & (ly < 4)))[:, None], col * .56, col)
    return t


def house_wall(w, h, plaster, doors=(), windows=(), stone_h=.5):
    base = stone(["6f6a72", "7e7880", "8d868a", "9a9292"], 10, 6)

    def t(u, v):
        U, V = np.floor(u * 32), np.floor(v * 32)
        WW, HH = int(w * 32), int(h * 32)
        n = noise(U / 7, V / 7, 9) * .6 + h2(U, V) * .25
        col = ramp(plaster, n + .1)
        step = max(20, WW // max(2, round(w)))
        beam = (U % step < 4) | (U > WW - 5) | (V > HH - 6) | (np.abs(V - HH * .62) < 2.5)
        dg = (np.abs((U % step) - (V - HH * .62) * step / (HH * .38)) < 2.6) & (V > HH * .62)
        wood = ramp(["4a2f26", "5a3a2b", "6a4631"], h2(np.floor(U / 2), np.floor(V / 7), 2))
        col = np.where((beam | dg)[:, None], wood, col)
        col = np.where((V < stone_h * 32)[:, None], base(u, v), col)
        for wx, wz, ww, wh in windows:
            a, b, c, d = wx * 32, wz * 32, (wx + ww) * 32, (wz + wh) * 32
            fr = (U >= a - 3) & (U <= c + 3) & (V >= b - 3) & (V <= d + 3)
            col = np.where(fr[:, None], C("3d261f"), col)
            ins = (U >= a) & (U <= c) & (V >= b) & (V <= d)
            g = ramp(["e08a35", "f5b04a", "ffd577", "ffe9a6"], (V - b) / (d - b + 1) * .6 + h2(np.floor(U / 5), np.floor(V / 5)) * .4)
            bars = (np.floor(U - a) % 7 == 3) | (np.floor(V - b) % 8 == 4)
            col = np.where(ins[:, None], np.where(bars[:, None], C("59382a"), g), col)
            sill = (U >= a - 5) & (U <= c + 5) & (V >= b - 7) & (V < b - 2)
            fl = ramp(["3d6b35", "5b8f3f", "d8556a", "f2c14e"], h2(U, V, 8))
            col = np.where(sill[:, None], fl, col)
        for dx, dw, dh in doors:
            a, c, d = dx * 32, (dx + dw) * 32, dh * 32
            mid = (a + c) / 2
            top = d - ((U - mid) / (dw * 16)) ** 2 * 7
            col = np.where(((U >= a - 4) & (U <= c + 4) & (V <= top + 4))[:, None], C("a59a92") * (.8 + .3 * h2(np.floor(U / 4), np.floor(V / 5)))[:, None], col)
            ins = (U >= a) & (U <= c) & (V <= top)
            pl = ramp(["55301f", "6b3f27", "7d4c2e"], h2(np.floor((U - a) / 5), 1))
            pl = np.where((np.floor(U - a) % 5 == 0)[:, None], pl * .6, pl)
            pl = np.where((np.abs(V - 10) < 1.5)[:, None] | (np.abs(V - d * .7) < 1.5)[:, None], C("2e2a30"), pl)
            col = np.where(ins[:, None], pl, col)
        return col * np.where(V > HH - 12, .8, 1)[:, None]
    return t


# ---------------------------------------------------------------- solids
def walls(x0, y0, x1, y1, z0, z1, tl, tr):
    face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], [(0, 0), (x1 - x0, 0), (x1 - x0, z1 - z0)], tl)
    face([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], [(0, 0), (y1 - y0, 0), (y1 - y0, z1 - z0)], tr, .66)


def box(x0, y0, x1, y1, z0, z1, tex, top=None):
    walls(x0, y0, x1, y1, z0, z1, tex, tex)
    face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(0, 0), (x1 - x0, 0), (x1 - x0, y1 - y0)], top or tex, 1.15)


def flat(cols):
    return lambda u, v: ramp(cols, noise(u * 9, v * 9) * .7 + h2(np.floor(u * 32), np.floor(v * 32)) * .3)


PLANK = lambda u, v: ramp(["6b4329", "7f5232", "93633c"], h2(np.floor(v * 6), np.floor(u * 1.5))) * np.where(np.floor(v * 32) % 5 == 0, .62, 1)[:, None]


def gable(x0, y0, x1, y1, z, rise, cols, axis, wall):
    """Ridge along `axis`; the opposite-axis end shows a gable triangle."""
    o = .28
    t = roof(cols)
    if axis == "y":
        xm, w = (x0 + x1) / 2, (x1 - x0) / 2
        L, s = y1 - y0 + 2 * o, math.hypot(w + o, rise)
        e = z - rise * o / w
        a, b = y0 - o, y1 + o
        face([(x0 - o, a, e), (x0 - o, b, e), (xm, b, z + rise), (xm, a, z + rise)], [(0, 0), (L, 0), (L, s)], t, 1.12)
        face([(x0, y1, z), (x1, y1, z), (xm, y1, z + rise)], [(0, 0), (2 * w, 0), (w, rise)], wall)
        face([(x1 + o, b, e), (x1 + o, a, e), (xm, a, z + rise), (xm, b, z + rise)], [(0, 0), (L, 0), (L, s)], t, .8)
        tr = [(x0 - o, b, e), (xm, b, z + rise), (x1 + o, b, e)]
    else:
        ym, w = (y0 + y1) / 2, (y1 - y0) / 2
        L, s = x1 - x0 + 2 * o, math.hypot(w + o, rise)
        e = z - rise * o / w
        a, b = x0 - o, x1 + o
        face([(a, y0 - o, e), (b, y0 - o, e), (b, ym, z + rise), (a, ym, z + rise)], [(0, 0), (L, 0), (L, s)], t, .95)
        face([(x1, y1, z), (x1, y0, z), (x1, ym, z + rise)], [(0, 0), (2 * w, 0), (w, rise)], wall, .66)
        face([(a, y1 + o, e), (b, y1 + o, e), (b, ym, z + rise), (a, ym, z + rise)], [(0, 0), (L, 0), (L, s)], t, 1.08)
        tr = [(b, y1 + o, e), (b, ym, z + rise), (b, y0 - o, e)]
    p = [proj(*q) for q in tr]
    line(p, "3a241f", 4)
    line([(a, b - 1) for a, b in p], "8a5a37", 2)


def revolve(cx, cy, z0, radii, tex, top=None, outline=True):
    """Solid of revolution: one radius per pixel of height, painted bottom-up."""
    sx, sy = proj(cx, cy, z0)
    for i, r in enumerate(radii):
        rw = max(1.0, r * 45.25)
        yb, x0, x1 = sy - i, int(max(0, sx - rw)), int(min(W - 1, sx + rw))
        xs = np.arange(x0, x1 + 1)
        d = np.clip((xs - sx) / rw, -1, 1)
        hh = np.sqrt(1 - d * d) * rw / 2
        last = i == len(radii) - 1
        lit = np.clip(1.12 - .55 * (d * .8 + .35) ** 2 - .25 * np.clip(d, 0, 1), .45, 1.2)
        col = tex(np.arcsin(d) * r, np.full(len(xs), i / 32)) * lit[:, None]
        if outline:
            col[[0, -1]] = C("2a1d24")
        for k, x in enumerate(xs):
            a, b = int(round(yb - hh[k])), int(round(yb + hh[k]))
            if b < 0 or a >= H:
                continue
            if last and top is not None:
                seg = np.arange(max(a, 0), min(b, H - 1) + 1)
                img[seg, x] = top(np.full(len(seg), d[k] * r), (seg - yb) / rw * 2 * r)
                img[max(0, min(b, H - 1)), x] = col[k] * 1.15
            else:
                img[max(a, 0):min(b, H - 1) + 1, x] = col[k]


def blob(cx, cy, r, cols, seed):
    y0, y1, x0, x1 = int(max(0, cy - r - 3)), int(min(H, cy + r + 4)), int(max(0, cx - r - 3)), int(min(W, cx + r + 4))
    if y0 >= y1 or x0 >= x1:
        return
    y, x = YY[y0:y1, x0:x1], XX[y0:y1, x0:x1]
    dx, dy = (x - cx) / r, (y - cy) / r * 1.12
    d = np.hypot(dx, dy) + (h2(x // 2, y // 2, seed) - .5) * .28
    lit = .56 - dx * .3 - dy * .42 + (h2(x // 3, y // 2, seed + 1) - .5) * .42
    m = d < 1
    img[y0:y1, x0:x1][m] = ramp(cols, lit)[m]


GREEN = ["1c3a34", "27503a", "356b3d", "4c8a43", "6ea84c", "9cc65b"]
AUTUMN = ["6a2a2c", "93402f", "bd5c34", "da7f3b", "eda74d", "f8cd72"]
BLOSSOM = ["7a3a63", "a14f7c", "c86d96", "e491ae", "f4b6c6", "fddbe0"]


def tree(x, y, s, cols, seed):
    sx, sy = proj(x, y)
    r = random.Random(seed)
    for w, o in ((5, 0), (3, -1)):
        for k in range(int(34 * s)):
            ww = w * s + (3 if k < 4 else 0)
            yy = int(sy - k)
            if 0 <= yy < H:
                a, b = int(max(0, sx - ww + o)), int(max(0, min(W, sx + ww + o)))
                img[yy, a:b] = C("3b2723" if w == 5 else "6b472f") * (1 + .15 * ((k // 3) % 2))
    parts = [(r.uniform(-20, 20), r.uniform(-64, -34), r.uniform(12, 18)) for _ in range(13)]
    parts += [(0, -52, 24), (-14, -44, 17), (15, -44, 17), (0, -70, 15)]
    for px, py, pr in sorted(parts, key=lambda p: -p[1]):
        blob(sx + px * s, sy + py * s + 2, pr * s * 1.07, [cols[0]] * 2, seed)
    for px, py, pr in sorted(parts, key=lambda p: -p[1]):
        blob(sx + px * s, sy + py * s, pr * s, cols, seed + int(px))


