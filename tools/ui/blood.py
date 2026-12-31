"""Paints the blood a fallen creature leaves on the ground: python tools/ui/blood.py
Four pools, already seen from the game's camera (twice as wide as high). Needs numpy, scipy and Pillow."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

OUT = Path(__file__).resolve().parents[2] / "client/assets/world"
W, H, S = 240, 120, 4


def pool(seed):
    rng = np.random.default_rng(seed)
    n = W * S
    yy, xx = np.mgrid[0:n, 0:n] / n * 2 - 1
    field = np.zeros((n, n))

    def blob(x, y, r, k=1.0):
        nonlocal field
        field += k * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (r * r))
    blob(0, 0, .24, 1.3)
    for _ in range(16):                                           # the pool spreads unevenly
        a, d = rng.uniform(0, 6.28), rng.uniform(.14, .44)
        blob(np.cos(a) * d, np.sin(a) * d, rng.uniform(.06, .15))
    way = rng.uniform(0, 6.28)
    for _ in range(34):                                           # drops, most of them thrown one way
        a, d = way + rng.normal(0, .8), rng.uniform(.45, .88)
        r = rng.uniform(.012, .042) * (1.25 - d)
        for t in range(3):
            blob(np.cos(a) * (d - t * r * .8), np.sin(a) * (d - t * r * .8), r * (1 - t * .22), 1.1)
    rough = nd.gaussian_filter(rng.random((n, n)), n / 26)
    rough = (rough - rough.mean()) / rough.std()
    field += rough * .12 * np.clip(field * 3, 0, 1)
    m = np.clip((field - .52) / .10, 0, 1)
    deep = np.clip(nd.gaussian_filter(m, n / 34) * 1.35 - .35, 0, 1)
    h = nd.gaussian_filter(m, n / 110)
    gy, gx = np.gradient(h)
    wet = np.clip((-gx * .5 - gy) * 60, 0, 1) ** 2 * .22           # the rim nearest the light shines a little
    sky = nd.gaussian_filter(rng.random((n, n)), (n / 90, n / 34))
    sky = (sky - sky.mean()) / sky.std()
    wet += np.clip((sky - 1.25) / .8, 0, 1) * deep * .42           # and the sky lies on the wet middle
    fine = nd.gaussian_filter(rng.random((n, n)), 3)
    fine = (fine - fine.mean()) / fine.std()
    c = np.array([.60, .022, .020]) * (1 - deep[..., None]) + np.array([.36, .010, .014]) * deep[..., None]
    c = c * (1 + .06 * fine[..., None]) + np.array([.85, .42, .38]) * (wet * .55)[..., None]
    a = m * (.66 + .24 * deep)
    im = Image.fromarray(np.uint8(np.clip(np.dstack([c, a]), 0, 1) * 255), "RGBA")
    return im.resize((W, H), Image.LANCZOS)


for i, seed in enumerate((11, 24, 37, 58), 1):
    pool(seed).save(OUT / f"blood_{i}.png")
