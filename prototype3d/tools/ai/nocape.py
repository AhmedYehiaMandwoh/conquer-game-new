"""The whole figure without cape, tail, plumes: what the pieces are put on. Writes ref/pc_body.png and its box."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
src = open("C:/Work/GAME/prototype3d/tools/ai/pieces.py").read().split("P = {")[0]
exec(src)
m = Image.new("L", im.size, 0)
d = ImageDraw.Draw(m)
for s in (1, -1):
    X = lambda x: x if s > 0 else 1142 - x
    d.polygon([(X(x), y) for x, y in [(447, 560), (452, 600), (452, 700), (410, 790), (392, 860), (380, 1000), (350, 1070), (385, 1090), (376, 1130), (500, 1168), (500, 1300), (270, 1300), (330, 900), (350, 820), (388, 670), (412, 650), (430, 600)]], fill=255)
d.polygon([(486, 1140), (656, 1140), (650, 1300), (490, 1300)], fill=255)
for s in (1, -1):
    X = lambda x: x if s > 0 else 1142 - x
    d.polygon([(X(x), y) for x, y in [(377, 1136), (492, 1160), (482, 1240), (462, 1300), (444, 1345), (372, 1345), (384, 1250)]], fill=0)      # the greaves stay
    d.polygon([(X(x), y) for x, y in [(497, 1000), (571, 1000), (571, 1172), (545, 1168), (497, 1146)]], fill=0)                                 # and the apron
zone = np.asarray(m) > 0
warm = (a[..., 0] > a[..., 1] * 1.55) & (a[..., 0] > 26)
k = body & ~(zone & nd.binary_closing(warm, iterations=2))
t = Image.new("L", im.size, 0)
ImageDraw.Draw(t).polygon([(514, 1152), (545, 1168), (572, 1174), (605, 1166), (642, 1146), (642, 1180), (648, 1250), (680, 1270), (680, 1330), (590, 1330), (540, 1280)], fill=255)
k &= ~(np.asarray(t) > 0)
k[:232, :526] = 0; k[:232, 617:] = 0; k[:166] = 0
l, c = nd.label(nd.binary_opening(k, iterations=3))
k = nd.binary_dilation(l == 1 + np.argmax(nd.sum(k, l, range(1, c + 1))), iterations=2) & k
ys, xs = np.where(k)
b = [int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]
s = max(b[2] - b[0], b[3] - b[1]) * 1.1
o = [(b[0] + b[2]) / 2 - s / 2, (b[1] + b[3]) / 2 - s / 2]
box = (o[0], o[1], o[0] + s, o[1] + s)
f = Image.new("RGB", (1024, 1024), "white")
f.paste(im.transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC), (0, 0), Image.fromarray((k * 255).astype("uint8")).transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC))
f.save(R + "pc_body.png")
w = json.load(open(R + "pieces.json")); w["body"] = b; json.dump(w, open(R + "pieces.json", "w")); print(b)
