"""Writes shared/maps/twin_city.json. Maps are plain data: edit the JSON or this layout.
After changing terrain or objects, re-render the ground with tools/environment/build.sh."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOOT = {k: v["footprint"] for k, v in json.loads((ROOT / "shared/data/objects.json").read_text()).items()}
N = 80
r = random.Random(11)
g = [["g"] * N for _ in range(N)]
objs, taken = [], set()


def fill(x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            g[y][x] = c


def put(t, x, y):
    w, h = FOOT[t]
    objs.append({"type": t, "x": x, "y": y})
    for j in range(int(y - h / 2), int(-(-(y + h / 2) // 1))):
        for i in range(int(x - w / 2), int(-(-(x + w / 2) // 1))):
            taken.add((i, j))


fill(6, 6, 50, 50, "s")          # paved city core
fill(50, 28, N, 34, "s")        # east road
fill(28, 50, 34, N, "s")        # south road
fill(22, 23, 40, 41, "p")        # dark band around the dragon pond
fill(24, 25, 38, 39, "s")
fill(54, 0, 58, N, "w")         # canal
fill(54, 28, 58, 34, "d")        # bridge deck
for x0, y0, x1, y1 in ((6, 22, 9, 26), (22, 6, 26, 9), (6, 38, 9, 42), (38, 6, 41, 9), (43, 41, 50, 50), (6, 47, 20, 50), (45, 19, 50, 25)):
    fill(x0, y0, x1, y1, "g")

for i in range(6, N, 4):        # city walls along the north-west and north-east
    if not 53 <= i < 58:
        put("wall_x", i + 2, 5)
    put("wall_y", 5, i + 2)
put("hall_main", 14, 14)
put("hall_slate_s", 31, 13)
put("hall_jade_s", 46, 13)
put("hall_slate_e", 13, 31)
put("hall_jade_e", 13, 44)
put("pond", 31, 32)
put("portal", 46, 31)
put("trade_table", 21.5, 24.5)
for t, x, y in (("stall_amber", 25, 45.5), ("stall_blue", 31, 47.5), ("stall_red", 38, 45.5), ("stall_amber", 45, 37.5)):
    put(t, x, y)
for x, y in ((22, 23), (39, 23), (22, 40), (39, 40), (51, 27), (51, 34), (59, 27), (59, 34), (27, 52), (34, 52)):
    put("stone_lantern", x + .5, y + .5)
for x, y in ((17, 24), (17, 25), (18, 25), (28, 48), (41, 47)):
    put("barrel", x + .5, y + .5)
for x, y in ((20, 38), (21, 48), (35, 48), (42, 47)):
    put("crate", x + .5, y + .5)
for y in (27.5, 34.5):
    put("bridge_rail", 56, y)
for t, x, y in (("tree_blossom2", 7, 23), ("bush_flowers", 7, 25), ("tree_blossom", 24, 7), ("tree_green", 7, 39), ("bush", 8, 41), ("tree_blossom", 39, 7),
                ("tree_blossom2", 47, 22), ("bush_flowers", 45, 24), ("bush", 49, 19), ("tree_blossom", 45, 43), ("tree_green", 48, 47), ("bush_flowers", 43, 41), ("bush", 44, 48),
                ("tree_blossom2", 18, 48), ("tree_green2", 9, 49), ("bush_flowers", 14, 48)):
    put(t, x + .5, y + .5)
kinds = ["tree_green", "tree_green2", "tree_green", "tree_blossom", "tree_blossom2", "bush", "bush_flowers"]
spots = []
# monsters live in the fields outside the canal and the south gate
spawns = [("thorn_boar", 20.5, 60.5, 7, 6), ("thorn_boar", 42.5, 60.5, 7, 6), ("grey_wolf", 17.5, 73.5, 5, 4), ("grey_wolf", 67.5, 40.5, 6, 5),
          ("sand_scorpion", 69.5, 20.5, 6, 5), ("sand_scorpion", 68.5, 9.5, 5, 3), ("ember_tiger", 46.5, 73.5, 5, 4), ("ember_tiger", 68.5, 53.5, 5, 4), ("dusk_bear", 69.5, 69.5, 2, 1)]
still = [("training_dummy", 25.5, 22.5), ("training_dummy", 28.5, 22.5), ("training_dummy", 31.5, 22.5)]
for _ in range(4000):
    x, y = r.randrange(7, N), r.randrange(7, N)
    if (x > 50 or y > 50) and all(0 > y + d or y + d >= N or 0 > x + e or x + e >= N or g[y + d][x + e] == "g" for d in (-1, 0, 1) for e in (-1, 0, 1)) \
            and (x, y) not in taken and all((x - a) ** 2 + (y - b) ** 2 > 48 for a, b in spots) \
            and all((x - q[1]) ** 2 + (y - q[2]) ** 2 > 20 for q in spawns):
        spots.append((x, y))
        put(r.choice(kinds), x + .5, y + .5)

# trees outside the playable area: drawn by the client, unknown to the server
scenery, spots = [], []
for _ in range(9000):
    x, y = r.randrange(-15, N + 15), r.randrange(-15, N + 15)
    if (-1 <= x <= N and -1 <= y <= N) or 52 <= x < 60 or (26 <= y < 36 and x > 0) or (26 <= x < 36 and y > 0):
        continue
    if all((x - a) ** 2 + (y - b) ** 2 > 6 for a, b in spots):
        spots.append((x, y))
        scenery.append({"type": r.choice(kinds), "x": x + .5, "y": y + .5})

out = {"id": "twin_city", "name": "Twin City", "music": "twin_city", "width": N, "height": N,
       "legend": {"g": {"tile": "grass"}, "s": {"tile": "stone"}, "p": {"tile": "paving"}, "d": {"tile": "deck"}, "w": {"tile": "water", "blocked": True}},
       "spawn": {"x": 34.5, "y": 42.5}, "tiles": ["".join(q) for q in g], "objects": objs, "scenery": scenery,
       "spawns": [dict(zip(("monster", "x", "y", "radius", "count"), q)) for q in spawns + [(m, x, y, 0, 1) for m, x, y in still]]}
(ROOT / "shared/maps/twin_city.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
print(len(objs), "objects")
