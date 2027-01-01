"""From the picture: a clean enlarged copy to dress the body with, and its fine relief."""
import numpy as np
from PIL import Image, ImageFilter
R = "D:/Work/GAME/prototype3d/ref/"
im = Image.open(R + "hero.png").convert("RGB")
m = np.asarray(Image.open(R + "mask.png")) > 200
for _ in range(2):                                     # stay clear of the blurred rim
    m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
a = np.asarray(im).astype(np.float32)


def fill(a, m):
    """Pushes the inside colours outward, so nothing outside him is ever sampled."""
    lv, w = [(a * m[..., None], m.astype(np.float32))], None
    while min(lv[-1][1].shape) > 2:
        c, w = lv[-1]
        h, k = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2
        s = lambda q: q[:h:2, :k:2] + q[1:h:2, :k:2] + q[:h:2, 1:k:2] + q[1:h:2, 1:k:2]
        lv.append((s(c), s(w)))
    c, w = lv[-1]
    cur = c / np.maximum(w, 1e-6)[..., None]
    for c, w in lv[-2::-1]:
        up = np.stack([np.asarray(Image.fromarray(cur[..., i]).resize((c.shape[1], c.shape[0]), Image.BILINEAR)) for i in range(3)], 2)
        k = np.clip(w / 1.0, 0, 1)[..., None]
        cur = c / np.maximum(w, 1e-6)[..., None] * k + up * (1 - k)
    return cur


f = Image.fromarray(fill(a, m).clip(0, 255).astype("uint8"))
big = f.resize((im.width * 4, im.height * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(5, 45, 2))
big.save(R + "dress.png")
g = np.asarray(big.convert("L")).astype(np.float32)
b = lambda k: np.asarray(Image.fromarray(g.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(k))).astype(np.float32)
hp = (b(2) - b(22)) * .8 + (g - b(4)) * .25
hp = 127 + 110 * np.tanh(hp / 62)
Image.fromarray(hp.clip(0, 255).astype("uint8")).save(R + "relief.png")
