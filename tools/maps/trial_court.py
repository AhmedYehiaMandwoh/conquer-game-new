"""Writes shared/maps/trial_court.json, the arena of the Co-Solo Trial: a paved court inside a moat.
"instance" keeps it out of the open world; every trial gets a copy of its own.
After changing it, re-render the ground with tools/environment/build.sh and pack.py."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
N, A, B, MOAT, NOTCH = 40, 8, 32, 3, 4      # the court covers A..B, with its corners cut out
r = random.Random(5)


def court(x, y, grow=0):
    a, b = A - grow, B + grow
    corner = min(x - a, b - 1 - x) < NOTCH and min(y - a, b - 1 - y) < NOTCH
    return a <= x < b and a <= y < b and not corner


def tile(x, y):
    if not court(x, y):
        return "w" if court(x, y, MOAT) else "g"
    d = max(abs(x - 19.5), abs(y - 19.5))
    return "p" if 7 < d < 8 or d < 2 else "s"


objects = [{"type": "stone_lantern", "x": x + .5, "y": y + .5} for x, y in ((13, 13), (26, 13), (13, 26), (26, 26))]
objects += [{"type": t, "x": x + .5, "y": y + .5} for t, x, y in (("crate", 10, 17), ("barrel", 10, 18), ("crate", 29, 22), ("barrel", 28, 22))]
scenery = [{"type": "wall_x", "x": x, "y": 2} for x in range(-10, N + 12, 4)] + [{"type": "wall_y", "x": 2, "y": y} for y in range(4, N + 12, 4)]
spots = []
for _ in range(9000):
    x, y = r.randrange(-14, N + 14), r.randrange(-14, N + 14)
    if court(x, y, MOAT + 1) or (-1 <= x <= 4 and y > -1) or (-1 <= y <= 4 and x > -1):
        continue
    if all((x - a) ** 2 + (y - b) ** 2 > 9 for a, b in spots):
        spots.append((x, y))
        # nothing tall in front of the court, where it would hide the fight
        low = court(x, y, MOAT + 9) and x + y > N - 2 and max(x, y) > B
        scenery.append({"type": r.choice(["bush_flowers", "bush"] if low else ["tree_blossom", "tree_blossom2", "tree_green", "bush_flowers", "bush", "tree_green2"]), "x": x + .5, "y": y + .5})
out = {"id": "trial_court", "name": "Trial Court", "music": "battle", "instance": True, "width": N, "height": N,
       "legend": {"g": {"tile": "grass", "blocked": True}, "s": {"tile": "stone"}, "p": {"tile": "paving"}, "w": {"tile": "water", "blocked": True}},
       "spawn": {"x": 20.5, "y": 27.5}, "tiles": ["".join(tile(x, y) for x in range(N)) for y in range(N)], "objects": objects, "scenery": scenery}
(ROOT / "shared/maps/trial_court.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
print("\n".join(out["tiles"]))
