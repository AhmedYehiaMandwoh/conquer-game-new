"""Trims rendered city pieces and copies the ground chunks into the client: pack.py [MAP_ID]"""
import json
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
src, dst = root / "builds/env", root / "client/assets/world"
dst.mkdir(parents=True, exist_ok=True)
meta = {}
for name, o in json.loads((root / "shared/data/objects.json").read_text()).items():
    im = Image.open(src / f"{name}.png")
    ax, ay = (950, 1010) if name.startswith(("hall", "pond")) else (450, 760)   # as in objects.py
    box = im.getbbox()
    if box[0] == 0 or box[1] == 0 or box[2] == im.width or box[3] == im.height:
        raise SystemExit(f"{name} touches the edge of its render")
    im.crop(box).save(dst / f"{name}.png")
    meta[name] = {"anchor": [ax - box[0], ay - box[1]], "footprint": o["footprint"]}
(dst / "objects.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf8", newline="\n")
if len(sys.argv) > 1:
    mid = sys.argv[1]
    out = dst / mid
    out.mkdir(exist_ok=True)
    for f in out.glob("*.webp"):
        f.unlink()
    g = json.loads((src / f"ground/{mid}.json").read_text())
    g["chunks"] = []
    whole, step = None, 16
    files = sorted((src / "ground").glob(f"{mid}_*_*.png"))
    pos = [tuple(int(v) for v in f.stem.rsplit("_", 2)[1:]) for f in files]
    c = g["chunk"]
    whole = Image.new("RGB", ((max(p[0] for p in pos) + 1) * c // step, (max(p[1] for p in pos) + 1) * c // step), "#1c2618")
    for f, (x, y) in zip(files, pos):
        im = Image.open(f).convert("RGBA")
        if not im.getbbox():
            continue
        im.save(out / f"{x}_{y}.webp", quality=90, method=6)
        g["chunks"].append([x, y])
        s = im.resize((c // step,) * 2, Image.LANCZOS)
        whole.paste(s, (x * c // step, y * c // step), s)
    # minimap: ground plus objects, back to front
    mp = json.loads((root / f"shared/maps/{mid}.json").read_text())
    for o in sorted(mp["objects"] + mp["scenery"], key=lambda o: o["x"] + o["y"]):
        im = Image.open(dst / f"{o['type']}.png").convert("RGBA")
        a = meta[o["type"]]["anchor"]
        s = im.resize((max(1, im.width // step), max(1, im.height // step)), Image.LANCZOS)
        px, py = g["origin"][0] + (o["x"] - o["y"]) * 64 - a[0], g["origin"][1] + (o["x"] + o["y"]) * 32 - a[1]
        whole.paste(s, (round(px / step), round(py / step)), s)
    whole.save(out / "minimap.png")
    g["minimap_step"] = step
    (dst / f"{mid}.json").write_text(json.dumps(g) + "\n", encoding="utf8", newline="\n")
print("packed", len(meta), "objects")
