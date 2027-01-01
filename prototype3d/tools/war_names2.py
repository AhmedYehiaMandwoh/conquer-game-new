"""Names and signs on the picture of the whole of Bellfall, and every checked picture as JPG in builds/war_map2/.
	python tools/war_names2.py        (from prototype3d, on Windows; needs Pillow)"""
import json
import os
from PIL import Image, ImageDraw, ImageFont
OUT = "../builds/war_map2/"
os.makedirs(OUT, exist_ok=True)
d_ = json.load(open("shots/wm2_names.json"))
font = lambda n: ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", n)
LOOT = {"The Fallen Bell": 4, "Hollowring Town": 3, "Founders' Yard": 3, "Headspring": 2, "Clay Cuts": 2, "Dyers' Lines": 2, "The Ropewalk": 2, "The Reeds": 1, "Stillwood": 1}
INK, GOLD, CREAM = (16, 12, 10, 215), (212, 168, 82, 255), (244, 217, 138)
over = Image.open("shots/wm2_over.png").convert("RGB")
S = over.width / 1920
px = lambda p: (p[0] * over.width, p[1] * over.height)


def sign(d, k, x, y, r):
    """Our own signs: anvil, rope, leaf, drop."""
    c = {"smith": (214, 92, 28), "rope": (196, 156, 92), "hide": (64, 128, 52), "drop": (190, 26, 22)}[k]
    d.ellipse((x - r, y - r, x + r, y + r), fill=c + (255,), outline=(255, 246, 224, 255), width=max(1, int(r / 7)))
    w, q = (255, 250, 236), r / 10
    if k == "smith":
        d.polygon([(x + a * q, y + b * q) for a, b in ((-6, -4), (4, -4), (7, -3), (3, 0), (2, 3), (4, 5), (-4, 5), (-2, 3), (-3, 0), (-6, -1))], fill=w)
    elif k == "rope":
        for i in range(-2, 3):
            d.line([(x - 2.5 * q, y + (i * 2.6 + 1.3) * q), (x + 2.5 * q, y + (i * 2.6 - 1.3) * q)], fill=w, width=max(1, int(1.8 * q)))
    elif k == "hide":
        d.polygon([(x + a * q, y + b * q) for a, b in ((0, -6.5), (3.6, -2), (3.4, 2), (0, 5), (-3.4, 2), (-3.6, -2))], fill=w)
        d.line([(x, y - 3 * q), (x, y + 7 * q)], fill=c, width=max(1, int(q)))
    else:
        d.rectangle((x - 4.5 * q, y - 1 * q, x + 4.5 * q, y + 5 * q), fill=w)
        d.pieslice((x - 4 * q, y - 7 * q, x + 4 * q, y + 1 * q), 180, 360, fill=w)


def label(d, n, x, y, size):
    f = font(int(size * S))
    w, h = d.textlength(n, font=f) / 2 + 15 * S, size * .78 * S
    d.rounded_rectangle((x - w, y - h, x + w, y + h), 8 * S, fill=INK, outline=GOLD, width=max(1, int(2 * S)))
    d.text((x, y), n, font=f, fill=CREAM, anchor="mm")
    return h


a = over.copy()
d = ImageDraw.Draw(a, "RGBA")
for n, p in d_["names"].items():
    x, y = px(p)
    y = max(40 * S, y - 18 * S)
    h = label(d, n, x, y, 26)
    d.line((x, y + h, x, y + h + 18 * S), fill=GOLD, width=max(1, int(3 * S)))
label(d, "BELLFALL", 130 * S, 52 * S, 36)
a.save(OUT + "1_map_names.jpg", quality=94)
a = over.copy()
d = ImageDraw.Draw(a, "RGBA")
for k, pts in d_["marks"].items():
    for p in pts:
        sign(d, k, *px(p), 17 * S)
for n, p in d_["names"].items():                             # loot, in gold diamonds
    x, y = px(p)
    y = max(30 * S, y - 54 * S)
    for i in range(4):
        u, r = x + (i - 1.5) * 21 * S, 9 * S
        d.polygon([(u, y - r), (u + r, y), (u, y + r), (u - r, y)], fill=(255, 196, 46, 255) if i < LOOT[n] else (30, 26, 22, 190), outline=(20, 14, 8, 255))
d.rounded_rectangle((24 * S, 24 * S, 330 * S, 262 * S), 10 * S, fill=INK, outline=GOLD, width=max(1, int(2 * S)))
for i, (k, n) in enumerate((("smith", "Upgrade place"), ("rope", "Rope to climb"), ("hide", "Place to hide"), ("drop", "Supply drop"), (None, "Loot strength"))):
    y = (54 + 44 * i) * S
    if k:
        sign(d, k, 56 * S, y, 15 * S)
    else:
        d.polygon([(56 * S, y - 11 * S), (67 * S, y), (56 * S, y + 11 * S), (45 * S, y)], fill=(255, 196, 46, 255))
    d.text((86 * S, y), n, font=font(int(23 * S)), fill=CREAM, anchor="lm")
a.save(OUT + "2_map_signs.jpg", quality=94)
for i, n in enumerate(("bell", "street", "inside", "height", "hide", "yard", "cloth", "drop", "jump"), 3):
    if os.path.exists(f"shots/wm2_{n}.png"):
        Image.open(f"shots/wm2_{n}.png").convert("RGB").save(f"{OUT}{i}_{n}.jpg", quality=94)
print("saved", sorted(os.listdir(OUT)))
