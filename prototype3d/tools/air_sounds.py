"""The air of the game, made from numbers alone: wind, a storm far off, the sea, running water, and thunder. Whole waves round a circle: no seam in a loop."""
import numpy as np, wave, os
S = 44100
r = np.random.default_rng(31)
os.makedirs("assets/air", exist_ok=True)
def save(name, a, loud=.6):
    a = a / np.abs(a).max() * loud
    with wave.open(f"assets/air/{name}.wav", "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(S), w.writeframes((a * 32767).astype("<i2").tobytes())
def loop(sec):
    n = S * sec; q = np.fft.rfftfreq(n, 1 / S); t = np.arange(n) / n * 2 * np.pi
    def hiss(lo, hi):
        a = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * np.exp(-(np.log(np.clip(q, 1, None) / np.sqrt(lo * hi)) / np.log(hi / lo) * 1.8) ** 2), n); return a / a.std()
    def slow(j0, j1, deep): a = sum(np.sin(t * j + r.uniform(0, 6)) / j ** .5 for j in range(j0, j1)); a = (a - a.min()) / np.ptp(a); return 1 - deep + deep * a
    return hiss, slow, t
h, s, t = loop(14)                                     # wind: a low body, and a whistle that moves with the gusts
g = s(1, 8, .8); save("wind", h(70, 300) * .8 * g + h(300, 900) * .45 * g ** 2 + h(900, 1500) * .16 * g ** 4 + h(2200, 6000) * .05 * g ** 2)
h, s, t = loop(16)                                     # storm: harder gusts, a howl, rain on the wind
g = s(1, 12, .85); save("storm", h(45, 180) * .9 * g + h(200, 700) * .7 * g ** 2 + h(620, 760) * .22 * g ** 4 + h(2500, 9000) * .16 * s(2, 20, .4))
h, s, t = loop(18)                                     # the sea: waves that gather, break and draw back over stones
w = np.zeros_like(t)
for i in range(3): p = ((t / (2 * np.pi) * 3 - i) % 3) / 1.0; w += np.where(p < .35, (p / .35) ** 2.2, np.exp(-(p - .35) * 3.2)) * r.uniform(.75, 1)
save("sea", h(50, 220) * .55 * (.35 + w) + h(300, 1800) * .7 * w ** 1.3 + h(2500, 9000) * .33 * w ** 1.8 + h(400, 1500) * .07)
h, s, t = loop(8); n = len(t)                          # water by a bank: a murmur, and drops that ring and rise
a = h(250, 900) * .30 * s(3, 20, .4) + h(1200, 4000) * .10 * s(5, 40, .5)
for _ in range(420):
    at, f, d = r.integers(n), r.uniform(380, 1700), r.uniform(.012, .05); m = int(S * d * 5); u = np.arange(m) / S; b = np.sin(2 * np.pi * (f * u + f * 1.6 * u * u / (d * 10))) * np.exp(-u / d) * np.clip(u * 900, 0, 1) * r.uniform(.1, .8); a[(at + np.arange(m)) % n] += b
save("water", a)
for k in (1, 2, 3):                                    # thunder far away: one crack gone soft, and its long roll
    u = np.arange(S * 9) / S; e = np.zeros_like(u)
    for _ in range(9 + 3 * k): p = r.exponential(1.5); e += np.where(u > p, (1 - np.exp(-(u - p).clip(0) * 14)) * np.exp(-(u - p).clip(0) * r.uniform(.9, 2.4)), 0) * r.uniform(.25, 1)
    f = np.fft.rfftfreq(len(u), 1 / S); low = np.fft.irfft(np.fft.rfft(r.normal(size=len(u))) / (1 + (f / (70 + 25 * k)) ** 3) * (f > 22), len(u)); mid = np.fft.irfft(np.fft.rfft(r.normal(size=len(u))) / (1 + (f / 420) ** 3) * (f > 60), len(u))
    save(f"thunder_{k}", (low / low.std() + .30 * mid / mid.std() * np.exp(-u * .8)) * e * np.clip(u * 12, 0, 1) * np.clip((9 - u) / 2.5, 0, 1), .8)
