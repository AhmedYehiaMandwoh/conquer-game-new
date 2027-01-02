"""The two voices of the Chiming Court, made here from sines: a slab of stone that is struck, and the great fork. Our own.
Run with Python from prototype3d."""
import wave
import numpy as np
R = 44100
rng = np.random.default_rng(5)


def save(name, a, peak):
    a = a / np.abs(a).max() * peak
    f = wave.open(f"assets/war/{name}.wav", "wb")
    f.setnchannels(1), f.setsampwidth(2), f.setframerate(R)
    f.writeframes((a * 32767).astype("<i2").tobytes())
    f.close()
    print(name, len(a) / R, "s")


def strike(t, hz, far, hard):
    a = np.zeros_like(t)
    for k, loud, fade in far:
        for off in (-.0006, .0007):                     # two nearly alike, so that it lives
            a += loud * np.sin(2 * np.pi * hz * k * (1 + off) * t + rng.uniform(0, 6)) * np.exp(-t / fade)
    n = rng.normal(size=len(t)) * np.exp(-t / .006)      # the blow itself
    return a * (1 - np.exp(-t / .0012)) + hard * np.convolve(n, np.ones(5) / 5, "same")


t = np.arange(int(R * 3.6)) / R
end = lambda t: np.clip((t[-1] - t) / .3, 0, 1)
save("chime", strike(t, 392, [(1, 1, 1.1), (2.76, .5, .55), (5.4, .28, .25), (8.9, .14, .1), (.5, .18, .5)], .9) * end(t), .75)
t = np.arange(int(R * 7.0)) / R
hum = strike(t, 98, [(1, 1, 2.6), (2, .45, 2.0), (6.27, .22, .8), (3.0, .2, 1.4), (17.5, .07, .25)], .5)
save("fork", hum * (1 + .25 * np.sin(2 * np.pi * 1.3 * t)) * end(t), .8)
