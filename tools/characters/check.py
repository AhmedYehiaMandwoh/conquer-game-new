"""Checks a packed character against what the client reads: check.py CHARACTER... (exit 1 on any fault)"""
import json
import sys
from pathlib import Path
from PIL import Image

DIR = Path(__file__).resolve().parents[2] / "client/assets/characters"
NEED = {"idle", "walk", "run", "brisk", "attack", "attack2", "attack3", "hit", "death", "jump"}
KING = NEED | {"look", "slam_windup", "slam", "sweep"}
bad = 0
for name in sys.argv[1:]:
    m, faults = json.loads((DIR / f"{name}.json").read_text()), []
    say = faults.append
    want = KING if name.startswith("monkey_king") else NEED
    if set(m["anims"]) != want:
        say(f"names: missing {sorted(want - set(m['anims']))}, unknown {sorted(set(m['anims']) - want)}")
    im = Image.open(DIR / f"{name}.webp")
    for anim, a in m["anims"].items():
        n = a["frames"]
        if "seconds" not in a or "loop" not in a:
            say(f"{anim}: seconds or loop missing")
        if anim in ("attack", "attack2", "attack3", "slam", "sweep") and not 0 < a.get("hit", 0) < 1:
            say(f"{anim}: no hit")
        for d in range(8):
            cells = a["cells"][d] if len(a.get("cells", [])) == 8 else []
            if len(cells) != n:
                say(f"{anim} {d}: {len(cells)} cells for {n} frames")
            if any(x < 0 or y < 0 or w < 2 or h < 2 or x + w > im.width or y + h > im.height for x, y, w, h, *_ in cells):
                say(f"{anim} {d}: a cell outside the atlas")
            if m.get("edges") and len(m["edges"].get(f"{anim}_{d}", [])) != n:
                say(f"{anim} {d}: {len(m['edges'].get(f'{anim}_{d}', []))} edges for {n} frames")
    if name.startswith("monkey_king") and "slam" in m["anims"]:
        s = m["anims"]["slam"]
        print(name, "slam starts", round(s["seconds"] * s.get("hit", 0), 4), "s before the damage")
    print(name, im.size, sum(a["frames"] for a in m["anims"].values()) * 8, "frames:", "OK" if not faults else "")
    print(*("  " + f for f in faults), sep="\n", end="\n" if faults else "")
    bad += len(faults)
sys.exit(bool(bad))
