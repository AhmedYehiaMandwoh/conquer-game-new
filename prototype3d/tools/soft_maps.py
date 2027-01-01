"""One sheet for everything that swings: the cape, the two pheasant plumes and the tail's fur."""
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
W, H = 2048, 1024
g = np.random.default_rng(7)
lin = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
mix = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]


def noise(h, w, sy, sx, octs=5):
    out = np.zeros((h, w), np.float32)
    for o in range(octs):
        a = Image.fromarray(g.random((sy * 2 ** o + 1, sx * 2 ** o + 1), np.float32)).resize((w, h), Image.BICUBIC)
        out += np.asarray(a) * .5 ** o
    return (out - out.min()) / (out.max() - out.min())


alb = np.zeros((H, W, 3), np.float32)
hei = np.zeros((H, W), np.float32)
rou = np.full((H, W), .8, np.float32)
alp = np.ones((H, W), np.float32)
# cape: x 0..1023
v, u = np.mgrid[:H, :1024] / 1024
wear = noise(H, 1024, 6, 6)
weave = (np.sin(u * 1024 * math.pi / 3) * .5 + .5) * .5 + (np.sin(v * 1024 * math.pi / 3) * .5 + .5) * .5
c = mix(lin("5c1012"), lin("9c2022"), wear * .9 + (weave - .5) * .25)
hem = np.minimum(np.minimum(u, 1 - u), 1 - v)
seam = np.exp(-((hem - .022) / .0035) ** 2)
c = mix(c, lin("3c0a0b"), seam * .7 + (hem < .006) * .5)
swirl = np.zeros((H, 1024), np.float32)                 # the reference cape is plain
c = mix(c, lin("c0483a"), swirl * .35)
alb[:, :1024], hei[:, :1024], rou[:, :1024] = c, weave * .35 + swirl * .8 + (hem < .022) * .8, .78 - swirl * .15
# plume: x 1024..1279, its foot at the bottom
pw = 256
v, u = np.mgrid[:H, :pw]
t = 1 - v / H                                        # 0 at the crown, 1 at the tip
s = (u - pw / 2) / (pw / 2)
slant = t + np.abs(s) * .035
bars = .5 + .5 * np.sin(slant * 95 + np.sin(slant * 31) * 1.2 + np.sign(s) * .5)
barb = noise(H, pw, 90, 3, 4)
col = mix(lin("d9c3a0"), lin("5b3a24"), np.clip(bars * 1.9 - .95, 0, 1) * .9)
col = mix(col, lin("3f2a1b"), np.clip((slant - .50) / .20, 0, 1) * (.55 + .45 * bars))
col = col * (.78 + .44 * barb)[..., None]
wide = np.where(t < .17, .92, .80 * np.clip((1.0 - t) / .52, 0, 1) ** .55 * np.clip(.35 + t * 2.4, 0, 1))
rag = (noise(H, pw, 170, 1, 3) - .45) * .34
a = (np.abs(s) < wide + rag * (wide > .1)).astype(np.float32)
for k, (h0, tone) in enumerate((("b3201c", 0), ("1f6b3a", 1), ("b3201c", 2))):      # red, green, red tufts at the foot
    y0 = .012 + k * .050
    tooth = .022 * np.abs(((u / pw * 5) % 1) - .5) * 2
    band = (t > y0 - .005) & (t < y0 + .042 + tooth)
    shade = .55 + .75 * np.clip((t - y0) / .06, 0, 1)
    col = np.where(band[..., None], lin(h0) * (shade * (.8 + .4 * barb))[..., None], col)
    a = np.where(band & (np.abs(s) < .95), 1, a)
quill = np.exp(-(s / .035) ** 2)
col = mix(col, lin("e8d7b4"), quill * (t > .16) * .8)
alb[:, 1024:1280], alp[:, 1024:1280], rou[:, 1024:1280] = col, a, .62
hei[:, 1024:1280] = barb * .8 + quill
# fur: x 1280..1535 root at the bottom, for the tail
n = noise(H, 256, 3, 60, 4)
alb[:, 1280:1536] = mix(lin("4a2f1a"), lin("a67c4c"), n * .8 + (np.mgrid[:H, :256][0] / H < .4) * .12)
hei[:, 1280:1536] = n * 1.4
rou[:, 1280:1536] = .85
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype("uint8")).save(f"{OUT}/soft_{k}.png")
save(np.dstack([alb, alp]), "albedo")
save(np.dstack([rou, np.zeros_like(rou), np.zeros_like(rou)]), "rmg")
dv, du = np.gradient(hei)
nn = np.dstack([-du * 2.2, dv * 2.2, np.ones_like(du)])
nn /= np.linalg.norm(nn, axis=2, keepdims=True)
save(nn * .5 + .5, "normal")
