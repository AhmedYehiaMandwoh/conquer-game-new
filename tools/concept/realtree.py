"""Trees and bushes that hold up from close by: a trunk, limbs, branches and twigs, and folded leaves that grow from
the twigs. Takes the place of the kit's own under the same names. exec after kit.init()."""
from mathutils import Matrix  # noqa: E402

UPW = V((0, 0, 1))
M["leaf_r"] = kit.leafy("leaf_r", ["34591f", "5c8a32", "a3bb58"])
M["leaf_r2"] = kit.leafy("leaf_r2", ["40641f", "6f9434", "b4c062"])
M["blossom_r"] = kit.leafy("blossom_r", ["dd8fae", "f3bccd", "fff0f3"])
M["twig"] = material("twig", "4a382c", 0, .9, .5, 60, .3)
for q in ("leaf_r", "leaf_r2", "blossom_r"):
    for n_ in M[q].node_tree.nodes:
        if n_.type == "BSDF_PRINCIPLED":
            n_.inputs["Roughness"].default_value = .42
        if n_.type == "MIX_SHADER":
            n_.inputs[0].default_value = .42


def limb(store, pts, r0, r1, seg):
    """One tapering branch added to a shared mesh."""
    vs, fs = store
    base, n = len(vs), len(pts)
    side = (pts[1] - pts[0]).orthogonal().normalized()
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized()
        o, rad = d.cross(side), r0 + (r1 - r0) * i / (n - 1)
        vs += [tuple(p + (side * math.cos(a / seg * math.tau) + o * math.sin(a / seg * math.tau)) * rad) for a in range(seg)]
    fs += [(base + i * seg + a, base + i * seg + (a + 1) % seg, base + (i + 1) * seg + (a + 1) % seg, base + (i + 1) * seg + a) for i in range(n - 1) for a in range(seg)]


def wander(r, p, d, L, n, bendy, lift=0.0):
    pts = [p]
    for _ in range(n):
        d = (d + V((r.gauss(0, bendy), r.gauss(0, bendy), r.gauss(0, bendy) + lift))).normalized()
        pts.append(pts[-1] + d * L / n)
    return pts


def leaf(store, r, p, d, size, slim=.24):
    vs, fs = store
    nrm = (UPW + V((r.gauss(0, .5), r.gauss(0, .5), 0))).normalized()
    s = d.cross(nrm).normalized()
    nrm = s.cross(d).normalized()
    w, i = size * slim, len(vs)
    f = lambda t, k, z: tuple(p + d * size * t + s * w * k + nrm * size * z)
    vs += [f(0, 0, 0), f(.32, 1, .07), f(.7, .72, .05), f(1, 0, -.1), f(.7, -.72, .05), f(.32, -1, .07)]
    fs += [(i, i + 1, i + 2, i + 3), (i, i + 3, i + 4, i + 5)]


def bloom(store, r, p, size):
    vs, fs = store
    n = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.3, 1))).normalized()
    a = n.orthogonal().normalized()
    b_ = n.cross(a)
    t0 = r.uniform(0, 6)
    for k in range(5):
        t, i = t0 + k / 5 * math.tau, len(vs)
        g = lambda ang, rad, z: tuple(p + (a * math.cos(ang) + b_ * math.sin(ang)) * rad * size + n * z * size)
        vs += [g(t, .08, 0), g(t - .5, .7, .22), g(t, 1, .3), g(t + .5, .7, .22)]
        fs.append((i, i + 1, i + 2, i + 3))


def spray(leaves, blooms, wood, r, p, d, L, many, size):
    """A twig with side shoots, each carrying leaves on both sides."""
    pts = wander(r, p, d, L, 4, .12, -.01)
    limb(wood, pts, .011, .004, 4)
    for q in range(1, 5):
        for sgn in (-1, 1):
            e = (pts[q] - pts[q - 1]).normalized()
            s = e.cross(UPW).normalized() if abs(e.z) < .95 else V((1, 0, 0))
            sd = (e * .7 + s * sgn * .8 + V((0, 0, r.gauss(0, .3)))).normalized()
            sh = wander(r, pts[q], sd, L * r.uniform(.4, .62), 3, .14, -.05)
            limb(wood, sh, .006, .002, 3)
            for k in range(many):
                t = (k + r.random()) / many * 2.999
                j = int(t)
                c = sh[j].lerp(sh[j + 1], t - j)
                f = (sh[j + 1] - sh[j]).normalized()
                o = f.cross(UPW)
                o = o.normalized() if o.length > .05 else V((1, 0, 0))
                ld = (f * .55 + o * (1 if k % 2 else -1) * .8 + V((r.gauss(0, .25), r.gauss(0, .25), r.gauss(-.28, .25)))).normalized()
                if blooms is not None and r.random() < .82:
                    bloom(blooms, r, c + ld * r.uniform(.01, .07), r.uniform(.036, .055))
                else:
                    leaf(leaves, r, c, ld, size * r.uniform(.7, 1.15))


def realtree(kind, seed, height):
    r = random.Random(seed)
    wood, thin, leaves, blooms = ([], []), ([], []), ([], []), (([], []) if kind == "blossom" else None)
    k = height / 6.4
    trunk = wander(r, V((0, 0, -.1)), V((r.uniform(-.1, .1), r.uniform(-.1, .1), 1)), height * .66, 12, .07, .05)
    limb(wood, trunk, .2 * k, .055 * k, 14)
    for i in range(6):                                                     # roots
        a = i / 6 * math.tau + r.uniform(-.3, .3)
        o = V((math.cos(a), math.sin(a), 0))
        limb(wood, [V((0, 0, .5 * k)) + o * .08, o * .2 * k + V((0, 0, .2)), o * .42 * k + V((0, 0, .04)), o * r.uniform(.65, .95) * k + V((0, 0, -.08))], .11 * k, .03, 8)
    N_ = 14
    for i in range(N_):
        t = .46 + .54 * i / (N_ - 1)
        j = min(int(t * 12), 11)
        p = trunk[j].lerp(trunk[j + 1], t * 12 - j)
        a = i * 2.4 + r.uniform(-.35, .35)
        u_ = (t - .46) / .54
        rise = .5 + 1.5 * u_ ** 1.6
        d = V((math.cos(a), math.sin(a), rise)).normalized()
        L = height * r.uniform(.33, .41) * (.86 + .55 * u_ - .95 * u_ * u_)
        main = wander(r, p, d, L, 7, .13, .035)
        limb(wood, main, (.085 - .035 * t) * k, .018, 8)
        for b_ in range(8):
            u = .28 + .72 * b_ / 7
            j = min(int(u * 7), 6)
            q = main[j].lerp(main[j + 1], u * 7 - j)
            f = (main[j + 1] - main[j]).normalized()
            s = f.cross(UPW).normalized()
            bd = (f * .65 + s * (1 if b_ % 2 else -1) * r.uniform(.5, .95) + V((0, 0, r.gauss(.12, .35)))).normalized() if b_ < 7 else f
            bl = L * r.uniform(.3, .42) * (1.1 - .45 * u)
            br_ = wander(r, q, bd, bl, 4, .16, .02)
            limb(wood, br_, .024 * k, .009, 5)
            for w in range(4):
                z = .35 + .65 * w / 3
                j = min(int(z * 4), 3)
                g = br_[j].lerp(br_[j + 1], z * 4 - j)
                f2 = (br_[j + 1] - br_[j]).normalized()
                sd = (f2 * .8 + V((r.gauss(0, .55), r.gauss(0, .55), r.gauss(.1, .45)))).normalized()
                spray(leaves, blooms, thin, r, g, sd, r.uniform(.42, .68) * k ** .5, 14 if blooms is None else 10, .112)
    mesh("trunk", *wood, M["bark"])
    mesh("twigs", *thin, M["twig"])
    mesh("leaves", *leaves, M["leaf_r2" if seed % 2 == 0 else "leaf_r"])
    if blooms:
        mesh("blooms", *blooms, M["blossom_r"])


def realbush(kind, seed):
    r = random.Random(seed)
    thin, leaves = ([], []), ([], [])
    for i in range(46):
        a, z = i * 2.4, r.uniform(.15, 1.5)
        d = V((math.cos(a), math.sin(a), z)).normalized()
        st = wander(r, V((math.cos(a) * .06, math.sin(a) * .06, 0)), d, r.uniform(.2, .36), 3, .12, .04)
        limb(thin, st, .012, .006, 4)
        spray(leaves, None, thin, r, st[-1], (st[-1] - st[-2]).normalized(), r.uniform(.2, .32), 9, .085)
    mesh("twigs", *thin, M["twig"])
    mesh("leaves", *leaves, M["leaf_r"])
    if kind == "flowers":
        for _ in range(15):
            a, z = r.uniform(0, math.tau), r.uniform(.3, .95)
            q = math.sqrt(1 - z * z) * .52
            kit.flower(math.cos(a) * q, math.sin(a) * q, z * .55 + .06, .1)


kit.OBJECTS.update(tree_green=lambda: realtree("leaf", 5, 6.4), tree_green2=lambda: realtree("leaf", 12, 7.0),
                   tree_blossom=lambda: realtree("blossom", 8, 6.0), tree_blossom2=lambda: realtree("blossom", 21, 6.8),
                   bush=lambda: realbush("plain", 2), bush_flowers=lambda: realbush("flowers", 3))
