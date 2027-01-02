"""The roar of falling water, made from numbers alone. It is whole waves round a circle, so it has no seam when it loops."""
import numpy as np, wave
S, n = 44100, 44100 * 6
r = np.random.default_rng(12)
q = np.fft.rfftfreq(n, 1 / S)
def hiss(lo, hi):
    a = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * np.exp(-(np.log(np.clip(q, 1, None) / np.sqrt(lo * hi)) / np.log(hi / lo) * 1.6) ** 2), n)
    return a / a.std()
t = np.arange(n) / n * 2 * np.pi
slow = lambda k: 1 + .16 * sum(np.sin(t * j + r.uniform(0, 6)) / j ** .5 for j in range(2, k))
a = hiss(60, 300) * .55 * slow(9) + hiss(300, 1600) * .6 * slow(20) + hiss(1800, 8000) * .28 * slow(34)
a = a / np.abs(a).max() * .6
with wave.open("assets/war/falls.wav", "wb") as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(S), w.writeframes((a * 32767).astype("<i2").tobytes())
