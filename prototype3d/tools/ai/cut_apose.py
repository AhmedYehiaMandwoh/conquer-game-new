"""The hero in his open stance, cut out of ref/hero_apose.png: whole, without plumes, and the head alone."""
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
edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
big = [i + 1 for i, n in enumerate(nd.sum(free, lab, range(1, lab.max() + 1))) if n > 500]
body = ~np.isin(lab, [i for i in set(edge) | set(big) if i])
body = nd.binary_opening(body, iterations=1)
lab, n = nd.label(body)
body = lab == 1 + np.argmax(nd.sum(body, lab, range(1, n + 1)))


def save(keep, name):
    m = Image.fromarray((keep * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.7))
    o = Image.new("RGB", im.size, "white")
    o.paste(im, (0, 0), m)
    ys, xs = np.where(keep)
    c = o.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    s = int(max(c.size) * 1.14)
    f = Image.new("RGB", (s, s), "white")
    f.paste(c, ((s - c.width) // 2, (s - c.height) // 2))
    f.resize((1024, 1024), Image.LANCZOS).save(R + name)
    print(name, c.size)


bald = body.copy()
bald[:232, :526] = 0
bald[:232, 617:] = 0
bald[:166] = 0
save(body, "ap_full.png"), save(bald, "ap_body.png")
h = Image.new("L", im.size, 0)
ImageDraw.Draw(h).polygon([(480, 160), (660, 160), (660, 350), (632, 388), (612, 436), (571, 446), (530, 436), (510, 388), (480, 350)], fill=255)
save(bald & (np.asarray(h) > 0), "ap_head.png")
