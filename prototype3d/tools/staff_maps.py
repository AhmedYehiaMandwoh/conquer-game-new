"""The staff's surface, measured off the reference picture: two carved gold ends, dark lacquered wood with
bronze scrolls, a wrapped leather grip. Writes albedo, normal and rough/metal/glow maps."""
import math
import sys
import numpy as np
from PIL import Image, ImageFilter

OUT = sys.argv[1]
W, H = 1024, 4096
L = 968.0                                       # the staff's length in the picture's pixels
R = np.random.default_rng(4)
Y = lambda px: px / L * H                       # picture pixel -> texture row
AR = (2 * math.pi * 16 / W) / (L / H)           # one texel around, measured in texels along
height = np.zeros((H, W), np.float32)


def stamp(u, v, r, amp, layer=height):
    """A half round bead at (u around 0..1, v row) of radius r rows."""
    rx = int(r / AR) + 2
    ry = int(r) + 2
    cu, cv = u * W, v
    ys = np.arange(max(0, int(cv) - ry), min(H, int(cv) + ry + 1))
    xs = np.arange(int(cu) - rx, int(cu) + rx + 1)
    if not len(ys):
        return
    d2 = ((xs[None] - cu) * AR) ** 2 + (ys[:, None] - cv) ** 2
    q = amp * np.sqrt(np.clip(1 - d2 / (r * r), 0, 1))
    ix = np.ix_(ys, xs % W)
    layer[ix] = np.maximum(layer[ix], q)


def stroke(pts, r0, r1, amp, layer=height):
    """pts in rows: (across, along). The bead tapers from r0 to r1."""
    n = len(pts)
    for i, (a, v) in enumerate(pts):
        t = i / (n - 1)
        stamp(a / (W * AR), v, r0 + (r1 - r0) * t, amp, layer)


def volute(cx, cy, size, turns, start, hand):
    """A cloud curl: runs in from a stem and winds to an eye."""
    pts = []
    for i in range(170):
        t = i / 169
        k = size * (1 - t) ** .85
        a = start + hand * t * turns * 2 * math.pi
        pts.append((cx + math.cos(a) * k, cy + math.sin(a) * k))
    return pts


around = W * AR


def carve(y0, y1, layer, r=11.0, amp=1.0, waves=2, step=205, size=1.0):
    """Winding stems that throw off a curl at every bend, as chased on old bronze."""
    n = max(1, round((y1 - y0) / step))
    for w in range(waves):
        base = around * (w + .5) / waves
        sway = around / waves * .27
        x = lambda y: base + sway * math.sin((y - y0) / (y1 - y0) * n * math.pi + w * 1.7)
        stroke([(x(y), y) for y in np.linspace(y0, y1, 90 * n)], r, r, amp, layer)
        for i in range(n):
            y = y0 + (i + .5) * (y1 - y0) / n
            h = 1 if math.cos(((i + .5) * math.pi) + w * 1.7 - math.pi / 2) > 0 else -1
            k = min(step * .36, around / waves * .30) * size
            cx = x(y) - h * k * 1.02
            stroke(volute(cx, y, k, 1.75, 0 if h > 0 else math.pi, h), r * .95, r * .6, amp, layer)
            stamp(cx / around, y, r * 1.5, amp * 1.15, layer)
            for q, m in ((-1, .9), (1, .9), (-1, 1.35), (1, 1.35)):
                tip = [(x(y + q * k * m) + h * (6 + 46 * t ** .8), y + q * k * m + q * 58 * t * t) for t in np.linspace(0, 1, 60)]
                stroke(tip, r * .85, r * .18, amp * .85, layer)
                tip = [(cx - h * (k * .95 + 30 * math.sin(t * 2.6)), y + q * (k * .25 + 70 * t * m)) for t in np.linspace(0, 1, 60)]
                stroke(tip, r * .75, r * .15, amp * .75, layer)


def fbm(sy, sx, seed):
    g = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    for o in range(5):
        a = g.random((max(2, sy * 2 ** o), max(2, sx * 2 ** o)), np.float32)
        a = np.concatenate([a, a[:, :1]], 1)     # wraps around the pole
        im = Image.fromarray(a).resize((W + W // a.shape[1], H), Image.BICUBIC)
        out += np.asarray(im)[:, :W] * .5 ** o
    return (out - out.min()) / (out.max() - out.min())


zones = dict(gold=[(0, 193), (775, 968)], collar=[(190, 236), (729, 778)], wood=[(235, 407), (550, 730)], grip=[(407, 550)])
row = np.arange(H)[:, None] / H * L
inside = lambda k: sum(((row >= a) & (row < b)) for a, b in zones[k]).astype(bool) & np.ones((1, W), bool)
vine = np.zeros_like(height)
for a, b in zones["gold"]:
    carve(Y(a + 13), Y(b - 11), vine)
line = np.zeros_like(height)                    # finer, shallow scrolls on the wood nearest the collars
for a, b in ((240, 318), (650, 725)):
    carve(Y(a), Y(b), line, r=5.0, amp=1.0, waves=2, step=165, size=.9)
for y in (324, 400, 556, 644):
    line[(np.abs(row - y) < 1.1).repeat(W, 1)] = .8
stud = np.zeros_like(height)
for y in (213, 754):
    for i in range(8):
        stamp((i + .5) / 8, Y(y), 21, 1.6, stud)
gold, collar, wood, grip = (inside(k) for k in ("gold", "collar", "wood", "grip"))
u = np.arange(W)[None] / W
turn = (row - 407) / 11.5 + u + .22 * np.sin(u * 2 * math.pi) + .10 * np.sin(row * .11)                   # one strap wound round and round
saw = turn % 1
lap = np.clip(saw / .10, 0, 1) * (1 - .45 * saw)
edge = np.exp(-(np.minimum(saw, 1 - saw) / .05) ** 2)
grain = fbm(4, 64, 1)
cloud = fbm(24, 6, 2)
pits = fbm(160, 40, 3)
height = np.where(gold, vine, 0) + np.where(collar, stud, 0) + np.where(wood, line * .45 + grain * .10, 0) + np.where(grip, lap * .8 + pits * .16, 0) + np.where(gold | collar, pits * .07, 0)
scratch = np.zeros_like(height)
for i in range(420):
    y0, x0, n, s = R.integers(0, H), R.integers(0, W), R.integers(20, 120), R.uniform(-1.5, 1.5)
    k = np.arange(n)
    scratch[(y0 + k) % H, (x0 + (k * s).astype(int)) % W] = 1

lin = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
mix = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]
raised = np.clip(np.where(gold, vine, stud), 0, 1)
blur = lambda a, k: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(k)), np.float32) / 255
hollow = np.clip(blur(raised, 7) * 2.1 - raised * 1.5, 0, 1)          # dirt sits beside the relief, not on it
metal = mix(lin("dcaa62"), lin("5a3414"), hollow * .95 + (cloud - .55) * .5)
metal = mix(metal, lin("f3d48a"), scratch * .5 + np.clip(raised - .8, 0, 1) * 1.6)
lac = mix(lin("3a1a12"), lin("6e3524"), grain * .8 + (cloud - .5) * .5)
lac = mix(lac, lin("b8823e"), np.clip(line * 1.7 - .35, 0, 1))
lac = mix(lac, lin("8a4a34"), scratch * .5)
hide = mix(lin("1d1614"), lin("46362e"), lap * .55 + (cloud - .5) * .7 + pits * .3)
hide = mix(hide, lin("0c0908"), edge * .8)
alb = np.where(grip[..., None], hide, np.where(wood[..., None], lac, metal))
rough = np.where(grip, .72 - .12 * lap + .1 * pits, np.where(wood, np.where(line > .35, .38, .46 + .12 * grain), .20 + .34 * hollow + .12 * pits + .1 * scratch))
met = np.where(grip, 0, np.where(wood, np.clip(line * 1.8 - .5, 0, 1), 1.0))
soft = np.asarray(Image.fromarray((np.clip(vine, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
glow = np.where(gold, np.clip(soft * 1.5 - vine, 0, 1) ** 1.2, 0) + np.where(wood, np.clip(line, 0, 1), 0)
save = lambda a, n: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype("uint8")).save(f"{OUT}/staff_{n}.png")
save(alb, "albedo")
save(np.dstack([rough, met, glow]), "rmg")
dv, du = np.gradient(height)
du = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
k = 9.0
n = np.dstack([-du * k / AR, dv * k, np.ones_like(du)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
save(n * .5 + .5, "normal")
print("staff maps", height.max())
