"""The painted map of Bellfall for the HUD, out of assets/war/war.json. Run with Python from prototype3d."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
w = json.load(open("assets/war/war.json"))
n, s = len(w["lines"]), w["lines"].index(0)
W, D = w["width"], w["height"]
G = {k: np.array(w[k], float).reshape(n, len(w["lines_x"]))[s - 1:s + D + 2, s - 1:s + W + 2] for k in ("land", "earth", "clay", "char", "dry")}
wet = np.pad(np.array(w["wet"]).reshape(D + 1, W + 1), 1, mode="edge")
S = 3                                                       # drawn at 6000 wide, then made small
H, W_ = (W + D) * 2, (W + D) * 4
py, px = np.mgrid[0:H, 0:W_]
sx, sy = px * 16.0 - 16000, py * 16.0
x, y = sx / 128 + sy / 64, sy / 64 - sx / 128
ok = (x >= 0) & (y >= 0) & (x <= W) & (y <= D)
gx, gy = np.clip(x + 1, 0, W + 1.9), np.clip(y + 1, 0, D + 1.9)
i, j = gx.astype(int), gy.astype(int)
u, v = gx - i, gy - j


def at(a):
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


land = at(G["land"])
dx, dz = np.gradient(G["land"], axis=1), np.gradient(G["land"], axis=0)
light = np.clip(1 + .55 * at(-dx * .5 - dz * .6) * -1, .55, 1.4)
rng = np.random.default_rng(2)
grain = np.asarray(Image.fromarray((rng.random((H // 4, W_ // 4)) * 255).astype("uint8")).resize((W_, H), Image.BICUBIC)) / 255 - .5
c = lambda h: np.array([int(h[k:k + 2], 16) for k in (0, 2, 4)], float)
st = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((a - lo) / (hi - lo), 0, 1))[..., None]
mix = lambda a, b, t: a + (b - a) * t
img = mix(c("5f7a34"), c("84914a"), st(at(G["dry"]) + grain * .3, .1, .9))
img = mix(img, c("a98a5c"), st(at(G["earth"]) + grain * .3, .38, .62))
img = mix(img, c("a9603a"), st(at(G["clay"]) + grain * .3, .38, .62))
img = mix(img, c("4a4034"), st(at(G["char"]), .5, .9) * .6)
img = img * (light * (1 + grain * .12) * (.92 + land / 90))[..., None]
lv = np.where(wet > -50, wet, -99)
water = wet[np.clip(np.round(gy).astype(int), 0, D + 2), np.clip(np.round(gx).astype(int), 0, W + 2)]
deep = water - land
img = mix(img, mix(c("5fa09a"), c("1f5c66"), st(deep, 0, 2.2)), (st(deep, 0, .15)))
img = np.dstack([np.clip(img, 0, 255), ok * 255.0]).astype("uint8")
im = Image.fromarray(img, "RGBA").resize((W_ * 2, H * 2), Image.LANCZOS)
d = ImageDraw.Draw(im)
P = lambda q, r: (((q - r) * 64 + 16000) / 8, (q + r) * 32 / 8)
for q in w["rocks"]:
    a, b = P(q[1], q[3])
    r = 3 * q[5]
    d.ellipse((a - r, b - r * .7, a + r, b + r * .7), fill=(128, 124, 112, 255))
for q in w["bridges"]:
    a = math.radians(q[3])
    e, t = (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))
    d.polygon([P(q[0] + e[0] * o * 10 + t[0] * h * 2.2, q[1] + e[1] * o * 10 + t[1] * h * 2.2) for o, h in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=(122, 74, 44, 255), outline=(60, 34, 20, 255))
def box(x, z, t, hw, hd, c0, c1):
    """A roof seen from above, its ridge along its width."""
    e, f = (math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t))
    at_ = lambda u, v: P(x + e[0] * u + f[0] * v, z + e[1] * u + f[1] * v)
    d.polygon([at_(-hw, -hd), at_(hw, -hd), at_(hw, hd), at_(-hw, hd)], fill=(24, 26, 34, 255))
    for v0, v1, k in ((-hd + .4, 0, c0), (0, hd - .4, c1)):
        d.polygon([at_(-hw + .4, v0), at_(hw - .4, v0), at_(hw - .4, v1), at_(-hw + .4, v1)], fill=k + (255,))


MOVED = {41: (61.0, 142.6), 39: (79.0, 166.5)}
for i, q in enumerate(w["homes"]):
    x_, z_ = MOVED.get(i, (q[1], q[3]))
    jade, hay = q[0][0] in "cf", q[0][0] == "t"
    k = w["kinds"][q[0]]["size"]
    box(x_, z_, q[4], k[0] / 2 + .9, k[1] / 2 + .9, (58, 122, 110) if jade else (150, 118, 62) if hay else (62, 84, 120), (78, 148, 132) if jade else (178, 142, 78) if hay else (82, 106, 146))
box(46, 110, math.pi / 2, 27, 4.4, (62, 84, 120), (82, 106, 146))
col = {"tree_green": "4c6b2a", "tree_green2": "57772f", "tree_blossom": "d79bb0", "tree_blossom2": "dca6b8", "tree_gold": "d8a02c", "tree_gold2": "cf7a2a"}
for q in sorted(w["trees"], key=lambda q: q[1] + q[3]):
    if q[0] in col:
        a, b = P(q[1], q[3])
        r, k = 11 * q[5], tuple(int(e) for e in c(col[q[0]]))
        d.ellipse((a - r, b - r * .7 + 3, a + r, b + r * .7 + 3), fill=(38, 50, 24, 255))
        d.ellipse((a - r, b - r * 1.0, a + r, b + r * .6), fill=k + (255,))
        d.ellipse((a - r * .6, b - r * .9, a + r * .3, b), fill=tuple(min(255, int(e * 1.18)) for e in k) + (255,))
def band(r0, r1, y0, y1, k):
    """A ring of the Chiming Court, lit from the north-west."""
    for i in range(72):
        t0, t1 = math.tau * i / 72, math.tau * (i + 1) / 72
        e = 1 + .22 * math.cos((t0 + t1) / 2 - 3.9) * (1 if y1 else -1)
        d.polygon([P(312 + math.cos(t) * r, 126 + math.sin(t) * r) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))], fill=tuple(min(255, int(q * e)) for q in k) + (255,))


band(0, 35, 0, 1, (150, 143, 130))
for i in range(5):
    band(12 + 3 * i, 15 + 3 * i, 0, 0, tuple(int(q * (.66 + .07 * i)) for q in (176, 168, 150)))
band(0, 12, 0, 0, (128, 120, 106))
for i in range(24):
    if i not in (3, 10, 11, 20):
        q = [P(312 + math.cos(t) * r, 126 - math.sin(t) * r) for r, t in ((28.2, math.tau * i / 24), (32, math.tau * i / 24), (32, math.tau * (i + 1) / 24), (28.2, math.tau * (i + 1) / 24))]
        d.polygon(q, fill=(206, 198, 180, 255), outline=(92, 40, 30, 255))
a, b = P(312, 126)
d.ellipse((a - 30, b - 17, a + 30, b + 17), fill=(60, 44, 24, 255))
d.line((a - 14, b, a - 14, b - 52), fill=(168, 116, 48, 255), width=10)
d.line((a + 14, b, a + 14, b - 52), fill=(140, 94, 38, 255), width=10)
d.line((a - 18, b, a + 18, b), fill=(168, 116, 48, 255), width=10)
a, b = P(108, 122)
for r, k in ((84, "3c2c18"), (78, "8a6a34"), (60, "5d7f68"), (40, "9c7a3c"), (14, "3c2c18")):
    d.ellipse((a - r, b - r * .55, a + r, b + r * .55), fill=tuple(int(e) for e in c(k)) + (255,))
im = im.resize((W_, H), Image.LANCZOS)
os.makedirs("assets/world/bellfall", exist_ok=True)
im.save("assets/world/bellfall/minimap.png")
print("minimap", im.size)
