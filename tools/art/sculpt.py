"""Tiny z-buffered software sculptor: spheres, capsules and quads -> pixel sprites.

Model space: X = character's right, Y = forward, Z = up, in pixels.
Yaw 0 faces the camera (screen down); it grows clockwise as seen on screen.
"""
import math

import numpy as np

LIGHT = np.array([-.52, .66, .54])
LEVELS = np.array([.42, .62, .82, 1.0, 1.2, 1.42])


def rgb(c):
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


class Sculpt:
    def __init__(self, w, h, ax, ay, yaw=0.0, pitch=0.0):
        self.w, self.h, self.ax, self.ay = w, h, ax, ay
        self.c, self.s = math.cos(yaw), math.sin(yaw)
        self.pc, self.ps = math.cos(pitch), math.sin(pitch)
        self.z = np.full((h, w), -1e9, np.float32)
        self.col = np.zeros((h, w, 3), np.float32)
        self.glow = np.zeros((h, w), bool)

    def view(self, p):
        x, y, z = p
        y, z = y * self.pc - z * self.ps, y * self.ps + z * self.pc  # fall backwards
        # facing the camera, the character's right is on screen left
        gx, gy = -x * self.c - y * self.s, y * self.c - x * self.s
        return self.ax + gx, self.ay + gy * .5 - z * .95, gy * .87 + z * .45

    def _put(self, y, x, z, col, lit, glow):
        m = z > self.z[y, x]
        y, x = y[m], x[m]
        self.z[y, x] = z[m]
        if glow:
            c = np.broadcast_to(col, (len(y), 3))
        else:
            k = LEVELS[np.clip((lit[m] * 6).astype(int), 0, 5)][:, None]
            # cool shadows, warm highlights
            c = col * k * np.where(k < .8, [[.9, .93, 1.12]], [[1.02, 1.0, .95]])
        self.col[y, x] = c
        self.glow[y, x] = glow

    def ball(self, p, r, col, glow=False):
        self._ball(*self.view(p), r, rgb(col), glow)

    def _ball(self, cx, cy, cz, r, col, glow):
        r = max(r, .6)
        x0, x1 = max(0, math.ceil(cx - r)), min(self.w - 1, math.floor(cx + r))
        y0, y1 = max(0, math.ceil(cy - r)), min(self.h - 1, math.floor(cy + r))
        if x0 > x1 or y0 > y1:
            return
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        dx, dy = (x - cx) / r, (y - cy) / r
        q = 1 - dx * dx - dy * dy
        m = q >= 0
        dz = np.sqrt(q[m])
        lit = np.clip(.48 + .52 * (dx[m] * LIGHT[0] - dy[m] * LIGHT[1] + dz * LIGHT[2]), 0, .999)
        self._put(y[m], x[m], cz + dz * r, col, lit, glow)

    def limb(self, a, b, r0, r1, col, glow=False):
        a, b, col = np.array(self.view(a)), np.array(self.view(b)), rgb(col)
        n = max(1, int(np.abs(b - a).max() * 1.4))
        for i in range(n + 1):
            t = i / n
            self._ball(*(a + (b - a) * t), r0 + (r1 - r0) * t, col, glow)

    def path(self, pts, r0, r1, col, glow=False):
        for i in range(len(pts) - 1):
            n = len(pts) - 1
            self.limb(pts[i], pts[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, col, glow)

    def quad(self, p, col, glow=False):
        v = [np.array(self.view(q)) for q in p]
        for t in ((0, 1, 2), (0, 2, 3)) if len(v) == 4 else ((0, 1, 2),):
            self._tri(*[v[i] for i in t], rgb(col), glow)

    def _tri(self, a, b, c, col, glow):
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-6:
            return
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(self.w - 1, int(max(a[0], b[0], c[0])) + 1)
        y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(self.h - 1, int(max(a[1], b[1], c[1])) + 1)
        if x0 > x1 or y0 > y1:
            return
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
        v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
        m = (u >= -.02) & (v >= -.02) & (u + v <= 1.02)
        n = np.cross((b - a) * [1, -1, 1], (c - a) * [1, -1, 1])
        n = n / (np.linalg.norm(n) + 1e-9)
        n = n if n[2] > 0 else -n
        z = a[2] + u[m] * (b[2] - a[2]) + v[m] * (c[2] - a[2])
        self._put(y[m], x[m], z, col, np.full(m.sum(), np.clip(.46 + .5 * float(n @ LIGHT), 0, .999)), glow)

    def image(self):
        """RGBA with a dark silhouette and softened inner contour lines."""
        a = self.z > -1e8
        out = np.zeros((self.h, self.w, 4), np.float32)
        z = np.pad(np.where(a, self.z, -1e4), 1, constant_values=-1e4)
        near = np.maximum.reduce([z[:-2, 1:-1], z[2:, 1:-1], z[1:-1, :-2], z[1:-1, 2:]])
        inner = a & (near - self.z > 5) & ~self.glow
        out[..., :3] = np.where(inner[..., None], self.col * .5, self.col)
        out[..., 3] = a * 255
        p = np.pad(a & ~self.glow, 1)
        edge = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~a
        out[edge] = [26, 18, 26, 255]
        return out.clip(0, 255).astype(np.uint8)
