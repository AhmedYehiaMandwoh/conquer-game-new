"""A stand-in body blown up from the outline, only to try the later stages while the converter is on its way."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
m = np.asarray(Image.open("C:/Work/GAME/prototype3d/ref/mask.png"))[200:1100, 240:640] > 128
d = nd.distance_transform_edt(m)
t = np.sqrt(np.clip(d * 2 * 45 - d * d, 0, 45 * 45)) * 1.1 * (d < 45) + 49.5 * (d >= 45)
t = nd.gaussian_filter(t, 2) * m
q = t[::2, ::2]
ok = m[::2, ::2]
H, W = q.shape
yy, xx = np.mgrid[:H, :W]
def side(sg): return np.stack([xx * 2, -yy * 2, sg * q], -1).reshape(-1, 3) / 900.
v = np.concatenate([side(1), side(-1)])
c = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
a = (yy * W + xx)[:-1, :-1][c]
fr = np.concatenate([np.stack([a, a + W, a + W + 1], 1), np.stack([a, a + W + 1, a + 1], 1)])
f = np.concatenate([fr, fr[:, ::-1] + H * W])
used = np.unique(f); idx = np.zeros(len(v), int); idx[used] = np.arange(len(used))
x, f = v[used], idx[f][:, ::-1]
with open("C:/Work/GAME/prototype3d/ref/proxy.ply", "wb") as o:
    o.write(f"ply\nformat binary_little_endian 1.0\nelement vertex {len(x)}\nproperty float x\nproperty float y\nproperty float z\nelement face {len(f)}\nproperty list uchar int vertex_indices\nend_header\n".encode())
    o.write(x.astype("<f4").tobytes())
    q = np.empty(len(f), dtype=[("n", "u1"), ("i", "<i4", 3)]); q["n"] = 3; q["i"] = f[:, ::-1]
    o.write(q.tobytes())
print(len(x), len(f))
