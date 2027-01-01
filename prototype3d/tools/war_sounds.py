"""Our own sounds for the war map, made from numbers alone: a window that breaks, a door on an old hinge."""
import numpy as np, wave
S = 44100
r = np.random.default_rng(4)
def save(n, a):
    a = a / np.abs(a).max() * .85
    with wave.open(f"assets/war/{n}.wav", "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(S), w.writeframes((a * 32767).astype("<i2").tobytes())
t = np.arange(int(S * 1.5)) / S
a = np.zeros_like(t)
n = r.normal(size=t.size)
a += np.diff(n, prepend=0) * np.exp(-t * 26) * 1.2 + n * np.exp(-t * 60) * .5          # the blow
for i in range(75):                                                                    # shards ringing as they fall
    at, f, q = r.exponential(.22), r.uniform(2300, 9500), r.uniform(18, 60)
    u = t - at
    a += np.where((u > 0) & (at < 1.3), np.sin(2 * np.pi * f * u) * np.exp(-np.clip(u, 0, 9) * q), 0) * r.uniform(.05, .28) * np.exp(-at * 1.2)
save("glass", a * np.clip((1.5 - t) * 8, 0, 1))
t = np.arange(int(S * .75)) / S
f = 105 + 60 * np.sin(t * 5) + 25 * np.sin(t * 23)
ph = np.cumsum(f) / S
creak = np.clip(np.sin(2 * np.pi * ph), .55, 1) - .55
k = np.exp(-((np.arange(400) / 90.) ** 1)) * np.sin(np.arange(400) * .16)
creak = np.convolve(creak * (1 + .5 * r.normal(size=t.size)), k)[:t.size] * np.sin(np.pi * t / .75) ** .6
u = np.clip(t - .55, 0, 9)
save("door", creak / np.abs(creak).max() * .5 + np.where(t > .55, np.sin(2 * np.pi * 92 * u) * np.exp(-u * 30) + r.normal(size=t.size) * np.exp(-u * 90) * .4, 0))
