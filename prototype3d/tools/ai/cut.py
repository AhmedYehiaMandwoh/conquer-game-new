"""Cuts the hero out of the reference picture: no staff, no ground shadow, white around him."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = "C:/Work/GAME/prototype3d/ref/"
im = Image.open(R + "hero.png").convert("RGB")
a = np.asarray(im).astype(float)
W, H = im.size
bg = a.min(2) > 226
chroma = a.max(2) - a.min(2)
shade = (chroma < 11) & (a.mean(2) > 62)               # the floor's shadow is a neutral grey
yy, xx = np.mgrid[:H, :W]
free = bg | (shade & (yy > 860))
m = Image.fromarray((~free * 255).astype("uint8"))
d = ImageDraw.Draw(m)
d.rectangle((700, 0, W, H), fill=0)                    # the staff drawn alone
d.polygon([(20, 1000), (20, 960), (262, 640), (300, 672), (60, 1005)], fill=0)   # its lower end
d.polygon([(487, 372), (482, 345), (650, 80), (700, 80), (700, 130), (520, 340), (506, 352)], fill=0)  # and upper
d.polygon([(486, 380), (500, 348), (520, 330), (512, 368), (497, 377)], fill=0)
d.polygon([(296, 628), (352, 540), (361, 552), (345, 600), (314, 645), (300, 640)], fill=0)   # the grip above his fist
if "plumes":                                           # moving parts are modelled on their own
    d.polygon([(340, 100), (530, 100), (530, 240), (471, 240), (471, 226), (458, 214), (443, 209), (428, 214), (416, 226), (416, 240), (340, 240)], fill=0)
    d.polygon([(455, 893), (476, 890), (477, 872), (500, 884), (501, 899), (504, 922), (514, 946), (524, 970), (490, 972), (462, 935)], fill=0)
    d.polygon([(571, 926), (612, 915), (612, 955), (569, 966)], fill=0)
    d.polygon([(521, 492), (541, 494), (543, 520), (556, 543), (561, 572), (571, 592), (581, 614), (582, 634), (576, 660), (572, 678), (581, 681), (590, 667), (596, 685), (582, 707), (589, 718),
               (602, 713), (650, 900), (632, 932), (572, 906), (571, 880), (577, 856), (573, 838), (577, 831), (602, 816), (601, 800), (591, 780), (566, 700), (567, 682), (557, 664), (541, 630), (526, 600), (518, 585), (518, 560), (523, 535), (527, 522)], fill=0)
    d.polygon([(298, 823), (278, 910), (333, 891), (331, 872), (321, 852), (325, 838)], fill=0)
    d.polygon([(330, 640), (349, 560), (352, 585), (345, 606), (338, 640)], fill=0)
m = m.filter(ImageFilter.MedianFilter(5))
q = np.asarray(m) > 127
seen = np.zeros_like(q)                                # keep only what hangs together with him
stack = [(560, 443)]
while stack:
    y, x = stack.pop()
    if 0 <= y < H and 0 <= x < W and q[y, x] and not seen[y, x]:
        seen[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
out = Image.new("RGB", im.size, "white")
mask = Image.fromarray((seen * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.6))
out.paste(im, (0, 0), mask)
mask.save(R + "mask.png")
ys, xs = np.where(seen)
print("box", xs.min(), ys.min(), xs.max(), ys.max())


def frame(box, size, name):
    c = out.crop(box)
    s = int(max(c.size) * 1.2)
    f = Image.new("RGB", (s, s), "white")
    at = ((s - c.size[0]) // 2, (s - c.size[1]) // 2)
    f.paste(c, at)
    f.resize((size, size), Image.LANCZOS).save(R + name)
    print(name, "scale", size / s, "origin", box[0] - at[0], box[1] - at[1])


frame((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), 1024, "in_full.png")
h = Image.new("L", im.size, 0)                         # head and collar alone
ImageDraw.Draw(h).polygon([(385, 200), (505, 200), (505, 372), (492, 384), (478, 398), (440, 405), (405, 392), (392, 372), (380, 350)], fill=255)
solo = Image.new("RGB", im.size, "white")
solo.paste(out, (0, 0), h)
out = solo
frame((388, 205, 500, 405), 1024, "in_head.png")
