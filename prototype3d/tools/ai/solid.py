"""A thin, holed shell -> one closed solid that keeps the shell's surface. solid.py IN.ply OUT.ply FLOOR_FRACTION"""
import sys
import numpy as np
import trimesh
from scipy import ndimage as nd
from skimage import measure
m = trimesh.load(sys.argv[1], process=False)
v = np.asarray(m.vertices, np.float32)
h, r = .0055, .085
lo = v.min(0) - .10
n = np.ceil((v.max(0) + .10 - lo) / h).astype(int)
tri = v[np.asarray(m.faces)]
pts = np.concatenate([v, tri.mean(1), (tri[:, 0] + tri[:, 1]) / 2])
shell = np.zeros(n, bool)
shell[tuple(np.floor((pts - lo) / h).astype(int).T)] = True
d = nd.distance_transform_edt(~shell).astype(np.float32) * h
floor = int((v[:, 1].min() + (v[:, 1].max() - v[:, 1].min()) * float(sys.argv[3]) - lo[1]) / h)
wall = d <= r
wall[:, :floor] = True                                   # the neck's open end is stopped
lab, _ = nd.label(~wall)
out = lab == lab[0, -1, 0]
back = nd.distance_transform_edt(~out).astype(np.float32) * h - r
skin = h * .9 - d
phi = np.maximum(nd.gaussian_filter(back, .8) - h * .5, skin)
phi[:, :floor - 1] = -1
for a in range(3):
    s = [slice(None)] * 3
    s[a] = [0, -1]
    phi[tuple(s)] = -1
x, f, _, _ = measure.marching_cubes(nd.gaussian_filter(phi, .55), 0)
o = trimesh.Trimesh(x * h + lo + h / 2, f, process=True)
o = max(o.split(only_watertight=False), key=lambda q: len(q.faces))
trimesh.smoothing.filter_taubin(o, iterations=4)
if o.volume < 0:
    o.invert()
o.export(sys.argv[2])
print("SOLID", len(o.faces), "volume %.3f" % o.volume, "closed", o.is_watertight)
