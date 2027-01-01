"""What lies on the ground of Bellfall, out of the approved drawing: weapons, armour, flasks, a pouch, and for later steps the
beaten fighter's coffer and the supply drop. Our own shapes; war_map2.py is not changed.
	source tools/turn.sh; bash tools/run_bl.sh loot export_loot.py 100 1 none      (half a minute)"""
L_SRC = open("/work/prototype3d/tools/war_map2.py", encoding="utf8").read()
L_X = open("/work/prototype3d/tools/export_war.py", encoding="utf8").read()
X_OUT = "/work/prototype3d/assets/war/loot/"
import os  # noqa: E402
os.makedirs(X_OUT, exist_ok=True)


def l_cut(s, a, b):
    i = s.index(a)
    return s[i:s.index(b, i)]


exec(compile(L_SRC[:L_SRC.index("# the land itself")], "war_map2:head", "exec"))
exec(l_cut(L_SRC, "# ------------------------------------------------------------------ building kit", "class Ruin(Clean)"))
exec(l_cut(L_SRC, "def chunk(k, p, e, rnd, m):", "exec(part(war_src, \"def house("))
exec(l_cut(L_X, "X_USED = set()", "\n# ----"))
plain("potion", "b3201c", .12)
exec(l_cut(L_SRC, "# ------------------------------------------------------------------ loot, at its true size", "# one house, gone through by the war"))
def loft(k, rings, m, n=20, cap=True):
    """A skin over rings: each (centre, across, up, half width, half height, squareness)."""
    v = []
    for c, u, w, a_, b_, q_ in rings:
        for i in range(n):
            t = math.tau * i / n
            e = 2 / q_
            x, y = math.copysign(abs(math.cos(t)) ** e, math.cos(t)), math.copysign(abs(math.sin(t)) ** e, math.sin(t))
            v.append(tuple(V(c) + V(u) * a_ * x + V(w) * b_ * y))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    if cap:
        f += [tuple(range(n))[::-1], tuple(range(len(v) - n, len(v)))]
    k.add(v, f, m)


def leaf(k, c, along, out, lo, wd, th, m, tip=.35):
    """One small plate of lamellar armour: a slab with a pointed lower end."""
    along, out = V(along).normalized(), V(out).normalized()
    side = along.cross(out)
    edge = [(-.5, -.5), (.5 - tip * .5, -.5), (.5, 0), (.5 - tip * .5, .5), (-.5, .5)]
    v = [tuple(V(c) + along * (x * lo) + side * (y * wd) + out * o) for o in (0, th) for x, y in edge] + [tuple(V(c) + along * (-.05 * lo) + out * (th * 2.1))]
    k.add(v, [(0, 1, 2, 3, 4)[::-1]] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 1) % 5, 10) for i in range(5)], m)


# a coat of plates lying on its back: x from the neck (-) to the hem (+), the breast upward
lt = Kit()


def body(x, a, grow=0.0):
    """A point of the trunk at its length x and its angle a (0 right, 90 deg the breastbone), and the way out of it."""
    u = (x + .30) / .60
    wd = .205 + .035 * math.cos(u * 5.2) + .03 * max(0, u - .6)
    hi = .115 + .030 * math.sin(math.pi * min(1, u * 1.5)) - .02 * max(0, u - .6)
    n_ = V((0, math.cos(a) / wd, math.sin(a) / hi)).normalized()
    return V((x, wd * math.cos(a), hi * math.sin(a) + .035)) + n_ * grow, n_


loft(lt, [((x, 0, .035), (0, 1, 0), (0, 0, 1), body(x, 0)[0].y * .97, (body(x, math.pi / 2)[0].z - .035) * .95 if x > -.3 else .07, 2) for x in (-.24, -.18, -.08, .04, .16, .28, .33)], "leather", 28)
for j in range(8):                                           # rows of plates, each over the next
    x = -.17 + j * .062
    for i in range(15):
        a = math.radians(4 + 172 * (i + .5 * (j % 2)) / 15)
        if a < math.radians(177):
            p, n_ = body(x, a, .006)
            leaf(lt, p, (1, 0, -.12), n_, .082, .048, .006, "steel")
for x, r_ in ((-.205, .016), (.20, .014)):                     # the collar's edge and the belt
    ring = [body(x, math.radians(q), .012)[0] for q in range(-6, 187, 12)]
    for p, q in zip(ring, ring[1:]):
        lt.rod(p, q, r_, "gold" if x < 0 else "leather", 8)
p, n_ = body(.20, math.pi / 2, .02)
lt.rod(p, p + n_ * .016, .046, "gold", 16), lt.rod(p + n_ * .014, p + n_ * .024, .026, "red", 12)
p, n_ = body(-.06, math.pi / 2, .012)
lt.rod(p, p + n_ * .012, .040, "gold", 18)
for e in (-1, 1):                                            # the shoulders: four bands each, and straps to the breast
    for j in range(4):
        c, r_ = V((-.20 + j * .045, e * (.225 + .022 * j), .085 - .020 * j)), .085 + .006 * j
        v = [tuple(c + V((dx, e * r_ * math.cos(a) * .75, r_ * math.sin(a))) + V((0, 0, h))) for dx, h in ((0, .010), (.062, 0)) for a in [math.radians(-25 + 150 * i / 10) for i in range(11)]]
        lt.add(v, [(i, i + 1, i + 12, i + 11) for i in range(10)], "steel")
        for i in range(10):
            lt.rod(V(v[11 + i]), V(v[12 + i]), .0055, "gold", 5)
    lt.rod(body(-.2, math.radians(90 - e * 42), .012)[0], body(-.1, math.radians(90 - e * 30), .014)[0], .010, "leather", 6)
for i in range(6):                                           # the skirt's hanging flaps
    a = math.radians(18 + 144 * i / 5)
    p, n_ = body(.27, a, .008)
    for j in range(3):
        leaf(lt, p + V((.055 * j, (p.y) * .07 * j, -.018 * j)), (1, p.y * .8, -.25), n_, .07, .078, .006, "steel" if j < 2 else "gold", .2)
PLATE = lt.done("plate")

# the helmet: a ribbed bowl, a brow plate, a guard of plates for the neck, flaps at the cheeks
lt = Kit()
lt.turn([(.150, 0), (.153, .03), (.149, .08), (.128, .15), (.085, .205), (.035, .232), (0, .236)], (0, 0, 0), "steel", 32)
for i in range(8):
    a = math.tau * (i + .5) / 8
    pr = [(.153, .03), (.150, .08), (.129, .15), (.086, .206), (.034, .234)]
    for (r0, z0), (r1, z1) in zip(pr, pr[1:]):
        lt.rod((r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), .006, "gold", 6)
lt.turn([(.151, -.004), (.161, 0), (.163, .018), (.160, .034), (.151, .036)], (0, 0, 0), "gold", 32)
lt.turn([(.036, .228), (.030, .245), (.014, .255), (.018, .275), (.012, .295), (0, .315)], (0, 0, 0), "gold", 12)
v = [((.166 + .030 * (1 - abs(q) / 3) * h) * math.cos(q * .17), (.166 + .030 * (1 - abs(q) / 3) * h) * math.sin(q * .17), .02 + .085 * h * (1 - (q / 3.6) ** 2)) for h in (0, 1) for q in range(-3, 4)]
lt.add(v, [(i, i + 1, i + 8, i + 7) for i in range(6)], "gold")
lt.rod((.170, 0, .045), (.186, 0, .05), .020, "red", 12)
for j in range(4):
    for i in range(15):
        a = math.radians(62 + 236 * (i + .5 * (j % 2)) / 15)
        if a < math.radians(300):
            r_ = .158 + .014 * j
            leaf(lt, (r_ * math.cos(a), r_ * math.sin(a), -.018 - .034 * j), (math.cos(a) * .35, math.sin(a) * .35, -1), (math.cos(a), math.sin(a), .35), .052, .046, .005, "steel" if j < 3 else "gold")
HELM = lt.done("helmet")
lt = Kit()                                                   # its plume: many soft blades swept back
for i in range(26):
    q, e = i / 25, (-1) ** i
    a0 = V((.02 - .03 * q, e * .006, .30))
    pts_ = [a0 + V((-.20 * t * (.35 + q), e * (.010 + .035 * t * (1 - q)), .17 * math.sin(t * 2.5) * (1.15 - .75 * q) - .12 * t * t * q)) for t in (0, .25, .5, .75, 1)]
    for t, (p, r_) in enumerate(zip(pts_, pts_[1:])):
        w0, w1 = (.006, .016, .018, .012, .002)[t], (.006, .016, .018, .012, .002)[t + 1]
        lt.add([tuple(p + V((0, -w0, 0))), tuple(p + V((0, w0, w0 * .5))), tuple(r_ + V((0, w1, w1 * .5))), tuple(r_ + V((0, -w1, 0)))], [(0, 1, 2, 3)], "plume")
plain("plume", "b3241a", .8)
PLUME = lt.done("plume")

# boots: one stands, one has fallen over
lt = Kit()


def boot(M_):
    k = Kit()
    loft(k, [((0, -.02, z), (1, 0, 0), (0, 1, 0), a_, b_, 2.2) for z, a_, b_ in ((.06, .045, .062), (.10, .043, .058), (.16, .044, .052), (.24, .052, .058), (.30, .058, .064), (.335, .060, .066))], "leather", 20)
    loft(k, [((0, y, .020 + h / 2), (1, 0, 0), (0, 0, 1), a_, h / 2, 2.6) for y, a_, h in ((-.078, .030, .05), (-.065, .043, .09), (-.02, .047, .115), (.04, .047, .095), (.10, .050, .070), (.15, .044, .056), (.185, .026, .046), (.198, .008, .040))], "leather", 20)
    loft(k, [((0, y, .010), (1, 0, 0), (0, 0, 1), a_, .012, 4) for y, a_ in ((-.088, .028), (-.07, .046), (0, .046), (.06, .048), (.11, .054), (.16, .046), (.198, .024), (.208, .008))], "sole", 20)
    for z, r_ in ((.335, .009), (.09, .006), (.20, .005)):
        a_, b_ = {.335: (.061, .067), .09: (.046, .061), .20: (.049, .056)}[z]
        ring = [V((a_ * math.cos(t), -.02 + b_ * math.sin(t), z)) for t in [math.tau * i / 16 for i in range(17)]]
        for p, q in zip(ring, ring[1:]):
            k.rod(p, q, r_, "gold", 6)
    for j in range(4):                                       # plates down the shin
        leaf(k, (0, .034 + .006 * abs(j - 1.5), .295 - .05 * j), (0, 0, -1), (0, 1, .1), .066, .062, .006, "steel")
    k.box(-.02, .10, .088, .02, .135, .094, "gold")
    at_ = len(lt.v)
    for q, m_ in zip(k.f, k.m):
        lt.add([tuple(M_ @ V(k.v[i])) for i in q], [tuple(range(len(q)))], k.names[m_])


plain("sole", "241810", .9)
boot(Matrix.Translation((-.10, 0, 0)) @ Matrix.Rotation(.15, 4, "Z"))
boot(Matrix.Translation((.06, -.03, .062)) @ Matrix.Rotation(-.55, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"))
BOOTS = lt.done("boots")

# a quiver with a wide mouth, bound in brass, its arrows fletched in red
lt = Kit()
lt.turn([(0, 0), (.030, 0), (.036, .03), (.038, .30), (.046, .46), (.050, .50), (.043, .50), (.036, .44), (0, .42)], (0, 0, 0), "leather", 18)
for z in (.035, .17, .31, .478):
    lt.turn([(.037 + .010 * max(0, z - .25) / .23, z - .012), (.043 + .010 * max(0, z - .25) / .23, z), (.037 + .010 * max(0, z - .25) / .23, z + .012)], (0, 0, 0), "gold", 18)
for i in range(8):
    a, r_ = i * 2.4, .010 + .0032 * i
    p, q = V((r_ * math.cos(a), r_ * math.sin(a), .3)), V((r_ * 1.5 * math.cos(a), r_ * 1.5 * math.sin(a), .66 + .012 * (i % 3)))
    lt.rod(p, q, .0038, "wood", 5)
    for t in range(3):
        b_ = V((math.cos(t * 2.1 + a), math.sin(t * 2.1 + a), 0)) * .017
        lt.add([tuple(q - V((0, 0, .09))), tuple(q - V((0, 0, .08)) + b_), tuple(q - V((0, 0, .015)) + b_), tuple(q)], [(0, 1, 2, 3)], "cloth_r" if i % 3 else "cloth_w")
k_ = Kit()
for q, m_ in zip(lt.f, lt.m):                                # laid down
    k_.add([(lt.v[i][2], lt.v[i][1], lt.v[i][0] + .052) for i in q], [tuple(range(len(q)))], lt.names[m_])
QUIVER = k_.done("quiver")

# a sword: a long straight blade with a ridge, a winged guard, a bound grip, a ring and its red tassel
lt = Kit()
bl = [(0, .024, .0065), (.45, .021, .0055), (.68, .019, .005), (.76, .011, .003), (.80, .001, .001)]
v = [q for x, wd, th in bl for q in ((x, -wd, .03), (x, 0, .03 + th), (x, wd, .03), (x, 0, .03 - th))]
lt.add(v, [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(4) for i in range(4)], "steel")
loft(lt, [((x, 0, .03), (0, 1, 0), (0, 0, 1), a_, b_, 2.5) for x, a_, b_ in ((-.022, .020, .014), (-.010, .060, .016), (.006, .072, .014), (.016, .040, .012), (.03, .026, .010))], "gold", 16)
loft(lt, [((x, 0, .03), (0, 1, 0), (0, 0, 1), a_, a_ * .8, 2) for x, a_ in ((-.19, .013), (-.15, .016), (-.10, .015), (-.02, .014))], "red", 12)
for i in range(9):
    lt.turn([(.0158, -.003), (.0178, 0), (.0158, .003)], (0, 0, 0), "gold", 12)
    lt.v[-36:] = [(-.18 + i * .018, q[0], .03 + q[1] * .82) for q in [(w_[0], w_[1]) for w_ in lt.v[-36:]]]
loft(lt, [((x, 0, .03), (0, 1, 0), (0, 0, 1), a_, a_ * .8, 2) for x, a_ in ((-.225, .006), (-.215, .021), (-.20, .024), (-.19, .015))], "gold", 14)
for i in range(12):
    lt.rod((-.225, 0, .03), (-.30 - .05 * math.sin(i * 2.1) ** 2, .05 + .035 * math.cos(i * 1.7), .010 + .004 * (i % 3)), .0035, "cloth_r", 4)
SWORD = lt.done("sword")

# star iron: a small tied sack, slumped, with pieces of the ore before it
lt = Kit()
v, n_ = [], 28
prof_ = [(.05, 0), (.135, .006), (.158, .05), (.150, .10), (.112, .145), (.060, .172), (.038, .186), (.050, .205), (.078, .232), (.070, .238), (.03, .215)]
for r_, z in prof_:
    for i in range(n_):
        a = math.tau * i / n_
        fold = .10 * math.sin(a * 7 + z * 9) * min(1, z * 9) + .07 * mn.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, z * 9)))
        v.append(((r_ * (1 + fold)) * math.cos(a) + .10 * z * z * 6 * .4, r_ * (1 + fold) * math.sin(a), z * (1 + .08 * math.cos(a - 1))))
lt.add(v, [(j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i) for j in range(len(prof_) - 1) for i in range(n_)], "sack")
lt.turn([(.040, .176), (.050, .186), (.042, .196)], (.008, 0, 0), "cloth_r", 16)
for i in range(2):
    lt.rod((.045, 0, .186), (.12, .03 - .07 * i, .125), .005, "cloth_r", 5)
rnd_ = random.Random(5)
for x, y, e in ((.20, .02, .030), (.17, .11, .022), (.24, -.07, .020), (.13, -.17, .026)):
    chunk(lt, (x, y, e * .7), (e * 1.2, e, e * .8), rnd_, "ore")
plain("sack", "7d6a48", .95), plain("ore", "5f7fb8", .22, .8, .5)
POUCH = lt.done("pouch")
lt = Kit()                                                   # a drinking gourd
lt.turn([(0, 0), (.05, .006), (.068, .045), (.055, .09), (.028, .112), (.04, .14), (.036, .168), (.014, .186), (.012, .2), (0, .202)], (0, 0, 0), "gourd", 24), lt.turn([(.016, .195), (.018, .215), (0, .222)], (0, 0, 0), "cord", 10), lt.turn([(.029, .104), (.037, .112), (.029, .12)], (0, 0, 0), "cloth_r", 18)
plain("gourd", "b5762c", .35)
GOURD = lt.done("gourd")
# what is left of a beaten fighter: a coffer bound with his sash. The lid is apart, hinged at the back (y = .26, z = .36)
lt = Kit()
BW, BD, BH = .42, .26, .36
for e in (-1, 1):
    for j in range(3):                                       # three boards to a side, with a seam between
        z0, z1 = .035 + j * .109, .035 + j * .109 + .104
        lt.box(-BW, e * BD - .012, z0, BW, e * BD + .012, z1, "wood"), lt.box(e * BW - .012, -BD, z0, e * BW + .012, BD, z1, "wood")
lt.box(-BW, -BD, .03, BW, BD, .05, "dark")
for x in (-1, 1):
    for y in (-1, 1):                                        # iron at the corners, and feet
        px, py = x * BW, y * BD
        lt.box(px - x * .07, py + y * .010, .02, px + x * .018, py + y * .020, BH, "iron"), lt.box(px + x * .010, py - y * .07, .02, px + x * .020, py + y * .018, BH, "iron")
        lt.turn([(0, 0), (.026, 0), (.034, .016), (.026, .034), (0, .036)], (px - x * .03, py - y * .03, 0), "gold", 10)
        for z in (.07, .19, .31):
            lt.rod((px - x * .045, py + y * .018, z), (px - x * .045, py + y * .028, z), .008, "gold", 8)
for e in (-1, 1):
    lt.box(-BW - .016, e * BD - .016 * e, BH - .022, BW + .016, e * BD + .018 * e, BH, "iron")
lt.box(-.055, -BD - .026, .215, .055, -BD - .012, .335, "gold"), lt.rod((0, -BD - .024, .285), (0, -BD - .034, .285), .014, "iron", 10)
for x in (-.235, .235):                                      # the sash, twice round
    for a, b in (((x, -BD - .022, .02), (x, -BD - .022, BH - .02)), ((x, BD + .022, .02), (x, BD + .022, BH - .02))):
        lt.box(x - .045, a[1] - .004, a[2], x + .045, a[1] + .004, b[2], "cloth_y")
    lt.box(x - .045, -BD - .02, .010, x + .045, BD + .02, .018, "cloth_y")
for t in range(5):                                           # what lies in it: a folded cloak, a strap
    lt.box(-.36 + .03 * t, -.20 + .012 * t, .05 + .030 * t, .10 - .02 * t, .20 - .015 * t, .078 + .030 * t, "cloth_r" if t % 2 == 0 else "leather")
lt.turn([(0, 0), (.06, 0), (.075, .05), (.055, .12), (.03, .14), (.045, .17), (0, .165)], (.26, .05, .05), "sack", 14)
COFFER = lt.done("coffer")
lt = Kit()                                                   # the lid: staves over two arched ends; its hinge at the origin
n_ = 9
arch = [(-BD + BD * -math.cos(math.pi * i / n_) * 1.05, .145 * math.sin(math.pi * i / n_)) for i in range(n_ + 1)]
for i in range(n_):
    (y0, z0), (y1, z1) = arch[i], arch[i + 1]
    dy, dz = y1 - y0, z1 - z0
    l_ = math.hypot(dy, dz)
    ny, nz = -dz / l_ * .020, dy / l_ * .020
    g = .015
    q = [(y0 + dy * g, z0 + dz * g), (y1 - dy * g, z1 - dz * g), (y1 - dy * g + ny, z1 - dz * g + nz), (y0 + dy * g + ny, z0 + dz * g + nz)]
    lt.add([(x, *p) for x in (-BW - .01, BW + .01) for p in q], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "wood")
    for x, wd, m in ((-BW - .004, .022, "iron"), (BW + .004, .022, "iron"), (-.235, .045, "cloth_y"), (.235, .045, "cloth_y")):
        k0, k1 = (1.25, 1.75) if m == "iron" else (1.1, 1.4)
        q = [(y0 + ny * k0, z0 + nz * k0), (y1 + ny * k0, z1 + nz * k0), (y1 + ny * k1, z1 + nz * k1), (y0 + ny * k1, z0 + nz * k1)]
        lt.add([(x + e, *p) for e in (-wd, wd) for p in q], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
for x in (-BW, BW):
    lt.add([(x, y, z) for y, z in arch], [tuple(range(n_ + 1))], "dark")
for a, b in (((-BW - .015, -2 * BD - .018), (BW + .015, -2 * BD + .008)), ((-BW - .015, -.008), (BW + .015, .018))):
    lt.box(a[0], a[1], 0, b[0], b[1], .022, "iron")
lt.box(-.045, -2 * BD - .030, -.045, .045, -2 * BD - .016, .045, "gold")
for e in (-1, 1):                                            # the knot of the sash, over the lock
    lt.rod((e * .235, -2 * BD - .020, .035), (e * .02, -2 * BD - .052, .050), .020, "cloth_y", 8)
    v = [(e * (.02 + .10 * t), -2 * BD - .055 - .02 * math.sin(t * 3), .05 + s_ * .035 * math.sin(math.pi * min(1, t * 1.1 + .05)) + .02) for t in (0, .25, .5, .75, 1) for s_ in (-1, 1)]
    lt.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(4)], "cloth_y")
    v = [(e * (.012 + .05 * t) + q * .026, -2 * BD - .056 - .01 * math.sin(t * 5), .045 - .21 * t) for t in (0, .33, .66, 1) for q in (-1, 1)]
    lt.add(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(3)], "cloth_y")
lt.rod((-.026, -2 * BD - .058, .05), (.026, -2 * BD - .058, .05), .026, "cloth_y", 10)
LID = lt.done("coffer_lid")
# a supply drop: a lacquered chest (its lid apart, hinged at y = .5, z = .74), the paper lantern that bears it down, the same lantern spent
plain("lamp", "e2452a", .8, 0, 1.1), plain("flame", "ffb347", .6, 0, 7)
lt = Kit()
DW, DD, DH = .72, .5, .74
for e in (-1, 1):
    lt.box(-DW, e * DD - .02, .08, DW, e * DD + .02, DH, "red"), lt.box(e * DW - .02, -DD, .08, e * DW + .02, DD, DH, "red")
    for z in (.10, DH - .05):
        lt.box(-DW - .03, e * DD - .03, z, DW + .03, e * DD + .034 * e, z + .05, "gold"), lt.box(e * DW - .03, -DD - .03, z, e * DW + .034 * e, DD + .03, z + .05, "gold")
    for x in (-.36, 0, .36):                                 # a gold lozenge on every panel
        y = e * (DD + .024)
        lt.add([(x - .10, y, .42), (x, y, .30), (x + .10, y, .42), (x, y, .54), (x, y + e * .018, .42)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "gold")
    for x in (-.18, .18):
        lt.box(x - .018, e * DD - .01, .14, x + .018, e * DD + .030 * e, DH - .04, "gold")
    lt.turn([(.055, -.010), (.075, 0), (.055, .010)], (0, 0, 0), "gold", 14)     # ring handles at the ends
    lt.v[-42:] = [(e * (DW + .05) + q[2], q[0], .42 + q[1]) for q in lt.v[-42:]]
lt.box(-DW, -DD, .07, DW, DD, .10, "dark")
for x in (-1, 1):
    for y in (-1, 1):
        px, py = x * DW, y * DD
        lt.box(px - .06, py - .06, .0, px + .06, py + .06, DH, "gold"), lt.turn([(0, 0), (.06, 0), (.085, .035), (.06, .075), (0, .08)], (px, py, 0), "gold", 12)
        lt.turn([(.03, 0), (.05, .02), (.085, .07), (.092, .10), (.075, .10), (.05, .05), (0, .05)], (x * (DW + .13), y * (DD + .10), DH - .10), "gold", 16)    # censers: the smoke comes from these
        lt.rod((px, py, DH - .06), (x * (DW + .13), y * (DD + .10), DH - .07), .018, "gold", 6), lt.turn([(0, 0), (.06, .0), (.045, .025), (0, .035)], (x * (DW + .13), y * (DD + .10), DH - .045), "flame", 10)
for t in range(4):                                           # straw and a silk cloth within
    lt.box(-.62 + .02 * t, -.42 + .015 * t, .10 + .05 * t, .62 - .03 * t, .42 - .02 * t, .145 + .05 * t, "cloth_y" if t == 3 else "rope")
DROP = lt.done("drop")
lt = Kit()
lt.box(-DW - .05, -2 * DD - .05, 0, DW + .05, .05, .07, "dark"), lt.box(-DW + .04, -2 * DD + .05, .07, DW - .04, -.05, .15, "red"), lt.box(-DW + .16, -2 * DD + .17, .15, DW - .16, -.17, .20, "red")
for z, m_ in ((.07, .0), (.15, .11)):
    for a, b_ in (((-DW - .01 + m_, -2 * DD - .0 + m_), (DW + .01 - m_, -2 * DD + .03 + m_)), ((-DW - .01 + m_, -.03 - m_), (DW + .01 - m_, -m_)), ((-DW - .01 + m_, -2 * DD + m_), (-DW + .03 + m_, -m_)), ((DW - .03 - m_, -2 * DD + m_), (DW + .01 - m_, -m_))):
        lt.box(*a, z - .01, *b_, z + .022, "gold")
lt.turn([(.13, 0), (.14, .02), (.06, .05), (.05, .08), (.09, .12), (.07, .17), (0, .20)], (0, -DD, .20), "gold", 18)
lt.box(-.08, -2 * DD - .085, -.10, .08, -2 * DD - .045, .06, "gold"), lt.turn([(0, 0), (.03, 0), (.03, .02), (0, .025)], (0, 0, 0), "red", 10)
lt.v[-40:] = [(q[0], -2 * DD - .085 - q[2], -.02 + q[1]) for q in lt.v[-40:]]
DROP_LID = lt.done("drop_lid")
lt = Kit()                                                   # the lantern over it: paper on ribs, a fire in its mouth
pr = [(.62, 2.45), (.98, 2.75), (1.28, 3.2), (1.42, 3.7), (1.38, 4.2), (1.15, 4.65), (.78, 4.95), (.36, 5.08), (0, 5.10)]
N_ = 32
v = [((r_ * (1 + .035 * math.cos(16 * math.tau * i / N_))) * math.cos(math.tau * i / N_), (r_ * (1 + .035 * math.cos(16 * math.tau * i / N_))) * math.sin(math.tau * i / N_), z) for r_, z in pr for i in range(N_)]
lt.add(v, [(j * N_ + i, j * N_ + (i + 1) % N_, (j + 1) * N_ + (i + 1) % N_, (j + 1) * N_ + i) for j in range(len(pr) - 1) for i in range(N_)], "lamp")
for i in range(8):
    a = math.tau * i / 8
    for (r0, z0), (r1, z1) in zip(pr, pr[1:]):
        lt.rod((r0 * 1.04 * math.cos(a), r0 * 1.04 * math.sin(a), z0), (r1 * 1.04 * math.cos(a), r1 * 1.04 * math.sin(a), z1), .016, "gold", 5)
for r_, z in ((.64, 2.45), (1.47, 3.72), (.37, 5.09)):
    lt.turn([(r_ - .03, z - .03), (r_ + .02, z), (r_ - .03, z + .03)], (0, 0, 0), "gold", 32)
lt.turn([(0, 2.38), (.16, 2.40), (.22, 2.50), (.18, 2.50), (0, 2.46)], (0, 0, 0), "gold", 16), lt.turn([(.15, 2.48), (.13, 2.62), (.05, 2.82), (0, 2.90)], (0, 0, 0), "flame", 12)
for i in range(4):
    a = math.tau * (i + .5) / 4
    lt.rod((.16 * math.cos(a), .16 * math.sin(a), 2.44), (.62 * math.cos(a), .62 * math.sin(a), 2.45), .012, "gold", 5)
for x in (-1, 1):
    for y in (-1, 1):
        lt.rod((x * DW, y * DD, DH + .05), (x * .46, y * .42, 2.45), .016, "rope", 6)
for i in range(12):                                          # a fringe round its mouth
    a = math.tau * (i + .25) / 12
    lt.rod((.64 * math.cos(a), .64 * math.sin(a), 2.43), (.65 * math.cos(a), .65 * math.sin(a), 2.18), .014, "cloth_y", 5)
LANTERN = lt.done("drop_lantern")
lt = Kit()
exec(l_cut(L_SRC, "v, f = [], []\nfor i in range(49):\n    for j in range(13):", "DROP = dr.done").replace("dr.", "lt."))
for i in range(6):                                           # its ribs, broken through the paper
    a = i * 1.05
    c = V((1.75 + .9 * math.cos(a), .55 + .8 * math.sin(a), .30))
    lt.rod(c, c + V((.55 * math.cos(a + .8), .55 * math.sin(a + .8), .28 - .05 * i)), .014, "gold", 5)
SPENT = lt.done("drop_spent")
for l_n, l_d in (("helmet", HELM), ("plume", PLUME), ("sword", SWORD), ("bow", BOW), ("quiver", QUIVER), ("pole", POLE), ("flask", FLASK), ("gourd", GOURD), ("plate", PLATE), ("boots", BOOTS), ("pouch", POUCH), ("coffer", COFFER), ("coffer_lid", LID), ("drop", DROP), ("drop_lid", DROP_LID), ("drop_lantern", LANTERN), ("drop_spent", SPENT)):
    l_o = bpy.data.objects.new("loot", l_d)
    sc.collection.objects.link(l_o)
    bpy.context.view_layer.update()
    x_write(l_n, x_parts([l_o]))
    print("WHO", l_n, "size", [round(q, 2) for q in l_o.dimensions], flush=True)
    bpy.data.objects.remove(l_o)
json.dump({k: SPEC[k] for k in X_USED if k in SPEC}, open(X_OUT + "materials.json", "w"), indent=1)
print("WHO materials", {k: k in SPEC for k in sorted(X_USED)}, flush=True)
print("DONE", flush=True)
