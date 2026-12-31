"""Compares what two clients saw at the same moments."""
import json
import math
import sys

a, b = (json.load(open(f"{sys.argv[1]}/{k}.json")) for k in "ab")
names = sorted(set(a[-1]["actors"]) & set(b[-1]["actors"]))
mine = [n for n in names if n[4] in "ab"]
heroes = [max((n for n in mine if n[4] == k), key=lambda n: int(n[5:]), default=None) for k in "ab"]
if None in heroes:
    sys.exit(f"FAIL: clients do not see each other: {names}")
for h in heroes:
    for label, log in (("a", a), ("b", b)):
        pts = [r["actors"][h] for r in log if h in r["actors"]]
        walked = math.dist(pts[0][:2], pts[-1][:2])
        frames = sum(p[2] for p in pts)
        print(f"client {label} saw {h} walk {walked:.2f} tiles over {frames} frames, ending at {pts[-1][:2]}")
        if walked < 1.5 or frames < 10:
            sys.exit("FAIL: no movement seen")
    # compare both views at matching wall-clock times
    gaps, j = [], 0
    for r in a:
        while j + 1 < len(b) and b[j + 1]["t"] <= r["t"]:
            j += 1
        if h in r["actors"] and h in b[j]["actors"] and abs(b[j]["t"] - r["t"]) < .05:
            gaps.append(math.dist(r["actors"][h][:2], b[j]["actors"][h][:2]))
    # A dropped frame on a software renderer shows up as one wide sample, so the band is
    # read at the 95th percentile. Where the walk ends is compared exactly: that is what a
    # real desync moves, and it must keep failing when there is one.
    gaps.sort()
    p95 = gaps[max(0, math.ceil(.95 * len(gaps)) - 1)] if gaps else 0.0
    print(f"  views of {h} differ by at most {gaps[-1] if gaps else 0:.2f} tiles, 95th percentile {p95:.2f} over {len(gaps)} samples")
    if not gaps or p95 > .8 or math.dist(a[-1]["actors"][h][:2], b[-1]["actors"][h][:2]) > .05:
        sys.exit("FAIL: the two clients disagree")
print("PASS")
