"""Paints the hero's one sheet: what faces us from the front picture, what faces away from the back picture."""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
D = "C:/Work/GAME/prototype3d/"
sys.path[:0] = [D + "tools", D + "tools/ai"]
from hero2_prep import fill  # noqa: E402
from pieces import PIC, R, figure  # noqa: E402
OUT = D + "assets/hero2"
S, CX, BY = 1.78 / 948, 427, 1099
K = 3
Z = lambda n: np.load(f"{OUT}/bake/{n}.npy").astype(np.float32)
pos, onrm, ao, tn, sk = (Z(k) for k in ("pos", "onrm", "ao", "tnrm", "skin"))
which = np.load(f"{OUT}/bake/which.npy"); fine = np.load(f"{OUT}/bake/fine.npz"); ORDER = json.load(open(f"{OUT}/bake/order.json"))
size = which.shape[0]
onrm = onrm * 2 - 1
FIG = {k: figure(v) for k, v in PIC.items()}
ss = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
lin = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def outline(n):
    return np.asarray(Image.open(R + f"pm_{n}.png")) > 127


def poly(p):
    m = Image.new("L", (864, 1152), 0); ImageDraw.Draw(m).polygon(p, fill=255); return np.asarray(m) > 0


def dress(pic, m):
    """One piece's own colours, enlarged, pushed outward past its edge."""
    m = nd.binary_erosion(m & FIG[pic][0], iterations=2)
    f = Image.fromarray(fill(FIG[pic][1], m).clip(0, 255).astype("uint8"))
    big = f.resize((864 * K, 1152 * K), Image.LANCZOS).filter(ImageFilter.UnsharpMask(4, 45, 2))
    return np.asarray(big).astype(np.float32) / 255


def sample(d, px, py):
    return np.stack([nd.map_coordinates(d[..., i], [py * K - .5, px * K - .5], order=1, mode="nearest") for i in range(3)], -1)


flip = lambda m: m[:, np.clip(2 * CX - np.arange(864), 0, 863)]
a_ = FIG["back"][1]
capered = (a_[..., 0] > 60) & (a_[..., 1] < a_[..., 0] * .33)
BACK = {"shoulder": flip(outline("shoulder")), "bracer": flip(outline("bracer")), "boot": flip(outline("boot")), "crown": flip(outline("crown")),
        "chest": poly([(384, 290), (470, 290), (494, 350), (496, 478), (362, 478), (360, 350)]),
        "belt": poly([(366, 476), (500, 476), (500, 560), (510, 620), (440, 596), (374, 600)]),
        "tasset": poly([(478, 612), (502, 604), (532, 640), (586, 760), (590, 806), (516, 824), (494, 700)])}
g = np.random.default_rng(5)
vol = lambda p, sc, seed: nd.map_coordinates(np.random.default_rng(seed).random((64, 64, 64), np.float32), [(p[..., i] * sc[i]) % 64 for i in range(3)], order=1, mode="wrap")
ALB, ROU, MET = np.zeros((size, size, 3), np.float32), np.full((size, size), .8, np.float32), np.zeros((size, size), np.float32)


def side_on(d, px, py, y, nx, front):
    """Round the sides the picture is folded back on itself, so nothing is dragged out into a streak."""
    sx = np.where(nx >= 0, 1., -1.)
    fold = np.abs(((y - front) / S * .8 + 5) % 64 - 32)
    return sample(d, px - sx * (4 + (32 - fold)), py)


def back_in(o, lo, hi):
    """Past hi the pattern turns back on itself, between lo and hi, instead of being dragged out."""
    a = np.abs(o); w = hi - lo
    return np.sign(o) * np.where(a > hi, hi - np.abs((a - hi + w) % (2 * w) - w), a)


for k, n in enumerate(ORDER):
    m = which == k
    p, q, oc = pos[m], onrm[m], np.clip(ao[m][:, 0], 0, 1)
    px, py, y = p[:, 0] / S + CX, BY - p[:, 2] / S, p[:, 1]
    hi = fine[n]
    fr = np.full((1152, 864), 9., np.float32); bk = np.full((1152, 864), -9., np.float32)
    ij = (np.clip((BY - hi[:, 2] / S).astype(int), 0, 1151), np.clip((hi[:, 0] / S + CX).astype(int), 0, 863))
    np.minimum.at(fr, ij, hi[:, 1]); np.maximum.at(bk, ij, hi[:, 1])
    fr, bk = nd.minimum_filter(fr, 3), nd.maximum_filter(bk, 3)
    at = (np.clip(py.astype(int), 0, 1151), np.clip(px.astype(int), 0, 863))
    soft_ = lambda m_: nd.map_coordinates(nd.gaussian_filter(np.clip(m_, -.5, .5), 1.2), [py - .5, px - .5], order=1, mode="nearest")      # by halves of a pixel, or its steps show as blocks
    a0, a1 = (-.085, -.040) if n == "body" else (-.045, -.018)
    seen, seenb = ss(-(y - soft_(fr)), a0, a1), ss(y - soft_(bk), a0, a1)
    gold, rough = np.zeros(len(p), np.float32), np.full(len(p), .82, np.float32)
    nz = vol(p, (260, 260, 260), 3)
    if n == "hands":
        s_ = sk[m]; col = np.where(s_ < .0031308, s_ * 12.92, 1.055 * np.clip(s_, 1e-6, 1) ** (1 / 2.4) - .055) * 1.0
        hp = FIG["front"][1][612:672, 214:242].reshape(-1, 3) / 255.                  # the hand's own colour in the picture
        hp = hp[(hp[:, 0] > .45) & (hp[:, 0] > hp[:, 2] * 1.15) & (hp.min(1) < .85)]
        col = col * (np.median(hp, 0) * 1.04 / np.median(col, 0))
        print("hand", np.median(hp, 0).round(2))
        rough[:] = .58
    elif n == "under":
        ang = np.arctan2(p[:, 0], -p[:, 1])
        fold = .5 + .5 * np.sin(ang * 28)
        col = lin("541c1c") + (lin("7c2a26") - lin("541c1c")) * (fold * .6 + nz * .4)[:, None]
        hem = ss(py, 772, 778) * (1 - ss(py, 783, 787))
        col += (lin("a8743a") - col) * (hem * .8)[:, None]
        rough[:] = .86
    else:
        pic = "base" if n in ("body", "head") else "front"
        d = dress(pic, outline(n))
        direct = sample(d, px, py)
        wf = ss(-q[:, 1], .12, .42) * seen
        rim = side_on(d, px, py, y, q[:, 0], fr[at])
        col = rim + (direct - rim) * wf[:, None]
        if n in BACK:
            bm = BACK[n] & ~(nd.binary_opening(capered, iterations=2) & (n in ("shoulder", "boot", "tasset")))
            db = dress("back", bm)
            bx = 2 * CX - px
            wb = ss(q[:, 1], .22, .55) * (.35 + .65 * seenb)
            if n == "chest":                                   # the picture shows his back only between the cape's halves
                bx = CX + back_in(bx - CX, 22, 58)
            if n == "belt":
                bx = CX + back_in(bx - CX, 28, 60)
            if n == "bracer":                                  # the plate over the hand is the same on both faces
                wb = wb * (1 - ss(py, 594, 604)); g_ = ss(py, 594, 604)
                col += (direct - col) * g_[:, None]; oc = oc + (1 - oc) * g_ * .8
            col += (sample(db, bx, py) - col) * wb[:, None]
            if n == "boot":                                    # the round ornament half seen in the picture is whole from the side
                o_ = nd.binary_erosion(outline(n), iterations=3)
                xe = np.where(o_.any(1), 863 - o_[:, ::-1].argmax(1), 0).astype(np.float32)
                xe[870:1020] = nd.gaussian_filter1d(nd.median_filter(xe[870:1020], 9), 3)
                row = np.clip(py.astype(int), 0, 1151)
                y0, y1 = np.full(1152, 9., np.float32), np.full(1152, -9., np.float32)
                np.minimum.at(y0, ij[0], hi[:, 1]); np.maximum.at(y1, ij[0], hi[:, 1])
                far = np.abs(y - (y0 + y1)[row] / 2) / np.maximum((y1 - y0)[row] / 2, .02)
                w_ = ss(np.abs(q[:, 0]), .55, .85) * ss(py, 872, 884) * (1 - ss(py, 1000, 1016))
                col += (sample(d, xe[row] - 1 - 34 * np.clip(far, 0, 1), py) - col) * w_[:, None]
        elif n == "body":                                      # plain cloth behind, in the front's own colours
            weave = .5 + .25 * np.sin(p[:, 0] / S * 3.1) + .25 * np.sin(p[:, 2] / S * 3.1)
            big = vol(p, (26, 26, 14), 8)
            bands = [(0, "8a3538"), (497, "5d4a40"), (540, "853437"), (697, "464039"), (866, "4c4036"), (1022, "cfc6b8"), (1052, "4a443d")]
            cloth = FIG["base"][1] / 255.
            red = lambda y0, y1: np.median(cloth[y0:y1, CX - 70:CX + 70].reshape(-1, 3), 0)
            lin_ = lin
            own = {"8a3538": red(350, 480), "853437": red(570, 680)}
            lin = lambda h: own.get(h, lin_(h)) if isinstance(h, str) else h
            print("cloth", own)
            tone = np.zeros_like(col)
            for (y0, h), (y1, _) in zip(bands, bands[1:] + [(1400, "")]):
                w = ss(py, y0 - 2, y0 + 2) * (1 - ss(py, y1 - 2, y1 + 2)) if y0 else 1 - ss(py, y1 - 2, y1 + 2)
                tone += lin(h) * w[:, None]
            arm = (np.abs(px - CX) > 150) & (py > 496) & (py < 640)
            strand = vol(p, (420, 420, 60), 1)
            tone = np.where(arm[:, None], lin("5d3b1d") + (lin("b07d45") - lin("5d3b1d")) * strand[:, None], tone * (.88 + .05 * weave + .24 * big)[:, None])
            lin = lin_
            o_ = np.abs(px - CX)                                # his own cloth with its folds, taken from beside the lapel and the knot
            x_ = np.where((py < 690) & (o_ < 105), CX - np.where(o_ < 48, 96 - o_, o_), px)
            real = sample(d, x_, py)
            low = nd.gaussian_filter(nd.zoom(d.mean(2), 1 / 6, order=1), 9)      # its broad shading goes, its folds stay
            lo_ = nd.map_coordinates(low, [py * K / 6, x_ * K / 6], order=1, mode="nearest")
            real = real * np.clip(tone.mean(1) / np.maximum(lo_, .03), .6, 1.7)[:, None]
            k_ = .75 - .55 * ss(-np.abs(px - CX), -112, -96) * (py < 690)      # the middle of his back stays plain: no folds mirrored down the spine
            tone = np.where(arm[:, None], tone, tone * (1 - k_)[:, None] + real * k_[:, None])
            wb = np.maximum(ss(q[:, 1], -.10, .30), 1 - np.maximum(seen, ss(q[:, 1], -.9, -.1)))
            wb = np.maximum(wb, arm * np.maximum(ss(np.abs(q[:, 0]), .45, .75), ss(col.min(1), .45, .55)))      # fur, not the grey behind him
            col += (tone - col) * wb[:, None]
            rough[:] = .88
        elif n == "head":
            strand = vol(p, (420, 420, 45), 1) * .6 + vol(p, (900, 900, 90), 2) * .4
            hair = lin("5c3a1c") + (lin("c08d55") - lin("5c3a1c")) * np.clip(strand * 1.6 - .3, 0, 1)[:, None]
            ear = np.zeros(len(p), bool)
            kh = np.maximum(ss(q[:, 1], -.55, -.15), 1 - seen) * (1 - ear)
            col += (hair - col) * kh[:, None]
            pin = ss(np.abs(px - CX), 47.5, 50) * ss(py, 212, 216) * (1 - ss(py, 251, 256))       # the ears themselves, skin all round
            depth_in = ss(-q[:, 1], -.2, .8) * (1 - oc * .6)
            skin_ = lin("b27858") + (lin("7a4034") - lin("b27858")) * np.clip(depth_in + (nz - .5) * .15, 0, 1)[:, None]
            col += (skin_ - col) * (pin * (1 - wf * .8))[:, None]
            face = ((px - CX) / 37) ** 2 + ((py - 243) / 42) ** 2 < 1
            rough = np.where(face & (kh < .4), .58, .90)
    if n not in ("hands", "under"):
        mx, mn = col.max(1), col.min(1)
        L = col @ np.array([.3, .59, .11], np.float32)
        if n not in ("head", "body"):
            sat = (mx - mn) / np.maximum(mx, 1e-3)
            hue = 60 * (col[:, 1] - col[:, 2]) / np.maximum(mx - mn, 1e-3)
            gold = ss(hue, 30, 36) * (1 - ss(hue, 56, 64)) * ss(sat, .30, .44) * ss(mx, .24, .38) * (col[:, 0] >= col[:, 1]) * (col[:, 1] >= col[:, 2])
            shine = np.clip((mx - .25) / .6, 0, 1)
            jade = ss(col[:, 1] - col[:, 0], .02, .08)
            rough = .66 - .10 * shine
            rough = rough + (.40 - .14 * shine - rough) * gold
            rough = np.where(jade > .5, .34, rough)
            col = np.clip(col, 0, 1) ** (1.06 - .18 * gold)[:, None] * (1 + (np.array([1.20, 1.07, .86], np.float32) - 1) * gold[:, None])
        elif n == "body":
            col = np.clip(col, 0, 1) ** .96
    rough = np.clip(rough + (nz - .5) * .08, .16, 1)
    col = col * (1 - (1 - oc ** .8) * (.20 if n == "head" else .42))[:, None]
    ALB[m], ROU[m], MET[m] = col, rough, gold
    print("painted", n, "metal %.2f" % gold.mean(), flush=True)
used = which < 255
near = nd.distance_transform_edt(~used, return_distances=False, return_indices=True)
fix = lambda a: a[near[0], near[1]]
save = lambda a, k: Image.fromarray((np.clip(fix(a), 0, 1) * 255).round().astype("uint8")).save(f"{OUT}/hero_{k}.png")
save(ALB, "albedo")
save(np.dstack([ROU, MET, np.zeros_like(ROU)]), "rmg")
bad = (tn[..., 2] < .62) | (which == ORDER.index("hands"))      # detail read off the wrong side of a thin plate comes out black
print("normals laid flat %.2f%%" % (bad[used].mean() * 100))
bad = nd.binary_dilation(bad, iterations=max(1, size // 2048)) & used
tn[bad] = (.5, .5, 1)
save(tn, "normal")
