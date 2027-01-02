"""Our own sounds of water, made from numbers alone: a hand that enters it, and a man who falls into it."""
import numpy as np, wave
S = 44100
r = np.random.default_rng(9)
def save(n, a):
    a = a / np.abs(a).max() * .8
    with wave.open(f"assets/war/{n}.wav", "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(S), w.writeframes((a * 32767).astype("<i2").tobytes())
def band(n, lo, hi):                                            # hiss between two pitches
    f = np.fft.rfft(r.normal(size=n)); q = np.fft.rfftfreq(n, 1 / S)
    return np.fft.irfft(f * np.exp(-(np.log(np.clip(q, 1, None) / np.sqrt(lo * hi)) / np.log(hi / lo) * 2) ** 2), n)
def drops(t, n, late, lo, hi):                                  # each bubble sings a short note that rises
    a = np.zeros_like(t)
    for i in range(n):
        at, f, q = r.exponential(late), r.uniform(lo, hi), r.uniform(18, 50)
        u = np.clip(t - at, 0, 9)
        a += np.sin(2 * np.pi * (f * u + f * 1.6 * u * u)) * np.exp(-u * q) * (t > at) * r.uniform(.1, 1)
    return a
def norm(a): return a / np.abs(a).max()
t = np.arange(int(S * .8)) / S
a = norm(band(t.size, 500, 3500)) * np.clip(t * 40, 0, 1) * np.exp(-t * 7.5) * .7 + norm(drops(t, 26, .16, 350, 1300)) * .5
save("stroke", a * np.clip((.8 - t) * 8, 0, 1))
t = np.arange(int(S * 1.7)) / S
a = norm(band(t.size, 90, 700)) * np.exp(-t * 7) + norm(band(t.size, 700, 5000)) * np.clip(t * 14, 0, 1) * np.exp(-t * 3.6) * .6 + norm(drops(t, 70, .35, 180, 1000)) * .45
save("plunge", a * np.clip((1.7 - t) * 5, 0, 1))
