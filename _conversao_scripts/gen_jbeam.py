"""Generate the G8 1800 DD jbeam files (BeamNG coords: +x left, -y forward, +z up)."""
import sys, os, json, math, re

meta_path, glow_path, veh_dir, veh = sys.argv[1:5]
meta = json.load(open(meta_path, encoding="utf-8"))
glow = json.load(open(glow_path, encoding="utf-8"))
P = "g8dd"
AUTH = "Possato Jr, DOIDIN MODS, LC3D Mods, EdsonV12 (modelo PBSU) / conversao BeamNG"

# ------------------------------------------------------------------ helpers
nodes_pos = {}
node_mass = {}


def r3(v):
    return round(v, 4)


class Sec:
    """Collects jbeam table rows (lists) and modifier rows (dicts)."""
    def __init__(self, header):
        self.rows = [header]

    def add(self, *row):
        self.rows.append(list(row))

    def opt(self, **kw):
        self.rows.append(kw)

    def render(self, indent="        "):
        return "[\n" + ",\n".join(indent + json.dumps(r, ensure_ascii=False) for r in self.rows) + "\n    ]"


class Part:
    def __init__(self, name, slot_type, info_name, value=1000):
        self.name = name
        self.d = {"information": {"authors": AUTH, "name": info_name, "value": value}, "slotType": slot_type}
        self.secs = {}

    def sec(self, key, header):
        if key not in self.secs:
            self.secs[key] = Sec(header)
        return self.secs[key]

    def render(self):
        items = ['    %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in self.d.items()]
        items += ['    %s: %s' % (json.dumps(k), s.render()) for k, s in self.secs.items()]
        return '"%s": {\n%s\n}' % (self.name, ",\n".join(items))


def nodes_sec(part):
    return part.sec("nodes", ["id", "posX", "posY", "posZ"])


def beams_sec(part):
    return part.sec("beams", ["id1:", "id2:"])


def tris_sec(part):
    return part.sec("triangles", ["id1:", "id2:", "id3:"])


def node(part, name, x, y, z, weight, **opts):
    assert name not in nodes_pos, name
    nodes_pos[name] = (x, y, z)
    node_mass[name] = weight
    row = [name, r3(x), r3(y), r3(z)]
    o = {"nodeWeight": weight}
    o.update(opts)
    row.append(o)
    nodes_sec(part).add(*row)


def beam(part, a, b, **opts):
    assert a in nodes_pos and b in nodes_pos, (a, b)
    if opts:
        beams_sec(part).add(a, b, opts)
    else:
        beams_sec(part).add(a, b)


def dist(a, b):
    pa, pb = nodes_pos[a], nodes_pos[b]
    return math.sqrt(sum((pa[i] - pb[i]) ** 2 for i in range(3)))


def tri(part, a, b, c, outward):
    """Add a collision triangle with its normal pointing along `outward` (a vector)."""
    pa, pb, pc = (nodes_pos[n] for n in (a, b, c))
    u = [pb[i] - pa[i] for i in range(3)]
    v = [pc[i] - pa[i] for i in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    if sum(n[i] * outward[i] for i in range(3)) < 0:
        b, c = c, b
    tris_sec(part).add(a, b, c)


def quad(part, a, b, c, d, outward):
    tri(part, a, b, c, outward)
    tri(part, a, c, d, outward)


def attach(part, n, targets, **opts):
    for t in targets:
        beam(part, n, t, **opts)


BEAM_RESET = {"beamPrecompression": 1, "beamType": "|NORMAL", "beamLongBound": 1, "beamShortBound": 1}

# ------------------------------------------------------------------ geometry constants
X_RAIL = 0.48
Z_WHEEL = 0.475
R_TIRE = 0.535
AX_F, AX_D, AX_T = -3.31, 3.46, 4.875
# station: y, z floor outer, z floor inner, z mid, z roof, x outer, x roof, arch
STATIONS = [
    (-6.20, 0.45, 0.45, 1.40, 2.45, 1.18, 1.00, False),
    (-5.45, 0.40, 0.40, 2.10, 3.35, 1.27, 1.10, False),
    (-4.55, 0.40, 0.40, 2.10, 3.92, 1.29, 1.15, False),
    (AX_F, 1.25, 0.90, 2.10, 3.98, 1.29, 1.15, True),
    (-2.20, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (-1.10, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (0.00, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (1.10, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (2.25, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (AX_D, 1.25, 0.90, 2.10, 3.98, 1.29, 1.15, True),
    (AX_T, 1.25, 0.90, 2.10, 3.98, 1.29, 1.15, True),
    (6.10, 0.40, 0.40, 2.10, 3.98, 1.29, 1.15, False),
    (7.00, 0.45, 0.45, 2.10, 3.95, 1.29, 1.12, False),
    (7.72, 0.50, 0.50, 2.10, 3.90, 1.15, 1.02, False),
]
NS = len(STATIONS)


def sid(i):
    return "%02d" % i


# ================================================================== MAIN PART
main = Part(veh, "main", "Marcopolo Paradiso G8 1800 DD Scania 6x2", 950000)
main.d["information"]["name"] = "Marcopolo Paradiso G8 1800 DD"
main.d["slots2"] = None  # placeholder keeps key order; filled below
main.d["refNodes"] = None
skin_parts = []
for f in sorted(meta["skins"]):
    s = re.sub(r"[^a-z0-9]+", "_", os.path.splitext(f)[0].lower()).strip("_")
    skin_parts.append((P + "_skin_" + s, os.path.splitext(f)[0], s))
default_skin_part = P + "_skin_" + re.sub(r"[^a-z0-9]+", "_", os.path.splitext(meta["default_skin"])[0].lower()).strip("_")

# ================================================================== BODY
body = Part(P + "_body", P + "_body", "Carroceria G8 1800 DD", 300000)
ns = nodes_sec(body)
ns.opt(frictionCoef=0.5)
ns.opt(nodeMaterial="|NM_METAL")
ns.opt(collision=True)
ns.opt(selfCollision=True)
ns.opt(group=P + "_body")
for i, (y, zfo, zfi, zm, zr, xo, xr, arch) in enumerate(STATIONS):
    end = i in (0, NS - 1)
    wf, wm, wr = (100, 80, 45) if end else (122, 95, 55)
    node(body, "f%sll" % sid(i), xo, y, zfo, wf)
    node(body, "f%sl" % sid(i), X_RAIL, y, zfi, wf)
    node(body, "f%sr" % sid(i), -X_RAIL, y, zfi, wf)
    node(body, "f%srr" % sid(i), -xo, y, zfo, wf)
    node(body, "m%sl" % sid(i), xo if not end else xo + 0.05, y, zm, wm)
    node(body, "m%sr" % sid(i), -(xo if not end else xo + 0.05), y, zm, wm)
    node(body, "r%sl" % sid(i), xr, y, zr, wr)
    node(body, "r%sr" % sid(i), -xr, y, zr, wr)
ns.opt(group="")
node(body, "refup", -X_RAIL, AX_F + 1.11, 1.00, 5, collision=False, selfCollision=False)

bs = beams_sec(body)
bs.opt(**BEAM_RESET)
bs.opt(deformLimitExpansion=1.1)
RING = [("f%sll", "f%sl"), ("f%sl", "f%sr"), ("f%sr", "f%srr"), ("f%sll", "m%sl"), ("m%sl", "r%sl"),
        ("r%sl", "r%sr"), ("r%sr", "m%sr"), ("m%sr", "f%srr"), ("m%sl", "m%sr"),
        ("f%sl", "m%sl"), ("f%sr", "m%sr"), ("f%sll", "m%sr"), ("f%srr", "m%sl"),
        ("m%sl", "r%sr"), ("m%sr", "r%sl"), ("f%sl", "m%sr"), ("f%sr", "m%sl")]
LONG = ["f%sll", "f%sl", "f%sr", "f%srr", "m%sl", "m%sr", "r%sl", "r%sr"]
DIAG = [("f%sll", "f%sl"), ("f%sl", "f%sr"), ("f%sr", "f%srr"),           # floor
        ("f%sll", "m%sl"), ("f%srr", "m%sr"),                                # lower sides
        ("m%sl", "r%sl"), ("m%sr", "r%sr"),                                  # upper sides
        ("r%sl", "r%sr"), ("m%sl", "m%sr"),                                  # roof, upper floor
        ("f%sl", "m%sl"), ("f%sr", "m%sr")]                                  # inner bulkheads
bs.opt(beamSpring=30001000, beamDamp=3000, beamDeform=150000, beamStrength="FLT_MAX")
for i in range(NS):
    for a, b in RING:
        beam(body, a % sid(i), b % sid(i))
for i in range(NS - 1):
    for a in LONG:
        beam(body, a % sid(i), a % sid(i + 1))
bs.opt(beamSpring=20001000, beamDamp=2000, beamDeform=100000, beamStrength="FLT_MAX")
for i in range(NS - 1):
    for a, b in DIAG:
        beam(body, a % sid(i), b % sid(i + 1))
        beam(body, b % sid(i), a % sid(i + 1))
# bending rigidifiers along the frame rails and the beltline
bs.opt(beamSpring=10001000, beamDamp=1000, beamDeform=120000, beamStrength="FLT_MAX")
for i in range(NS - 2):
    for a in ("f%sl", "f%sr", "m%sl", "m%sr"):
        beam(body, a % sid(i), a % sid(i + 2))
bs.opt(beamSpring=1001000, beamDamp=200, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
attach(body, "refup", ["f04r", "f04l", "f05r", "m04r", "f03r"])

ts = tris_sec(body)
ts.opt(groundModel="metal")
ts.opt(dragCoef=8)
for i in range(NS - 1):
    a, b = sid(i), sid(i + 1)
    ym = (STATIONS[i][0] + STATIONS[i + 1][0]) / 2
    arch = STATIONS[i][7] or STATIONS[i + 1][7]
    down = (0, 0, -1)
    quad(body, "f%sl" % a, "f%sl" % b, "f%sr" % b, "f%sr" % a, down)
    if not arch:
        quad(body, "f%sll" % a, "f%sll" % b, "f%sl" % b, "f%sl" % a, down)
        quad(body, "f%sr" % a, "f%sr" % b, "f%srr" % b, "f%srr" % a, down)
    quad(body, "f%sll" % a, "f%sll" % b, "m%sl" % b, "m%sl" % a, (1, 0, 0))
    quad(body, "f%srr" % a, "f%srr" % b, "m%sr" % b, "m%sr" % a, (-1, 0, 0))
    quad(body, "m%sl" % a, "m%sl" % b, "r%sl" % b, "r%sl" % a, (1, 0, 0.3))
    quad(body, "m%sr" % a, "m%sr" % b, "r%sr" % b, "r%sr" % a, (-1, 0, 0.3))
    quad(body, "r%sl" % a, "r%sl" % b, "r%sr" % b, "r%sr" % a, (0, 0, 1) if i > 1 else (0, -1, 1))
for i, out in ((0, (0, -1, 0)), (NS - 1, (0, 1, 0))):
    s = sid(i)
    tri(body, "f%sll" % s, "m%sl" % s, "f%sl" % s, out)
    tri(body, "f%sl" % s, "m%sl" % s, "m%sr" % s, out)
    tri(body, "f%sl" % s, "m%sr" % s, "f%sr" % s, out)
    tri(body, "f%sr" % s, "m%sr" % s, "f%srr" % s, out)
    tri(body, "m%sl" % s, "r%sl" % s, "r%sr" % s, out)
    tri(body, "m%sl" % s, "r%sr" % s, "m%sr" % s, out)

fb = body.sec("flexbodies", ["mesh", "[group]:", "nonFlexMaterials"])
for m in meta["meshes"]:
    if m["name"].startswith(P + "_body_"):
        fb.add(m["name"], [P + "_body"])

# --- prop frames (steering wheel + needles): local Z = tilted rotation axis
props = body.sec("props", ["func", "mesh", "idRef:", "idX:", "idY:", "baseRotation", "rotation", "translation",
                           "min", "max", "offset", "multiplier"])
ns.opt(collision=False)
ns.opt(selfCollision=False)
bs.opt(**BEAM_RESET)
bs.opt(beamSpring=1001000, beamDamp=100, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
DASH = ["f01l", "f01ll", "m01l", "f02l", "m02l", "f00l", "f00ll", "m00l"]
PROP_DEF = {"steer": ("steering", "sw", -1000, 1000, 1.0),
            "needle_speed": ("wheelspeed", "gs", -170, 0, -170 / 110 * 3.6),
            "needle_rpm": ("rpm", "gr", -240, 0, -0.08)}
for key, (func, nn, mn, mx, mult) in PROP_DEF.items():
    pinfo = meta["props"].get(key)
    if not pinfo:
        continue
    c = pinfo["pivot"]
    t = math.radians(pinfo["tilt"])
    v = (0.0, math.cos(t), -math.sin(t))
    node(body, nn + "0", c[0], c[1], c[2], 1.5)
    node(body, nn + "x", c[0] + 0.15, c[1], c[2], 1.5)
    node(body, nn + "y", c[0], c[1] + 0.15 * v[1], c[2] + 0.15 * v[2], 1.5)
    for n in (nn + "0", nn + "x", nn + "y"):
        attach(body, n, DASH)
    beam(body, nn + "0", nn + "x")
    beam(body, nn + "0", nn + "y")
    beam(body, nn + "x", nn + "y")
    props.add(func, P + "_" + key, nn + "0", nn + "x", nn + "y", {"x": 0, "y": 0, "z": 0},
              {"x": 0, "y": 0, "z": 1}, {"x": 0, "y": 0, "z": 0}, mn, mx, 0, round(mult, 4))
ns.opt(collision=True)
ns.opt(selfCollision=True)

cams = body.sec("camerasInternal", ["type", "x", "y", "z", "fov", "id1:", "id2:", "id3:", "id4:", "id5:", "id6:"])
cams.opt(collision=False)
cams.opt(selfCollision=False)
cams.opt(nodeWeight=2)
cams.opt(beamSpring=900, beamDamp=200)
cams.opt(beamDeform="FLT_MAX", beamStrength="FLT_MAX")
cams.add("driver", 0.60, -4.52, 1.72, 65, "f01l", "f01ll", "m01l", "f02l", "f02ll", "m02l", {"isInside": True})
cams.add("passenger", 0.55, -4.10, 3.35, 75, "m02l", "m02r", "r02l", "r02r", "m03l", "r03l", {"isInside": True})
body.d["glowMap"] = glow

# ================================================================== AXLES
# loads for spring preload are computed after all masses are known; springs are filled in later
axle_parts = {}
spring_rows = []   # (part, seat, top, axle_key)
unsprung = set()


def frame_targets(y0, side):
    """Body nodes around an axle station used to anchor suspension mounts."""
    i = min(range(NS), key=lambda k: abs(STATIONS[k][0] - y0))
    s = "l" if side > 0 else "r"
    o = "ll" if side > 0 else "rr"
    j1, j2 = max(i - 1, 0), min(i + 1, NS - 1)
    return i, ["f%s%s" % (sid(i), s), "f%s%s" % (sid(i), o), "m%s%s" % (sid(i), s),
               "f%s%s" % (sid(j1), s), "f%s%s" % (sid(j2), s), "m%s%s" % (sid(j1), s), "m%s%s" % (sid(j2), s)]


def link_mount_targets(ym, side):
    i = min(range(NS), key=lambda k: abs(STATIONS[k][0] - ym))
    s = "l" if side > 0 else "r"
    o = "ll" if side > 0 else "rr"
    other = "r" if side > 0 else "l"
    j = i + 1 if STATIONS[i][0] < ym else i - 1
    j = max(0, min(NS - 1, j))
    return ["f%s%s" % (sid(i), s), "f%s%s" % (sid(i), o), "m%s%s" % (sid(i), s), "f%s%s" % (sid(j), s),
            "f%s%s" % (sid(i), other), "f%s%s" % (sid(j), o)]


def build_axle(key, y0, steer, duals, link_dir, x_end, x_spring, wheel_x, weights):
    p = key.lower()
    ax = Part("%s_axle_%s" % (P, key), "%s_axle_%s" % (P, key),
              {"F": "Eixo dianteiro direcional", "D": "Eixo de tracao (rodado duplo)", "T": "Terceiro eixo (auxiliar)"}[key],
              4000)
    axle_parts[key] = ax
    before = set(nodes_pos)
    n = nodes_sec(ax)
    n.opt(frictionCoef=0.5)
    n.opt(nodeMaterial="|NM_METAL")
    n.opt(collision=True)
    n.opt(selfCollision=False)
    n.opt(group="%s_axle_%s" % (P, key))
    wc, we, ws = weights
    node(ax, p + "a1", 0, y0 - 0.25, Z_WHEEL, wc)
    node(ax, p + "a2", 0, y0 + 0.25, Z_WHEEL, wc)
    node(ax, p + "a3", 0, y0, 0.70, wc)
    node(ax, p + "a4", 0, y0, 0.24, wc)
    for sgn, s in ((1, "l"), (-1, "r")):
        node(ax, p + "a3" + s, sgn * x_end, y0, 0.70, we)
        node(ax, p + "a4" + s, sgn * x_end, y0, 0.25, we)
        if not steer:
            node(ax, p + "a1" + s, sgn * x_end, y0 - 0.25, Z_WHEEL, we)
            node(ax, p + "a2" + s, sgn * x_end, y0 + 0.25, Z_WHEEL, we)
        node(ax, p + "as" + s, sgn * x_spring, y0, 0.70, ws)
    if steer:
        n.opt(group="%s_knuckle" % P)
        for sgn, s in ((1, "l"), (-1, "r")):
            node(ax, p + "a5" + s, sgn * (x_end - 0.08), y0 + 0.38, 0.25, 30)
            node(ax, p + "a6" + s, sgn * (x_end + 0.14), y0 - 0.30, Z_WHEEL, 30)
            node(ax, p + "a7" + s, sgn * (x_end - 0.24), y0 - 0.03, 0.55, 30)
    # wheel hub nodes
    n.opt(collision=True)
    for sgn, s in ((1, "l"), (-1, "r")):
        n.opt(group="wheelhub_%s%s" % (key, "L" if sgn > 0 else "R"))
        node(ax, p + "w1" + s, sgn * wheel_x[1], y0, Z_WHEEL, 30 if not duals else 45)          # inner
        node(ax, p + "w1" + s + s, sgn * wheel_x[0], y0, Z_WHEEL, 30 if not duals else 45)      # outer
    n.opt(group="")
    unsprung.update(k for k in nodes_pos if k not in before)
    # frame-side mounts (part of body structure)
    n.opt(collision=False)
    n.opt(group=P + "_body")
    for sgn, s in ((1, "l"), (-1, "r")):
        node(ax, p + "lm" + s, sgn * X_RAIL, y0 + link_dir * 0.95, 0.30, 35)
        node(ax, p + "um" + s, sgn * x_spring, y0 + link_dir * 0.95, 0.80, 35)
        node(ax, p + "st" + s, sgn * x_spring, y0, 1.19, 45)
    if steer:
        node(ax, p + "x9l", x_end - 0.24, y0 - 0.95, 0.60, 35)
    n.opt(group="")

    b = beams_sec(ax)
    b.opt(**BEAM_RESET)
    b.opt(deformLimitExpansion=1.1)
    b.opt(beamSpring=45001000 if duals else 30001000, beamDamp=1000, beamDeform=200000, beamStrength="FLT_MAX")
    c = [p + "a1", p + "a2", p + "a3", p + "a4"]
    for i in range(4):
        for j in range(i + 1, 4):
            beam(ax, c[i], c[j])
    for s in ("l", "r"):
        ends = [p + "a3" + s, p + "a4" + s] + ([] if steer else [p + "a1" + s, p + "a2" + s])
        for i in range(len(ends)):
            for j in range(i + 1, len(ends)):
                beam(ax, ends[i], ends[j])
        for e in ends:
            for cc in c:
                beam(ax, e, cc)
        for t in ends[:2] + c:
            beam(ax, p + "as" + s, t)
    beam(ax, p + "a3l", p + "a3r")
    beam(ax, p + "a4l", p + "a4r")
    # hubs
    b.opt(beamSpring=25001000, beamDamp=800, beamDeform=200000, beamStrength="FLT_MAX")
    for s in ("l", "r"):
        hub = [p + "w1" + s, p + "w1" + s + s]
        beam(ax, hub[0], hub[1])
        if steer:
            kn = [p + "a5" + s, p + "a6" + s, p + "a7" + s]
            for k in kn:
                beam(ax, k, p + "a3" + s)
                beam(ax, k, p + "a4" + s)
            beam(ax, kn[0], kn[1])
            beam(ax, kn[0], kn[2])
            beam(ax, kn[1], kn[2])
            for h in hub:
                for t in kn + [p + "a3" + s, p + "a4" + s]:
                    beam(ax, h, t, **({"name": "axle_%s%s" % (key, s.upper())} if (h == hub[0] and t == p + "a3" + s) else {}))
        else:
            for h in hub:
                for t in (p + "a1" + s, p + "a2" + s, p + "a3" + s, p + "a4" + s):
                    beam(ax, h, t, **({"name": "axle_%s%s" % (key, s.upper())} if (h == hub[0] and t == p + "a3" + s) else {}))
    if steer:
        beam(ax, p + "a5l", p + "a5r")       # tie rod
    # frame mounts (rigid to the body)
    b.opt(beamSpring=15001000, beamDamp=800, beamDeform=150000, beamStrength="FLT_MAX")
    for sgn, s in ((1, "l"), (-1, "r")):
        attach(ax, p + "lm" + s, link_mount_targets(y0 + link_dir * 0.95, sgn))
        attach(ax, p + "um" + s, link_mount_targets(y0 + link_dir * 0.95, sgn))
        beam(ax, p + "lm" + s, p + "um" + s)
        _, ft = frame_targets(y0, sgn)
        attach(ax, p + "st" + s, ft)
    beam(ax, p + "lml", p + "lmr")
    if steer:
        attach(ax, p + "x9l", ["f02l", "f02ll", "f03l", "f02r", "m02l", "f01l"])
    # suspension links
    b.opt(beamSpring=25001000, beamDamp=2500, beamDeform=300000, beamStrength=3000000)
    beam(ax, p + "a4", p + "lml", dampCutoffHz=500)
    beam(ax, p + "a4", p + "lmr", dampCutoffHz=500)
    beam(ax, p + "asl", p + "uml", dampCutoffHz=500)
    beam(ax, p + "asr", p + "umr", dampCutoffHz=500)
    for s in ("l", "r"):
        spring_rows.append((ax, p + "as" + s, p + "st" + s, key))
    if steer:
        hy = ax.sec("hydros", ["id1:", "id2:"])
        hy.opt(beamPrecompression=1, beamType="|NORMAL", beamLongBound=1, beamShortBound=1)
        hy.opt(beamSpring=15001000, beamDamp=1000, beamDeform=200000, beamStrength="FLT_MAX")
        hy.add(p + "x9l", p + "a7l", {"factor": 0.18, "steeringWheelLock": 900, "inRate": 1.2, "outRate": 1.2,
                                      "inputSource": "steering_input", "inputFactor": 1})
    tr = tris_sec(ax)
    tr.opt(groundModel="metal")
    tr.opt(dragCoef=5)
    tr.opt(triangleType="NONCOLLIDABLE")
    tri(ax, p + "a1", p + "a3", p + "a2", (0, 0, 1))
    tri(ax, p + "a1", p + "a4", p + "a2", (0, 0, -1))
    tr.opt(triangleType="NORMALTYPE")
    return ax


build_axle("F", AX_F, steer=True, duals=False, link_dir=1, x_end=0.86, x_spring=0.70,
           wheel_x=(1.20, 0.87), weights=(45, 40, 40))
build_axle("D", AX_D, steer=False, duals=True, link_dir=-1, x_end=0.80, x_spring=0.55,
           wheel_x=(1.20, 0.62), weights=(90, 70, 50))
build_axle("T", AX_T, steer=False, duals=False, link_dir=1, x_end=0.80, x_spring=0.70,
           wheel_x=(1.18, 0.85), weights=(45, 40, 40))


# ------------------------------------------------------------------ wheels (pressureWheels + flexbodies)
def wheels(ax, key, specs, tire_w, brake, park, ff=False):
    """specs: list of (name, hubGroup, group, node1, node2, nodeArm, wheelDir, extra, offset)"""
    pw = ax.sec("pressureWheels", ["name", "hubGroup", "group", "node1:", "node2:", "nodeS", "nodeArm:", "wheelDir"])
    pw.opt(hubRadius=0.29, hubWidth=tire_w, numRays=16, tireWidth=tire_w, radius=R_TIRE)
    pw.opt(hubTreadBeamSpring=3501000, hubTreadBeamDamp=120, hubPeripheryBeamSpring=3501000, hubPeripheryBeamDamp=120,
           hubSideBeamSpring=4001000, hubSideBeamDamp=120, hubBeamDeform=200000, hubBeamStrength=500000,
           hubNodeWeight=2.5, hubNodeMaterial="|NM_METAL", hubFrictionCoef=0.5)
    pw.opt(enableTireLbeams=False, enableTireReinfBeams=True, enableTireSideReinfBeams=False,
           enableTreadReinfBeams=False, enableTirePeripheryReinfBeams=False,
           disableMeshBreaking=False, disableHubMeshBreaking=False, enableHubcaps=False)
    pw.opt(wheelSideBeamSpring=0, wheelSideBeamDamp=100, wheelSideBeamSpringExpansion=1201000,
           wheelSideBeamDampExpansion=100, wheelSideTransitionZone=0.05, wheelSideBeamPrecompression=0.975)
    pw.opt(wheelReinfBeamSpring=80000, wheelReinfBeamDamp=500, wheelReinfBeamDampCutoffHz=500,
           wheelReinfBeamPrecompression=0.98)
    pw.opt(wheelTreadBeamSpring=901000, wheelTreadBeamDamp=200, wheelTreadBeamDampCutoffHz=500,
           wheelTreadBeamPrecompression=0.98)
    pw.opt(wheelPeripheryBeamSpring=701000, wheelPeripheryBeamDamp=200, wheelPeripheryBeamDampCutoffHz=500,
           wheelPeripheryBeamPrecompression=0.98)
    pw.opt(wheelSideBeamDeform=90000, wheelSideBeamStrength=95000, wheelReinfBeamDeform=90000,
           wheelReinfBeamStrength=95000, wheelTreadBeamDeform=90000, wheelTreadBeamStrength=110000,
           wheelPeripheryBeamDeform=180000, wheelPeripheryBeamStrength=200000)
    pw.opt(nodeWeight=1.3, nodeMaterial="|NM_RUBBER", hasTire=True, triangleCollision=False,
           pressurePSI="$tirepressure", dragCoef=5)
    pw.opt(frictionCoef=1, slidingFrictionCoef=1, treadCoef=0.6, noLoadCoef=1.07, loadSensitivitySlope=0.0000035,
           fullLoadCoef=0.25, softnessCoef=0.3)
    pw.opt(selfCollision=False, collision=True)
    pw.opt(brakeTorque="$=$brakestrength*%d" % brake, parkingTorque=park, brakeSpring=200,
           enableBrakeThermals=False, enableABS=True)
    for name, hub, grp, n1, n2, arm, wdir, extra, off in specs:
        pw.opt(wheelOffset=off)
        pw.add(name, hub, grp, n1, n2, 9999, arm, wdir, extra)
    pw.opt(wheelOffset=0)
    pw.opt(axleBeams=[])


ax = axle_parts["F"]
wheels(ax, "F", [
    ("FL", "wheel_FL", "tire_FL", "fw1ll", "fw1l", "fa6l", -1,
     {"torqueCoupling:": "fa1", "torqueArm:": "fa2", "steerAxisUp:": "fa3l", "steerAxisDown:": "fa4l", "axleBeams": ["axle_FL"]}, 0),
    ("FR", "wheel_FR", "tire_FR", "fw1rr", "fw1r", "fa6r", 1,
     {"torqueCoupling:": "fa1", "torqueArm:": "fa2", "steerAxisUp:": "fa3r", "steerAxisDown:": "fa4r", "axleBeams": ["axle_FR"]}, 0),
], 0.29, 14000, 0)
ax = axle_parts["D"]
wheels(ax, "D", [
    ("RL1", "wheel_RL1", "tire_RL1", "dw1ll", "dw1l", "da3l", -1, {"torqueCoupling:": "da1l", "torqueArm:": "da2l", "axleBeams": ["axle_DL"]}, -0.155),
    ("RR1", "wheel_RR1", "tire_RR1", "dw1rr", "dw1r", "da3r", 1, {"torqueCoupling:": "da1r", "torqueArm:": "da2r", "axleBeams": ["axle_DR"]}, -0.155),
    ("RL2", "wheel_RL2", "tire_RL2", "dw1ll", "dw1l", "da3l", -1, {"torqueCoupling:": "da1l", "torqueArm:": "da2l", "axleBeams": ["axle_DL"]}, 0.155),
    ("RR2", "wheel_RR2", "tire_RR2", "dw1rr", "dw1r", "da3r", 1, {"torqueCoupling:": "da1r", "torqueArm:": "da2r", "axleBeams": ["axle_DR"]}, 0.155),
], 0.27, 10000, 15000)
ax = axle_parts["T"]
wheels(ax, "T", [
    ("TL", "wheel_TL", "tire_TL", "tw1ll", "tw1l", "ta3l", -1, {"torqueCoupling:": "ta1l", "torqueArm:": "ta2l", "axleBeams": ["axle_TL"]}, 0),
    ("TR", "wheel_TR", "tire_TR", "tw1rr", "tw1r", "ta3r", 1, {"torqueCoupling:": "ta1r", "torqueArm:": "ta2r", "axleBeams": ["axle_TR"]}, 0),
], 0.29, 10000, 0)

for key, groups in (("F", {"FL": ["wheel_FL", "tire_FL", "wheelhub_FL"], "FR": ["wheel_FR", "tire_FR", "wheelhub_FR"]}),
                    ("D", {"RL": ["wheel_RL1", "tire_RL1", "wheel_RL2", "tire_RL2", "wheelhub_DL"],
                           "RR": ["wheel_RR1", "tire_RR1", "wheel_RR2", "tire_RR2", "wheelhub_DR"]}),
                    ("T", {"TL": ["wheel_TL", "tire_TL", "wheelhub_TL"], "TR": ["wheel_TR", "tire_TR", "wheelhub_TR"]})):
    f = axle_parts[key].sec("flexbodies", ["mesh", "[group]:", "nonFlexMaterials"])
    for w, g in groups.items():
        f.add("%s_wheel_%s" % (P, w), g)

axle_parts["D"].sec("powertrain", ["type", "name", "inputName", "inputIndex"])
pt = axle_parts["D"].secs["powertrain"]
pt.add("differential", "differential_R", "driveshaft", 1,
       {"diffType": ["open", "locked"], "lockTorque": 1500000, "gearRatio": 2.92, "uiName": "Diferencial traseiro",
        "defaultVirtualInertia": 4, "friction": 20, "dynamicFriction": 0.008, "torqueLossCoef": 0.03})
pt.add("differential", "differential_RL", "differential_R", 1, {"diffType": "dually", "gearRatio": 1, "lockTorque": 2000000,
       "friction": 16, "dynamicFriction": 0.027, "uiName": "Rodado duplo esquerdo", "defaultVirtualInertia": 2})
pt.add("differential", "differential_RR", "differential_R", 2, {"diffType": "dually", "gearRatio": 1, "lockTorque": 2000000,
       "friction": 16, "dynamicFriction": 0.027, "uiName": "Rodado duplo direito", "defaultVirtualInertia": 2})
for w, diff, idx in (("RL1", "differential_RL", 1), ("RL2", "differential_RL", 2), ("RR1", "differential_RR", 1), ("RR2", "differential_RR", 2)):
    pt.add("shaft", "wheelaxle_" + w, diff, idx, {"connectedWheel": w, "uiName": "Semi-eixo " + w, "friction": 1})

# ================================================================== POWERTRAIN
eng = Part(P + "_engine", P + "_engine", "Scania DC13 450 cv Euro 6", 60000)
eng.d["powertrain"] = None
n = nodes_sec(eng)
n.opt(frictionCoef=0.5)
n.opt(nodeMaterial="|NM_METAL")
n.opt(collision=True)
n.opt(selfCollision=True)
n.opt(group=P + "_engine")
for nm, x, y, z in (("en1l", 0.35, 7.40, 0.75), ("en1r", -0.35, 7.40, 0.75), ("en2l", 0.35, 6.55, 0.75),
                    ("en2r", -0.35, 6.55, 0.75), ("en3l", 0.35, 7.40, 1.55), ("en3r", -0.35, 7.40, 1.55),
                    ("en4l", 0.35, 6.55, 1.55), ("en4r", -0.35, 6.55, 1.55)):
    node(eng, nm, x, y, z, 150, **({"isExhaust": "mainEngine"} if nm == "en4l" else {}))
n.opt(group=P + "_transmission")
for nm, x, y, z in (("tra1", 0, 5.95, 0.95), ("tra2l", 0.20, 6.15, 0.68), ("tra2r", -0.20, 6.15, 0.68),
                    ("tra3l", 0.18, 6.20, 1.20), ("tra3r", -0.18, 6.20, 1.20)):
    node(eng, nm, x, y, z, 80)
n.opt(group="")
b = beams_sec(eng)
b.opt(**BEAM_RESET)
b.opt(beamSpring=20001000, beamDamp=5000, beamDeform=250000, beamStrength="FLT_MAX")
en = ["en1l", "en1r", "en2l", "en2r", "en3l", "en3r", "en4l", "en4r"]
for i in range(8):
    for j in range(i + 1, 8):
        beam(eng, en[i], en[j])
tra = ["tra1", "tra2l", "tra2r", "tra3l", "tra3r"]
for i in range(5):
    for j in range(i + 1, 5):
        beam(eng, tra[i], tra[j])
for t in tra:
    for e in ("en2l", "en2r", "en4l", "en4r"):
        beam(eng, t, e)
b.opt(beamSpring=4001000, beamDamp=2500, beamDeform=60000, beamStrength=400000)
beam(eng, "en1l", "f12l", name="engine")
beam(eng, "en1r", "f12r")
for e, ts_ in (("en1l", ["f13l", "f12ll", "f13ll"]), ("en1r", ["f13r", "f12rr", "f13rr"]),
               ("en2l", ["f11l", "f12l", "f11ll"]), ("en2r", ["f11r", "f12r", "f11rr"]),
               ("en3l", ["m12l", "m13l"]), ("en3r", ["m12r", "m13r"]), ("en4l", ["m11l", "m12l"]), ("en4r", ["m11r", "m12r"])):
    attach(eng, e, ts_)
for t, ts_ in (("tra2l", ["f11l", "f10l"]), ("tra2r", ["f11r", "f10r"]), ("tra1", ["f11l", "f11r"])):
    attach(eng, t, ts_)

# ---- Scania K 450 6x2 Euro 6: DC13 164 (450 cv) + Opticruise GRS895R + retarder R4100 (pesquisa 12/11/2026)
# Curva liquida no volante (Nm), oficial de 900 a 1800 rpm (grafico Scania K-chassis HF Travel), resto estimado.
DC13_TORQUE = [(600, 1250), (700, 1650), (800, 2050), (900, 2350), (1000, 2350), (1100, 2350), (1200, 2350),
               (1300, 2350), (1400, 2255), (1500, 2105), (1600, 1975), (1700, 1860), (1800, 1755), (1900, 1640),
               (2000, 1450), (2100, 1100), (2200, 600), (2300, 150)]
ENG_FRICTION, ENG_DYN_FRICTION = 37, 0.1          # Nm e Nm/(rad/s): o jogo desconta isso da tabela
TURBO_WG = (33, 34)                                # psi; alvo do wastegate = media = 33,5 psi
# turbo: rpm -> (eficiencia, fator de exaustao); o torque com turbo = tabela x (1 + 0,06 x psi x eficiencia)
TURBO_DEF = [(0, 0.17, 0.10), (250, 0.17, 0.10), (500, 0.63, 0.46), (650, 0.78, 0.77), (800, 0.84, 0.89),
             (1000, 0.86, 0.90), (1200, 0.86, 0.90), (1400, 0.86, 0.91), (1600, 0.86, 0.92), (1800, 0.86, 0.93),
             (2000, 0.86, 0.94), (2200, 0.86, 0.94), (2400, 0.80, 0.94)]
# pressao do turbo medida no jogo a plena carga em regime (psi por rpm); calibrada em 12/11/2026
TURBO_PSI_MEDIDO = [(600, 33.5), (2400, 33.5)]


def _interp(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return tab[-1][1]


def _base_torque():
    """Tabela 'torque' do jbeam (antes do turbo) que reproduz a curva DC13_TORQUE liquida no jogo."""
    eff = [(r, e) for r, e, _ in TURBO_DEF]
    rows = [["rpm", "torque"], [0, 0], [300, 450]]
    for rpm, t in DC13_TORQUE + [(2400, 0)]:
        fr = ENG_FRICTION + ENG_DYN_FRICTION * rpm * math.pi / 30 if t > 0 else 0
        mult = 1 + 0.06 * _interp(TURBO_PSI_MEDIDO, rpm) * _interp(eff, rpm)
        rows.append([rpm, round((t + fr) / mult)])
    return rows


eng.d["powertrain"] = [["type", "name", "inputName", "inputIndex"], ["combustionEngine", "mainEngine", "dummy", 0]]
eng.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                      ["$somMotorG8", "range", "dB", "Engine", -3, -15, 0, "Volume do motor (DC13)", "Volume do motor e do escape.", {"stepDis": 1}],
                      ["$somEstouroG8", "range", "dB", "Engine", -4, -12, 6, "Estouro do diesel (DC13)", "Ganho dos medios e agudos (estouro da combustao).", {"stepDis": 1}]]
eng.d["mainEngine"] = {
    "torque": _base_torque(),
    # freio-motor de escape (Scania: 242 kW a 2.400 rpm, cerca de 960 Nm); comandado pelo g8_retarder
    "torqueCompressionBrake": [["rpm", "torque"], [0, 0], [600, 150], [1000, 330], [1400, 530], [1800, 720],
                               [2200, 880], [2400, 960], [2700, 1000]],
    "idleRPM": 600, "maxRPM": 2400, "revLimiterRPM": 2200, "revLimiterType": "soft", "revLimiterSmoothOvershootRPM": 60,
    "inertia": 2.5, "friction": ENG_FRICTION, "dynamicFriction": ENG_DYN_FRICTION,
    "engineBrakeTorque": 140, "idleRPMRoughness": 60,
    "burnEfficiency": [[0, 0.20], [0.1, 0.25], [0.3, 0.32], [0.4, 0.46], [0.7, 0.44], [1, 0.42]],
    "energyStorage": "mainTank", "requiredEnergyType": "diesel",
    "particulates": 0.05, "instantAfterFireCoef": 0, "sustainedAfterFireCoef": 0,
    "thermalsEnabled": False, "maxTorqueRating": 4000, "maxOverTorqueDamage": 1500,
    "torqueReactionNodes:": ["en1l", "en1r", "en3l"], "breakTriggerBeam": "engine", "uiName": "Scania DC13",
    "soundConfig": "soundConfig", "soundConfigExhaust": "soundConfigExhaust",
    "starterSample": "event:>Engine>Starter>i6dt_12800cc_stock_2014_01_mn_eng",
    "starterSampleExhaust": "event:>Engine>Starter>i6dt_12800cc_stock_2014_01_mn_exh",
    "shutOffSampleEngine": "event:>Engine>Shutoff>i6dt_12800cc_stock_2014_01_mn_eng",
    "shutOffSampleExhaust": "event:>Engine>Shutoff>i6dt_12800cc_stock_2014_01_mn_exh",
    "starterVolume": 0.87, "starterVolumeExhaust": 0.87, "shutOffVolumeEngine": 0.87, "shutOffVolumeExhaust": 0.87,
    "starterThrottleKillTime": 0.8, "idleRPMStartRate": 0.7, "idleRPMStartCoef": 0.8,
    "turbocharger": "turbocharger",
}
eng.d["turbocharger"] = {
    "hissLoopEvent": "event:>Vehicle>Forced_Induction>Turbo_04>turbo_hiss",
    "whineLoopEvent": "event:>Vehicle>Forced_Induction>turbo_semi_01>turbo_spin",
    "bovEnabled": False, "bovSoundVolumeCoef": 0.0, "hissVolumePerPSI": 0.02,
    "whineVolumePer10kRPM": 0.05, "whinePitchPer10kRPM": 0.135,
    "wastegateStart": TURBO_WG[0], "wastegateLimit": TURBO_WG[1], "maxExhaustPower": 2000,
    "backPressureCoef": 0.000005, "frictionCoef": 20.5, "inertia": 2.5, "damageThresholdTemperature": 750,
    "pressurePSI": [[0, 0], [15000, 0], [30000, 5], [60000, 13], [90000, 22], [120000, 37], [150000, 45],
                    [200000, 60], [250000, 75], [300000, 90]],
    "engineDef": [list(r) for r in TURBO_DEF],
}
# som: eventos FMOD gravados do 12,8 L I6 de 2014 (o mesmo do percheron), EQ e sliders do mi5 (aprovados pelo usuario)
eng.d["soundConfig"] = {"sampleName": "i6dt_12800cc_stock_2014_01_mn_eng", "mainGain": "$somMotorG8",
                        "onLoadGain": 1.0, "offLoadGain": 0.7, "maxLoadMix": 1.0, "minLoadMix": 0.0,
                        "lowShelfGain": 8, "lowShelfFreq": 160, "highShelfGain": "$somEstouroG8", "highShelfFreq": 1000,
                        "eqLowGain": 0, "eqLowFreq": 250, "eqLowWidth": 0.1, "eqHighGain": 0, "eqHighFreq": 1600,
                        "eqHighWidth": 0.1, "fundamentalFrequencyCylinderCount": 6, "eqFundamentalGain": 0}
eng.d["soundConfigExhaust"] = {"sampleName": "i6dt_12800cc_stock_2014_01_mn_exh", "mainGain": "$somMotorG8",
                               "onLoadGain": 1.0, "offLoadGain": 0.35, "maxLoadMix": 1.0, "minLoadMix": 0,
                               "lowShelfGain": 0, "lowShelfFreq": 110, "highShelfGain": 0, "highShelfFreq": 3000,
                               "eqLowGain": 0, "eqLowFreq": 120, "eqLowWidth": 0.1, "eqHighGain": 0,
                               "eqHighFreq": 2400, "eqHighWidth": 0.1,
                               "fundamentalFrequencyCylinderCount": 6, "eqFundamentalGain": 0}

# Opticruise GRS895R (12 marchas, sem conversor): embreagem + caixa manual que troca sozinha no modo Arcade.
# gearRatios: [Re2, Re1, N, 1..12]; a re ao lado do 0 e a R1 (11,00), a da esquerda a R2 (8,91).
GRS895R = [-8.91, -11.00, 0, 11.32, 9.16, 7.21, 5.83, 4.63, 3.75, 3.02, 2.44, 1.92, 1.56, 1.24, 1.00]


def _per_gear(fwd, rev=0):
    """lista por marcha no formato do manualGearbox: [R2, R1, N, 1..12]"""
    return [rev, rev, 0] + list(fwd)


trans = Part(P + "_transmission", P + "_transmission", "Scania Opticruise GRS895R 12 marchas + retarder", 30000)
trans.d["powertrain"] = [["type", "name", "inputName", "inputIndex"],
                         ["frictionClutch", "clutch", "mainEngine", 1],
                         ["manualGearbox", "gearbox", "clutch", 1],
                         ["differential", "transOutput", "gearbox", 1,
                          {"diffType": "locked", "lockTorque": 50000, "friction": 0.44, "dynamicFriction": 0.00048,
                           "torqueLossCoef": 0.012, "uiName": "Saida do cambio", "defaultVirtualInertia": 0.1}],
                         ["hydrodynamicRetarder", "retarder", "transOutput", 2],
                         ["torsionReactor", "torsionReactorR", "transOutput", 1, {}],
                         ["shaft", "driveshaft", "torsionReactorR", 1, {"uiName": "Cardan", "electricsName": "driveshaft", "friction": 1}]]
trans.d["torsionReactorR"] = {"torqueReactionNodes:": ["en1l", "en1r", "en3l"]}
trans.d["clutch"] = {"uiName": "Embreagem", "additionalEngineInertia": 2.0, "clutchMass": 18,
                     "clutchFreePlay": 0.2, "lockSpringCoef": 0.8, "lockDampRatio": 0.05}
trans.d["gearbox"] = {"uiName": "Opticruise", "gearRatios": GRS895R,
                      "friction": 5.9, "dynamicFriction": 0.00582, "torqueLossCoef": 0.014, "gearboxNode:": ["tra1"],
                      "gearWhineCoefsInput": _per_gear([0.20, 0.20, 0.19, 0.19, 0.18, 0.18, 0.17, 0.17, 0.16, 0.16, 0.15, 0.15], 0.45),
                      "gearWhineCoefsOutput": _per_gear([0.60, 0.55, 0.50, 0.45, 0.42, 0.40, 0.38, 0.36, 0.34, 0.32, 0.30, 0.30]),
                      "gearWhineInputEvent": "event:>Vehicle>Transmission>industrial_01>twine_in",
                      "gearWhineOutputEvent": "event:>Vehicle>Transmission>industrial_01>twine_out",
                      "forwardInputPitchCoef": 1.4, "forwardOutputPitchCoef": 0.8,
                      "gearWhineInputPitchCoefSmoothing": 75, "gearWhineOutputPitchCoefSmoothing": 75,
                      "gearWhineInputVolumeCoefSmoothing": 20, "gearWhineOutputVolumeCoefSmoothing": 20}
# retarder Scania R4100: 4.100 Nm no cardan, rotor a 2,035x o cardan (patamar 2.015 Nm no rotor), limite ~500 kW
trans.d["retarder"] = {"gearRatio": 0.4914, "strengthSmoothing": 10, "torqueDropOffRange": 500, "coolantEnergyCoef": 1,
                       "brakeTorque": [["rpm", "torque"], [0, 0], [200, 46], [400, 185], [600, 410], [800, 718],
                                       [1000, 1107], [1200, 1538], [1400, 1896], [1500, 2015], [2370, 2015],
                                       [2600, 1837], [3000, 1592], [3500, 1364], [4000, 1194], [5000, 955],
                                       [6000, 796], [7000, 682], [8000, 597]]}
trans.d["controller"] = [["fileName"], ["g8_retarder", {"name": "retarderControl"}]]
trans.d["retarderControl"] = {"controlledRetarder": "retarder", "controlledEngine": "mainEngine", "stages": 5,
                              "brakePedalRange": 0.3, "minSpeed": 3, "exhaustBrakeFromStage": 1}
_up_lo = [1250, 1250, 1250, 1300, 1300, 1300, 1350, 1350, 1350, 1350, 1350, 1350]
_up_hi = [1750, 1800, 1850, 1850, 1900, 1900, 1900, 1900, 1900, 1900, 1900, 1900]
_dn_lo = [0, 750, 800, 850, 850, 900, 900, 900, 950, 950, 950, 950]
_dn_hi = [0, 1050, 1100, 1150, 1200, 1250, 1250, 1300, 1300, 1300, 1300, 1300]
trans.d["vehicleController"] = {
    "clutchLaunchStartRPM": 450, "clutchLaunchTargetRPM": 300, "clutchInRate": 12, "clutchOutRate": 8,
    "transmissionShiftDelay": 0.15, "transmissionGearChangeDelay": 0.6, "neutralSelectionDelay": 0.5,
    "revMatchThrottle": 0.3, "calculateOptimalLoadShiftPoints": False,
    "lowShiftUpRPM": _per_gear(_up_lo), "highShiftUpRPM": _per_gear(_up_hi),
    "lowShiftDownRPM": _per_gear(_dn_lo), "highShiftDownRPM": _per_gear(_dn_hi),
    "topSpeedLimit": 27.8,   # limitador de fabrica de 100 km/h (m/s)
}
trans.d["actionsEnabled"] = [["id"], ["g8dd_retarder_up"], ["g8dd_retarder_down"], ["g8dd_retarder_modo"],
                             ["increaseRetarderLevel"], ["decreaseRetarderLevel"]]

fuel = Part(P + "_fueltank", P + "_fueltank", "Tanque de diesel 600 L", 3000)
fuel.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                       ["$fuel", "range", "L", "Chassis", 600, 0, 600, "Combustivel", "Volume inicial de diesel", {"stepDis": 10}]]
fuel.d["energyStorage"] = [["type", "name"], ["fuelTank", "mainTank"]]
fuel.d["mainTank"] = {"energyType": "diesel", "fuelCapacity": 600, "startingFuelCapacity": "$fuel",
                      "fuel": {"[engineGroup]:": ["fuel"]}, "breakTriggerBeam": "fuelTank"}
n = nodes_sec(fuel)
n.opt(collision=False)
n.opt(selfCollision=False)
n.opt(nodeMaterial="|NM_PLASTIC")
n.opt(group="")
n.opt(engineGroup=["fuel"])
n.opt(chemEnergy=50, burnRate=1.2, flashPoint=220, vaporPoint=95, specHeat=0.03, selfIgnitionCoef=0.2,
      smokePoint=220, containerBeam="fuelTank")
for nm, x, y in (("ft1", 0.9, -0.55), ("ft2", -0.9, -0.55), ("ft3", 0.0, -0.55)):
    node(fuel, nm, x, y, 0.62, 0.5)
n.opt(engineGroup="")
n.opt(chemEnergy=False, burnRate=False, flashPoint=False, vaporPoint=False, specHeat=False,
      selfIgnitionCoef=False, smokePoint=False, containerBeam=False)
b = beams_sec(fuel)
b.opt(**BEAM_RESET)
b.opt(beamSpring=100000, beamDamp=200, beamDeform=12000, beamStrength=73000)
attach(fuel, "ft1", ["f05l", "f05ll", "f06l", "f06ll", "m05l"])
attach(fuel, "ft2", ["f05r", "f05rr", "f06r", "f06rr", "m05r"])
attach(fuel, "ft3", ["f05l", "f05r", "f06l", "f06r", "m05l", "m05r"])
b.opt(beamSpring=200, beamDamp=10, beamDeform=60, beamStrength=100)
beam(fuel, "f05ll", "f07l", name="fuelTank", containerBeam="fuelTank")

# ================================================================== LIGHTS (common LED emitters)
lights = Part(P + "_lights", P + "_lights", "Iluminacao LED", 2000)
L = []   # (slot, part, desc, vars)


def light(slot, part, desc, electric, pos, rot, ref, pattern=None):
    v = {"$electric": electric, "$nodeRef": ref[0], "$nodeX": ref[1], "$nodeY": ref[2], "$deformGroup": "",
         "$posX": r3(pos[0]), "$posY": r3(pos[1]), "$posZ": r3(pos[2]), "$rotX": rot[0], "$rotY": rot[1], "$rotZ": rot[2]}
    if pattern:
        v["$lightPattern"] = pattern
    L.append([slot, [part], [], part, desc, {"coreSlot": True, "variables": v}])


FR = ("f00l", "f00ll", "f01l")
FRr = ("f00r", "f00rr", "f01r")
RE = ("f13l", "f13ll", "f12l")
REr = ("f13r", "f13rr", "f12r")
# emitters sit just outside the lens meshes so the lenses do not shadow them
for sgn, s, ref in ((1, "L", FR), (-1, "R", FRr)):
    rr = RE if sgn > 0 else REr
    light("%s_lowbeam_%s" % (P, s), "led_headlight_white_25W", "Farol baixo " + s, "lowhighbeam",
          (sgn * 1.10, -6.01, 0.90), (-1.0, 0, 180), ref, "LHD")
    light("%s_highbeam_%s" % (P, s), "led_headlight_white_30W", "Farol alto " + s, "highbeam",
          (sgn * 1.15, -5.93, 0.51), (0, 0, 180), ref)
    light("%s_signal_F_%s" % (P, s), "led_modern_amber_5W", "Seta dianteira " + s, "signal_" + s,
          (sgn * 1.05, -6.02, 0.82), (0, 0, 180), ref)
    light("%s_tail_%s" % (P, s), "led_modern_red_1W", "Lanterna " + s, "lowhighbeam",
          (sgn * 1.18, 7.82, 1.45), (0, 0, 0), rr)
    light("%s_brake_%s" % (P, s), "led_modern_red_5W", "Freio " + s, "brakelights",
          (sgn * 1.02, 7.84, 0.96), (0, 0, 0), rr)
    light("%s_signal_R_%s" % (P, s), "led_modern_amber_5W", "Seta traseira " + s, "signal_" + s,
          (sgn * 1.22, 7.80, 1.18), (0, 0, 0), rr)
    light("%s_reverse_%s" % (P, s), "led_modern_white_5W", "Luz de re " + s, "reverse",
          (sgn * 1.20, 7.82, 1.05), (0, 0, 0), rr)
lights.d["slots2"] = [["name", "allowTypes", "denyTypes", "default", "description"]] + L

# ================================================================== SKINS
skin_objs = []
for pname, label, s in skin_parts:
    sp = Part(pname, "paint_design", label, 500)
    sp.d["information"]["authors"] = "Pedro Fernandes (Skins PBSU/R)"
    sp.d["globalSkin"] = s
    skin_objs.append(sp)

# ================================================================== SPRINGS (preload from static load)
sprung = {k: v for k, v in node_mass.items() if k not in unsprung}
# unsprung: axle nodes + hubs + generated wheel nodes (approx 16*2*2.5 + 16*2*1.3 per wheel)
wheel_mass = 16 * 2 * 2.5 + 16 * 2 * 1.3
FUEL_KG, FUEL_Y, FUEL_Z = 510.0, -0.55, 0.62   # full tank: the game adds this mass to the fuel nodes
M = sum(sprung.values()) + FUEL_KG
cy = (sum(node_mass[k] * nodes_pos[k][1] for k in sprung) + FUEL_KG * FUEL_Y) / M
cz = (sum(node_mass[k] * nodes_pos[k][2] for k in sprung) + FUEL_KG * FUEL_Z) / M
K = {"F": 205000, "D": 200000, "T": 105000}
yR = (AX_D * K["D"] + AX_T * K["T"]) / (K["D"] + K["T"])
FF = M * 9.81 * (yR - cy) / (yR - AX_F)
FRg = M * 9.81 - FF
load = {"F": FF / 2, "D": FRg * K["D"] / (K["D"] + K["T"]) / 2, "T": FRg * K["T"] / (K["D"] + K["T"]) / 2}
spring_info = {}
for part_, seat, top, key in spring_rows:
    Lb = dist(seat, top)
    k = K[key]
    pre = 1 + load[key] / (k * Lb)
    c = 2 * 0.25 * math.sqrt(k * load[key] / 9.81)
    b = beams_sec(part_)
    b.opt(beamPrecompression=1, beamType="|NORMAL", beamLongBound=1, beamShortBound=1)
    b.opt(beamSpring=k, beamDamp=300, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
    beam(part_, seat, top, beamPrecompression=round(pre, 4), beamPrecompressionTime=0.5)
    b.opt(beamType="|BOUNDED", beamLongBound=0.25, beamShortBound=0.6, beamSpring=0, beamDamp=round(c),
          beamLimitSpring=5001000, beamLimitDamp=1000, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
    beam(part_, seat, top, beamDampRebound=round(1.5 * c), dampCutoffHz=500)
    b.opt(beamType="|SUPPORT", beamLongBound=2, beamSpring=10001000, beamDamp=500, beamDeform=300000,
          beamStrength=2000000)
    beam(part_, seat, top, beamPrecompression=0.72)
    b.opt(**BEAM_RESET)
    spring_info[key] = {"len": round(Lb, 3), "k": k, "load_N": round(load[key]), "precomp": round(pre, 3), "damp": round(c)}

# ================================================================== MAIN PART FILL
main.d["slots2"] = [
    ["name", "allowTypes", "denyTypes", "default", "description"],
    [P + "_body", [P + "_body"], [], P + "_body", "Carroceria", {"coreSlot": True}],
    [P + "_axle_F", [P + "_axle_F"], [], P + "_axle_F", "Eixo dianteiro", {"coreSlot": True}],
    [P + "_axle_D", [P + "_axle_D"], [], P + "_axle_D", "Eixo de tracao", {"coreSlot": True}],
    [P + "_axle_T", [P + "_axle_T"], [], P + "_axle_T", "Terceiro eixo", {"coreSlot": True}],
    [P + "_engine", [P + "_engine"], [], P + "_engine", "Motor", {"coreSlot": True}],
    [P + "_transmission", [P + "_transmission"], [], P + "_transmission", "Cambio", {"coreSlot": True}],
    [P + "_fueltank", [P + "_fueltank"], [], P + "_fueltank", "Tanque", {"coreSlot": True}],
    [P + "_lights", [P + "_lights"], [], P + "_lights", "Iluminacao"],
    ["paint_design", ["paint_design"], [], default_skin_part, "Pintura"],
    ["soundscape_horn", ["soundscape_horn"], [], "soundscape_horn_12", "Buzina"],
]
main.d["refNodes"] = [["ref:", "back:", "left:", "up:", "leftCorner:", "rightCorner:"],
                      ["f04r", "f05r", "f04l", "refup", "f00ll", "f00rr"]]
main.d["cameraExternal"] = {"distance": 17, "distanceMin": 6, "offset": {"x": 0, "y": 0.8, "z": 2.2}, "fov": 65}
main.d["cameraChase"] = {"distance": 17, "distanceMin": 10, "defaultRotation": {"x": 0, "y": -12, "z": 0},
                         "offset": {"x": 0, "y": 0.8, "z": 2.6}, "fov": 65}
main.d["scaledragCoef"] = 1
main.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                       ["$brakestrength", "range", "", "Brakes", 1, 0.6, 1.0, "Forca de freio", "Multiplicador do torque de freio", {"minDis": 60, "maxDis": 100}],
                       ["$tirepressure", "range", "psi", "Wheels", 110, 60, 130, "Pressao dos pneus", "Pressao relativa", {}],
                       ["$headlightPitchComp", "range", "degree", "Headlights", 0, -3, 3, "Inclinacao do farol", "Ajuste do facho", {"minDis": -3, "maxDis": 3}]]
main.d["controller"] = [["fileName"], ["vehicleController", {}]]
main.d["input"] = {"FFBcoef": 3}

# ================================================================== WRITE
def write(fname, parts):
    txt = "{\n" + ",\n".join(p.render() for p in parts) + "\n}\n"
    json.loads(txt)   # strict JSON sanity check (jbeam is a superset)
    with open(os.path.join(veh_dir, fname), "w", encoding="utf-8") as f:
        f.write(txt)


write(P + ".jbeam", [main, body, lights])
write(P + "_suspension.jbeam", [axle_parts["F"], axle_parts["D"], axle_parts["T"]])
write(P + "_powertrain.jbeam", [eng, trans, fuel])
write(P + "_skins.jbeam", skin_objs)
total = sum(node_mass.values()) + 8 * wheel_mass
print(json.dumps({"nodes": len(nodes_pos), "sprung_mass": round(M), "total_mass_est": round(total),
                  "cg_y": round(cy, 2), "cg_z": round(cz, 2), "springs": spring_info,
                  "beams": {p.name: len(p.secs["beams"].rows) for p in [main, body, lights, eng, fuel] + list(axle_parts.values()) if "beams" in p.secs}}, indent=1))
