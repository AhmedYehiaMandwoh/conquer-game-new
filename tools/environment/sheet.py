"""Contact sheet of rendered pieces for review: sheet.py OUT NAME..."""
import sys
from PIL import Image
out, *names = sys.argv[1:]
ims = []
for n in names:
    a = Image.open(f"builds/env/{n}.png")
    ims.append(a.crop(a.getbbox()))
W = 2000
x = y = rh = 0
pos = []
for a in ims:
    if x + a.width > W:
        x, y, rh = 0, y + rh + 10, 0
    pos.append((x, y)); x += a.width + 12; rh = max(rh, a.height)
o = Image.new("RGB", (W, y + rh), "#77716a")
for a, p in zip(ims, pos):
    o.paste(a, p, a)
o.save(out)
