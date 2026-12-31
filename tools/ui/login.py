"""Cuts the sign-in picture (docs/concept/login.jpg) into live interface art, and finishes the character
selection scene rendered by tools/environment/title.py (plate and heroes, in builds/title).
Needs OpenCV; run it in a throwaway container:
  docker run --rm -v "$PWD:/work" python:3.12-slim sh -c "pip install -q opencv-python-headless pillow && python /work/tools/ui/login.py"
"""
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / "builds/title", ROOT / "client/assets/ui/login"
OUT.mkdir(parents=True, exist_ok=True)
pic = cv2.imread(str(ROOT / "docs/concept/login.jpg"))
H = 1080
K = H / pic.shape[0]
W = round(pic.shape[1] * K)
big = cv2.resize(pic, (W, H), interpolation=cv2.INTER_LANCZOS4)
soft = cv2.GaussianBlur(big, (0, 0), 1.6)
big = np.clip(big.astype(float) * 1.55 - soft.astype(float) * .55, 0, 255)  # the enlargement stays crisp


def px(x, y):
    """The panel was measured on a 4x enlargement whose corner is at (515, 175) in the picture."""
    return round((515 + x / 4) * K), round((175 + y / 4) * K)


def box(x0, y0, x1, y1):
    return (*px(x0, y0), *px(x1, y1))


rng = np.random.default_rng(3)


def fill(im, x0, y0, x1, y1, pad=5):
    """Replaces a rectangle by a smooth blend of what lies left and right of it."""
    left = im[y0:y1, x0 - pad:x0].mean(axis=1, keepdims=True)
    right = im[y0:y1, x1:x1 + pad].mean(axis=1, keepdims=True)
    t = np.linspace(0, 1, x1 - x0)[None, :, None]
    noise = rng.normal(0, 1.1, (y1 - y0, x1 - x0, 1))
    im[y0:y1, x0:x1] = left * (1 - t) + right * t + noise


# widgets without their captions
parts = {}
clean = big.copy()
fill(clean, *box(190, 410, 480, 512))
fill(clean, *box(190, 574, 480, 678))
fill(clean, *box(620, 752, 836, 838))
fill(clean, *box(430, 922, 1024, 1006))
fill(clean, *box(664, 1266, 796, 1346))
for name, b in {"field_user": (163, 394, 1294, 524), "field_lock": (163, 559, 1294, 691), "gold": (148, 726, 1307, 862),
                "red": (148, 897, 1307, 1032), "check": (163, 1093, 233, 1162)}.items():
    x0, y0, x1, y1 = box(*b)
    im = clean[y0:y1, x0:x1]
    if name in ("gold", "red"):  # pointed ends, so they also look right outside the panel
        big_a = np.zeros((im.shape[0] * 4, im.shape[1] * 4), np.uint8)
        h_, w_ = big_a.shape
        cv2.fillPoly(big_a, [np.array([(3, h_ // 2), (34, 5), (w_ - 34, 5), (w_ - 3, h_ // 2), (w_ - 34, h_ - 5), (34, h_ - 5)])], 255)
        im = np.dstack([im, cv2.resize(big_a, (w_ // 4, h_ // 4), interpolation=cv2.INTER_AREA)])
    cv2.imwrite(str(OUT / f"{name}.png"), im)
    parts[name] = [x0, y0, x1 - x0, y1 - y0]
# the frame with an empty inside; widgets are placed on it by the client
low = box(0, 1385, 0, 0)[1]
x0, y0, x1, y1 = box(150, 368, 1318, 1440)
edge = big.copy()
calm = edge.copy()
for y in range(y0, y1):
    a, b = (x0, x1) if y < low else (px(290, 0)[0], px(1180, 0)[0])
    fill(calm, a, y, b, y + 1)
broad = cv2.GaussianBlur(calm[y0:y1, x0:x1], (0, 0), sigmaX=6, sigmaY=14) + cv2.GaussianBlur(rng.normal(0, 3.2, (y1 - y0, x1 - x0, 1)), (0, 0), .8)[..., None]
inside = np.zeros((y1 - y0, x1 - x0, 1))
inside[:] = 1
inside[low - y0:, :px(290, 0)[0] - x0] = 0
inside[low - y0:, px(1180, 0)[0] - x0:] = 0
inside = cv2.GaussianBlur(inside, (0, 0), 2.0)[..., None]
inside = np.minimum(1, inside)
edge[y0:y1, x0:x1] = broad * inside + edge[y0:y1, x0:x1] * (1 - inside)
cv2.imwrite(str(OUT / "back.jpg"), edge, [cv2.IMWRITE_JPEG_QUALITY, 95])


def cut(rect, sure, name, never=()):
    """Separates something from the picture with GrabCut. rect, sure: x0 y0 x1 y1 in picture pixels."""
    m = np.full(pic.shape[:2], cv2.GC_BGD, np.uint8)
    m[rect[1]:rect[3], rect[0]:rect[2]] = cv2.GC_PR_BGD
    for r in sure:
        m[r[1]:r[3], r[0]:r[2]] = cv2.GC_FGD
    for r in never:
        m[r[1]:r[3], r[0]:r[2]] = cv2.GC_BGD
    cv2.grabCut(pic, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
    a = np.where((m == 1) | (m == 3), 255, 0).astype(np.uint8)
    n, lab, stat, _ = cv2.connectedComponentsWithStats(a)
    for i in range(1, n):
        if stat[i, cv2.CC_STAT_AREA] < 60:
            a[lab == i] = 0
    return a


def save(rgb, alpha, name):
    a = cv2.GaussianBlur(cv2.resize(alpha, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 1.0)
    a = np.clip((a.astype(float) - 90) * 1.6, 0, 255)
    ys, xs = np.where(a > 4)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cv2.imwrite(str(OUT / f"{name}.png"), np.dstack([rgb, a])[y0:y1, x0:x1])
    return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


frame = cut((520, 172, 878, 556), [(536, 207, 856, 546)], "panel")
parts["panel"] = save(edge, frame, "panel")

# selection scene: the picture without its two warriors. What they hide comes from our own render of
# the same place, graded toward the picture; both share one camera, so a soft seam is enough.
plate = cv2.resize(cv2.imread(str(SRC / "plate.png")), (W, H)).astype(float)
gain = []
for c in range(3):
    q = np.linspace(1, 99, 33)
    gain.append((np.percentile(plate[..., c], q), np.percentile(big[..., c], q)))


def grade(im, k=.75):
    out = im.astype(float).copy()
    for c in range(3):
        out[..., c] = np.interp(im[..., c], *gain[c]) * k + im[..., c] * (1 - k)
    return np.clip(out, 0, 255)


AROUND = {  # generous outlines in picture pixels
    "warrior_m": [(272, 18), (308, 18), (326, 250), (334, 440), (388, 408), (392, 326), (482, 326), (498, 404), (552, 424), (556, 736), (268, 736)],
    "warrior_f": [(944, 380), (1000, 384), (1014, 452), (1066, 476), (1082, 640), (1106, 736), (738, 736), (738, 694), (862, 596), (906, 560), (912, 462)],
}
frame_big = cv2.dilate(cv2.resize(frame, (W, H)), np.ones((25, 25)))
outside = np.ones((H, W), np.float32)
masks = {}
for name, line in AROUND.items():
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(line) * K).astype(np.int32)], 255)
    masks[name] = m
    outside[cv2.dilate(m, np.ones((9, 9))) > 0] = 0
outside[frame_big > 0] = 0
# the light of the render follows the picture around each hidden part
plate = grade(plate)
light = cv2.GaussianBlur((big - plate).astype(np.float32) * outside[..., None], (0, 0), 34) / (cv2.GaussianBlur(outside, (0, 0), 34)[..., None] + 1e-3)
plate = np.clip(plate + light, 0, 255)
picked, square = {}, big.copy()
for name, line in AROUND.items():
    m = masks[name]
    seam = cv2.GaussianBlur(m, (0, 0), 9)[..., None] / 255.0
    square = square * (1 - seam) + plate * seam
    picked[name] = save(big, cv2.dilate(cv2.resize(m, (pic.shape[1], pic.shape[0])), np.ones((17, 17))), name)
# the panel is a separate piece there, so the temple behind it has to be whole
seam = cv2.GaussianBlur(frame_big, (0, 0), 7)[..., None] / 255.0
square = square * (1 - seam) + plate * seam
# the tip of the glaive stood against sky and blossoms: grow those over it
tip = np.zeros((H, W), np.uint8)
cv2.fillPoly(tip, [np.round(np.array([(270, 14), (308, 14), (318, 200), (322, 330), (268, 330)]) * K).astype(np.int32)], 255)
shift = round(78 * K)  # the same tree a little further left
moved = np.uint8(np.clip(np.roll(big, shift, axis=1), 0, 255))
grown = moved.astype(float)
row = np.clip((H * .40 - np.arange(H)) / 60, 0, 1)[:, None, None]
seam = cv2.GaussianBlur(tip, (0, 0), 5)[..., None] / 255.0 * row
square = square * (1 - seam) + grown * seam
cv2.imwrite(str(OUT / "square.jpg"), square, [cv2.IMWRITE_JPEG_QUALITY, 95])
blades = json.loads((SRC / "heroes.json").read_text())
heroes = {}
for name in blades:
    if name in picked:
        heroes[name] = {"at": picked[name], "blades": [[round(v * K) for v in ((299, 560, 290, 45) if name == "warrior_m" else (893, 622, 765, 712))]]}
        continue
    im = cv2.imread(str(SRC / f"{name}.png"), cv2.IMREAD_UNCHANGED)
    a = im[..., 3]
    ys, xs = np.where(a > 60)
    b = [int(max(0, xs.min() - 30)), int(max(0, ys.min() - 20)), int(min(im.shape[1], xs.max() + 60)), im.shape[0]]
    rgb = grade(im[..., :3], .55)
    cv2.imwrite(str(OUT / f"{name}.png"), np.dstack([rgb, a])[b[1]:b[3], b[0]:b[2]])
    heroes[name] = {"at": [b[0], b[1], b[2] - b[0], b[3] - b[1]], "blades": blades[name]}
(OUT / "layout.json").write_text(json.dumps({"size": [W, H], "parts": parts, "heroes": heroes}, indent=1) + "\n", encoding="utf8", newline="\n")
print(W, H, parts)
