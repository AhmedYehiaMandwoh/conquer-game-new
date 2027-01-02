# minimap_plaza.py OUT.png : takes the old dragon fountain off the painted small map (as committed in 12dc4cd); stone and dark band are taken from the same picture
import io, subprocess, sys
import numpy as np
from PIL import Image
raw = subprocess.run(["git", "show", "12dc4cd:prototype3d/assets/world/twin_city/minimap.png"], capture_output=True, check=True).stdout
src = Image.open(io.BytesIO(raw)); mode = src.mode
im = np.array(src.convert("RGBA")).astype(float)
X, Y = 360, 120                                  # everything below is measured from here
a = im[Y:Y + 140, X:X + 180, :3]
yy, xx = np.mgrid[0:140, 0:180]
far = np.abs(xx - 84) / 55.5 + np.abs(yy - 69.5) / 27.0      # 1 on the inner edge of the dark band
gone = (np.abs(xx - 84) / 42.0 + np.abs(yy - 67.5) / 23.0 < 1) | ((xx > 72) & (xx < 99) & (yy > 36) & (yy < 62) & (np.abs(xx - 84) / 65.5 + np.abs(yy - 69.5) / 33.0 < 1))
rng = np.random.default_rng(4)


def fill(mask, lo, hi, h, w):
    """covers the mask with small soft-edged pieces of clean ground"""
    lum = a.mean(2); flat = a.max(2) - a.min(2)
    ok = (lum > lo) & (lum < hi) & (flat < 32) & ~gone
    spots = [(y, x) for y in range(18, 100 - h) for x in range(20, 150 - w) if ok[y:y + h, x:x + w].all()]
    assert len(spots) > 15, len(spots)
    wy = np.minimum(np.arange(h) + 1, h - np.arange(h)); wx = np.minimum(np.arange(w) + 1, w - np.arange(w))
    k = np.minimum(np.minimum.outer(wy, wx), 2).astype(float)[..., None] ** 3
    s = np.zeros_like(a); n = np.zeros(a.shape[:2] + (1,))
    for y in range(20, 110, h - 2):
        for x in range(20, 150, w - 2):
            v, u = spots[rng.integers(len(spots))]
            s[y:y + h, x:x + w] += a[v:v + h, u:u + w] * k; n[y:y + h, x:x + w] += k
    return np.where(mask[..., None], s / np.maximum(n, 1e-6), a)


stone = fill(gone, 105, 205, 7, 10)
dark = fill(gone, 55, 100, 3, 5)
a[:] = np.where((gone & (far < 1))[..., None], stone, np.where(gone[..., None], dark, a))
Image.fromarray(im.round().astype("uint8"), "RGBA").convert(mode).save(sys.argv[1])
