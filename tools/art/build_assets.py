"""Generates every client texture from code: python tools/art/build_assets.py [heroes|world|ui ...]"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/concept"))
OUT = ROOT / "client/assets"

# ---------------------------------------------------------------- characters
ANIMS = [("idle", 4), ("walk", 8), ("attack", 6), ("hit", 2), ("death", 5)]
LOOKS = {
    "warrior": [{}, dict(cloth="24458a", cape="2c5cc0", trim="e0c070", metal="aebccc", hair="17131c"),
                dict(cloth="2f5a3a", cape="3a7a4a", metal="a89468", hair="6a3a22"), dict(cloth="35323e", cape="4a4656", metal="6a6c78", trim="c04a3a", hair="d8d4cc")],
    "archer": [{}, dict(cloth="7a4a2c", cape="5a3420", trim="e6c890"), dict(cloth="2f5f86", cape="224766", hair="1c1820"), dict(cloth="8a2f3a", cape="5f2028", hair="c89a52")],
    "mage": [{}, dict(cloth="8a4ab0", hair="2a1c30", trim="f0d8f0"), dict(cloth="a83a34", hair="1c1820", trim="f0c860"), dict(cloth="e2ddd0", hair="6a4a34", trim="5a9ab0")],
    "assassin": [{}, dict(cloth="4a2026", trim="d04a3a"), dict(cloth="243c44", trim="3fa8a0", hair="5a3424"), dict(cloth="d8d6d2", trim="5a78a8", hair="e8e6e0")],
}


def sheet(job):
    from heroes import SIZE, hero
    kind, i = job
    n = sum(c for _, c in ANIMS)
    im = Image.new("RGBA", (SIZE * n, SIZE * 8))
    for d in range(8):
        col = 0
        for name, count in ANIMS:
            for f in range(count):
                p = f / (count if name in ("idle", "walk") else max(1, count - 1))
                im.paste(Image.fromarray(hero(kind, name, p, d * math.pi / 4, LOOKS[kind][i])), (col * SIZE, d * SIZE))
                col += 1
    im.quantize(128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(OUT / f"characters/{kind}_{i}.png")
    return kind, i


def heroes():
    from heroes import AX, AY, SIZE
    (OUT / "characters").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        list(ex.map(sheet, [(k, i) for k in LOOKS for i in range(4)]))
    (OUT / "characters/sheet.json").write_text(json.dumps(dict(size=SIZE, anchor=[AX, AY], anims=ANIMS), indent=1) + "\n", newline="\n")


# ---------------------------------------------------------------- terrain
def terrain():
    import isokit as k
    rows = [("grass", 8), ("stone", 8), ("paving", 8), ("deck", 8), ("water", 8)]
    atlas = np.zeros((32 * len(rows), 64 * 8, 4), np.uint8)
    yy, xx = np.mgrid[0:32, 0:64]
    u, v = (xx - 31.5) / 32, yy / 16 + .03
    x, y = np.clip((u + v) / 2, 0, .999), np.clip((v - u) / 2, 0, .999)
    half = np.where(yy < 16, 2 * (yy + 1), 2 * (32 - yy))
    mask = (xx >= 32 - half) & (xx < 32 + half)
    for r, (kind, n) in enumerate(rows):
        for i in range(n):
            X, Y = x + i * 7.0, y + i * 3.0
            fine = k.h2(xx + i * 64, yy, r)
            if kind == "grass":
                c = k.ramp(["35592f", "3f6835", "4b783b", "598842", "6b9a4b"], .18 + k.noise(X * 5, Y * 5, 2) * .45 + k.h2(xx + i * 70, yy // 2, 1) * .3)
                fl = k.h2(xx // 2 + i * 40, yy // 2, 6) > (.985 if i % 3 == 0 else 1)
                c = np.where(fl[..., None], k.ramp(["f4b6c6", "e491ae", "fddbe0"], k.h2(xx // 2, yy // 2, 8)), c)
            elif kind == "water":
                c = k.ramp(["1d5464", "236677", "2a7a87", "3b939a"], k.noise(X * 3, Y * 4, 5) * .7 + k.h2(xx // 4 + i * 20, yy, 2) * .25)
                c = np.where((np.sin(y * 12 + k.noise(X * 4, Y * 4, 3) * 6 + x * 3) > .93)[..., None], k.C("9adcd4"), c)
            else:
                cols = {"stone": ["857d76", "908880", "9a928a", "a59d93", "afa79c"], "paving": ["5d6470", "69707b", "757b85"], "deck": ["9a938b", "a8a097", "b5ada3", "c0b8ad"]}[kind]
                div = 1 if kind == "stone" else 2
                fx, fy = (x * div) % 1, (y * div) % 1
                cell = np.floor(x * div) + 3 * np.floor(y * div)
                c = k.ramp(cols, k.h2(cell, i, 3) * .42 + k.noise(X * 5, Y * 5, 4) * .38 + fine * .2)
                w = .045 * div
                c = np.where(((fx < w) | (fy < w))[..., None], c * .62, np.where(((fx < w * 2) | (fy < w * 2))[..., None], c * 1.1, c))
                if kind == "stone" and i in (2, 5):
                    c = np.where((np.abs(k.noise(X * 2.2, Y * 2.2, 21) - .5) < .02)[..., None], c * .74, c)
                if kind == "stone" and i in (3, 6):
                    c = np.where((((fx < .14) | (fy < .14)) & (fine > .55))[..., None], k.C("5f7a48"), c)
            t = atlas[r * 32:r * 32 + 32, i * 64:i * 64 + 64]
            t[..., :3], t[..., 3] = c.clip(0, 255), mask * 255
    (OUT / "world").mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(OUT / "world/terrain.png")


# ---------------------------------------------------------------- objects
def objects():
    import isokit as k
    import twin_city as t
    S, J = t.SLATE, t.JADE
    wall = t.stone(t.GRAY, 16, 9)
    red = t.stone(["6d2a28", "7d322c", "8d3c32"], 24, 6)

    def wall_seg(axis):
        a, b = (1, .5) if axis == "x" else (.5, 1)
        t.box(-a, -b, a, b, 0, 2.3, wall)
        t.box(-a, -b, a, b, 2.3, 2.5, red)
        r = t.roof(S)
        if axis == "x":
            t.face([(-1, .6, 2.45), (1, .6, 2.45), (1, 0, 2.95), (-1, 0, 2.95)], [(0, 0), (2, 0), (2, .8)], r, 1, None)
            p = [t.proj(-1, 0, 2.97), t.proj(1, 0, 2.97)]
        else:
            t.face([(.6, 1, 2.45), (.6, -1, 2.45), (0, -1, 2.95), (0, 1, 2.95)], [(0, 0), (2, 0), (2, .8)], r, .72, None)
            p = [t.proj(0, -1, 2.97), t.proj(0, 1, 2.97)]
        t.line(p, "1a2030", 5)
        t.line([(a, b - 1) for a, b in p], t.C2[1], 3)

    def green(c, seed):
        return lambda: (t.oval(.25, 0, 34), t.tree(0, 0, 1.05, c, seed))
    things = {
        "hall_main": lambda: t.hall(-2.7, -2.3, 1.7, 2.1, 1.9, 1.4, .5, S, "e", None, .85),
        "hall_slate": lambda: t.hall(-2.1, -1.8, 1.2, 1.8, 1.75, 1.3, .3, S, "e"),
        "hall_jade": lambda: t.hall(-1.8, -2.1, 1.8, 1.2, 1.75, 1.3, .3, J, "s"),
        "pond": t.pond, "portal": lambda: t.portal(0, 0),
        "stall_amber": lambda: t.stall(0, 0, "d8a05a", "e6b878", 0), "stall_blue": lambda: t.stall(0, 0, "3a55a8", "4a68bc", 1),
        "stone_lantern": lambda: t.post(0, 0), "barrel": lambda: t.barrel(0, 0), "crate": lambda: t.crate(0, 0),
        "tree_green": green(k.GREEN, 21), "tree_blossom": green(k.BLOSSOM, 24),
        "wall_x": lambda: wall_seg("x"), "wall_y": lambda: wall_seg("y"), "rail_x": lambda: t.rail((-1, 0), (1, 0), .1),
    }
    meta = {}
    for name, draw in things.items():
        shots = []
        for bg in (0, 255):  # draw on black and on white to recover transparency
            k.img[:] = bg
            t.GLOWS.clear()
            draw()
            shots.append(k.img.clip(0, 255).copy())
        b, w = shots
        a = np.clip(1 - (w - b).mean(-1) / 255, 0, 1)
        rgba = np.dstack([np.where(a[..., None] > .01, b / np.maximum(a[..., None], .01), 0).clip(0, 255), a * 255]).astype(np.uint8)
        im = Image.fromarray(rgba)
        x0, y0, x1, y1 = im.getbbox()
        im.crop((x0, y0, x1, y1)).save(OUT / f"world/{name}.png")
        meta[name] = {"anchor": [k.OX - x0, k.OY - y0], "glow": [[round(g[0] - k.OX), round(g[1] - k.OY), g[2], g[3]] for g in t.GLOWS]}
    (OUT / "world/objects.json").write_text(json.dumps(meta, indent=1) + "\n", newline="\n")


# ---------------------------------------------------------------- interface
def ui():
    import twin_city as t
    (OUT / "ui").mkdir(parents=True, exist_ok=True)

    def panel(name, fill, edge, corner, size=24):
        im = Image.new("RGBA", (size, size), fill)
        d = ImageDraw.Draw(im)
        for i, c in enumerate(("#120c12", edge, "#4a3420")):
            d.rectangle((i, i, size - 1 - i, size - 1 - i), outline=c)
        if corner:
            for a in (0, size - 5):
                for b in (0, size - 5):
                    d.rectangle((a, b, a + 4, b + 4), fill="#e0b04a", outline="#5a3a1a")
        im.save(OUT / f"ui/{name}.png")
    panel("panel", (28, 23, 33, 225), "#a87b38", True)
    panel("field", (18, 12, 18, 235), "#6b4c28", False)
    panel("button", (74, 50, 40, 255), "#c08c40", False)
    panel("button_hover", (104, 68, 48, 255), "#ffd97a", False)
    panel("button_pressed", (48, 32, 30, 255), "#a87b38", False)
    ring = Image.new("RGBA", (34, 18))
    d = ImageDraw.Draw(ring)
    d.ellipse((1, 1, 32, 16), outline="#ffe27a")
    d.ellipse((9, 5, 24, 12), outline="#ffffff")
    ring.save(OUT / "ui/move_marker.png")
    icon = Image.new("RGBA", (64, 64))
    d = ImageDraw.Draw(icon)
    d.ellipse((1, 1, 62, 62), fill="#120c12")
    d.ellipse((3, 3, 60, 60), fill="#e0b04a")
    d.ellipse((7, 7, 56, 56), fill="#24458a")
    for s in (-1, 1):  # facing crescents: the twin emblem
        m = Image.new("L", (64, 64))
        q = ImageDraw.Draw(m)
        cx = 32 + s * 7
        q.ellipse((cx - 13, 19, cx + 13, 45), fill=255)
        q.ellipse((cx + s * 6 - 11, 21, cx + s * 6 + 11, 43), fill=0)
        icon.paste(Image.new("RGBA", (64, 64), "#ffe9a0"), (0, 0), m)
    icon = icon.resize((256, 256), Image.NEAREST)
    icon.save(OUT / "ui/icon.png")
    icon.save(OUT / "ui/icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    t.render(hud_on=False).save(OUT / "ui/title.png")


if __name__ == "__main__":
    want = sys.argv[1:] or ["heroes", "terrain", "objects", "ui"]
    for w in want:
        {"heroes": heroes, "terrain": terrain, "objects": objects, "ui": ui}[w]()
        print("built", w)
