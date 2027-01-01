"""Closes the small holes of converted shells and keeps their surface. close.py NAME,RADIUS,CELL ... (ref/pc_NAME_1.ply -> ref/so_NAME.ply)"""
import sys
import numpy as np
import trimesh
from scipy import ndimage as nd
from skimage import measure
R = "/p/ref/"
for job in sys.argv[1:]:
    name, r, h = job.split(",")
    r, h = float(r), float(h)
    m = trimesh.load(R + f"pc_{name}.ply" if name[-1].isdigit() else R + f"pc_{name}_1.ply", process=False)
    v = np.asarray(m.vertices, np.float32)
    lo = v.min(0) - r - 4 * h
    n = np.ceil((v.max(0) + r + 4 * h - lo) / h).astype(int)
    tri = v[np.asarray(m.faces)]
    shell = np.zeros(n, bool)
    for p in (v, tri.mean(1), (tri[:, 0] + tri[:, 1]) / 2, (tri[:, 1] + tri[:, 2]) / 2):
        shell[tuple(np.floor((p - lo) / h).astype(int).T)] = True
    del m, tri, v
    d = nd.distance_transform_edt(~shell).astype(np.float32) * h
    wall = d <= r
    lab, _ = nd.label(~wall)
    out = lab == lab[0, 0, 0]
    del lab, wall
    back = nd.distance_transform_edt(~out).astype(np.float32) * h - r
    phi = np.maximum(nd.gaussian_filter(back, .8) - h * .6, h * .8 - d)
    del back, d, out
    for ax in (2, 0):                            # narrow pits and pinholes get a floor just under the surface round them
        for way in (1, -1):
            sol = np.moveaxis(phi, ax, 2)[:, :, ::way]
            hit = sol > 0
            high = np.where(hit.any(2), hit.shape[2] - hit.argmax(2), 0).astype(np.float32)
            full = nd.grey_closing(high, footprint=np.hypot(*np.mgrid[-5:6, -5:6]) <= 5.2)
            for i, j in np.argwhere(full - high > 2.5):
                k = int(hit.shape[2] - full[i, j]) + 1
                sol[i, j, k:k + 4] = np.maximum(sol[i, j, k:k + 4], h * .7)
            del sol, hit
    for a in range(3):
        s = [slice(None)] * 3
        s[a] = [0, -1]
        phi[tuple(s)] = -1
    x, f, _, _ = measure.marching_cubes(nd.gaussian_filter(phi, .5), 0)
    o = trimesh.Trimesh(x * h + lo + h / 2, f, process=True)
    bits = [q for q in o.split(only_watertight=False) if len(q.faces) > 3000]
    o = trimesh.util.concatenate([q for q in bits if q.is_watertight is False or q.volume != 0])
    trimesh.smoothing.filter_taubin(o, iterations=3)
    if o.volume < 0:
        o.invert()
    o.export(R + f"so_{name}.ply")
    print("CLOSED", name, n.tolist(), len(o.faces), "bits", len(bits), "volume %.3f" % o.volume, flush=True)
