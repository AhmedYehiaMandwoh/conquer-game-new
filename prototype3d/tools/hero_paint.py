"""Paints the hero's atlas from the picture: what faces the viewer is the picture itself, the rest continues it."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
D = "C:/Work/GAME/prototype3d/"
OUT = D + "assets/hero"
S = 1.78 / 832
Z = lambda n: np.load(f"{OUT}/bake/{n}.npy").astype(np.float32)
pos, on, ao, sk, ih, tn = (Z(k) for k in ("pos", "onrm", "ao", "skin", "ishand", "tnrm"))
size = pos.shape[0]
on = on * 2 - 1
used = np.abs(pos).sum(2) > 1e-6
dress = np.asarray(Image.open(D + "ref/dress.png").convert("RGB")).astype(np.float32) / 255
K = 4


def sample(px, py):
    return np.stack([nd.map_coordinates(dress[..., i], [py * K - .5, px * K - .5], order=1, mode="nearest") for i in range(3)], -1)


ss = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
px, py = pos[..., 0] / S + 443, 1085 - pos[..., 2] / S
y = pos[..., 1]
# who stands in front: nearest depth in every half pixel of the picture
hi = np.load(OUT + "/bake/high.npy")
near = np.full((1152, 864), 9., np.float32)
np.minimum.at(near, (np.clip((1085 - hi[:, 2] / S).astype(int), 0, 1151), np.clip((hi[:, 0] / S + 443).astype(int), 0, 863)), hi[:, 1])
near = nd.minimum_filter(near, 3)
front = near[np.clip(py.astype(int), 0, 1151), np.clip(px.astype(int), 0, 863)]
seen = ss(-(y - front), -.060, -.030)
wf = ss(-on[..., 1], .10, .38) * seen
direct = sample(px, py)
# round the sides the picture is folded back on itself, so no pixel is dragged out into a streak
sx = np.where(on[..., 0] >= 0, 1.0, -1.0)
fold = np.abs(((y - front) / S * .8 + 6) % 72 - 36)
side = sample(px - sx * (5 + (36 - fold) * ss(-np.abs(on[..., 1]), -.85, -.35)), py)
behind = sample(px, py)
rest = side + (behind - side) * ss(on[..., 1], .45, .75)[..., None]
col = rest + (direct - rest) * wf[..., None]
# fur over the back of the head
g = np.random.default_rng(2)
vol = lambda sc, seed: nd.map_coordinates(np.random.default_rng(seed).random((64, 64, 64), np.float32), [(pos[..., i] * sc[i]) % 64 for i in range(3)], order=1, mode="wrap")
strand = vol((420, 420, 45), 1) * .6 + vol((900, 900, 90), 2) * .4
lin = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
hair = lin("4a2f18") + (lin("a87a48") - lin("4a2f18")) * np.clip(strand * 1.6 - .3, 0, 1)[..., None]
inhead = (np.abs(px - 443) < 66) & (py > 252) & (py < 436)
crown = (np.abs(px - 443) < 40) & (py <= 253)
kh = np.where(inhead, 1 - wf, 0) * ss(on[..., 1], -.85, -.45) * (1 - (ss(np.abs(px - 443), 42, 47) * ss(py, 300, 306) * (1 - ss(py, 346, 354)) * (on[..., 1] < .3)))
col += (hair - col) * kh[..., None]
# even out the picture's own light a little: the game lights him itself
L = dress.mean(2)
big = nd.gaussian_filter(L, 46)
lev = nd.map_coordinates(big, [np.clip(py * K, 0, L.shape[0] - 1), np.clip(px * K, 0, L.shape[1] - 1)], order=1)
col *= (np.clip(.36 / np.maximum(lev, .08), .7, 2.0) ** np.where(inhead | crown, .22, .6))[..., None]

R, G, B = col[..., 0], col[..., 1], col[..., 2]
mx, mn = col.max(2), col.min(2)
sat = (mx - mn) / np.maximum(mx, 1e-3)
hue = 60 * (G - B) / np.maximum(mx - mn, 1e-3)              # only right for reds to yellows, which is all we ask
gold = ss(hue, 30, 37) * (1 - ss(hue, 56, 64)) * ss(sat, .30, .42) * ss(mx, .20, .34) * (R >= G) * (G >= B)
fillet = inhead & (py > 278) & (py < 308) & (on[..., 1] < .2)
gold = np.where(inhead, gold * fillet * ss(mx, .45, .6), gold)
pelt = (py > 480) & (py < 700) & (py < 705) & (np.abs(px - 443) < 125) & (np.abs(px - 443) > 0)
tiger = pelt & (((py > 590) & (np.abs(px - 443) > 38)) | (py < 540) & (np.abs(px - 443) > 60) & (py > 505))
belt = (py > 560) & (py < 592)
gold = np.where(tiger & ~belt, 0, gold)
gold = np.clip(nd.gaussian_filter(gold, 1.0) * 1.15, 0, 1)
face = inhead & (((px - 443) / 46) ** 2 + ((py - 342) / 50) ** 2 < 1) & (py > 303)
col = np.where(face[..., None], np.clip(col, 0, 1) ** 1.04, np.clip(col, 0, 1) ** .93)
hand = ih[..., 0] > .5
skin = inhead & (sat > .2) & (hue < 28) & (mx > .42) & (kh < .4)
gold = np.where(hand, 0, gold)
fur = (inhead & ~skin & ~fillet) | (tiger & ~belt) | (kh > .4)
shine = np.clip((mx - .25) / .6, 0, 1)
rough = np.where(fur, .95, np.where(skin | inhead, .74, .66 - .10 * shine))
rough = rough + (.42 - .16 * shine - rough) * gold
grain = vol((700, 700, 700), 5)
rough = np.clip(rough + (grain - .5) * .10, .16, 1)
warm = np.array([1.22, 1.08, .86], np.float32)               # metal shows its colour only by what it mirrors
col = col * (1 + (warm - 1) * gold[..., None])
sk = np.where(sk < .0031308, sk * 12.92, 1.055 * np.clip(sk, 1e-6, 1) ** (1 / 2.4) - .055)   # baked linear, saved as sRGB
handcol = sk * np.array([1.0, .93, .86], np.float32)
col = np.where(hand[..., None], handcol * (.75 + .25 * ao[..., :1]), col)
rough = np.where(hand, .55, rough)
occ = np.clip(ao[..., 0], 0, 1) ** .7
col *= (1 - (1 - occ) * (.06 + .50 * (1 - wf)) * np.where(inhead, .25, 1))[..., None]
near_ = nd.distance_transform_edt(~used, return_distances=False, return_indices=True)
fix = lambda a: a[near_[0], near_[1]]
save = lambda a, k: Image.fromarray((np.clip(fix(a), 0, 1) * 255).round().astype("uint8")).save(f"{OUT}/hero_{k}.png")
save(col, "albedo")
save(np.dstack([rough, gold, np.zeros_like(rough)]), "rmg")
bad = tn.sum(2) < .3
tn[bad] = (.5, .5, 1)
soft_ = np.where(inhead & (gold < .3), .55, 0)[..., None]      # a face is not carved like armour
tn = tn + (np.array([.5, .5, 1], np.float32) - tn) * soft_
save(tn, "normal")
print("painted", size, "gold %.2f" % gold[used].mean(), "seen %.2f" % wf[used].mean())
