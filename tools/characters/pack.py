"""Packs rendered frames into one trimmed atlas per character: pack.py CHARACTER...
CHARACTER_step adds a walk and a gait between walking and running; the old "walk" was a run.
CHARACTER_combo, when rendered, replaces the single attack by the three of the combo."""
import json
import math
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
dst = root / "client/assets/characters"
dst.mkdir(parents=True, exist_ok=True)
PAD, LIMIT = 3, 8192
TALL = 10240         # only for a sheet that cannot be smaller; cards able to run Godot take 16384
PX, RISE, STEP = 112, math.sin(math.radians(30)), .4         # as in render.py; a blow carries the body at most STEP metres


def rein(roots):
    """Pixels to move each frame, so a leaping fighter stays at its place and begins and ends there."""
    out = []
    for f, (x, y) in enumerate(roots):
        far = math.hypot(x, y)
        t = f / (len(roots) - 1)
        u = min(1, t / .25, (1 - t) / .3)
        keep = min(far, STEP) * u * u * (3 - 2 * u) / far if far > .01 else 1
        out.append((round(x * (keep - 1) * PX), round(-y * (keep - 1) * RISE * PX)))
    return out


for name in sys.argv[1:]:
    src = root / "builds/char/frames" / name
    meta = json.loads((src / "meta_0.json").read_text())
    for f in src.glob("meta_[1-7].json"):
        meta.get("edges", {}).update(json.loads(f.read_text()).get("edges", {}))
    where, shift, source = {}, 0, {}
    steps = root / "builds/char/frames" / f"{name}_step"
    if steps.is_dir():
        gaits = json.loads((steps / "meta_0.json").read_text())
        for f in steps.glob("meta_[1-7].json"):
            gaits.get("edges", {}).update(json.loads(f.read_text()).get("edges", {}))
        old, edges = meta["anims"].pop("walk"), meta.setdefault("edges", {})
        run = {**old, "metres": gaits["anims"]["run"]["metres"]}
        n = run["frames"]
        turn = round(gaits["anims"]["run"]["start"] * n)        # begin on the same foot as the walk
        for d in range(8):
            if f"walk_{d}" in edges:
                e = edges.pop(f"walk_{d}")
                edges[f"run_{d}"] = e[turn:] + e[:turn]
            for f in range(n):
                source["run", d, f] = src / f"walk_{d}_{(f + turn) % n:02}.png"
        edges.update(gaits.get("edges", {}))
        for k in ("walk", "brisk"):
            meta["anims"][k] = {j: v for j, v in gaits["anims"][k].items() if j != "start"}
            for d in range(8):
                for f in range(gaits["anims"][k]["frames"]):
                    source[k, d, f] = steps / f"{k}_{d}_{f:02}.png"
        meta["anims"]["run"] = run
    extra = root / "builds/char/frames" / f"{name}_combo"
    if extra.is_dir():
        more = json.loads((extra / "meta_0.json").read_text())
        for f in extra.glob("meta_[1-7].json"):
            more.get("edges", {}).update(json.loads(f.read_text()).get("edges", {}))
        shift = more["anchor"][0] - meta["anchor"][0]      # its frames are larger, the feet stay together
        meta["anims"].update(more["anims"])
        meta.setdefault("edges", {}).update(more.get("edges", {}))
        meta["size"], meta["anchor"] = more["size"], more["anchor"]
        where = dict.fromkeys(more["anims"], extra)
    pull = {}
    if (extra / "roots.json").exists():
        pull = {k: rein(v) for k, v in json.loads((extra / "roots.json").read_text()).items()}
        for k, v in pull.items():
            for (dx, dy), blades in zip(v, meta.get("edges", {}).get(k, [])):
                for b in blades:
                    b[:] = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy]
    items = []
    for anim, a in meta["anims"].items():
        move = 0 if anim in where else shift
        for d in range(8):
            for f in range(a["frames"]):
                dx, dy = pull[f"{anim}_{d}"][f] if f"{anim}_{d}" in pull else (0, 0)
                file = source.get((anim, d, f), where.get(anim, src) / f"{anim}_{d}_{f:02}.png")
                wide = root / "builds/char/frames" / f"{name}_combo_wide" / file.name
                more_room = 100 if anim in where and wide.exists() else 0      # WIDE in render.py
                im = Image.open(wide if more_room else file)
                box = im.getbbox()
                if box[0] == 0 or box[1] == 0 or box[2] == im.width or box[3] == im.height:
                    print("warning: clipped", name, anim, d, f)
                items.append((anim, d, f, (box[0] + move - more_room + dx, box[1] + move - more_room + dy), im.crop(box)))
    order = sorted(range(len(items)), key=lambda i: -items[i][4].height)
    for W in (4096, 6144, LIMIT):  # widen only when the sheet would be too tall for a graphics card
        x = y = row = 0
        spot = {}
        for i in order:
            im = items[i][4]
            if x + im.width + PAD > W:
                x, y, row = 0, y + row + PAD, 0
            spot[i] = (x, y)
            x, row = x + im.width + PAD, max(row, im.height)
        h = (y + row + 3) // 4 * 4
        if h <= LIMIT:
            break
    else:
        if h > TALL:
            raise SystemExit(f"{name}: atlas is {h} px tall, limit {TALL}")
        print("note:", name, "is taller than", LIMIT)
    sheet = Image.new("RGBA", (W, h))
    for i, (anim, d, f, box, im) in enumerate(items):
        sheet.paste(im, spot[i])
        meta["anims"][anim].setdefault("cells", [[] for _ in range(8)])[d].append([*spot[i], im.width, im.height, box[0], box[1]])
    sheet.save(dst / f"{name}.webp", quality=92, method=4, exact=False)
    (dst / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    print(name, sheet.size, len(items), "frames")
