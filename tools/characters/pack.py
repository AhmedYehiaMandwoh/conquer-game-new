"""Packs rendered frames into one trimmed atlas per character: pack.py CHARACTER..."""
import json
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
dst = root / "client/assets/characters"
dst.mkdir(parents=True, exist_ok=True)
W, PAD = 4096, 3
for name in sys.argv[1:]:
    src = root / "builds/char/frames" / name
    meta = json.loads((src / "meta_0.json").read_text())
    items = []
    for anim, a in meta["anims"].items():
        for d in range(8):
            for f in range(a["frames"]):
                im = Image.open(src / f"{anim}_{d}_{f:02}.png")
                box = im.getbbox()
                if box[0] == 0 or box[1] == 0 or box[2] == im.width or box[3] == im.height:
                    print("warning: clipped", name, anim, d, f)
                items.append((anim, d, f, box, im.crop(box)))
    order = sorted(range(len(items)), key=lambda i: -items[i][4].height)
    x = y = row = 0
    spot = {}
    for i in order:
        im = items[i][4]
        if x + im.width + PAD > W:
            x, y, row = 0, y + row + PAD, 0
        spot[i] = (x, y)
        x, row = x + im.width + PAD, max(row, im.height)
    h = (y + row + 3) // 4 * 4
    if h > 8192:
        raise SystemExit(f"{name}: atlas is {h} px tall, limit 8192")
    sheet = Image.new("RGBA", (W, h))
    for i, (anim, d, f, box, im) in enumerate(items):
        sheet.paste(im, spot[i])
        meta["anims"][anim].setdefault("cells", [[] for _ in range(8)])[d].append([*spot[i], im.width, im.height, box[0], box[1]])
    sheet.save(dst / f"{name}.webp", quality=92, method=4, exact=False)
    (dst / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    print(name, sheet.size, len(items), "frames")
