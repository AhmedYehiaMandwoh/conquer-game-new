"""Writes shared/maps/twin_city.json. Maps are plain data: edit the JSON or this layout."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
N = 48
r = random.Random(11)
g = [["g"] * N for _ in range(N)]


def fill(x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            g[y][x] = c


fill(6, 6, 36, 36, "s")          # paved city core
fill(36, 21, 48, 25, "s")        # east road
fill(21, 36, 25, 48, "s")        # south road
fill(16, 16, 26, 26, "p")        # plaza around the dragon pond
fill(17, 17, 25, 25, "s")
fill(39, 4, 42, 48, "w")         # canal
fill(39, 21, 42, 25, "d")        # bridge deck
for x0, y0, x1, y1 in ((6, 15, 8, 18), (15, 6, 18, 8), (6, 33, 9, 36), (33, 6, 36, 9), (27, 33, 31, 36)):
    fill(x0, y0, x1, y1, "g")

objs = []


def put(t, x, y):
    objs.append({"type": t, "x": x, "y": y})


for i in range(4, 48, 2):        # city walls along the north-west and north-east
    put("wall_x", i + 1, 3.5)
    put("wall_y", 3.5, i + 1)
put("hall_main", 11, 12)
put("hall_slate", 21.5, 9.5)
put("hall_jade", 30.5, 11.5)
put("hall_slate", 10.5, 23.5)
put("hall_jade", 10.5, 30.5)
put("pond", 21, 21)
put("portal", 32, 23)
for t, x, y in (("stall_amber", 17, 30.5), ("stall_blue", 20, 32.5), ("stall_amber", 16, 33.5), ("stall_blue", 29, 29.5)):
    put(t, x, y)
for x, y in ((16, 16), (25, 16), (16, 25), (25, 25), (37, 20), (37, 25), (43, 20), (43, 25), (20, 37), (25, 37)):
    put("stone_lantern", x + .5, y + .5)
for x, y in ((14, 21), (14, 22), (14, 33), (18, 34)):
    put("barrel", x + .5, y + .5)
for x, y in ((14, 29), (15, 28), (22, 34), (31, 30)):
    put("crate", x + .5, y + .5)
used = set()
for x, y in ((6, 16), (7, 15), (16, 6), (17, 7), (7, 34), (34, 7), (28, 34), (30, 33), (34, 17), (34, 29)):
    put("tree_blossom", x + .5, y + .5)
    used.add((x, y))
for _ in range(1500):
    x, y = r.randrange(5, N), r.randrange(5, N)
    if g[y][x] == "g" and (x > 36 or y > 36) and all(abs(x - a) + abs(y - b) > 3 for a, b in used):
        if all(0 <= y + d < N and 0 <= x + e < N and g[y + d][x + e] not in "sd" for d in (-1, 0, 1) for e in (-1, 0, 1) if 0 <= y + d < N and 0 <= x + e < N):
            used.add((x, y))
            put(r.choice(("tree_green", "tree_green", "tree_blossom")), x + .5, y + .5)

out = {"id": "twin_city", "name": "Twin City", "music": "twin_city", "width": N, "height": N,
       "legend": {"g": {"tile": "grass"}, "s": {"tile": "stone"}, "p": {"tile": "paving"}, "d": {"tile": "deck"}, "w": {"tile": "water", "blocked": True}},
       "spawn": {"x": 26.5, "y": 27.5}, "tiles": ["".join(q) for q in g], "objects": objs}
s = json.dumps(out, indent=1)
(ROOT / "shared/maps/twin_city.json").write_text(s + "\n", encoding="utf8", newline="\n")
print(len(objs), "objects")
