"""Draws the launcher: its icon, its window and every movable part, from the game's own art.
  python tools/ui/launcher.py          writes launcher/art (1x and @2x), and previews to builds/launcher
Needs numpy, scipy and Pillow. Text in the window is live; only the name of the game is painted."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[2]
ART, UI, SHOW = ROOT / "launcher/art", ROOT / "client/assets/ui", ROOT / "builds/launcher"
for d in (ART, SHOW):
    d.mkdir(parents=True, exist_ok=True)
W, H, K = 1120, 680, 2                       # the window in its own pixels, and the size everything is painted at
BAR = 548                                    # where the lower bar begins
GOLD = np.array([[.10, .055, .03], [.36, .21, .08], [.66, .44, .17], [.90, .70, .34], [1, .93, .70]])
RICH = np.array([[.16, .05, .01], [.45, .20, .03], [.80, .47, .08], [.98, .74, .22], [1, .93, .60]])
STEEL = np.array([[.20, .20, .27], [.42, .45, .55], [.72, .76, .84], [.92, .95, .98], [1, 1, 1]])
rng = np.random.default_rng(7)


def blur(a, r):
    return np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(r)), float) / 255


def metal(mask, soft, table=GOLD, outline=3):
    """A flat shape becomes lit, embossed metal with a dark outline."""
    m = np.asarray(mask, float) / 255
    h = (blur(m, soft) + blur(m, soft / 2)) / 2 * m
    gy, gx = np.gradient(blur(h, max(1, soft / 5)))
    n = np.dstack([-gx * soft * 2, -gy * soft * 2, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    lit = np.clip(n @ np.array([-.45, -.7, .55]), 0, 1)
    v = np.clip(.14 + lit * .95, 0, 1) * (len(table) - 1)
    i = np.minimum(v.astype(int), len(table) - 2)
    c = table[i] * (1 - (v - i)[..., None]) + table[i + 1] * (v - i)[..., None]
    rim = blur(np.asarray(mask.filter(ImageFilter.MaxFilter(outline * 2 + 1)), float) / 255, 1.2)
    rgb = c * m[..., None] + np.array([.03, .015, .01]) * (1 - m[..., None])
    return Image.fromarray(np.uint8(np.dstack([rgb, np.maximum(m, rim * .92)]) * 255), "RGBA")


def forge(mask, bevel, tint, outline, flat=.0, seed=1):
    """Polished metal for the icon: a round bevel of the given width, a sky and a ground to reflect, sharp glints.
    flat: how much of the bevel's height is a flat top."""
    m = np.asarray(mask, float) / 255
    d = nd.gaussian_filter(nd.distance_transform_edt(m > .5), bevel * .06)
    u = np.clip(d / bevel, 0, 1)
    h = np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)) * (1 - flat) + np.minimum(u, 1) * flat
    h = nd.gaussian_filter(h, bevel * .10) * bevel
    gy, gx = np.gradient(h)
    n = np.dstack([-gx, -gy, np.full_like(h, .62)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    up = -n[..., 1] * .82 - n[..., 0] * .57                         # toward the light, upper left
    v = .40 + .42 * up + .10 * np.sin(up * 7)
    grain = nd.gaussian_filter(np.random.default_rng(seed).random(m.shape), (bevel * .05, bevel * .5))
    v += (grain - grain.mean()) / grain.std() * .012
    v = np.clip(v, 0, 1) * (len(tint) - 1)
    i = np.minimum(v.astype(int), len(tint) - 2)
    c = tint[i] * (1 - (v - i)[..., None]) + tint[i + 1] * (v - i)[..., None]
    glint = np.clip((n @ np.array([-.50, -.62, .60]) - .90) / .10, 0, 1) ** 2
    c = c + (1 - c) * (glint * .85)[..., None]
    rim = nd.gaussian_filter(nd.grey_dilation(m, size=(outline * 2 + 1,) * 2), outline * .3)
    rgb = c * m[..., None] + np.array([.045, .015, .01]) * (1 - m[..., None])
    return Image.fromarray(np.uint8(np.clip(np.dstack([rgb, np.maximum(m, rim)]), 0, 1) * 255), "RGBA")


def glow(size, mask, colour, r, strength=1.0):
    a = blur(np.asarray(mask, float) / 255, r) * strength
    g = np.zeros((size[1], size[0], 4))
    g[..., :3] = colour
    g[..., 3] = np.clip(a, 0, 1)
    return Image.fromarray(np.uint8(g * 255), "RGBA")


def write(im, name):
    im.save(ART / f"{name}@2x.png")
    im.resize((im.width // K, im.height // K), Image.LANCZOS).save(ART / f"{name}.png")


# --- the icon: a red realm and a blue one, held together by one burning blade
def icon(n=1024, plain=False):
    """plain: fewer and broader shapes, for the sizes a taskbar uses."""
    im = Image.new("RGBA", (n, n))
    c, R = n / 2, n * .485
    ring = n * (.105 if plain else .085)
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = (xx - c) / R, (yy - c) / R
    r = np.hypot(dx, dy)
    # the halves meet along the curve of a twin circle
    upper, lower = np.hypot(dx, dy + .42) < .42, np.hypot(dx, dy - .42) < .42
    red = ((dx < 0) | upper) & ~lower
    seam = np.asarray(Image.fromarray(np.uint8(red * 255)).filter(ImageFilter.GaussianBlur(n / 700)), float) / 255
    ball = np.clip(1.12 - .75 * np.hypot(dx + .3, dy + .38), .22, 1)[..., None]
    fire = np.array([.86, .13, .07]) * ball + np.array([.25, .10, .0]) * ball ** 3
    sea = np.array([.08, .27, .74]) * ball + np.array([.02, .15, .22]) * ball ** 3
    if not plain:                                                # slow swirls inside each realm
        a = np.arctan2(dy, dx)
        w = .5 + .5 * np.sin(3 * a + 9 * r + 1.2 * np.sin(5 * r))
        fire, sea = fire * (.80 + .34 * w[..., None]), sea * (.80 + .34 * w[..., None])
    rgb = fire * seam[..., None] + sea * (1 - seam[..., None])
    disc = np.clip((1 - r) * R + .5, 0, 1)
    im.alpha_composite(Image.fromarray(np.uint8(np.clip(np.dstack([rgb, disc]), 0, 1) * 255), "RGBA"))
    shine = np.clip(1 - np.hypot(dx + .34, (dy + .50) * 1.5) / .62, 0, 1) ** 1.6 * .30      # glass over both realms
    im.alpha_composite(Image.fromarray(np.uint8(np.dstack([np.ones((n, n, 3)), shine * disc]) * 255), "RGBA"))
    rimdark = np.clip((r - .60) / .32, 0, 1) ** 2 * .60 * disc                              # the ring throws a shadow inward
    im.alpha_composite(Image.fromarray(np.uint8(np.dstack([np.zeros((n, n, 3)), rimdark]) * 255), "RGBA"))
    line = nd.binary_dilation((np.abs(seam - .5) < .45) & (r < .97), iterations=n // (75 if plain else 105))
    im.alpha_composite(forge(Image.fromarray(np.uint8(line * 255)), n / 90, RICH, n // 340))
    m = Image.new("L", (n, n))
    d = ImageDraw.Draw(m)
    d.ellipse([c - R, c - R, c + R, c + R], fill=255)
    d.ellipse([c - R + ring, c - R + ring, c + R - ring, c + R - ring], fill=0)
    im.alpha_composite(forge(m, ring * .5, RICH, n // 170))
    if not plain:
        m = Image.new("L", (n, n))
        d = ImageDraw.Draw(m)
        d.ellipse([c - R + ring * 1.12, c - R + ring * 1.12, c + R - ring * 1.12, c + R - ring * 1.12], fill=255)
        d.ellipse([c - R + ring * 1.36, c - R + ring * 1.36, c + R - ring * 1.36, c + R - ring * 1.36], fill=0)
        im.alpha_composite(forge(m, ring * .12, RICH, 2))
        m = Image.new("L", (n, n))                               # eight studs of the ring
        d = ImageDraw.Draw(m)
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            x, y, q = c + math.cos(a) * (R - ring * .56), c + math.sin(a) * (R - ring * .56), ring * .52
            d.ellipse([x - q, y - q, x + q, y + q], fill=255)
        im.alpha_composite(forge(m, ring * .5, RICH, n // 230))
    # the sword: its two faces catch different light
    w, top, guard, end = n * (.085 if plain else .066), n * .028, n * .66, n * .975
    m = Image.new("L", (n, n))
    blade = [(c, top), (c + w, top + w * 2.3), (c + w * .80, guard), (c - w * .80, guard), (c - w, top + w * 2.3)]
    ImageDraw.Draw(m).polygon(blade, fill=255)
    im.alpha_composite(glow((n, n), m, (1, .42, .05), n / 16, 1.7))
    im.alpha_composite(glow((n, n), m, (1, .78, .30), n / 48, 1.2))
    body = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(body)
    d.line(blade + blade[:1], fill=(38, 14, 10, 255), width=n // 75, joint="curve")
    along = np.clip((yy - top) / (guard - top), 0, 1)[..., None]
    for side, hot, cold in ((-1, (1, 1, .97), (.86, .88, .92)), (1, (.86, .72, .60), (.45, .48, .60))):
        half = Image.new("L", (n, n))
        ImageDraw.Draw(half).polygon([(c, top), (c + side * w, top + w * 2.3), (c + side * w * .80, guard), (c, guard)], fill=255)
        rgb = np.array(hot) * (1 - along) + np.array(cold) * along
        body.alpha_composite(Image.fromarray(np.uint8(np.dstack([rgb, np.asarray(half, float) / 255]) * 255), "RGBA"))
    d.line([(c - w * .93, top + w * 2.4), (c - w * .74, guard)], fill=(255, 255, 255, 255), width=max(2, n // 190))
    d.line([(c, top + n * .02), (c, guard)], fill=(96, 84, 92, 255), width=max(2, n // 230))
    im.alpha_composite(body)
    m = Image.new("L", (n, n))
    d = ImageDraw.Draw(m)
    g = n * (.215 if plain else .19)
    d.rounded_rectangle([c - w * .50, guard, c + w * .50, end - w], w * .3, fill=255)
    im.alpha_composite(forge(m, w * .5, RICH * np.array([.75, .42, .38]), n // 170))
    if not plain:
        d = ImageDraw.Draw(im)
        for k in range(5):                                       # the wound grip
            y = guard + n * .07 + k * n * .028
            d.line([(c - w * .46, y + n * .012), (c + w * .46, y - n * .012)], fill=(255, 205, 96, 255), width=n // 130)
    m = Image.new("L", (n, n))
    d = ImageDraw.Draw(m)
    d.polygon([(c - g, guard - n * .052), (c - g * .93, guard + n * .012), (c - g * .45, guard + n * .034), (c, guard + n * .058), (c + g * .45, guard + n * .034),
               (c + g * .93, guard + n * .012), (c + g, guard - n * .052), (c + g * .5, guard - n * .018), (c, guard - n * .034), (c - g * .5, guard - n * .018)], fill=255)
    d.ellipse([c - w * .95, end - w * 1.9, c + w * .95, end], fill=255)
    im.alpha_composite(forge(m, n * .034, RICH, n // 150))
    if not plain:                                                # a red stone in the guard
        m = Image.new("L", (n, n))
        ImageDraw.Draw(m).ellipse([c - n * .030, guard - n * .018, c + n * .030, guard + n * .042], fill=255)
        im.alpha_composite(forge(m, n * .03, np.array([[.15, 0, .02], [.45, .02, .03], [.85, .07, .05], [1, .35, .20], [1, .85, .75]]), n // 200))
    return im


full, small = icon(), icon(plain=True)
sizes = {s: (small if s <= 40 else full).resize((s, s), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.6, 70 if s <= 40 else 25, 0)) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)}
sizes[256].save(ART / "launcher.ico", append_images=[v for s, v in sizes.items() if s < 256], sizes=[(s, s) for s in sizes])
full.resize((512, 512), Image.LANCZOS).save(ART / "icon.png")
(UI / "icon.ico").write_bytes((ART / "launcher.ico").read_bytes())       # the game wears the same emblem
sizes[256].save(UI / "icon.png")


# --- the window
def cover(im, w, h, k, dx=0, dy=0):
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return im.crop((dx, dy, dx + w, dy + h))


def plate(w, h, alpha=.90, radius=10, top=(.13, .065, .055), bottom=(.055, .028, .028)):
    """Dark lacquer with a thin double gold line."""
    t = np.linspace(0, 1, h)[:, None, None]
    c = np.broadcast_to(np.array(top) * (1 - t) + np.array(bottom) * t, (h, w, 3)).copy()
    g = blur(rng.random((h, w)), 2)
    c += ((g - g.mean()) / g.std() * .008)[..., None]
    m = Image.new("L", (w, h))
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    im = Image.fromarray(np.uint8(np.clip(np.dstack([c, np.asarray(m, float) / 255 * alpha]), 0, 1) * 255), "RGBA")
    line = Image.new("L", (w, h))
    d = ImageDraw.Draw(line)
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius, outline=255, width=5)
    d.rounded_rectangle([13, 13, w - 14, h - 14], max(2, radius - 6), outline=120, width=2)
    im.alpha_composite(metal(line, 3, outline=1))
    return im


def corner(size):
    """A square fret, as on the corners of the sign-in panel."""
    m = Image.new("L", (size, size))
    d, t = ImageDraw.Draw(m), size // 9
    d.line([(t, size), (t, t), (size, t)], fill=255, width=t)
    d.line([(t * 3, size - t), (t * 3, t * 3), (size - t, t * 3), (size - t, t * 5), (t * 5, t * 5), (t * 5, size - t), (t * 3, size - t)], fill=255, width=round(t * .8), joint="curve")
    return metal(m, t / 2, outline=2)


def framed(w, h, size=52, **k):
    im, c = plate(w, h, **k), corner(size)
    for i, at in enumerate(((0, 0), (0, h - size), (w - size, h - size), (w - size, 0))):
        im.alpha_composite(c.rotate(90 * i), at)
    return im


def lettering(text, size, face="palab.ttf", gap=0):
    font = ImageFont.truetype(face, size)
    w = round(sum(font.getlength(c) + gap for c in text))
    m = Image.new("L", (w + 60, round(size * 1.5)))
    d, x = ImageDraw.Draw(m), 30
    for c in text:
        d.text((x, size * .1), c, 255, font)
        x += font.getlength(c) + gap
    im = Image.new("RGBA", m.size)
    im.alpha_composite(glow(m.size, m.filter(ImageFilter.MaxFilter(7)), (.02, .01, .01), 9, 1.5))
    im.alpha_composite(metal(m, size / 22, outline=3))
    return im


square = Image.open(UI / "login/square.jpg").convert("RGB")
back = cover(square, W * K, H * K, 1.37, 240).filter(ImageFilter.GaussianBlur(2.2)).convert("RGBA")
yy, xx = np.mgrid[0:H * K, 0:W * K]
dusk = np.array([.10, .035, .07])                                 # late light: the figure and the text stand out
far = np.clip(np.hypot((xx - 1500) / 1250, (yy - 520) / 800), 0, 1) ** 1.5
a = np.asarray(back, float)[..., :3] / 255
a = a * np.array([1.0, .84, .74]) * (1 - .72 * far[..., None]) + dusk * (.30 * far[..., None])
back = Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)).convert("RGBA")
hero = Image.open(UI / "login/monkey_king_m.png").convert("RGBA")
hero = hero.resize((round(hero.width * 1.52), round(hero.height * 1.52)), Image.LANCZOS)
at = (1555 - 690, (BAR + 14) * K - hero.height)
alpha = Image.new("L", back.size)
alpha.paste(hero.getchannel("A"), at)
back.alpha_composite(glow(back.size, alpha, (1, .55, .18), 46, .55))
back.alpha_composite(ImageEnhance.Contrast(hero).enhance(1.06), (max(0, at[0]), at[1]), (max(0, -at[0]), 0))
spark = Image.new("L", back.size)                                 # embers from the staff
d = ImageDraw.Draw(spark)
for _ in range(150):
    x, y, r = rng.uniform(820, 2200), rng.uniform(120, 1080), rng.exponential(1.7) + .8
    d.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(110, 255)))
back.alpha_composite(glow(back.size, spark, (1, .52, .12), 6, 2.6))
back.alpha_composite(glow(back.size, spark, (1, .88, .55), .8, 1.0))
name = lettering("Twin Realms", 128, gap=3)
back.alpha_composite(name, (36 * K, 18 * K))
back.alpha_composite(framed(376 * K, 392 * K, alpha=.86), (32 * K, 130 * K))
low = plate((W + 24) * K, (H - BAR + 24) * K, alpha=.97, radius=2)
back.alpha_composite(low, (0, BAR * K), (12 * K, 0))
rule = Image.new("L", (320 * K, 12))
d = ImageDraw.Draw(rule)
d.polygon([(0, 6), (320, 3), (640, 6), (320, 9)], fill=255)
d.polygon([(320 - 16, 6), (320, 0), (320 + 16, 6), (320, 12)], fill=255)
back.alpha_composite(metal(rule, 2, outline=1), (60 * K, 182 * K))
edge = Image.new("L", back.size)
ImageDraw.Draw(edge).rectangle([1, 1, W * K - 2, H * K - 2], outline=255, width=4)
back.alpha_composite(metal(edge, 2, outline=1))
back = back.convert("RGB")
write(back, "window")


# --- buttons
def stretch(src, w, h):
    """Keeps the carved ends of a sign-in button and stretches only its middle."""
    im = Image.open(UI / f"login/{src}.png").convert("RGBA")
    k = h / im.height
    im = im.resize((round(im.width * k), h), Image.LANCZOS)
    e = round(62 * k)
    out = Image.new("RGBA", (w, h))
    out.paste(im.crop((0, 0, e, h)), (0, 0))
    out.paste(im.crop((e, 0, im.width - e, h)).resize((w - 2 * e, h), Image.LANCZOS), (e, 0))
    out.paste(im.crop((im.width - e, 0, im.width, h)), (w - e, 0))
    return out


def states(im, name):
    write(im, name)
    write(ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(1.1)).enhance(1.28), name + "_hover")
    write(ImageEnhance.Brightness(im).enhance(.74), name + "_down")
    write(ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(.12)).enhance(.62), name + "_off")


states(stretch("gold", 260 * K, 76 * K), "play")
states(stretch("red", 126 * K, 32 * K), "small")


def tool(kind):
    n = 30 * K
    m = Image.new("L", (n, n))
    d = ImageDraw.Draw(m)
    if kind == "close":
        d.line([(19, 19), (41, 41)], fill=255, width=7)
        d.line([(41, 19), (19, 41)], fill=255, width=7)
    else:
        d.line([(18, 38), (42, 38)], fill=255, width=7)
    im = plate(n, n, alpha=.80, radius=8)
    im.alpha_composite(metal(m, 3, outline=2))
    return im


states(tool("close"), "close")
states(tool("minimise"), "minimise")

# --- the progress bar: a trough, and a fill that is cut to the length reached
bw, bh = 700 * K, 22 * K
trough = plate(bw, bh, alpha=1, radius=8, top=(.02, .012, .012), bottom=(.07, .04, .035))
write(trough, "bar")
fw, fh = bw - 16, bh - 16
t, x = np.linspace(0, 1, fh)[:, None], np.linspace(0, 1, fw)[None, :]
shade = .62 + .5 * np.exp(-((t - .28) / .2) ** 2) - .25 * t
c = np.dstack([(.78 + .22 * x) * shade, (.30 + .38 * x) * shade, (.06 + .12 * x) * shade])
for tone, mix in (("fill", c), ("fill_bad", np.dstack([.62 * shade + 0 * x, .12 * shade + 0 * x, .10 * shade + 0 * x]))):
    write(Image.fromarray(np.uint8(np.clip(np.dstack([mix, np.ones((fh, fw))]), 0, 1) * 255), "RGBA"), tone)
tip = Image.new("L", (28 * K, 28 * K))
ImageDraw.Draw(tip).ellipse([24, 12, 32, 44], fill=255)
flare = glow(tip.size, tip, (1, .60, .16), 9, 2.2)
flare.alpha_composite(glow(tip.size, tip, (1, .95, .75), 2, 1))
write(flare, "tip")

PARTS = {"window": [0, 0, W, H], "drag": [0, 0, W - 84, 40], "minimise": [1042, 12, 30, 30], "close": [1078, 12, 30, 30],
         "news_title": [60, 146, 320, 34], "news": [60, 202, 320, 300], "status": [36, 566, 700, 26], "bar": [36, 598, 700, 22],
         "fill": [40, 602, 692, 14], "detail": [36, 626, 440, 22], "repair": [610, 634, 126, 32], "version": [36, 650, 440, 20], "play": [812, 576, 260, 76]}
COLOURS = {"title": "f3d08a", "text": "eadcc8", "quiet": "a8988a", "good": "9fd48a", "bad": "ff9a80", "on_play": "fff6dc", "on_small": "ffe9cf"}
(ART / "layout.json").write_text(json.dumps({"size": [W, H], "parts": PARTS, "colours": COLOURS, "font_sizes": {"news_title": 20, "news": 15, "status": 17, "detail": 14, "version": 13, "play": 30, "play_long": 23, "small": 15}}, indent=1) + "\n", encoding="utf8", newline="\n")


# --- previews, with the words a player would read
def show(file, status, tone, detail, share, play, on, bad=False, hover=False):
    im = back.convert("RGBA")
    put = lambda n, key: im.alpha_composite(Image.open(ART / f"{n}@2x.png").convert("RGBA"), tuple(v * K for v in PARTS[key][:2]))
    put("minimise", "minimise"), put("close", "close"), put("bar", "bar"), put("small", "repair")
    put("play" + ("_hover" if hover else "" if on else "_off"), "play")
    f = Image.open(ART / ("fill_bad@2x.png" if bad else "fill@2x.png"))
    w = round(f.width * share)
    if w:
        im.alpha_composite(f.crop((0, 0, w, f.height)), tuple(v * K for v in PARTS["fill"][:2]))
        if share < 1 and not bad:
            im.alpha_composite(Image.open(ART / "tip@2x.png"), (PARTS["fill"][0] * K + w - 28, PARTS["fill"][1] * K - 14))
    d = ImageDraw.Draw(im)

    def say(key, text, size, colour, face="segoeui.ttf", mid=False, dy=0):
        x, y, w_, h_ = PARTS[key]
        fnt = ImageFont.truetype(face, size * K)
        at = ((x + w_ / 2) * K, (y + h_ / 2) * K + 3) if mid else (x * K, (y + dy) * K)
        d.text(at, text, "#" + colour, fnt, anchor="mm" if mid else "la", stroke_width=2 if mid else 0, stroke_fill="#2a0f08")
    say("news_title", "What's new in 0.5.0", 20, COLOURS["title"], "seguisb.ttf")
    lines = [("New gear for every class", "Two full sets, a storm ring and a dragon heart."), ("Food and strength gourds", "Eat in a fight. Drink before a boss."),
             ("The Monkey King, redrawn", "A real leap, a wide sweep and a staff that grows."), ("Six copies at your side", "They strike one after another.")]
    for i, (a_, b_) in enumerate(lines):
        say("news", a_, 16, COLOURS["text"], "seguisb.ttf", dy=i * 70)
        say("news", b_, 14, COLOURS["quiet"], dy=i * 70 + 24)
    say("status", status, 17, COLOURS[tone], "seguisb.ttf")
    say("detail", detail, 14, COLOURS["quiet"])
    say("version", "Version 0.5.0", 13, COLOURS["quiet"])
    say("play", play, 30 if len(play) < 6 else 23, COLOURS["on_play"] if on else "9c948c", "palab.ttf", True)
    say("repair", "Repair", 15, COLOURS["on_small"], "seguisb.ttf", True)
    im = im.convert("RGB")
    im.save(SHOW / f"{file}@2x.png")
    im.resize((W, H), Image.LANCZOS).save(SHOW / f"{file}.png")


show("ready", "Everything is up to date", "good", "Server online", 1, "PLAY", True)
show("updating", "Downloading the Monkey King  ·  62%", "text", "65 MB of 106 MB  ·  4.2 MB/s  ·  10 seconds left", .62, "UPDATING", False)
show("offline", "No connection to the update server", "bad", "Check your internet. You can still play this version.", 0, "PLAY", True)
sheet = Image.new("RGB", (900, 560), "#2b2d33")
ImageDraw.Draw(sheet).rectangle([0, 420, 900, 560], fill="#e9eaee")
sheet.paste(full.resize((380, 380), Image.LANCZOS), (20, 20), full.resize((380, 380), Image.LANCZOS))
x = 430
for s in (256, 128):
    sheet.paste(sizes[s], (x, 20), sizes[s])
    x += s + 20
for y in (330, 470):
    x = 430
    for s in (64, 48, 40, 32, 24, 20, 16):
        sheet.paste(sizes[s], (x, y), sizes[s])
        x += s + 22
sheet.save(SHOW / "icon.png")
