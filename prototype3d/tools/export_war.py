"""Bellfall for the game: the land, the water, the bell, the crossings and what grows, out of the approved drawing.
	blender -b --python export_war.py -- 100 1 none      (by tools/run_bl.sh, MEM=6g)
Runs the drawing's own script piece by piece and writes what each piece made into assets/war/. war_map2.py is not changed.
Houses are written without their door leaves and window panes: those are apart, since they open and break.
Loot, drops and smoke are not written yet: they come in a later step."""
X_SRC = open("/work/prototype3d/tools/war_map2.py", encoding="utf8").read()
X_OUT = "/work/prototype3d/assets/war/"
import os  # noqa: E402
os.makedirs(X_OUT, exist_ok=True)
X_BAR = "# ------------------------------------------------------------------ "
X_CUTS = [("land", X_BAR + "building kit, and houses"), ("houses", X_BAR + "the bell"), ("bell", X_BAR + "small things"), ("small", 'exec(part(war_src, "def bridge("'), ("cross", "# the Ropewalk: one long roof"),
          ("yards", "# Headspring: the stair"), ("hill", "# what the war left about"), ("litter", X_BAR + "what grows"), ("grows", X_BAR + "people")]
X_GOT, x_at = {}, 0
X_PANES, X_BACK = {}, {}


def x_swap(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    return s.replace(a, b)


# the drawing's code, changed on the way in: rubble told apart (nobody stumbles on crumbs), panes kept aside
X_SRC = x_swap(X_SRC, '(2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)\n\n\nexec(part(war_src, "def house(', '(2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m + "~")\n\n\nexec(part(war_src, "def house(')
X_SRC = x_swap(X_SRC, "                pane = 9 if leap", "                x_from = len(s.f)\n                pane = 9 if leap")
X_SRC = x_swap(X_SRC, "\n    def box(s, x0, y0, z0, x1, y1, z1, m):\n        x0, x1, y0", "                x_pane(s, x_from, mid, ax, h1 - h0, q1 - q0, pane < .35 and not s.gone(*mid, .7))\n\n    def box(s, x0, y0, z0, x1, y1, z1, m):\n        x0, x1, y0")


def x_pane(s, at_, mid, ax, wide, tall, whole):
    """Glass and lattice of one window, taken out of the house."""
    fs, ms = s.f[at_:], s.m[at_:]
    s.f, s.m = s.f[:at_], s.m[:at_]
    X_PANES.setdefault(s.seed, []).append(dict(mid=mid, ax=ax, wide=wide, tall=tall, whole=whole, v=[s.v[i] for q in fs for i in q], n=[len(q) for q in fs], m=[s.names[k] for k in ms]))


for x_name, x_mark in X_CUTS:
    if x_name == "houses":
        for n in list(SPEC):
            SPEC[n + "~"] = SPEC[n]
        x_leaf = part(war_src, "        a = math.radians(100)\n", "        x = q * 1.55")
        war_src = x_swap(war_src, x_leaf, "")                # the door's leaves are made apart
        x_part = "k.wall((-w / 2 + .1, d * .17), (w / 2 - .1, d * .17), z, z + FL - .1, [(w * .62, w * .62 + 1.5, 0, 2.5)], \"plaster\", .16)"
        war_src = x_swap(war_src, x_part, "e_ = 1.55 if lv else 0\n        k.wall((-w / 2 + .1 + e_, d * .17), (w / 2 - .1, d * .17), z, z + FL - .1, [(w * .62 - e_, w * .62 + 1.5 - e_, 0, 2.5)], \"plaster\", .16)")   # upstairs the stair leads through to the back room
        war_src = x_swap(war_src, 'n, y0, y1 = 14, -d / 2 + 1.0,', 'n, y0, y1 = 14, -d / 2 + 1.4,')   # room to turn onto the stair
        x_sill = 'k.box(-w / 2 - .14, -d / 2 - .14, z, w / 2 + .14, -d / 2 - .09, z + .5, "stone2")'
        war_src = x_swap(war_src, x_sill, "[k.box(a, -d / 2 - .14, z, b, -d / 2 - .09, z + .5, 'stone2') for a, b in (((-w / 2 - .14, -1.1), (1.1, w / 2 + .14)) if lv == 0 else ((-w / 2 - .14, w / 2 + .14),))]")   # the plinth stops at the door
    x_to = X_SRC.index(x_mark, x_at)
    x_had = set(bpy.data.objects) if x_at else set()
    exec(compile(X_SRC[x_at:x_to], "war_map2:" + x_name, "exec"))
    X_GOT[x_name] = [o for o in bpy.data.objects if o not in x_had]
    x_at = x_to
    print("WHO part", x_name, len(X_GOT[x_name]), flush=True)
bpy.context.view_layer.update()
X_USED = set()


def x_parts(objs, back=Matrix()):
    """Every triangle of these objects, gathered by material."""
    deps, groups = bpy.context.evaluated_depsgraph_get(), {}
    for o in objs:
        if o.type not in ("MESH", "CURVE"):
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        w = back @ o.matrix_world
        nw = w.to_3x3().inverted().transposed()
        slots = [s.material.name.split(".")[0].removeprefix("m_").removeprefix("x_") for s in o.material_slots]
        ns, co, flip = [(nw @ n.vector).normalized() for n in me.corner_normals], [w @ v.co for v in me.vertices], w.determinant() < 0
        ba = me.attributes.get("burn")
        burn = [q.value for q in ba.data] if ba else None
        for t in me.loop_triangles:
            g = groups.setdefault(slots[min(t.material_index, len(slots) - 1)], ({}, [], [], [], []))
            f = []
            for c in ((0, 2, 1) if flip else (0, 1, 2)):
                p, n = co[t.vertices[c]], ns[t.loops[c]]
                key = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in g[0]:
                    g[0][key] = len(g[1])
                    g[1].append(tuple(p)), g[2].append(tuple(n))
                    g[4].append(min(1, burn[t.vertices[c]]) if burn else 0)
                f.append(g[0][key])
            if len(set(f)) == 3:
                g[3].append(f)
        ev.to_mesh_clear()
    return [(m, v, n, f, b if any(b) else None) for m, (_, v, n, f, b) in groups.items()]


def x_write(name, parts):
    made = []
    for m, v, n, f, shade in parts:
        was_, (m, _, sub) = m, m.partition("@")              # "glass@pane3": a piece of its own
        d = bpy.data.meshes.new(m)
        d.from_pydata(v, [], f)
        d.polygons.foreach_set("use_smooth", [True] * len(f))
        d.normals_split_custom_set_from_vertices(n)
        if shade:
            d.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color", [q for s in shade for q in (s, s, s, 1)])
        d.materials.append(bpy.data.materials.get("x_" + m) or bpy.data.materials.new("x_" + m))
        X_USED.add(m)
        o = bpy.data.objects.new(sub + "_" + m if sub else m, d)
        sc.collection.objects.link(o)
        made.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in made:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{X_OUT}{name}.glb", use_selection=True, export_animations=False, export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_texcoords=False)
    for o in made:
        bpy.data.objects.remove(o)
    print("OBJ", name, {p[0]: len(p[3]) for p in parts}, flush=True)


named = lambda part_, *names: [o for o in X_GOT[part_] if o.name.split(".")[0] in names]
SHIFT = Matrix.Translation((125, -125, 0))                   # the game's own places: x east, z south, both from the corner
# ---- what stands on the land
x_bell = [o for o in X_GOT["bell"] if o.parent == bell]
x_write("bell", x_parts(x_bell, BT.inverted()))
x_write("bell_rope", x_parts([o for o in X_GOT["bell"] if o not in x_bell], SHIFT))
x_stones = [o for o in X_GOT["cross"] if o.data and o.data in ROCKS]
x_paved = named("cross", "paved")
x_write("paved", x_parts(x_paved, SHIFT))
x_write("crossings", x_parts([o for o in X_GOT["cross"] if o not in x_stones and o not in x_paved], SHIFT))
x_write("works", x_parts(named("yards", "casting pit") + named("hill", "stair", "spring"), SHIFT))
x_grown = [o for o in X_GOT["grows"] if o.type == "MESH"]
x_write("boats", x_parts([o for o in x_grown if o.data == BOAT], SHIFT))
x_write("pillars", x_parts(named("grows", "pillar"), SHIFT))


def x_bare(d):
    """A mesh in its own space."""
    o = bpy.data.objects.new("bare", d)
    sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    p = x_parts([o])
    bpy.data.objects.remove(o)
    return p


for i, d in enumerate(ROCKS):
    x_write(f"rock{i}", x_bare(d))
for i, d in enumerate(RD):
    x_write(f"reed{i}", x_bare(d))


# ---- houses, each with its panes
x_homes, x_kinds = [], {}
x_y = lambda p: r3(p[0], p[2], -p[1])
r3 = lambda *q: [round(e, 3) for e in q]
for n, q in KIND.items():
    for s_ in (1, 2):
        name, seed = n + str(s_), ord(n) * 7 + s_
        w, d, floors = q[:3]
        probe = Ruin(seed, w, d, floors)
        parts, wins = x_bare(H[name]), []
        for i, p in enumerate(X_PANES.get(seed, [])):
            k_, got = 0, {}
            for c, m in zip(p["n"], p["m"]):
                v = [V(e) - V(p["mid"]) for e in p["v"][k_:k_ + c]]
                k_ += c
                g = got.setdefault(m, ([], [], []))
                a = (v[1] - v[0]).cross(v[2] - v[0])
                a = a.normalized() if a.length else V((0, 0, 1))
                b = len(g[0])
                g[0].extend(tuple(e) for e in v), g[1].extend([tuple(a)] * c)
                g[2].extend((b, b + j, b + j + 1) for j in range(1, c - 1))
            parts += [(f"{m}@pane{i}", *g, None) for m, g in got.items()]
            wins.append(dict(at=x_y(p["mid"]), along="x" if p["ax"] else "z", wide=round(p["wide"], 2), tall=round(p["tall"], 2), state="whole" if p["whole"] else "broken" if got else "open"))
        doors = [dict(at=x_y((0, -d / 2, .24)), out=1, wide=1.9, tall=2.72)]
        x = -w / 2 + w * .72
        if not probe.gone(x, d / 2, 1.3, .15):
            doors.append(dict(at=x_y((x, d / 2, .24)), out=-1, wide=1.4, tall=2.56))
        x_write("house_" + name, parts)
        x_kinds[name] = dict(size=[w, d, floors], windows=wins, doors=doors, back=x_y((x, d / 2, .24)), stair=[round(-w / 2 + .8, 3), round(d / 2 - 1.4, 3), round(-d * .17 + .15, 3)] if floors > 1 else None)
for i, (k_, o, x, y, t) in enumerate(BUILT):
    x_homes.append([k_ + str(1 + i % 2)] + r3(x, o.location.z, y, math.radians(t)))
# the leaf of a door: its hinge at the origin, a metre wide and 2.72 tall, stretched to each door
lf = Clean()
lf.box(0, -.035, 0, 1, .035, 2.72, "red")
for a0, a1, b0, b1 in ((0, 1, 0, .16), (0, 1, 2.56, 2.72), (0, .1, 0, 2.72), (.9, 1, 0, 2.72), (0, 1, 1.0, 1.12)):
    lf.box(a0, -.055, b0, a1, .055, b1, "dark")
for z in (.28, .56, .84, 2.44):
    lf.box(.1, -.045, z, .9, .045, z + .03, "dark")
for q in (-1, 1):
    lf.turn([(0, 0), (.055, 0), (.055, .03), (0, .05)], (.84, q * .07, 1.25), "gold", 12), lf.rod((.84, q * .1, 1.26), (.84, q * .1, 1.08), .014, "gold", 6)
x_write("door", x_bare(lf.done("leaf")))

# ---- what is left in the rooms: nobody sleeps here any more
x_i = X_SRC.index("fu = Kit()")
exec(X_SRC[x_i:X_SRC.index("war = Ruin(501")])
x_things, x_place = {}, []


def x_thing(name, d):
    if name not in x_things:
        x_things[name] = d
        x_write("thing_" + name, x_bare(d))


for n, d in (("table", TABLE), ("shelf", SHELF), ("stool", STOOL), ("jar", JAR), ("arrows", ARROWS)):
    x_thing(n, d)
rn = random.Random(77)
for name, hx, hz, hy, turn in x_homes:
    w, d, floors = x_kinds[name]["size"]
    for lv in range(floors):
        z = .25 + lv * FL
        fl = Ruin(ord(name[0]) * 7 + int(name[1]), w, d, floors).floor
        for what, u, v, t, tip, up in (("table", rn.uniform(1.6, w / 2 - 1.3), rn.uniform(-d * .25, 0), rn.uniform(0, 180), rn.choice(((0, 0), (78, 0), (180, 0))), .45), ("shelf", rn.uniform(.0, w * .1), d * .17 - .32, rn.uniform(-3, 3), (0, 0), 0), ("shelf", rn.uniform(-w * .3, 0), d / 2 - .35, 0, (0, 0), 0),
                                 ("stool", rn.uniform(-1, w * .35), rn.uniform(-d * .4, -d * .1), rn.uniform(0, 360), rn.choice(((90, 0), (0, 0))), .22), ("stool", rn.uniform(-1, w * .35), rn.uniform(d * .25, d * .4), rn.uniform(0, 360), (90, 0), .22),
                                 ("jar", rn.uniform(w * .3, w * .44), d * .17 - .4, 0, (0, 0), 0), ("jar", rn.uniform(-w * .35, 0), rn.uniform(d * .3, d * .4), rn.uniform(0, 360), (80, 0), .2), ("arrows", rn.uniform(0, w * .3), rn.uniform(-d * .35, 0), rn.uniform(0, 360), (0, 0), 0)):
            if (lv and math.dist((u, v), fl[:2]) < fl[2] + .9) or (lv == 0 and abs(u) < 1.1 and v < 0) or rn.random() < .15:
                continue                                     # not over the hole, nor before the door
            M_ = Matrix.Translation(W(hx, hy, hz)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation((u, v, z + (up if tip != (0, 0) else 0) * (1.6 if tip[0] == 180 else 1))) @ Matrix.Rotation(math.radians(t), 4, "Z") @ Matrix.Rotation(math.radians(tip[0]), 4, "X")
            x_place.append((what, M_))

# ---- the yards, the gate, the ropes and what the war left, each thing once and many times placed
x_skip = {DROP, *[H[k] for k in H]}
x_seen = {d: n for n, d in x_things.items()}
x_n = {}
for o in X_GOT["small"] + X_GOT["yards"] + X_GOT["hill"] + X_GOT["litter"]:
    if o.type == "CURVE":
        d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        d.name = "line_over"
    elif o.type == "MESH" and o.data not in x_skip and o.data.name.split(".")[0] not in ("casting pit", "stair", "spring"):
        d = o.data
    else:
        continue
    if d not in x_seen:
        b = d.name.split(".")[0].replace(" ", "_").lower()
        x_n[b] = x_n.get(b, 0) + 1
        x_seen[d] = b + str(x_n[b])
        x_thing(x_seen[d], d)
    x_place.append((x_seen[d], o.matrix_world.copy()))
x_flip = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))          # Blender's axes to the game's


def x_full(M_):
    a, p = x_flip @ M_.to_3x3() @ x_flip.transposed(), M_.translation
    return r3(p.x + 125, p.z, 125 - p.y, *[a[i][j] for i in range(3) for j in range(3)])


x_climb = []
for i in (1, 6, 9, 14, 19, 21, 28, 30, 34, 35, 36):
    k_, o, x, y, t = BUILT[i]
    if KIND[k_][2] == 2:
        M_ = Matrix.Translation(o.location) @ Matrix.Rotation(math.radians(t), 4, "Z")
        a, b = (M_ @ V((-KIND[k_][0] * .34, -KIND[k_][1] / 2 - 1.5, z)) for z in (.2, 7.0))
        x_climb.append({"foot": r3(a.x + 125, a.z, 125 - a.y), "top": r3(b.x + 125, b.z, 125 - b.y)})
x_climb.append({"foot": r3(FX, FZ, FY), "top": r3(FX, FZ + 12.8, FY)})


# ---- trees seen from afar: few leaves, each of them larger
def x_thin(kind, one_in, grow, bark):
    rnd_, out = random.Random(3), []
    for d, m in TREES[kind + "2"]:
        name = d.materials[0].name.split(".")[0].removeprefix("m_").removeprefix("x_")
        if name == "bark":
            o = bpy.data.objects.new("thin", d)
            sc.collection.objects.link(o)
            o.matrix_world = m
            q = o.modifiers.new("d", "DECIMATE")
            q.ratio = bark
            bpy.context.view_layer.update()
            out += x_parts([o])
            bpy.data.objects.remove(o)
            continue
        up = list(range(len(d.vertices)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        for p in d.polygons:
            a = root(p.vertices[0])
            for i in p.vertices[1:]:
                up[root(i)] = a
        leaves_ = {}
        for p in d.polygons:
            leaves_.setdefault(root(p.vertices[0]), []).append(tuple(p.vertices))
        v, n, f, shade = [], [], [], []
        for fs in leaves_.values():
            if rnd_.random() * one_in > 1:
                continue
            ids = sorted({i for q in fs for i in q})
            c = sum((d.vertices[i].co for i in ids), V()) / len(ids)
            new, s = {}, rnd_.random()
            for i in ids:
                new[i] = len(v)
                v.append(tuple(m @ (c + (d.vertices[i].co - c) * grow))), n.append(tuple(m.to_3x3() @ d.vertices[i].normal)), shade.append(s)
            f += [tuple(new[i] for i in q) for q in fs]
        out.append((name, v, n, f, shade))
    return out


for k_ in ("tree_green", "tree_green2", "tree_blossom", "tree_blossom2"):
    x_write(k_ + "_lod3", x_thin(k_, 7, 2.3, .09))
    x_write(k_ + "_lod4", x_thin(k_, 42, 4.6, .025))

# ---- where everything stands
x_first = {TREES[k][0][0]: (k[:-1], TREES[k][0][1].inverted()) for k in TREES}
trees, woods, rocks, reeds = [], [], [], []


def x_spot(M_):
    p, q, s = M_.decompose()
    return r3(p.x + 125, p.z, 125 - p.y, q.to_euler().z, s.x)


for o in x_grown:
    if o.data in x_first:
        k, inv = x_first[o.data]
        s = x_spot(o.matrix_world @ inv)
        (trees if inside(s[0], s[2], (-3, -3, 253, 253)) else woods).append([k] + s)
    elif o.data in ROCKS:
        rocks.append([ROCKS.index(o.data)] + x_spot(o.matrix_world))
    elif o.data in RD:
        reeds.append([RD.index(o.data)] + x_spot(o.matrix_world))
rocks += [[ROCKS.index(o.data)] + x_spot(o.matrix_world) for o in x_stones]
g_ = lambda p: r3(p[0] + 125, p[2], 125 - p[1])
# the water, with the way along it and the way across
sv, sf, run_, prev_ = [], [], 0.0, None
for a in range(45, 441):
    lv, mid = LEVEL[a], pol(a, arm(a))
    run_ += math.dist(mid, prev_) if prev_ else 0
    prev_ = mid
    steps = [LEVEL[a - 1], lv] if a > 45 and LEVEL[a - 1] - lv > .5 else [lv]
    for z in steps:
        for e in (-6, 6):
            x, y = pol(a, arm(a) + e)
            sv.append(r3(x, z, y, e, run_))
        k = len(sv)
        if k > 2:
            sf += [k - 4, k - 3, k - 1, k - 4, k - 1, k - 2]
falls = []
for a, hi, lo in drops:
    g, t_ = [], 57 / arm(min(a, 440))
    for i in range(25):
        for j in range(9):
            t = j / 8
            x, y = pol(a + .1 + (1.2 * t ** .6 + .25 * mn.noise(V((i * 1.3, t * 2, a)))) * t_, arm(a) - 6.1 + 12.2 * i / 24)
            g.append(r3(x, hi + .05 - (hi - lo) * t ** 1.7, y, i / 24, t))
    falls.append(g)
sx_, sy_ = pol(45, arm(45))
wet = []
for y in range(251):
    for x in range(251):
        d, lv = stream(x, y)
        q = []
        if math.hypot(x - CX, y - CY) < 67:
            q.append(-1.12)
        if d < 6.6 or math.dist((x, y), (sx_, sy_)) < 6.4:
            q.append(lv)
        wet.append(round(max(q), 2) if q else -99)
off = BX + V((125, -125, 0))
E_ = [V((e.x, e.z, -e.y)) for e in (BT.to_3x3() @ V((1, 0, 0)), BT.to_3x3() @ V((0, 0, 1)), -(BT.to_3x3() @ V((0, 1, 0))))]
json.dump({"id": "bellfall", "name": "Bellfall", "width": 250, "height": 250,
           "lines": [q for q in xs_], "land": [round(v.co.z, 3) for v in land.data.vertices],
           "earth": [round(q, 2) for q in earth], "clay": [round(q, 2) for q in clay], "char": [round(q, 2) for q in char], "dry": [round(q, 2) for q in dry],
           "stream": sv, "stream_faces": sf, "falls": falls, "source": r3(sx_, LEVEL[45], sy_), "lake": [CX, -1.12, CY, 67], "wet": wet,
           "bell": {"at": r3(off.x, off.z, -off.y), "basis": [r3(*e) for e in E_], "light": [CX + 1, 4.2, CY]},
           "names": [[n, q[0], q[1]] for n, q in {"The Fallen Bell": (CX, CY), "Hollowring Town": pol(82, SR), "Headspring": (214, 30), "Founders' Yard": (212, 122), "Clay Cuts": (202, 205), "Dyers' Lines": (104, 222), "The Reeds": pol(226, 50), "The Ropewalk": (46, 110), "Stillwood": (28, 30)}.items()],
           "bridges": [r3(*pol(a, arm(a)), LEVEL[a] + 1.1, a) for a in (100, 150, 236, 300, 356)], "cracks": [[a, w_] for a, w_, _ in CRACKS],
           "homes": x_homes, "kinds": x_kinds, "things": [[n] + x_full(M_) for n, M_ in x_place], "climb": x_climb, "upgrades": [r3(x, height(x, y), y, math.radians(t)) for x, y, t in SMITHS],
           "trees": trees, "woods": woods, "rocks": rocks, "reeds": reeds}, open(X_OUT + "war.json", "w"), separators=(",", ":"))
json.dump({k: SPEC[k] for k in {q.removesuffix("~") for q in X_USED} if k in SPEC and k != "bronze"}, open(X_OUT + "materials.json", "w"), indent=1)
print("WHO counts", len(trees), "trees", len(woods), "woods", len(rocks), "rocks", len(reeds), "reeds", len(falls), "falls", sorted(X_USED), flush=True)
print("DONE", flush=True)
