"""Draws the ornate gold interface and finishes the icons: python tools/ui/skin.py (needs builds/ui/icons and builds/ui/skills)"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / "builds/ui", ROOT / "client/assets/ui"
for d in ("skin", "items", "skills"):
    (OUT / d).mkdir(parents=True, exist_ok=True)
S = 4
GOLD = np.array([[.10, .055, .03], [.36, .21, .08], [.66, .44, .17], [.90, .70, .34], [1, .93, .70]])
rng = np.random.default_rng(5)


def blur(a, r):
    return np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(r)), float) / 255


def ramp(v, table):
    v = np.clip(v, 0, 1) * (len(table) - 1)
    i = np.minimum(v.astype(int), len(table) - 2)
    f = (v - i)[..., None]
    return table[i] * (1 - f) + table[i + 1] * f


def metal(mask, round_=5.0, table=GOLD, outline=3):
    """Turns a flat shape into lit, embossed metal with a dark outline. mask: L image at S times the size."""
    m = np.asarray(mask, float) / 255
    h = sum(blur(m, r) for r in (round_, round_ / 2)) / 2 * m
    gy, gx = np.gradient(blur(h, 1.2))
    k = 9 * round_ / 5
    n = np.dstack([-gx * k, -gy * k, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    lit = np.clip(n @ np.array([-.45, -.7, .55]), 0, 1)
    worn = blur(rng.random(m.shape), 2.5)
    worn = (worn - worn.mean()) / (worn.std() + 1e-6)
    c = ramp(.12 + lit * .95 + worn * .035, table)
    rim = blur(np.asarray(mask.filter(ImageFilter.MaxFilter(outline * 2 + 1)), float) / 255, 1.2)
    a = np.maximum(m, rim * .92)
    rgb = c * m[..., None] + np.array([.03, .015, .01]) * (1 - m[..., None])
    return Image.fromarray(np.uint8(np.dstack([rgb, a]) * 255), "RGBA")


def canvas(w, h=None):
    im = Image.new("L", (w * S, (h or w) * S), 0)
    return im, ImageDraw.Draw(im)


def save(im, name):
    im.resize((im.width // S, im.height // S), Image.LANCZOS).save(OUT / f"skin/{name}.png")


def fill(w, h, box, radius, top, bottom, alpha, grain=.02):
    m, d = canvas(w, h)
    d.rounded_rectangle([b * S for b in box], radius * S, fill=255)
    t = np.linspace(0, 1, h * S)[:, None, None]
    c = np.array(top) * (1 - t) + np.array(bottom) * t
    c = np.broadcast_to(c, (h * S, w * S, 3)).copy()
    g = blur(rng.random((h * S, w * S)), 3)
    c += ((g - g.mean()) / (g.std() + 1e-6) * grain)[..., None]
    return Image.fromarray(np.uint8(np.clip(np.dstack([c, np.asarray(m, float) / 255 * alpha]), 0, 1) * 255), "RGBA")


def spiral(d, x, y, r, turns, start, width, cw=1, n=60):
    p = []
    for i in range(n + 1):
        t = i / n
        a = start + cw * t * turns * 2 * math.pi
        k = r * (1 - t * .86)
        p.append(((x + math.cos(a) * k) * S, (y + math.sin(a) * k) * S, width * (1 - .55 * t) * S / 2))
    for a, b in zip(p, p[1:]):
        d.line([a[:2], b[:2]], fill=255, width=max(1, round(a[2] * 2)))
        d.ellipse([a[0] - a[2], a[1] - a[2], a[0] + a[2], a[1] + a[2]], fill=255)
    e = p[-1]
    d.ellipse([e[0] - width * S * .55, e[1] - width * S * .55, e[0] + width * S * .55, e[1] + width * S * .55], fill=255)


def frame(w, h, r, thick, inner=0, gap=3):
    im, d = canvas(w, h)
    d.rounded_rectangle([2 * S, 2 * S, (w - 2) * S, (h - 2) * S], r * S, outline=255, width=round(thick * S))
    if inner:
        q = 2 + thick + gap
        d.rounded_rectangle([q * S, q * S, (w - q) * S, (h - q) * S], max(1, r - q) * S, outline=255, width=round(inner * S))
    return im, d


# window panel, margin 34
f, d = frame(128, 128, 9, 4, 1.4, 3)
for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
    q, e = canvas(128)
    e.polygon([(1 * S, 1 * S), (30 * S, 1 * S), (24 * S, 8 * S), (8 * S, 24 * S), (1 * S, 30 * S)], fill=255)
    spiral(e, 15, 15, 8, 1.3, math.pi * .75, 3)
    if sx:
        q = q.transpose(Image.FLIP_LEFT_RIGHT)
    if sy:
        q = q.transpose(Image.FLIP_TOP_BOTTOM)
    f = ImageChops.lighter(f, q)
im = fill(128, 128, (3, 3, 125, 125), 8, (.105, .07, .06), (.055, .035, .04), .94)
im.alpha_composite(metal(f))
save(im, "panel")
# light plate, margin 16
f, d = frame(64, 64, 7, 3.2, 1, 2)
im = fill(64, 64, (3, 3, 61, 61), 6, (.13, .085, .06), (.06, .038, .04), .86)
im.alpha_composite(metal(f, 4))
save(im, "plate")
# glassy chat body
f, d = frame(64, 64, 4, 1.8)
im = fill(64, 64, (2, 2, 62, 62), 4, (.05, .04, .05), (.03, .025, .035), .62, .008)
im.alpha_composite(metal(f, 3, GOLD * .72))
save(im, "glass")
# item slot
for name, tone in (("slot", .8), ("slot_hover", 1.25)):
    f, d = frame(56, 56, 5, 2.8)
    im = fill(56, 56, (3, 3, 53, 53), 4, (.05, .035, .04), (.13, .095, .085), .95)
    im.alpha_composite(metal(f, 3.4, np.clip(GOLD * tone, 0, 1)))
    save(im, name)
# buttons, margin 14
for name, top, low, tone in (("button", (.42, .14, .10), (.24, .065, .055), .95), ("button_hover", (.62, .22, .14), (.36, .10, .07), 1.2), ("button_down", (.20, .06, .05), (.32, .10, .08), .9), ("button_off", (.20, .17, .16), (.13, .11, .11), .5),
                             ("tab", (.10, .07, .065), (.05, .035, .04), .6), ("tab_on", (.30, .17, .08), (.10, .06, .05), 1.05)):
    f, d = frame(48, 48, 6, 2.6)
    im = fill(48, 48, (3, 3, 45, 45), 5, top, low, .97)
    im.alpha_composite(metal(f, 3.4, np.clip(GOLD * tone, 0, 1)))
    save(im, name)
# bars: a dark groove and glossy fills
f, d = frame(40, 24, 5, 2)
im = fill(40, 24, (2, 2, 38, 22), 4, (.03, .02, .025), (.11, .08, .08), .95)
im.alpha_composite(metal(f, 2.6, GOLD * .85))
save(im, "bar")
for name, c in (("red", (.80, .13, .10)), ("blue", (.13, .38, .82)), ("gold", (.86, .60, .16)), ("green", (.25, .66, .24))):
    t = np.linspace(0, 1, 20 * S)
    v = .62 + .55 * np.exp(-((t - .22) / .16) ** 2) - .25 * np.clip((t - .55) / .45, 0, 1) + .22 * np.exp(-((t - .95) / .08) ** 2)
    a = np.clip(np.array(c)[None, :] * v[:, None] + .32 * np.exp(-((t - .2) / .09) ** 2)[:, None], 0, 1)
    im = Image.fromarray(np.uint8(np.repeat(np.dstack([a[:, None, :], np.ones((len(t), 1, 1))]), 8 * S, 1) * 255), "RGBA")
    save(im, f"fill_{name}")


def disc(size, r0, r1, studs=0, curls=False):
    im, d = canvas(size)
    c = size / 2
    d.ellipse([(c - r1) * S, (c - r1) * S, (c + r1) * S, (c + r1) * S], fill=255)
    for i in range(studs):
        a = i / studs * 2 * math.pi + math.pi / 4
        x, y = c + math.cos(a) * r1, c + math.sin(a) * r1
        d.ellipse([(x - 5) * S, (y - 5) * S, (x + 5) * S, (y + 5) * S], fill=255)
    if curls:
        for s in (-1, 1):
            spiral(d, c + s * r1 * .72, c - r1 * .78, 9, 1.2, math.pi / 2, 4, s)
            spiral(d, c + s * r1 * .8, c + r1 * .72, 9, 1.2, -math.pi / 2, 4, -s)
    d.ellipse([(c - r0) * S, (c - r0) * S, (c + r0) * S, (c + r0) * S], fill=0)
    return im


big = metal(ImageChops.lighter(disc(160, 57, 68, 0, True), disc(160, 71, 73.5)), 7)
save(big, "ring")
save(metal(disc(96, 37, 44, 4), 5), "ring_small")
b = fill(40, 40, (3, 3, 37, 37), 17, (.16, .10, .07), (.06, .04, .04), .97)
b.alpha_composite(metal(disc(40, 14.5, 18.5), 3))
save(b, "badge")
m, d = canvas(128)                              # round mask for faces
d.ellipse([S, S, 127 * S, 127 * S], fill=255)
save(Image.merge("RGBA", [Image.new("L", m.size, 255)] * 3 + [m]), "round")

# scrollwork closing the skill bar
f, d = canvas(84, 96)
spiral(d, 44, 62, 21, 1.55, math.pi * .1, 8, -1)
spiral(d, 22, 80, 12, 1.4, 0, 5.5, -1)
spiral(d, 30, 30, 13, 1.4, math.pi * .5, 5.5, 1)
d.line([(43 * S, 18 * S), (62 * S, 30 * S), (66 * S, 60 * S)], fill=255, width=7 * S, joint="curve")
d.line([(34 * S, 86 * S), (84 * S, 88 * S)], fill=255, width=7 * S)
d.line([(56 * S, 22 * S), (84 * S, 8 * S)], fill=255, width=6 * S)
im = metal(f, 6)
save(im, "curl")

# small pictograms
G = {}


def glyph(name, draw, size=32, table=GOLD):
    f, d = canvas(size)
    L = lambda pts, w=3.4: (d.line([(x * S, y * S) for x, y in pts], fill=255, width=round(w * S), joint="curve"), [d.ellipse([(x - w / 2) * S, (y - w / 2) * S, (x + w / 2) * S, (y + w / 2) * S], fill=255) for x, y in (pts[0], pts[-1])])
    draw(d, L)
    save(metal(f, 3, table, 2), f"g_{name}")


ring = lambda d, x, y, r, w=3.4: d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=255, width=round(w * S))
glyph("close", lambda d, L: (L([(9, 9), (23, 23)]), L([(23, 9), (9, 23)])))
glyph("plus", lambda d, L: (L([(16, 7), (16, 25)]), L([(7, 16), (25, 16)])))
glyph("minus", lambda d, L: L([(7, 16), (25, 16)]))
glyph("lock", lambda d, L: (d.rounded_rectangle([8 * S, 15 * S, 24 * S, 27 * S], 2 * S, fill=255), d.arc([10.5 * S, 5 * S, 21.5 * S, 23 * S], 180, 360, fill=255, width=3 * S)))
glyph("unlock", lambda d, L: (d.rounded_rectangle([8 * S, 15 * S, 24 * S, 27 * S], 2 * S, fill=255), d.arc([16.5 * S, 5 * S, 27.5 * S, 23 * S], 180, 330, fill=255, width=3 * S)))
glyph("zoom_in", lambda d, L: (ring(d, 14, 14, 9), L([(21, 21), (27, 27)], 4.4), L([(10, 14), (18, 14)], 2.6), L([(14, 10), (14, 18)], 2.6)))
glyph("zoom_out", lambda d, L: (ring(d, 14, 14, 9), L([(21, 21), (27, 27)], 4.4), L([(10, 14), (18, 14)], 2.6)))
glyph("map", lambda d, L: (L([(5, 8), (12, 5), (20, 9), (27, 6), (27, 24), (20, 27), (12, 23), (5, 26), (5, 8)], 2.6), L([(12, 5), (12, 23)], 2), L([(20, 9), (20, 27)], 2)))
glyph("sound", lambda d, L: (d.polygon([(5 * S, 12 * S), (10 * S, 12 * S), (17 * S, 5 * S), (17 * S, 27 * S), (10 * S, 20 * S), (5 * S, 20 * S)], fill=255), d.arc([12 * S, 9 * S, 24 * S, 23 * S], -60, 60, fill=255, width=round(2.6 * S)), d.arc([12 * S, 4 * S, 29 * S, 28 * S], -60, 60, fill=255, width=round(2.6 * S))))
glyph("mute", lambda d, L: (d.polygon([(5 * S, 12 * S), (10 * S, 12 * S), (17 * S, 5 * S), (17 * S, 27 * S), (10 * S, 20 * S), (5 * S, 20 * S)], fill=255), L([(21, 12), (28, 20)], 2.8), L([(28, 12), (21, 20)], 2.8)))
glyph("system", lambda d, L: (ring(d, 16, 16, 7, 4), [L([(16 + math.cos(a) * 8, 16 + math.sin(a) * 8), (16 + math.cos(a) * 11.5, 16 + math.sin(a) * 11.5)], 4.4) for a in [i * math.pi / 4 for i in range(8)]]))
glyph("send", lambda d, L: d.polygon([(6 * S, 6 * S), (27 * S, 16 * S), (6 * S, 26 * S), (11 * S, 16 * S)], fill=255))
glyph("arrow", lambda d, L: d.polygon([(16 * S, 3 * S), (25 * S, 27 * S), (16 * S, 21 * S), (7 * S, 27 * S)], fill=255))
glyph("coin", lambda d, L: (d.ellipse([3 * S, 3 * S, 29 * S, 29 * S], fill=255), d.rectangle([12.5 * S, 12.5 * S, 19.5 * S, 19.5 * S], fill=0), ring(d, 16, 16, 10.5, 1)))
glyph("quest", lambda d, L: (d.polygon([(16 * S, 2 * S), (32 * S, 2 * S), (28 * S, 38 * S), (20 * S, 38 * S)], fill=255), d.ellipse([19 * S, 43 * S, 29 * S, 53 * S], fill=255)), 56, np.clip(GOLD * np.array([1.15, 1.05, .6]), 0, 1))
glyph("ask", lambda d, L: (d.arc([13 * S, 3 * S, 37 * S, 25 * S], 170, 420, fill=255, width=7 * S), L([(30, 23), (24, 29), (24, 37)], 7), d.ellipse([19 * S, 43 * S, 29 * S, 53 * S], fill=255)), 56, np.clip(GOLD * np.array([1.15, 1.05, .6]), 0, 1))

# items keep their render, with a soft dark halo so they stand out on any slot
for p in (SRC / "icons").glob("*.png"):
    im = Image.open(p).convert("RGBA").resize((96, 96), Image.LANCZOS)
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, v * 2))
    o = Image.merge("RGBA", [Image.new("L", im.size, v) for v in (12, 7, 6)] + [a.point(lambda v: v * 3 // 4)])
    o.alpha_composite(im)
    o.save(OUT / f"items/{p.stem}.png")

HEAT = {
    "fire": [[.02, .0, .0], [.34, .04, .01], [.86, .24, .03], [1, .62, .12], [1, .97, .72]],
    "frost": [[.0, .02, .06], [.03, .12, .36], [.12, .42, .86], [.5, .82, 1], [.95, 1, 1]],
    "gold": [[.04, .02, .0], [.32, .17, .02], [.80, .52, .06], [1, .84, .28], [1, 1, .8]],
    "leaf": [[.0, .03, .01], [.04, .22, .08], [.16, .60, .22], [.62, .92, .38], [.97, 1, .85]],
    "dusk": [[.02, .0, .04], [.17, .04, .28], [.50, .16, .74], [.82, .50, 1], [1, .92, 1]],
}
TONE = {"warrior": "fire", "mage": "frost", "archer": "leaf", "assassin": "dusk", "monkey_king": "gold"}
content = json.loads((ROOT / "server/config/content.json").read_text())
yy, xx = np.mgrid[0:128, 0:128] / 127 * 2 - 1
for name, s in content["skills"].items():
    tone = "fire" if s["fx"] == "fire" else "gold" if s["fx"] in ("aura", "shield", "star") else TONE[s["class"]]
    if s["fx"] == "heal":
        tone = "leaf"
    table = np.array(HEAT[tone])
    src = Image.open(SRC / f"skills/{name}.png").convert("RGBA")
    if name == "clone_call":        # himself, with a copy at each side
        fig, wide = src.crop(src.getbbox()), Image.new("RGBA", (src.width * 2, src.height * 2))
        small = fig.resize((fig.width * 4 // 5, fig.height * 4 // 5), Image.LANCZOS)
        small = Image.merge("RGBA", [c.point(lambda v: v * 3 // 5) for c in small.split()[:3]] + [small.getchannel("A")])
        mid, foot = wide.width // 2, wide.height * 3 // 4
        for x in (-.42, .42):
            wide.alpha_composite(small, (round(mid + x * fig.width - small.width / 2), foot - small.height - fig.height // 12))
        wide.alpha_composite(fig, (mid - fig.width // 2, foot - fig.height))
        src = wide
    x0, y0, x1, y1 = src.getbbox()
    c, r = ((x0 + x1) / 2, (y0 + y1) / 2), max(x1 - x0, y1 - y0) / 2 * 1.02
    fig = src.crop([round(v) for v in (c[0] - r, c[1] - r, c[0] + r, c[1] + r)]).resize((128, 128), Image.LANCZOS)
    p = np.asarray(fig, float) / 255
    a, lum = p[..., 3], p[..., :3] @ np.array([.3, .59, .11])
    swirl = np.arctan2(yy, xx) * 3 + np.hypot(xx, yy) * 7
    back = .10 + .30 * np.exp(-(np.hypot(xx, yy + .1) / .75) ** 2) + .07 * np.sin(swirl) * np.clip(np.hypot(xx, yy), 0, 1)
    glow = blur(a, 9) * .62 + blur(a, 3) * .3
    body = .30 + 1.05 * lum
    v = np.maximum(back, back * .55 + glow) * (1 - a) + body * a
    rim = np.clip(blur(a, 2.2) - a * .55, 0, 1) * (1 - a) * .9
    im = np.clip(ramp(np.clip(v + rim, 0, 1), table), 0, 1)
    im *= np.clip(1.25 - .5 * np.maximum(np.abs(xx), np.abs(yy)) ** 4, 0, 1)[..., None]
    Image.fromarray(np.uint8(np.clip(im, 0, 1) * 255)).save(OUT / f"skills/{name}.png")
print("skin done")
