"""Plays a packed character as the game would: show.py CHARACTER OUT.gif [DIRECTION...]
Reads only the atlas and its json, so what moves here is what the client has."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

name, out, *dirs = sys.argv[1:]
A = Path(__file__).resolve().parents[2] / "client/assets/characters"
m, sheet = json.loads((A / f"{name}.json").read_text()), Image.open(A / f"{name}.webp").convert("RGBA")
PLAY = [("idle", 1), ("look", 1), ("walk", 2), ("run", 3), ("attack", 1), ("attack2", 1), ("attack3", 1), ("slam_windup", 1), ("slam", 1), ("hit", 1), ("death", 1)]
FPS, W, H, FOOT = 20, 420, 480, 400
frames = []
for anim, times in PLAY:
    if anim not in m["anims"]:
        continue
    a = m["anims"][anim]
    n = round(a["seconds"] * times * FPS)
    hold = 0 if a["loop"] or anim == "slam_windup" else 6
    for i in range(n + hold):
        t = i / FPS / a["seconds"]
        f = int(t * a["frames"]) % a["frames"] if a["loop"] else min(a["frames"] - 1, int(t * a["frames"]))
        im = Image.new("RGB", (W * len(dirs or [0]), H), "#5d6350")
        for k, d in enumerate(dirs or ["0"]):
            x, y, w, h, ox, oy = a["cells"][int(d)][f]
            c = sheet.crop((x, y, x + w, y + h))
            im.paste(c, (k * W + W // 2 + ox - m["anchor"][0], FOOT + oy - m["anchor"][1]), c)
        ImageDraw.Draw(im).text((8, 8), anim, fill="white")
        frames.append(im)
frames[0].save(out, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
print(out, len(frames), "frames,", round(len(frames) / FPS, 1), "s")
