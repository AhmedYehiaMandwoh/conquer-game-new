"""Each piece of the hero's armour cut out of ref/hero_apose.png on its own, so the converter spends all its detail on it.
Writes ref/pc_NAME.png and ref/pieces.json: where each piece sits in the picture."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
R = "D:/Work/GAME/prototype3d/ref/"
im = Image.open(R + "hero_apose.png").convert("RGB")
a = np.asarray(im).astype(float)
H, W = a.shape[:2]
chroma, lum = a.max(2) - a.min(2), a.mean(2)
yy = np.mgrid[:H, :W][0]
free = (chroma < 13) & ((lum > 196) | ((yy > 1240) & (lum > 105)))
lab, _ = nd.label(free)
big = [i + 1 for i, n in enumerate(nd.sum(free, lab, range(1, lab.max() + 1))) if n > 500]
body = nd.binary_opening(~np.isin(lab, big))
red = (a[..., 0] > 34) & (a[..., 1] < a[..., 0] * .36) & (a[..., 2] < a[..., 0] * .46)      # the cape's cloth
P = {  # his right side is made, his left is its mirror
    "shoulder": [(432, 352), (446, 372), (462, 380), (458, 400), (456, 440), (458, 462), (440, 488), (428, 494), (408, 548), (384, 590), (296, 560), (318, 520), (346, 482), (328, 450), (356, 392), (408, 360)],
    "chest": [(512, 372), (545, 412), (570, 440), (596, 412), (630, 372), (642, 400), (668, 430), (694, 440), (697, 500), (697, 590), (690, 622), (650, 618), (610, 606), (570, 598), (530, 606), (490, 618), (452, 622), (444, 590), (446, 500), (448, 440), (474, 430), (500, 400)],
    "belt": [(438, 608), (480, 612), (528, 632), (570, 618), (614, 632), (660, 612), (702, 608), (700, 640), (690, 700), (722, 760), (752, 850), (740, 878), (640, 862), (636, 890), (616, 905), (600, 890), (598, 780), (540, 780), (536, 890), (520, 905), (502, 890), (500, 862), (396, 878), (384, 850), (420, 760), (450, 700), (440, 640)],
    "tasset": [(404, 862), (440, 872), (502, 856), (506, 880), (486, 1000), (466, 1092), (340, 1062), (352, 1010)],
    "apron": [(538, 760), (600, 760), (606, 890), (630, 880), (642, 1000), (646, 1180), (490, 1180), (494, 1000), (502, 880), (532, 890)],
    "bracer": [(298, 612), (340, 626), (392, 668), (372, 700), (326, 760), (322, 786), (290, 786), (262, 834), (240, 826), (262, 760), (288, 690)],
    "boot": [(374, 1132), (494, 1152), (486, 1260), (452, 1380), (452, 1450), (400, 1476), (316, 1476), (320, 1430), (366, 1380), (380, 1260)],
    "crown": [(528, 172), (545, 186), (571, 160), (598, 186), (616, 172), (618, 200), (608, 228), (536, 228), (526, 200)],
    "head": [(528, 226), (616, 226), (660, 260), (660, 350), (640, 372), (618, 412), (571, 428), (526, 412), (504, 372), (484, 350), (484, 260)]}
where = {}
for n, poly in P.items():
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    k = body & (np.asarray(m) > 0)
    if n not in ("chest", "head", "crown"):
        k &= ~nd.binary_opening(red, iterations=1)
    l, c = nd.label(nd.binary_opening(k, iterations=3))
    k = nd.binary_fill_holes(nd.binary_dilation(l == 1 + np.argmax(nd.sum(k, l, range(1, c + 1))), iterations=1) & k)
    Image.fromarray((k * 255).astype("uint8")).save(R + f"pm_{n}.png")
    ys, xs = np.where(k)
    b = [int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]
    s = max(b[2] - b[0], b[3] - b[1]) * 1.16
    z = 1024 / s
    o = [(b[0] + b[2]) / 2 - s / 2, (b[1] + b[3]) / 2 - s / 2]
    box = (o[0], o[1], o[0] + s, o[1] + s)
    cut = im.transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC).filter(ImageFilter.UnsharpMask(4, 60, 2))
    mk = Image.fromarray((k * 255).astype("uint8")).transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC).filter(ImageFilter.GaussianBlur(z * .8)).point(lambda v: max(0, min(255, int((v - 110) * 4))))
    f = Image.new("RGB", (1024, 1024), "white")
    f.paste(cut, (0, 0), mk)
    f.save(R + f"pc_{n}.png")
    where[n] = b
json.dump(where, open(R + "pieces.json", "w"))
c = Image.new("RGB", (5 * 380, 760))
for i, n in enumerate(P):
    c.paste(Image.open(R + f"pc_{n}.png").resize((376, 376)), (i % 5 * 380, i // 5 * 380))
c.save(R + "../shots/pieces.png")
print(where)
