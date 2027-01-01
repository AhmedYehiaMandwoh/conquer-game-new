"""Each piece of the hero cut out of Ahmed's own pictures, so the converter spends all its detail on one piece.
ref/own/front.jpg armoured, base.jpg in plain cloth, back.jpg from behind, all in the same pose and frame.
Writes ref/pc_NAME.png (what the converter sees), pm_NAME.png (its outline) and pieces.json (where it sits)."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
R = "C:/Work/GAME/prototype3d/ref/"
PIC = {k: Image.open(R + f"own/{k}.jpg").convert("RGB") for k in ("front", "base", "back")}


def figure(im):
    """Him without the grey paper and his shadow on the floor."""
    a = np.asarray(im).astype(float)
    chroma, lum = a.max(2) - a.min(2), a.mean(2)
    yy = np.mgrid[:a.shape[0], :a.shape[1]][0]
    free = (chroma < 14) & ((lum > 190) | ((yy > 925) & (lum > 108)))
    lab, _ = nd.label(free)
    big = [i + 1 for i, n in enumerate(nd.sum(free, lab, range(1, lab.max() + 1))) if n > 260]
    return nd.binary_opening(~np.isin(lab, big)), a


P = {  # his right side is made, his left is its mirror
    "shoulder": ("front", [(316, 262), (346, 284), (346, 340), (336, 368), (322, 378), (323, 464), (298, 464), (297, 436), (276, 460), (204, 442), (212, 400), (244, 376), (226, 350), (250, 322), (258, 290), (300, 282)]),
    "chest": ("front", [(378, 276), (400, 302), (427, 330), (454, 302), (476, 276), (488, 300), (512, 306), (514, 340), (524, 380), (522, 450), (512, 474), (470, 482), (427, 470), (384, 482), (342, 474), (332, 450), (330, 380), (340, 340), (342, 306), (366, 300)]),
    "belt": ("front", [(334, 468), (392, 484), (427, 462), (462, 484), (522, 468), (518, 512), (530, 556), (556, 612), (508, 618), (506, 642), (488, 642), (480, 602), (474, 682), (450, 682), (447, 592), (407, 592), (404, 682), (380, 682), (374, 602), (366, 642), (342, 642), (344, 618), (298, 612), (324, 556), (336, 512)]),
    "tasset": ("front", [(312, 606), (378, 606), (384, 640), (366, 700), (344, 826), (252, 812), (262, 760), (284, 660)]),
    "apron": ("front", [(386, 586), (468, 586), (482, 700), (484, 868), (430, 884), (368, 868), (372, 700)]),
    "bracer": ("front", [(226, 460), (256, 476), (292, 498), (268, 530), (248, 574), (244, 592), (216, 598), (200, 628), (182, 620), (194, 580), (212, 500)]),
    "boot": ("front", [(280, 840), (356, 842), (368, 880), (352, 960), (338, 1040), (340, 1086), (300, 1106), (238, 1104), (242, 1072), (284, 1030), (280, 930)]),
    "crown": ("front", [(366, 140), (384, 116), (400, 122), (414, 112), (427, 108), (440, 112), (455, 122), (472, 116), (490, 140), (490, 166), (462, 170), (392, 170), (366, 166)]),
    "arm": ("front", [(226, 460), (256, 476), (296, 500), (268, 530), (248, 574), (246, 660), (210, 692), (180, 640), (194, 580), (212, 500)]),      # the bracer with its hand in it
    "crowned": ("front", [(366, 140), (384, 116), (400, 122), (414, 112), (427, 108), (440, 112), (455, 122), (472, 116), (490, 140), (490, 260), (466, 300), (427, 318), (388, 300), (364, 260)]),      # the crown on his head
    "head": ("base", [(360, 140), (496, 140), (496, 250), (474, 292), (452, 330), (426, 360), (402, 330), (382, 292), (360, 250)]),
    "body": ("base", None)}
TAIL = [(414, 702), (440, 702), (444, 740), (428, 900), (470, 950), (504, 960), (500, 1000), (460, 1000), (384, 920), (380, 850)]
if __name__ == "__main__":
    fig = {k: figure(v) for k, v in PIC.items()}
    where = {}
    for n, (pic, poly) in P.items():
        im, (body, a) = PIC[pic], fig[pic]
        m = Image.new("L", im.size, 0 if poly else 255)
        ImageDraw.Draw(m).polygon(poly or TAIL, fill=255 if poly else 0)
        k = body & (np.asarray(m) > 0)
        if n in ("shoulder", "belt", "tasset", "boot", "bracer"):        # the cape behind is not part of it
            t = .34 if n in ("belt", "tasset") else .50
            red = (a[..., 0] > 26) & (a[..., 1] < a[..., 0] * t) & (a[..., 2] < a[..., 0] * (t + .08))
            k &= ~nd.binary_opening(red, iterations=2)
        l, c = nd.label(nd.binary_opening(k, iterations=1))
        k = nd.binary_fill_holes(l == 1 + np.argmax(nd.sum(k, l, range(1, c + 1)))) & (body | (n != "body"))
        Image.fromarray((k * 255).astype("uint8")).save(R + f"pm_{n}.png")
        ys, xs = np.where(k)
        b = [int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]
        s = max(b[2] - b[0], b[3] - b[1]) * (1.1 if n == "body" else 1.16)
        o = [(b[0] + b[2]) / 2 - s / 2, (b[1] + b[3]) / 2 - s / 2]
        box = (o[0], o[1], o[0] + s, o[1] + s)
        cut = im.transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC).filter(ImageFilter.UnsharpMask(4, 50, 2))
        mk = Image.fromarray((k * 255).astype("uint8")).transform((1024, 1024), Image.EXTENT, box, Image.BICUBIC).filter(ImageFilter.GaussianBlur(820 / s)).point(lambda v: max(0, min(255, int((v - 110) * 4))))
        f = Image.new("RGB", (1024, 1024), "white")
        f.paste(cut, (0, 0), mk)
        f.save(R + f"pc_{n}.png")
        where[n] = b
    json.dump(where, open(R + "pieces.json", "w"))
    c = Image.new("RGB", (6 * 380, 760))
    for i, n in enumerate(P):
        c.paste(Image.open(R + f"pc_{n}.png").resize((376, 376)), (i % 6 * 380, i // 6 * 380))
    c.save(R + "../shots/pieces.png")
    print({k: v.size for k, v in PIC.items()}, where)
