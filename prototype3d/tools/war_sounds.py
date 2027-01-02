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
t = np.arange(int(S * 1.3)) / S                                                        # a hammer on an anvil: a bar of steel rings out of tune with itself
a = r.normal(size=t.size) * np.exp(-t * 220) * .8 + np.sin(2 * np.pi * 150 * t) * np.exp(-t * 55) * .9
for f, k, q in ((1180, .55, 7), (1196, .35, 6), (2490, .5, 9), (3270, .22, 12), (4710, .30, 15), (6930, .16, 24), (9150, .08, 34)):
    a += np.sin(2 * np.pi * f * t + f) * k * np.exp(-t * q)
save("anvil", a * np.clip((1.3 - t) * 8, 0, 1))
t = np.arange(int(S * 7.0)) / S                                                        # the Fallen Bell: huge, low, and cracked, so its tones beat and rasp a little
a = r.normal(size=t.size) * np.exp(-t * 90) * .25 + np.sin(2 * np.pi * 62 * t) * np.exp(-t * 20) * .8
for f, k, q in ((.5, .55, .45), (1, .9, .62), (1.19, .75, .85), (1.5, .35, 1.1), (2, .8, 1.25), (2.52, .32, 1.9), (2.66, .28, 2.2), (3.01, .36, 2.5), (4.07, .24, 3.6), (5.4, .15, 5.), (6.8, .10, 7.), (8.3, .06, 9.)):
    f *= 116
    a += (np.sin(2 * np.pi * f * t + f) + .55 * np.sin(2 * np.pi * (f * 1.0035 + .5) * t)) * k * np.exp(-t * q)
buzz = np.sign(np.sin(2 * np.pi * 116 * t)) * np.clip(np.sin(2 * np.pi * 58.3 * t), .7, 1)
a += (buzz - buzz.mean()) * np.exp(-t * 3.5) * .12
save("toll", a * np.clip(t * 400, 0, 1) * np.clip((7.0 - t) * 1.2, 0, 1))
