"""The Bellwarden's cape, the gift of a won match: our own drawing, laid on the cape from behind (Python with numpy and Pillow).
	python tools/win/cape.py        -> assets/win/cape.png   red = gold thread, green = a darker weave, blue = the height of the stitches
	                                   assets/ui/items/look_bellwarden.png, its picture on the gift card"""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
from math import sin, cos, pi
W, H, S = 1024, 1536, 2
os.makedirs("assets/win", exist_ok=True)
im = Image.new("L", (W*S, H*S), 0); d = ImageDraw.Draw(im)
def line(p, w, c=255): d.line([(x*S, y*S) for x, y in p], fill=c, width=int(w*S), joint="curve")
def dot(x, y, r, c=255): d.ellipse(((x-r)*S, (y-r)*S, (x+r)*S, (y+r)*S), fill=c)
def both(p, w, c=255): line(p, w, c), line([(W-x, y) for x, y in p], w, c)
# border: two cords with a key of waves between them
for o, w in ((26, 12), (92, 6)): line([(o, 0), (o, H-o), (W-o, H-o), (W-o, 0)], w)
def scroll(x, y, r, t, turn):
    return [(x+cos(t+turn*a)*r*(1-a/9), y+sin(t+turn*a)*r*(1-a/9)) for a in np.linspace(0, 7.4, 60)]
for i in range(22): both(scroll(59, 40+i*64, 22, pi/2, 1), 5)
for i in range(7): both(scroll(120+i*62, H-59, 22, 0, 1), 5)
# rising clouds along the hem
for k, (x, y, r) in enumerate([(512, 1330, 78), (390, 1360, 60), (634, 1360, 60), (270, 1335, 66), (754, 1335, 66), (165, 1375, 44), (859, 1375, 44)]):
    line(scroll(x, y, r, pi, 1 if x <= 512 else -1), 9); line([(x+cos(a)*r*1.28, y+sin(a)*r*1.28) for a in np.linspace(pi*1.02, pi*1.98, 40)], 7)
# the bell, cracked as it lies in Bellfall
cx, top, bot = 512, 560, 960
def half(t): return 78+70*t**.7+92*max(0, t-.72)**1.25*3.2
L = [(cx-half(t), top+(bot-top)*t) for t in np.linspace(0, 1, 50)]; R = [(2*cx-x, y) for x, y in L]
dome = [(cx+cos(a)*78, top+sin(a)*58) for a in np.linspace(pi, 2*pi, 30)]
line(L[::-1]+dome+R, 14); line([L[-1], R[-1]], 20)
for t in (.10, .17, .62, .80): line([(cx-half(t), top+(bot-top)*t), (cx+half(t), top+(bot-top)*t)], 7)
line([(cx+cos(a)*30, top-72+sin(a)*30) for a in np.linspace(0, 2*pi, 40)], 12); dot(cx, bot+34, 26)
for x in (-96, -32, 32, 96):
    for y in (.27, .38, .49): dot(cx+x, top+(bot-top)*y, 11)
line([(cx+60, bot), (cx+34, bot-64), (cx+62, bot-118), (cx+30, bot-176), (cx+48, bot-214)], 12)
# rings of its sound
for r in (300, 352, 404):
    for a0 in (-.62, pi-.62): line([(cx+cos(a)*r, 770+sin(a)*r) for a in np.linspace(a0, a0+1.24, 50)], 10 if r == 300 else 7)
# a collar of leaves
for i in range(9):
    a = pi*(.1+.8*i/8); x, y = cx+cos(a)*330, 120+sin(a)*190
    line([(x, y), (x+cos(a)*58, y+sin(a)*58)], 14); dot(x+cos(a)*66, y+sin(a)*66, 10)
line([(cx+cos(a)*310, 120+sin(a)*172) for a in np.linspace(pi*.04, pi*.96, 60)], 10)
g = np.asarray(im.resize((W, H), Image.LANCZOS), float)/255
yy, xx = np.mgrid[:H, :W]
g *= .86+.14*np.sin((xx+yy)*.9)                          # thread
weave = np.clip(.5+.5*np.sin(xx/W*2*pi*9)*np.sin(yy/H*2*pi*13), 0, 1)**3
hgt = np.asarray(Image.fromarray((np.clip(g, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), float)/255
Image.fromarray((np.stack([np.clip(g, 0, 1), weave, hgt], 2)*255).astype(np.uint8)).save("assets/win/cape.png")
# the card's picture: the cape hanging, seen from behind
s = np.linspace(-1, 1, 360)[None]; v = np.linspace(0, 1, 420)[:, None]; w = .50+.34*v
u = s/w*.5+.5; ok = (np.abs(s) < w)
fold = np.cos((u-.5)*26*(.5+.5*v))*(.25+.5*v)
px, py = np.clip((u*W).astype(int), 0, W-1), np.broadcast_to(np.clip((v*H).astype(int), 0, H-1), u.shape)
k = g[py, px][..., None]; lit = (.62+.34*fold)[..., None]
c = (np.array([.085, .11, .25])*(1+.35*weave[py, px][..., None])*(1-k)+np.array([.98, .70, .26])*k)*lit*1.5
hem = v < 1-.03*(1+np.cos(u*40))*.5
a = Image.fromarray((np.dstack([np.clip(c, 0, 1), ok & hem])*255).astype(np.uint8))
a.resize((192, 224), Image.LANCZOS).save("assets/ui/items/look_bellwarden.png"); a.save("../../blows/t.png")
Image.open("assets/win/cape.png").split()[0].resize((280, 420)).save("../../blows/t1.png")
