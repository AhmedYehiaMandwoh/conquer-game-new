"""Fine relief drawn from Ahmed's three pictures: ref/relief_{front,base,back}.png"""
import sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, "C:/Work/GAME/prototype3d/tools/ai")
from pieces import PIC, R, figure  # noqa: E402


def fill(a, m):
    """Pushes the inside colours outward, so nothing outside the outline is ever sampled."""
    lv = [(a * m[..., None], m.astype(np.float32))]
    while min(lv[-1][1].shape) > 2:
        c, w = lv[-1]
        h, k = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2
        s = lambda q: q[:h:2, :k:2] + q[1:h:2, :k:2] + q[:h:2, 1:k:2] + q[1:h:2, 1:k:2]
        lv.append((s(c), s(w)))
    c, w = lv[-1]
    cur = c / np.maximum(w, 1e-6)[..., None]
    for c, w in lv[-2::-1]:
        up = np.stack([np.asarray(Image.fromarray(cur[..., i].astype(np.float32)).resize((c.shape[1], c.shape[0]), Image.BILINEAR)) for i in range(3)], 2)
        k = np.clip(w, 0, 1)[..., None]
        cur = c / np.maximum(w, 1e-6)[..., None] * k + up * (1 - k)
    return cur


if __name__ == "__main__":
    for n, im in PIC.items():
        m, a = figure(im)
        for _ in range(2):
            m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
        f = Image.fromarray(fill(a, m).clip(0, 255).astype("uint8"))
        big = f.resize((im.width * 4, im.height * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(5, 40, 2)).convert("L")
        g = np.asarray(big).astype(np.float32)
        b = lambda k: np.asarray(big.filter(ImageFilter.GaussianBlur(k))).astype(np.float32)
        hp = (b(2) - b(22)) * .8 + (g - b(4)) * .2
        Image.fromarray((127 + 110 * np.tanh(hp / 62)).clip(0, 255).astype("uint8")).save(R + f"relief_{n}.png")
        print("relief", n)
