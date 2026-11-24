"""Generate the G8 1800 DD jbeam files (BeamNG coords: +x left, -y forward, +z up)."""
import sys, os, json, math, re, copy

meta_path, glow_path, veh_dir, veh = sys.argv[1:5]
meta = json.load(open(meta_path, encoding="utf-8"))
glow = json.load(open(glow_path, encoding="utf-8"))
P = "g8dd"
AUTH = "Possato Jr, DOIDIN MODS, LC3D Mods, EdsonV12 (modelo PBSU) / conversao BeamNG"

# ------------------------------------------------------------------ helpers
nodes_pos = {}
node_mass = {}
node_opt = {}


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
    node_opt[name] = o
    row.append(o)
    nodes_sec(part).add(*row)


beam_pairs = set()


def beam(part, a, b, **opts):
    assert a in nodes_pos and b in nodes_pos, (a, b)
    beam_pairs.add(frozenset((a, b)))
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
# Real vehicle (Scania K 410/450 6x2 + Paradiso G8 1800 DD, Brazilian spec; see LEIA-ME):
#   tag axle rigid (not steered); 295/80 R22.5 on all axles; air suspension with levelling.
X_RAIL = 0.48
Z_WHEEL = 0.475            # wheel centre height in the 3D model (ride height)
R_TIRE = 0.52              # 295/80 R22.5 (loaded ~0.49, rolling 0.508); the mesh tyre is r 0.535
AX_F, AX_D, AX_T = -3.31, 3.46, 4.875      # axle positions of the 3D model
# target masses (kg), empty with full fuel (real: F ~6.0 t, D ~7.2 t, T ~4.0 t, 17.2 t)
TARGET_TOTAL = 17200.0
TARGET_AXLE_F = 6000.0
# full passenger + luggage load (real gross ~21.5 t: F 7.0, D 9.3, T 5.2)
LOAD_TOTAL = 4300.0
LOAD_AXLE_F = 1000.0
# air bag areas (m2): drive/tag share of the rear load follows the area (one circuit per side)
BAG_A = {"F": 0.070, "D": 0.053, "T": 0.060}
# anti-roll stiffness per axle (Nm/rad of body roll); bags give only ~0.2 MNm/rad
ARB_ROLL = {"F": 400000.0, "D": 460000.0, "T": 150000.0}   # tuned in game: ~5 deg/g transient body roll
# suspension natural frequency target and damping ratio (real: 1.0-1.3 Hz, zeta ~0.3)
ZETA = 0.30
# steering (real: inner 52 deg, outer ~44 deg, wheel ~950 deg lock to lock)
STEER_INNER_DEG = 52.0
STEER_WHEEL_LOCK = 950     # steeringWheelLock is HALF the range (electrics.steering = +-950 deg), but the game also
                           # scales the pad/keyboard steering rate by 450/lock; 950 keeps the slow heavy-vehicle rate
                           # (vanilla citybus/semi use 900).  The steering wheel PROP turns at half of it (PROP_DEF
                           # multiplier -0.5) so the wheel showed ~950 deg lock to lock (14/11/2026); the user asked for the real
                           # coach wheel: PROP multiplier -1.0 = 1900 deg lock to lock, ~2.6 turns each side
ACKERMANN_DEG = 6.5
CASTER_DEG = 5.5
STEER_TRIM = 0.0003            # drag link trim measured in game (centres the wheels under load)
STEER_TRIM_MM = -0.000035      # extra drag link trim per mm of $alturaRodagem: measured 14/11/2026, without it the bus
                               # pulled right with the suspension raised (R 1.8 km at +40 mm, 50 km/h) and left lowered
STEER_SIGN = -1             # torsionHydro inputFactor: picks which way +steering_input turns the pitman

# body stations: name id, y, kind (face0/front/normal/edge/arch/rear)
#   the 14 original stations keep their ids 00..13; the ones in between are 00a, 01a ...
STATIONS = [
    ("00", -6.02, "front"), ("00a", -5.72, "front"), ("01", -5.45, "front"), ("01a", -5.00, "normal"),
    ("02", -4.55, "normal"), ("02a", -3.95, "normal"), ("03", AX_F, "arch"), ("03a", -2.70, "normal"),
    ("04", -2.20, "normal"), ("04a", -1.65, "normal"), ("05", -1.10, "normal"), ("05a", -0.55, "normal"),
    ("06", 0.00, "normal"), ("06a", 0.55, "normal"), ("07", 1.10, "normal"), ("07a", 1.68, "normal"),
    ("08", 2.25, "normal"), ("08a", 2.85, "normal"), ("09", AX_D, "arch"), ("09a", 4.17, "arch"),
    ("10", AX_T, "arch"), ("10a", 5.48, "normal"), ("11", 6.10, "normal"), ("11a", 6.55, "normal"),
    ("12", 7.00, "normal"), ("13", 7.74, "rear"),
]
NS = len(STATIONS)
# front face line of the 3D model (y, z) seen from the side, centre of the windscreen
FACE = [(-6.06, 1.85), (-5.98, 2.05), (-5.90, 2.40), (-5.80, 2.65), (-5.66, 3.00), (-5.42, 3.40),
        (-5.24, 3.60), (-5.13, 3.80), (-4.95, 3.95), (-4.70, 4.10)]
Z_SILL, Z_K, Z_B, Z_M, Z_U, Z_R, Z_T = 0.40, 0.80, 1.32, 2.30, 2.95, 3.90, 4.03
X_WALL, X_ROOF, X_TOP, X_UF = 1.29, 1.18, 0.60, 0.55
Z_ARCH_SILL, Z_ARCH_RAIL, Z_ARCH_RAIL_TOP, Z_ARCH_B = 1.20, 1.00, 1.30, 1.75
# lower deck windows (y range) and upper deck windows: their quads get glass X beams
WIN_LOW = (-2.40, 2.05)
WIN_UP = (-5.10, 7.40)


def interp(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return tab[-1][1]


def sid(i):
    return STATIONS[i][0]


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
# Monocoque coach shell: two-chord frame rails (f = bottom chord, k = top chord at x +-0.48), sills f..ll,
# side walls (k..ll lower skirt, b lower window sill, m belt = upper floor edge, u upper window sill,
# r roof edge), upper floor diaphragm (m + n), roof (r + t).  Mass sits in the frame; the skin is light.
# Stations every 0.3-0.7 m; the original 14 keep their ids (00..13), the new ones are 00a, 01a ...
body = Part(P + "_body", P + "_body", "Carroceria G8 1800 DD", 300000)
ns = nodes_sec(body)
ns.opt(frictionCoef=0.5)
ns.opt(nodeMaterial="|NM_METAL")
ns.opt(collision=True)
ns.opt(selfCollision=True)
ns.opt(group=P + "_body")
ROW_KG = {"fll": 35, "fl": 45, "kll": 22, "kl": 35, "b": 12, "m": 22, "n": 18, "u": 12, "r": 12, "t": 10}
body_nodes = []          # (name, base weight) of shell nodes; final weights are set after all masses are known
station_rows = []        # per station: {row: (x, z)} on the left side (right is mirrored)
for i, (s, y, kind) in enumerate(STATIONS):
    arch = kind == "arch"
    end = i in (0, NS - 1)
    xw = {0: 1.20, 1: 1.26, NS - 1: 1.24}.get(i, X_WALL)
    xr = {0: 1.05, 1: 1.10, 2: 1.14, NS - 1: 1.10}.get(i, X_ROOF)
    if kind == "front":
        zface = interp(FACE, y)
        zr = zt = zface
        zm = min(Z_M, zface - 0.25)
    else:
        zr, zt, zm = (3.85, 3.95, Z_M) if kind == "rear" else (Z_R, Z_T, Z_M)
    rows = {}
    din = 0.0
    rows["fll"] = (xw, Z_ARCH_SILL if arch else Z_SILL, 0.0)
    rows["fl"] = (X_RAIL, Z_ARCH_RAIL if arch else Z_SILL, din)
    if not arch:
        rows["kll"] = (xw, Z_K, 0.0)
    rows["kl"] = (X_RAIL, Z_ARCH_RAIL_TOP if arch else Z_K, din)
    zb = Z_ARCH_B if arch else Z_B
    if zm - zb >= 0.25:
        rows["b"] = (xw, zb, 0.0)
    rows["m"] = (xw, zm, 0.0)
    rows["n"] = (X_UF, zm, din)
    if zr - 0.25 >= Z_U:
        rows["u"] = (xw, Z_U, 0.0)
    rows["r"] = (xr, zr, 0.0)
    rows["t"] = (X_TOP, zt, 0.0)
    station_rows.append(rows)
    for row, (x, z, dy) in rows.items():
        w = ROW_KG[row] * (0.8 if end else 1.0)
        if row in ("fll", "kll"):
            names = [(row[0] + s + "ll", x), (row[0] + s + "rr", -x)]
        else:
            names = [(row[0] + s + "l", x), (row[0] + s + "r", -x)]
        for nm, xx in names:
            node(body, nm, xx, y + dy, z, w)
            body_nodes.append((nm, w))
ns.opt(group="")
node(body, "refup", -X_RAIL, AX_F + 1.11, 1.00, 5, collision=False, selfCollision=False)


def bn(i, row, side):
    """body node name at station i, row key, side 'l'/'r' (None if that station has no such row)"""
    if row not in station_rows[i]:
        return None
    s = sid(i)
    if row in ("fll", "kll"):
        return row[0] + s + ("ll" if side == "l" else "rr")
    return row[0] + s + side


WALL = ["fll", "kll", "b", "m", "u", "r"]       # side wall polyline, bottom -> top


def wall_line(i, side):
    return [bn(i, r, side) for r in WALL if bn(i, r, side)]


def B(a, b_, **o):
    if a and b_ and a != b_:
        beam(body, a, b_, **o)


bs = beams_sec(body)
bs.opt(**BEAM_RESET)
# ---- frame: rails (two-chord truss), sills, floor cross members -- never breaks
bs.opt(deformLimitExpansion=1.1)
bs.opt(beamSpring=25001000, beamDamp=2000, beamDeform=280000, beamStrength="FLT_MAX")
FRAME_ROWS = ["fll", "fl", "kll", "kl"]
for i in range(NS):
    for sd in ("l", "r"):
        B(bn(i, "fll", sd), bn(i, "fl", sd))
        B(bn(i, "fl", sd), bn(i, "kl", sd))
        B(bn(i, "fll", sd), bn(i, "kll", sd) or bn(i, "kl", sd))
        B(bn(i, "kll", sd), bn(i, "kl", sd))
        B(bn(i, "fll", sd), bn(i, "kl", sd))
    B(bn(i, "fl", "l"), bn(i, "fl", "r"))
    B(bn(i, "kl", "l"), bn(i, "kl", "r"))
    B(bn(i, "fl", "l"), bn(i, "kl", "r"))
    B(bn(i, "fl", "r"), bn(i, "kl", "l"))
for i in range(NS - 1):
    for sd in ("l", "r"):
        for row in FRAME_ROWS:
            a, c = bn(i, row, sd), bn(i + 1, row, sd)
            if row == "kll":
                a = a or bn(i, "fll", sd)
                c = c or bn(i + 1, "fll", sd)
            B(a, c)
        # rail webs and floor diagonals
        B(bn(i, "fl", sd), bn(i + 1, "kl", sd))
        B(bn(i, "kl", sd), bn(i + 1, "fl", sd))
        B(bn(i, "fll", sd), bn(i + 1, "fl", sd))
        B(bn(i, "fl", sd), bn(i + 1, "fll", sd))
    B(bn(i, "fl", "l"), bn(i + 1, "fl", "r"))
    B(bn(i, "fl", "r"), bn(i + 1, "fl", "l"))
    B(bn(i, "kl", "l"), bn(i + 1, "kl", "r"))
    B(bn(i, "kl", "r"), bn(i + 1, "kl", "l"))
# rail bending rigidifiers (skip one station)
bs.opt(beamSpring=10001000, beamDamp=1000, beamDeform=120000, beamStrength="FLT_MAX", deformLimitExpansion="")
for i in range(NS - 2):
    for sd in ("l", "r"):
        for row in ("fl", "kl"):
            B(bn(i, row, sd), bn(i + 2, row, sd))

# ---- side walls
bs.opt(deformLimitExpansion=1.2)
bs.opt(beamSpring=10001000, beamDamp=1000, beamDeform=60000, beamStrength=2250000)
for i in range(NS):
    for sd in ("l", "r"):
        wl = wall_line(i, sd)
        for a, c in zip(wl, wl[1:]):
            B(a, c)
for i in range(NS - 1):
    for sd in ("l", "r"):
        for row in ("b", "m", "u", "r"):
            B(bn(i, row, sd), bn(i + 1, row, sd))
        # rows missing on one side of the segment (front slope, arches): tie to the nearest node by height
        for row in ("b", "u"):
            for j, k in ((i, i + 1), (i + 1, i)):
                if bn(j, row, sd) and not bn(k, row, sd):
                    z0 = station_rows[j][row][1]
                    near = min(wall_line(k, sd), key=lambda n_: abs(nodes_pos[n_][2] - z0))
                    B(bn(j, row, sd), near)
# wall face diagonals: plain panels 5 MN/m; window openings (glass) softer, deform 20 kN


def in_win(y, row_lo):
    if row_lo == "b":
        return WIN_LOW[0] <= y <= WIN_LOW[1]
    if row_lo == "u":
        return WIN_UP[0] <= y <= WIN_UP[1]
    return False


for glass in (False, True):
    if glass:
        bs.opt(beamSpring=3001000, beamDamp=300, beamDeform=20000, beamStrength=700000)
    else:
        bs.opt(beamSpring=5001000, beamDamp=500, beamDeform=45000, beamStrength=1250000)
    for i in range(NS - 1):
        ym = (STATIONS[i][1] + STATIONS[i + 1][1]) / 2
        for sd in ("l", "r"):
            la, lb = wall_line(i, sd), wall_line(i + 1, sd)
            for ra in range(len(WALL) - 1):
                lo, hi = WALL[ra], WALL[ra + 1]
                a0, a1 = bn(i, lo, sd), bn(i, hi, sd)
                b0, b1 = bn(i + 1, lo, sd), bn(i + 1, hi, sd)
                if not (a0 and a1 and b0 and b1):
                    continue
                if in_win(ym, lo) != glass:
                    continue
                B(a0, b1)
                B(a1, b0)
# wall rigidifiers (skip beams): bending stiffness for panels, yield early in a crash
bs.opt(beamSpring=3001000, beamDamp=300, beamDeform=12000, beamStrength="FLT_MAX", deformLimitExpansion="")
for i in range(NS):
    for sd in ("l", "r"):
        wl = wall_line(i, sd)
        for a, c in zip(wl, wl[2:]):
            B(a, c)
for i in range(NS - 2):
    for sd in ("l", "r"):
        for row in ("b", "m", "u", "r"):
            B(bn(i, row, sd), bn(i + 2, row, sd))

# ---- upper floor diaphragm (belt row m + inner row n): ties both walls, stops the 4 m box racking
bs.opt(deformLimitExpansion=1.2)
bs.opt(beamSpring=12001000, beamDamp=1200, beamDeform=70000, beamStrength=3000000)
for i in range(NS):
    B(bn(i, "m", "l"), bn(i, "n", "l"))
    B(bn(i, "n", "l"), bn(i, "n", "r"))
    B(bn(i, "n", "r"), bn(i, "m", "r"))
for i in range(NS - 1):
    for sd in ("l", "r"):
        B(bn(i, "n", sd), bn(i + 1, "n", sd))
bs.opt(beamSpring=5001000, beamDamp=500, beamDeform=45000, beamStrength=1500000)
for i in range(NS - 1):
    for sd in ("l", "r"):
        B(bn(i, "m", sd), bn(i + 1, "n", sd))
        B(bn(i, "n", sd), bn(i + 1, "m", sd))
    B(bn(i, "n", "l"), bn(i + 1, "n", "r"))
    B(bn(i, "n", "r"), bn(i + 1, "n", "l"))

# ---- roof
bs.opt(beamSpring=10001000, beamDamp=1000, beamDeform=45000, beamStrength=1950000)
for i in range(NS):
    B(bn(i, "r", "l"), bn(i, "t", "l"))
    B(bn(i, "t", "l"), bn(i, "t", "r"))
    B(bn(i, "t", "r"), bn(i, "r", "r"))
for i in range(NS - 1):
    for sd in ("l", "r"):
        B(bn(i, "t", sd), bn(i + 1, "t", sd))
bs.opt(beamSpring=4001000, beamDamp=400, beamDeform=40000, beamStrength=925000)
for i in range(NS - 1):
    for sd in ("l", "r"):
        B(bn(i, "r", sd), bn(i + 1, "t", sd))
        B(bn(i, "t", sd), bn(i + 1, "r", sd))
    B(bn(i, "t", "l"), bn(i + 1, "t", "r"))
    B(bn(i, "t", "r"), bn(i + 1, "t", "l"))
bs.opt(beamSpring=2501000, beamDamp=250, beamDeform=8000, beamStrength="FLT_MAX", deformLimitExpansion="")
for i in range(NS - 2):
    for sd in ("l", "r"):
        B(bn(i, "t", sd), bn(i + 2, "t", sd))

# ---- cross-section rings: racking diagonals (invisible), wall-to-frame and wall-to-floor ties (>= 40 kN)
bs.opt(deformLimitExpansion=1.1)
bs.opt(beamSpring=5001000, beamDamp=500, beamDeform=60000, beamStrength="FLT_MAX")
for i in range(NS):
    for sd, od in (("l", "r"), ("r", "l")):
        B(bn(i, "kll", sd) or bn(i, "fll", sd), bn(i, "n", od))       # lower deck X
        B(bn(i, "m", sd), bn(i, "t", od))                              # upper deck X
        B(bn(i, "kl", sd), bn(i, "n", sd))                             # inner posts (seat frames, stairs)
        B(bn(i, "kl", sd), bn(i, "b", sd) or bn(i, "m", sd))           # wall to frame
        B(bn(i, "n", sd), bn(i, "u", sd) or bn(i, "r", sd))            # upper wall to floor
        B(bn(i, "n", sd), bn(i, "b", sd))                              # lower wall to floor
# end bulkheads (front face below the windscreen, rear wall): X between left and right rows
bs.opt(beamSpring=6001000, beamDamp=600, beamDeform=50000, beamStrength=1250000)
for i in (0, NS - 1):
    wl, wr = wall_line(i, "l"), wall_line(i, "r")
    for a in ("b", "u", "r"):
        B(bn(i, a, "l"), bn(i, a, "r"))
    for a0, a1 in zip(WALL, WALL[1:]):
        if all(bn(i, q, s_) for q in (a0, a1) for s_ in ("l", "r")):
            B(bn(i, a0, "l"), bn(i, a1, "r"))
            B(bn(i, a0, "r"), bn(i, a1, "l"))
# nose space frame: the front stations (windscreen pillars, dash bulkhead, lower front corners) only had the shell
# beams, so on a real road the windscreen sill (t00) flapped ~7 mm above 10 Hz and the lower front corners (f00ll,
# k00ll, where the dash sits) ~12 mm at 3-10 Hz: the cockpit and windscreen shook in the driver's view (user,
# 14/11/2026).  Tie every node of the first stations to the nodes of the next two stations within 1.0 m (2.5 MN/m: stiffer
# beams pushed the physcheck metric of the light b00/t00 nodes to 0.96).
bs.opt(beamSpring=2501000, beamDamp=500, beamDeform=60000, beamStrength="FLT_MAX")
NOSE = [i for i in range(NS) if i <= 4]
for i in NOSE:
    ni = [bn(i, r_, s_) for r_ in station_rows[i] for s_ in ("l", "r") if bn(i, r_, s_)]
    for j in (i + 1, i + 2):
        nj = [bn(j, r_, s_) for r_ in station_rows[j] for s_ in ("l", "r") if bn(j, r_, s_)]
        for a in ni:
            for c in nj:
                if frozenset((a, c)) not in beam_pairs and dist(a, c) < 1.0:
                    B(a, c)
bs.opt(beamSpring=1001000, beamDamp=200, beamDeform="FLT_MAX", beamStrength="FLT_MAX", deformLimitExpansion="")
attach(body, "refup", ["f04r", "f04l", "f05r", "m04r", "f03r"])
bs.opt(deformLimitExpansion=1.1)

# ---- collision skin.  Triangles in the wheel wells (floor over the arches, wall below the belt next to an
# arch) are NONCOLLIDABLE: the tyres swing and bounce through that space.
ts = tris_sec(body)
ts.opt(groundModel="metal")
ts.opt(dragCoef=8)
tri_rows = []     # (collidable, a, b, c, outward)


def T(a, b_, c, out, coll=True):
    if a and b_ and c and len({a, b_, c}) == 3:
        tri_rows.append((coll, a, b_, c, out))


def Q(a, b_, c, d, out, coll=True):
    T(a, b_, c, out, coll)
    T(a, c, d, out, coll)


def zipper(la, lb, out, coll_fn):
    """triangulate between two node polylines (bottom -> top) of consecutive stations"""
    i = j = 0
    while i < len(la) - 1 or j < len(lb) - 1:
        if j == len(lb) - 1 or (i < len(la) - 1 and nodes_pos[la[i + 1]][2] <= nodes_pos[lb[j + 1]][2]):
            T(la[i], la[i + 1], lb[j], out, coll_fn(la[i], la[i + 1], lb[j]))
            i += 1
        else:
            T(la[i], lb[j + 1], lb[j], out, coll_fn(la[i], lb[j + 1], lb[j]))
            j += 1


for i in range(NS - 1):
    arch = STATIONS[i][2] == "arch" or STATIONS[i + 1][2] == "arch"
    front = STATIONS[i][2] == "front"
    f0 = lambda *n_: True
    well = (lambda *n_: not (arch and max(nodes_pos[q][2] for q in n_) < Z_M - 0.05))
    for sd, out in (("l", (1, 0, 0)), ("r", (-1, 0, 0))):
        zipper(wall_line(i, sd), wall_line(i + 1, sd), out, well)
    down = (0, 0, -1)
    Q(bn(i, "fll", "l"), bn(i + 1, "fll", "l"), bn(i + 1, "fl", "l"), bn(i, "fl", "l"), down, not arch)
    Q(bn(i, "fl", "l"), bn(i + 1, "fl", "l"), bn(i + 1, "fl", "r"), bn(i, "fl", "r"), down, not arch)
    Q(bn(i, "fl", "r"), bn(i + 1, "fl", "r"), bn(i + 1, "fll", "r"), bn(i, "fll", "r"), down, not arch)
    up = (0, -1, 1) if front else (0, 0, 1)
    Q(bn(i, "r", "l"), bn(i + 1, "r", "l"), bn(i + 1, "t", "l"), bn(i, "t", "l"), (0.3, up[1], 1))
    Q(bn(i, "t", "l"), bn(i + 1, "t", "l"), bn(i + 1, "t", "r"), bn(i, "t", "r"), up)
    Q(bn(i, "t", "r"), bn(i + 1, "t", "r"), bn(i + 1, "r", "r"), bn(i, "r", "r"), (-0.3, up[1], 1))
FACE_ROWS = [("fll", "fl"), ("kll", "kl"), ("b", None), ("m", "n"), ("u", None), ("r", "t")]


def face_row(i, outer, inner):
    row = [bn(i, outer, "l"), bn(i, inner, "l") if inner else None, bn(i, inner, "r") if inner else None,
           bn(i, outer, "r")]
    return [n_ for n_ in row if n_] if bn(i, outer, "l") else []


for i, out in ((0, (0, -1, 0)), (NS - 1, (0, 1, 0))):
    rows_ = [r_ for r_ in (face_row(i, o_, n_) for o_, n_ in FACE_ROWS) if r_]
    for la, lb in zip(rows_, rows_[1:]):
        # zipper across the bus (left -> right, x decreasing)
        a_, b_ = 0, 0
        while a_ < len(la) - 1 or b_ < len(lb) - 1:
            if b_ == len(lb) - 1 or (a_ < len(la) - 1 and -nodes_pos[la[a_ + 1]][0] <= -nodes_pos[lb[b_ + 1]][0]):
                T(la[a_], la[a_ + 1], lb[b_], out)
                a_ += 1
            else:
                T(la[a_], lb[b_ + 1], lb[b_], out)
                b_ += 1
cur = None
for coll, a, b_, c, out in tri_rows:
    if coll != cur:
        ts.opt(triangleType="NORMALTYPE" if coll else "NONCOLLIDABLE")
        cur = coll
    tri(body, a, b_, c, out)
ts.opt(triangleType="NORMALTYPE")

fb = body.sec("flexbodies", ["mesh", "[group]:", "nonFlexMaterials"])
for m in meta["meshes"]:
    if m["name"].startswith(P + "_body_"):
        fb.add(m["name"], [P + "_body"])
# painel: display central e luzes-espia (g8dd_painel.dae, gen_painel_dae.py) com a textura HTML do computador de
# bordo; o controlador g8_painel.lua (mantido a mao) desenha painel/painel.html.  Alt+O troca a tela do display.
fb.add(P + "_painel_tela", [P + "_body"])
# central multimidia (16/11/2026): tela g8dd_central.dae (gen_central_dae.py) com a textura HTML @g8dd_central;
# o controlador g8_central.lua (mantido a mao) desenha central/central.html: mapa do jogo e relogio.  Alt+G troca a tela.
fb.add(P + "_central_tela", [P + "_body"])
body.d["controller"] = [["fileName"], ["g8_painel", {"name": "painel"}], ["g8_central", {"name": "central"}]]
body.d["actionsEnabled"] = [["id"], ["g8dd_painel_tela"], ["g8dd_central_tela"]]

# --- prop frames (steering wheel + needles): local Z = tilted rotation axis
PROPS_HDR = ["func", "mesh", "idRef:", "idX:", "idY:", "baseRotation", "rotation", "translation",
             "min", "max", "offset", "multiplier"]
scania_props = []       # 20/11/2026: the Scania wheel and needles go to the part g8dd_chassi_scania (CABINE, below)
ns.opt(collision=False)
ns.opt(selfCollision=False)
bs.opt(**BEAM_RESET)
bs.opt(beamSpring=1001000, beamDamp=100, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
DASH = ["f01l", "f01ll", "m01l", "f02l", "m02l", "f00l", "f00ll", "m00l"]
# (func, node prefix, min, max, multiplier, offset, tilt override).  The prop meshes are LOCAL (origin = pivot,
# modelled flat: local Z = face normal = rotation axis, local +X = left, local +Y = towards the driver).
# baseTranslationGlobal puts them at the pivot.  The game turns the mesh with the idRef/idX/idY frame like this
# (measured on screenshots, 14/11/2026): local X -> idX, local Z -> idY, local Y -> Z x X.  So idY has to sit on
# the face NORMAL (0, sin t, cos t), t = tilt of the face from horizontal = tilt of the normal from vertical.
# Until 14/11/2026 idY sat in the face plane (0, cos t, -sin t): the wheel stood 55 deg with its top towards the
# driver and the needles stuck out of the dials.  Without baseTranslationGlobal they sat at the vehicle origin.
# PROP_SPIN = rotation axis sign: with the normal towards the driver, +angle about +Z turns counter-clockwise for
# him, so the props use z = -1 and keep "positive = clockwise for the driver".
# Needles: angles measured on instrumental_scania_euro_6.color.png, positive rotation = clockwise for the driver.
# Rest pose (from the mesh tip, local +x = left, +y = down the dial): speedo -117.8 deg, rev counter -116.3 deg from
# the dial top (not -90: the PBSU needles point 26-28 deg below the horizontal).  offset = zero angle - rest.
#   speedo: 0 km/h at -135 deg, 2.0 deg per km/h  -> 7.2 deg per m/s, offset -17.2
#   rev counter: 0 rpm at -143.5 deg, 0.0956 deg per rpm -> offset -27.2
# Checked in game 14/11/2026: 580 rpm idle on the 5 mark, 0 km/h on the zero mark (with -45/-53.5 the needles
# read ~26 deg low: 50 km/h showed 40).
# The dial face normal is (0, 0.8, 0.6) = 53 deg, not the 70 deg the PBSU script listed.
# Steering wheel: PBSU rotX = -35 (face 35 deg from horizontal, front edge up), 1900 deg lock to lock.
PROP_SPIN = -1
PROP_DEF = {"steer": ("steering", "sw", -1000, 1000, -1.0, 0, None),   # steering electric < 0 = right; - turns the wheel clockwise; 1.0: +-950 deg (~5 turns lock to lock, like a real coach)
            "needle_speed": ("wheelspeed", "gs", 0, 270, 7.2, -17.2, 53.1),
            "needle_rpm": ("rpm", "gr", 0, 268, 0.0956, -27.2, 53.1)}
for key, (func, nn, mn, mx, mult, off, tilt) in PROP_DEF.items():
    pinfo = meta["props"].get(key)
    if not pinfo:
        continue
    c = pinfo["pivot"]
    t = math.radians(tilt if tilt is not None else pinfo["tilt"])
    lift = 0.0 if key == "steer" else 0.006      # needles sat behind the dial face; lift them along its normal
    v = (0.0, math.sin(t), math.cos(t))          # face normal (towards the driver): the game maps local Z here
    node(body, nn + "0", c[0], c[1], c[2], 1.5)
    node(body, nn + "x", c[0] + 0.15, c[1], c[2], 1.5)
    node(body, nn + "y", c[0], c[1] + 0.15 * v[1], c[2] + 0.15 * v[2], 1.5)
    for n in (nn + "0", nn + "x", nn + "y"):
        attach(body, n, DASH)
    beam(body, nn + "0", nn + "x")
    beam(body, nn + "0", nn + "y")
    beam(body, nn + "x", nn + "y")
    scania_props.append([func, P + "_" + key, nn + "0", nn + "x", nn + "y", {"x": 0, "y": 0, "z": 0},
                         {"x": 0, "y": 0, "z": PROP_SPIN}, {"x": 0, "y": 0, "z": 0}, mn, mx, off, round(mult, 4),
                         {"baseTranslationGlobal": {"x": r3(c[0]), "y": r3(c[1] + lift * math.sin(t)), "z": r3(c[2] + lift * math.cos(t))}}])
ns.opt(collision=True)
ns.opt(selfCollision=True)

cams = body.sec("camerasInternal", ["type", "x", "y", "z", "fov", "id1:", "id2:", "id3:", "id4:", "id5:", "id6:"])
cams.opt(collision=False)
cams.opt(selfCollision=False)
cams.opt(nodeWeight=2)
cams.opt(beamSpring=900, beamDamp=200)
cams.opt(beamDeform="FLT_MAX", beamStrength="FLT_MAX")
cams.add("driver", 0.61, -4.72, 1.64, 65, "f01l", "f01ll", "m01l", "f02l", "f02ll", "m02l", {"isInside": True})
cams.add("passenger", 0.55, -4.10, 3.35, 75, "m02l", "m02r", "r02l", "r02r", "m03l", "r03l", {"isInside": True})
body.d["glowMap"] = glow

# ================================================================== AXLES
# Three rigid axles on air bags, each located by 4 links: two lower links + an upper V (lateral location).
# Front: links and drag link ahead of the axle, parallel and of equal length (no bump/roll steer).
# Drive: links ahead.  Tag: rigid, not steered (Brazilian spec), links behind.
# Everything is built at ride height; bag pressures come from the static load (filled in at the end).
axle_parts = {}
unsprung = set()
bag_rows = []      # (part, key, side, seat, top, n_bags_this_side)
shock_rows = []    # (part, key, side, bottom, top)
arb_rows = []      # (part, key, n1, n2, n3, n4)
LINK = 0.95        # link length (plan), the drag link has the same length


def vsub(a, b):
    return [a[i] - b[i] for i in range(3)]


def vadd(a, b):
    return [a[i] + b[i] for i in range(3)]


def vmul(a, k):
    return [x * k for x in a]


def vlen(a):
    return math.sqrt(sum(x * x for x in a))


def rot(p, o, axis, ang):
    """rotate point p about the axis through o (Rodrigues)"""
    k = vmul(axis, 1 / vlen(axis))
    v = vsub(p, o)
    c, s = math.cos(ang), math.sin(ang)
    kxv = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]]
    kv = sum(k[i] * v[i] for i in range(3))
    return vadd(o, [v[i] * c + kxv[i] * s + k[i] * kv * (1 - c) for i in range(3)])


def near_frame(pos, k=6, rows=("f", "k"), exclude=()):
    """nearest body frame nodes (f/k rows, both chords) to a mount position"""
    cand = [n_ for n_ in nodes_pos if n_[0] in rows and re.fullmatch(r"[fk]\d\da?(ll|rr|l|r)", n_)
            and n_ not in exclude]
    cand.sort(key=lambda n_: vlen(vsub(nodes_pos[n_], pos)))
    return cand[:k]


def near_body(pos, k=6, rows=("f", "k", "b", "m", "n")):
    cand = [n_ for n_ in nodes_pos if re.fullmatch(r"[fkbmnurt]\d\da?(ll|rr|l|r)", n_) and n_[0] in rows]
    cand.sort(key=lambda n_: vlen(vsub(nodes_pos[n_], pos)))
    return cand[:k]


def new_axle_part(key):
    ax = Part("%s_axle_%s" % (P, key), "%s_axle_%s" % (P, key),
              {"F": "Eixo dianteiro direcional", "D": "Eixo de tracao (rodado duplo)", "T": "Terceiro eixo (auxiliar)"}[key],
              4000)
    axle_parts[key] = ax
    n = nodes_sec(ax)
    n.opt(frictionCoef=0.5)
    n.opt(nodeMaterial="|NM_METAL")
    n.opt(collision=True)
    n.opt(selfCollision=False)
    return ax, n, beams_sec(ax)


def mount(ax, name, pos, w=35, k=6, mirror=True):
    """frame-side bracket node(s) tied to the nearest frame nodes (part of the sprung mass)"""
    nodes_sec(ax).opt(collision=False)
    nodes_sec(ax).opt(group="")
    out = []
    for sgn, s in (((1, "l"), (-1, "r")) if mirror else ((1, ""),)):
        nm = name + s
        p = [sgn * pos[0], pos[1], pos[2]]
        node(ax, nm, p[0], p[1], p[2], w)
        out.append(nm)
    nodes_sec(ax).opt(collision=True)
    return out


def tie_mounts(ax, names, k=6, extra=()):
    b = beams_sec(ax)
    b.opt(**BEAM_RESET)
    b.opt(deformLimitExpansion=1.1)
    b.opt(beamSpring=30001000, beamDamp=1500, beamDeform=200000, beamStrength="FLT_MAX")
    for nm in names:
        for t in near_frame(nodes_pos[nm], k):
            beam(ax, nm, t)
    for a, c in extra:
        beam(ax, a, c)


def truss(ax, names):
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            beam(ax, names[i], names[j])


# ------------------------------------------------------------------ FRONT AXLE (steered)
y0 = AX_F
ax, n, b = new_axle_part("F")
before = set(nodes_pos)
n.opt(group=P + "_axle_F")
node(ax, "fa1", 0, y0 - 0.22, Z_WHEEL, 50)
node(ax, "fa2", 0, y0 + 0.22, Z_WHEEL, 50)
node(ax, "fa3", 0, y0, 0.68, 50)
node(ax, "fa4", 0, y0, 0.30, 50)
cas = math.tan(math.radians(CASTER_DEG)) * 0.44 / 2      # kingpin top behind, bottom ahead
for sgn, s in ((1, "l"), (-1, "r")):
    node(ax, "fa3" + s, sgn * 0.97, y0 + cas, 0.70, 35)        # kingpin top (KPI ~6.5 deg, scrub ~2.5 cm)
    node(ax, "fa4" + s, sgn * 1.02, y0 - cas, 0.26, 35)        # kingpin bottom
    node(ax, "fa8" + s, sgn * 0.66, y0, 0.30, 35)            # lower link pivot
    node(ax, "fas" + s, sgn * 0.66, y0, 0.72, 35)            # bag seat, shock bottom
    node(ax, "fa1" + s, sgn * 0.82, y0 - 0.22, Z_WHEEL, 30)  # axle ends off the axle plane: torsional
    node(ax, "fa2" + s, sgn * 0.82, y0 + 0.22, Z_WHEEL, 30)  # stiffness against brake wind-up
n.opt(group="%s_knuckle" % P)
ack = 0.40 * math.tan(math.radians(ACKERMANN_DEG))
for sgn, s in ((1, "l"), (-1, "r")):
    node(ax, "fa5" + s, sgn * (1.015 - ack), y0 + 0.40, 0.28, 25)     # tie rod arm (behind the axle)
    node(ax, "fa6" + s, sgn * 1.12, y0 - 0.30, Z_WHEEL, 25)           # front knuckle arm (steering stop)
    node(ax, "fa7" + s, sgn * 0.74, y0, 0.52, 25)                     # drag link arm
for sgn, s in ((1, "l"), (-1, "r")):
    n.opt(group="wheelhub_F%s" % ("L" if sgn > 0 else "R"))
    node(ax, "fw1" + s, sgn * 0.92, y0, Z_WHEEL, 30)
    node(ax, "fw1" + s + s, sgn * 1.23, y0, Z_WHEEL, 30)
n.opt(group="")
unsprung.update(k for k in nodes_pos if k not in before)
lm = mount(ax, "flm", (0.66, y0 - LINK, 0.32))
um = mount(ax, "fum", (0.45, y0 - LINK, 0.72))
st = mount(ax, "fst", (0.66, y0, 1.03))
sh = mount(ax, "fsh", (0.80, y0 + 0.16, 1.20), 25)
# steering box (left): pitman axis fx3l-fx4l, reference fx5l, pitman ball fa9l (+ lower helper fa19l)
nodes_sec(ax).opt(collision=False)
node(ax, "fx3l", 0.99, y0 - LINK, 0.70, 25)
node(ax, "fx4l", 0.99, y0 - LINK, 0.38, 25)
node(ax, "fx5l", 0.85, y0 - LINK - 0.35, 0.55, 20)
node(ax, "fa9l", 0.74, y0 - LINK, 0.52, 30)
node(ax, "fa19l", 0.74, y0 - LINK, 0.40, 12)
nodes_sec(ax).opt(collision=True)
b.opt(**BEAM_RESET)
b.opt(deformLimitExpansion=1.1)
b.opt(beamSpring=28001000, beamDamp=1000, beamDeform=150000, beamStrength="FLT_MAX")
truss(ax, ["fa1", "fa2", "fa3", "fa4"])
for s in ("l", "r"):
    ends = ["fa3" + s, "fa4" + s, "fa8" + s, "fas" + s, "fa1" + s, "fa2" + s]
    truss(ax, ends)
    for e in ends:
        for c in ("fa1", "fa2", "fa3", "fa4"):
            beam(ax, e, c)
for a_ in ("fa1", "fa2", "fa3", "fa4"):
    beam(ax, a_ + "l", a_ + "r")
# knuckles: rotate about the kingpin fa3-fa4
for s in ("l", "r"):
    for k in ("fa5", "fa6", "fa7"):
        beam(ax, k + s, "fa3" + s)
        beam(ax, k + s, "fa4" + s)
    truss(ax, ["fa5" + s, "fa6" + s, "fa7" + s])
b.opt(beamSpring=40001000, beamDamp=500, beamDeform=150000, beamStrength=1500000)
for s in ("l", "r"):
    b.opt(breakGroup="wheel_F" + s.upper())
    for h in ("fw1" + s, "fw1" + s + s):
        for t in ("fa3", "fa4", "fa5", "fa6", "fa7"):
            beam(ax, h, t + s, **({"name": "axle_F" + s.upper()} if (h == "fw1" + s and t == "fa3") else {}))
    b.opt(breakGroup="")
b.opt(beamSpring=3001000, beamDamp=150, beamDeform=150000, beamStrength="FLT_MAX")
beam(ax, "fw1l", "fw1ll")
beam(ax, "fw1r", "fw1rr")
tie_mounts(ax, lm + um, extra=[("flml", "flmr"), ("fuml", "fumr"), ("flml", "fuml"), ("flmr", "fumr")])
tie_mounts(ax, st + sh, k=5)
tie_mounts(ax, ["fx3l", "fx4l", "fx5l"], k=6, extra=[("fx3l", "fx4l"), ("fx3l", "fx5l"), ("fx4l", "fx5l")])
# links
b.opt(beamSpring=50001000, beamDamp=8000, beamDeform=300000, beamStrength=3000000)
for s in ("l", "r"):
    beam(ax, "fa8" + s, "flm" + s, dampCutoffHz=500)
    beam(ax, "fa3", "fum" + s, dampCutoffHz=500)
# steering linkage: pitman arm (rigid about its axis), drag link, tie rod
fa_vars = [["$toe_F", "range", "", "Wheel Alignment", 1.0007, 0.98, 1.02, "Convergencia", "Ajuste da convergencia", {"subCategory": "Front"}],
           ["$steer_center_F", "range", "", "Wheel Alignment", 0.0, -0.02, 0.02, "Centro da direcao", "Ajuste fino do centro", {"subCategory": "Front"}]]
ax.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"]] + fa_vars
b.opt(beamSpring=35001000, beamDamp=1000, beamDeform=150000, beamStrength="FLT_MAX")
for a_ in ("fx3l", "fx4l"):
    beam(ax, a_, "fa9l")
    beam(ax, a_, "fa19l")
beam(ax, "fa9l", "fa19l")
b.opt(beamSpring=60001000, beamDamp=2000, beamDeform=200000, beamStrength=900000)
beam(ax, "fa9l", "fa7l", beamPrecompression="$=1+$steer_center_F+%.4f%+.6f*$alturaRodagem" % (STEER_TRIM, STEER_TRIM_MM),
     beamPrecompressionTime=0.5, dampCutoffHz=500)
beam(ax, "fa5l", "fa5r", beamPrecompression="$toe_F", beamPrecompressionTime=0.5, dampCutoffHz=500)
b.opt(**BEAM_RESET)
tb_ = ax.sec("torsionbars", ["id1:", "id2:", "id3:", "id4:"])
tb_.opt(spring=4000, damp=10, deform=45000, strength=2500000)
tb_.add("fx3l", "fx4l", "fa9l", "fa19l")


# --- steering kinematics: knuckle angle for a pitman rotation, to size the hydro and the lock stops
def knuckle_pts(s, ang):
    """knuckle points rotated about the kingpin; ang > 0 = wheel front towards +x (left turn) on both sides"""
    top, bot = nodes_pos["fa3" + s], nodes_pos["fa4" + s]
    axis = vsub(top, bot)
    return {k: rot(list(nodes_pos[k + s]), list(bot), axis, ang) for k in ("fa5", "fa6", "fa7")}


def solve(fn, lo, hi):
    flo = fn(lo)
    for _ in range(80):
        mid = (lo + hi) / 2
        fm = fn(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


L_drag = dist("fa9l", "fa7l")
L_tie = dist("fa5l", "fa5r")
pit_axis = vsub(nodes_pos["fx3l"], nodes_pos["fx4l"])


def steer_from_pitman(phi):
    """phi: pitman rotation (rad, about +z through fx4l). returns (left, right) knuckle angles, + = left turn"""
    ball = rot(list(nodes_pos["fa9l"]), list(nodes_pos["fx4l"]), pit_axis, phi)
    dl = solve(lambda a: vlen(vsub(knuckle_pts("l", a)["fa7"], ball)) - L_drag, -1.2, 1.2)
    pl = knuckle_pts("l", dl)["fa5"]
    dr = solve(lambda a: vlen(vsub(knuckle_pts("r", a)["fa5"], pl)) - L_tie, -1.2, 1.2)
    return dl, dr


# positive knuckle angle (left wheel front moving to +x) = left turn; find the pitman angle for each lock
def lock_for(direction):
    """returns pitman angle giving STEER_INNER_DEG on the inner wheel for a left (+1) or right (-1) turn"""
    tgt = math.radians(STEER_INNER_DEG)
    def f(phi):
        dl, dr = steer_from_pitman(phi)
        inner = dl if direction > 0 else -dr       # left turn: left wheel inner; right turn: right wheel
        return inner - tgt
    lo = 0.0
    while abs(lo) < 1.2:                     # step out from the centre until the target is passed
        hi = lo + direction * 0.02
        if f(hi) > 0:
            return solve(f, lo, hi)
        lo = hi
    return None


phiL, phiR = lock_for(1), lock_for(-1)
assert phiL is not None and phiR is not None, (phiL, phiR)
steer_info = {"pitman_rad": [round(phiL, 3), round(phiR, 3)]}
locks = {}
for d, ph in (("left", phiL), ("right", phiR)):
    dl, dr = steer_from_pitman(ph)
    locks[d] = (dl, dr)
    steer_info[d] = [round(math.degrees(dl), 1), round(math.degrees(dr), 1)]
dl0, dr0 = steer_from_pitman(0.0)
steer_info["centre"] = [round(math.degrees(dl0), 2), round(math.degrees(dr0), 2)]
# hard steering stops 2 deg past the hydro travel (the hydro sets the lock, the stop only backs it up)
b.opt(beamType="|SUPPORT", beamLongBound=5)
b.opt(beamSpring=10001000, beamDamp=500, beamDeform=250000, beamStrength=1000000)
d2 = math.radians(2)
STOP_ANG = {"l": (abs(locks["left"][0]) + d2, -(abs(locks["right"][0]) + d2)),     # (fa5 stop, fa6 stop)
            "r": (-(abs(locks["right"][1]) + d2), abs(locks["left"][1]) + d2)}
for s in ("l", "r"):
    p5 = knuckle_pts(s, STOP_ANG[s][0])["fa5"]
    p6 = knuckle_pts(s, STOP_ANG[s][1])["fa6"]
    pre5 = vlen(vsub(p5, nodes_pos["fa2"])) / dist("fa5" + s, "fa2")
    pre6 = vlen(vsub(p6, nodes_pos["fa1"])) / dist("fa6" + s, "fa1")
    steer_info["stop_" + s] = [round(pre5, 4), round(pre6, 4)]
    beam(ax, "fa5" + s, "fa2", beamPrecompression=round(pre5, 4))
    beam(ax, "fa6" + s, "fa1", beamPrecompression=round(pre6, 4))
# steering dampers on the knuckles
b.opt(beamPrecompression=1, beamType="|BOUNDED", beamLongBound=1, beamShortBound=1)
b.opt(beamSpring=0, beamDeform=50000, beamStrength=100000, beamLimitSpring=0, beamLimitDamp=0)
for s in ("l", "r"):
    beam(ax, "fa5" + s, "fa2", beamDamp=600, beamDampRebound=600, beamDampFast=2000, beamDampReboundFast=2000,
         beamDampVelocitySplit=0.025)
b.opt(**BEAM_RESET)
ax.d["torsionHydros"] = [["id1:", "id2:", "id3:", "id4:"],
                         {"spring": 1500000, "damp": 2, "deform": "FLT_MAX", "strength": 1500000},
                         ["fa9l", "fx3l", "fx4l", "fx5l",
                          {"precompressionAngle": 0, "precompressionTime": 1.01, "inputFactor": STEER_SIGN,
                           "inLimit": -round(abs(phiR if STEER_SIGN < 0 else phiL), 3),
                           "outLimit": round(abs(phiL if STEER_SIGN < 0 else phiR), 3),
                           "steeringWheelLock": STEER_WHEEL_LOCK, "inRate": 4, "outRate": 4,
                           "inputSource": "steering_input"}]]
ax.d["input"] = {"FFBcoef": 4}
ax.d["controller"] = [["fileName"], ["powerSteering", {"constantOffset": -0.55}]]
for s in ("l", "r"):
    bag_rows.append((ax, "F", s, "fas" + s, "fst" + s, 1))
    shock_rows.append((ax, "F", s, "fas" + s, "fsh" + s))
arb_rows.append((ax, "F", "flml", "fa8l", "fa8r", "flmr"))
tr = tris_sec(ax)
tr.opt(groundModel="metal")
tr.opt(dragCoef=5)
tr.opt(triangleType="NONCOLLIDABLE")
tri(ax, "fa1", "fa3", "fa2", (0, 0, 1))
tri(ax, "fa1", "fa4", "fa2", (0, 0, -1))
tr.opt(triangleType="NORMALTYPE")


# ------------------------------------------------------------------ DRIVE and TAG axles (rigid)
def rigid_axle(key, y0, d, wheel_x, wc, we, bag_dy, bag_x, ws):
    p = key.lower()
    ax, n, b = new_axle_part(key)
    before = set(nodes_pos)
    n.opt(group="%s_axle_%s" % (P, key))
    node(ax, p + "a1", 0, y0 - 0.25, Z_WHEEL, wc)
    node(ax, p + "a2", 0, y0 + 0.25, Z_WHEEL, wc)
    node(ax, p + "a3", 0, y0, 0.75, wc)
    node(ax, p + "a4", 0, y0, 0.25, wc)
    seats = {"l": [], "r": []}
    for sgn, s in ((1, "l"), (-1, "r")):
        node(ax, p + "a1" + s, sgn * 0.80, y0 - 0.25, Z_WHEEL, we)
        node(ax, p + "a2" + s, sgn * 0.80, y0 + 0.25, Z_WHEEL, we)
        node(ax, p + "a3" + s, sgn * 0.80, y0, 0.70, we)
        node(ax, p + "a4" + s, sgn * 0.80, y0, 0.25, we)
        node(ax, p + "a8" + s, sgn * 0.62, y0, 0.27, we)             # lower link pivot
        for j, dy in enumerate(bag_dy):
            nm = p + "as" + s + ("" if len(bag_dy) == 1 else str(j + 1))
            node(ax, nm, sgn * bag_x, y0 + dy, 0.66, ws)              # bag seat (axle carrier)
            seats[s].append(nm)
    for sgn, s in ((1, "l"), (-1, "r")):
        n.opt(group="wheelhub_%s%s" % (key, "L" if sgn > 0 else "R"))
        node(ax, p + "w1" + s, sgn * wheel_x[1], y0, Z_WHEEL, 45 if key == "D" else 30)
        node(ax, p + "w1" + s + s, sgn * wheel_x[0], y0, Z_WHEEL, 45 if key == "D" else 30)
    n.opt(group="")
    unsprung.update(k for k in nodes_pos if k not in before)
    lm = mount(ax, p[0] + "lm", (0.62, y0 + d * LINK, 0.30))
    um = mount(ax, p[0] + "um", (0.42, y0 + d * LINK, 0.80))
    tops = {"l": [], "r": []}
    for j, dy in enumerate(bag_dy):
        for nm in mount(ax, p[0] + "st" + ("" if len(bag_dy) == 1 else str(j + 1)), (bag_x, y0 + dy, 1.03), 30):
            tops[nm[-1] if len(bag_dy) == 1 else nm[-1]].append(nm)
    shp = [(-0.30, 0.0), (0.30, 0.0)] if key == "D" else [(0.0, 0.12 * d)]
    sh_tops, sh_bots = {"l": [], "r": []}, {"l": [], "r": []}
    for j, (dy, dyt) in enumerate(shp):
        for nm in mount(ax, p[0] + "sh" + ("" if len(shp) == 1 else str(j + 1)), (0.80, y0 + dy + dyt, 1.22), 25):
            sh_tops[nm[-1]].append(nm)
        for s in ("l", "r"):
            sh_bots[s].append(p + ("a1" if dy < 0 else ("a2" if dy > 0 else "a3")) + s)
    b.opt(**BEAM_RESET)
    b.opt(deformLimitExpansion=1.1)
    b.opt(beamSpring=32001000 if key == "D" else 24001000, beamDamp=1000, beamDeform=250000, beamStrength="FLT_MAX")
    c = [p + "a1", p + "a2", p + "a3", p + "a4"]
    truss(ax, c)
    for s in ("l", "r"):
        ends = [p + "a1" + s, p + "a2" + s, p + "a3" + s, p + "a4" + s]
        truss(ax, ends)
        for e in ends:
            for cc in c:
                beam(ax, e, cc)
        for e in [p + "a8" + s] + seats[s]:
            for t in ends + [p + "a3", p + "a4"]:
                beam(ax, e, t)
        if len(seats[s]) > 1:
            beam(ax, seats[s][0], seats[s][1])
    for a_ in ("a1", "a2", "a3", "a4"):
        beam(ax, p + a_ + "l", p + a_ + "r")
    b.opt(beamSpring=40001000, beamDamp=500, beamDeform=200000, beamStrength=2000000)
    for s in ("l", "r"):
        b.opt(breakGroup="wheel_%s%s" % (key, s.upper()))
        for h in (p + "w1" + s, p + "w1" + s + s):
            for t in (p + "a1" + s, p + "a2" + s, p + "a3" + s, p + "a4" + s):
                beam(ax, h, t, **({"name": "axle_%s%s" % (key, s.upper())} if (h == p + "w1" + s and t == p + "a3" + s) else {}))
        b.opt(breakGroup="")
    b.opt(beamSpring=3001000, beamDamp=150, beamDeform=200000, beamStrength="FLT_MAX")
    for s in ("l", "r"):
        beam(ax, p + "w1" + s, p + "w1" + s + s)
    tie_mounts(ax, lm + um, extra=[(lm[0], lm[1]), (um[0], um[1]), (lm[0], um[0]), (lm[1], um[1])])
    tie_mounts(ax, tops["l"] + tops["r"] + sh_tops["l"] + sh_tops["r"], k=5)
    b.opt(beamSpring=50001000, beamDamp=8000, beamDeform=350000, beamStrength=3000000)
    for s in ("l", "r"):
        beam(ax, p + "a8" + s, p[0] + "lm" + s, dampCutoffHz=500)
        beam(ax, p + "a3", p[0] + "um" + s, dampCutoffHz=500)
    # damper-only beams against axle wind-up / tramp
    b.opt(beamSpring=0, beamDamp=6000, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
    for s in ("l", "r"):
        beam(ax, p + "a3" + s, p[0] + "lm" + s, dampCutoffHz=500)
    b.opt(**BEAM_RESET)
    for s in ("l", "r"):
        for seat, top in zip(seats[s], tops[s]):
            bag_rows.append((ax, key, s, seat, top, len(seats[s])))
        for bot, top in zip(sh_bots[s], sh_tops[s]):
            shock_rows.append((ax, key, s, bot, top))
    arb_rows.append((ax, key, lm[0], p + "a8l", p + "a8r", lm[1]))
    tr = tris_sec(ax)
    tr.opt(groundModel="metal")
    tr.opt(dragCoef=5)
    tr.opt(triangleType="NONCOLLIDABLE")
    tri(ax, p + "a1", p + "a3", p + "a2", (0, 0, 1))
    tri(ax, p + "a1", p + "a4", p + "a2", (0, 0, -1))
    tr.opt(triangleType="NORMALTYPE")
    return ax


rigid_axle("D", AX_D, -1, wheel_x=(1.20, 0.62), wc=60, we=45, bag_dy=(-0.32, 0.32), bag_x=0.50, ws=35)
rigid_axle("T", AX_T, 1, wheel_x=(1.22, 0.92), wc=40, we=30, bag_dy=(0.0,), bag_x=0.62, ws=30)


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
    ("FL", "wheel_FL", "tire_FL", "fw1ll", "fw1l", "fa4l", -1,
     {"torqueCoupling:": "fa6l", "torqueArm:": "fa5l", "steerAxisUp:": "fa3l", "steerAxisDown:": "fa4l", "axleBeams": ["axle_FL"]}, 0),
    ("FR", "wheel_FR", "tire_FR", "fw1rr", "fw1r", "fa4r", 1,
     {"torqueCoupling:": "fa6r", "torqueArm:": "fa5r", "steerAxisUp:": "fa3r", "steerAxisDown:": "fa4r", "axleBeams": ["axle_FR"]}, 0),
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
       {"diffType": ["open", "locked"], "lockTorque": 1500000, "gearRatio": "$relDif", "uiName": "Diferencial traseiro",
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
    node(eng, nm, x, y, z, 148.125, engineGroup="engine_block", **({"isExhaust": "mainEngine"} if nm == "en4l" else {}))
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

# ---- termica do motor e agua (20/11/2026): nos que o combustionEngineThermals e a deteccao de agua do jogo pedem.
# Sem eles a termica ficava desligada (agua sempre a 80 graus, mesmo com "motor aquecido" desligado nas opcoes) e o
# motor nunca afogava.  Nos leves, sem colisao, presos na carroceria (nao mudam a estrutura).
#   en1..en4: engineGroup engine_block (massa termica do bloco, 1.185 kg: os 15 kg dos nos novos sairam daqui, para
#             a massa e o centro de gravidade do onibus nao mudarem)
#   in1: tomada de ar do motor, na lateral esquerda da traseira, ~2,6 m do chao (abaixo das janelas de cima), como
#        nos DD de motor traseiro; o motor afoga quando ela fica submersa (waterDamage, como o citybus/us_semi)
#   rad1/rad2: radiador na lateral esquerda do cofre, ao lado do motor
#   ex0/ex1: escapamento saindo por baixo da traseira, lado direito; exhaustAudioMufflingCoef 0 mantem o som abafado
#            como era (sem ponta de escape o jogo abafava o som do escape por inteiro)
n = nodes_sec(eng)
n.opt(collision=False)
n.opt(selfCollision=False)
n.opt(group="")
node(eng, "in1", 1.20, 7.35, 2.60, 3, engineGroup="engine_intake")
node(eng, "rad1", 1.10, 6.80, 0.85, 3, engineGroup="g8dd_radiator")
node(eng, "rad2", 1.10, 6.80, 1.45, 3, engineGroup="g8dd_radiator")
node(eng, "ex0", -0.75, 7.30, 0.45, 3)
node(eng, "ex1", -0.75, 7.72, 0.45, 3, exhaustAudioMufflingCoef=0)
n.opt(collision=True)
n.opt(selfCollision=True)
b = beams_sec(eng)
b.opt(beamSpring=2001000, beamDamp=100, beamDeform=40000, beamStrength="FLT_MAX")
attach(eng, "in1", ["m12l", "u12l", "m13l", "u13l"])
attach(eng, "rad1", ["k11all", "k12ll", "b11al", "b12l"])
attach(eng, "rad2", ["b11al", "b12l", "m11al", "m12l"])
beam(eng, "rad1", "rad2")
attach(eng, "ex0", ["f12r", "f12rr", "f13r"])
attach(eng, "ex1", ["f13r", "f13rr", "f12rr"])
b.opt(isExhaust="mainEngine")
beam(eng, "en4l", "ex0")
beam(eng, "ex0", "ex1")
b.opt(isExhaust=False)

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


def _base_torque(curve=None):
    """Tabela 'torque' do jbeam (antes do turbo) que reproduz a curva liquida (DC13_TORQUE ou OM460_TORQUE) no jogo."""
    curve = curve or DC13_TORQUE
    eff = [(r, e) for r, e, _ in TURBO_DEF]
    rows = [["rpm", "torque"], [0, 0], [300, 450]]
    for rpm, t in curve + [(2400, 0)]:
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
    "thermalsEnabled": True, "maxTorqueRating": 4000, "maxOverTorqueDamage": 1500,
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
# termica (20/11/2026), valores do us_semi/citybus de fabrica ajustados para o DC13/OM 460 de onibus: radiador traseiro
# grande com ventoinha mecanica (viscosa), 50 L de liquido de arrefecimento, 37 L de oleo, termostato a 90 graus.
# A temperatura de partida segue a opcao do jogo (Opcoes > Jogabilidade, "motor ja aquecido": startThermalsPreHeated).
# O retarder (coolantEnergyCoef 1) joga o calor da frenagem na agua, como no real; o g8_retarder corta a forca com a agua quente.
eng.d["mainEngine"].update({
    "engineBlockMaterial": "iron", "oilVolume": 37, "coolantVolume": 50, "engineBlockAirCoolingEfficiency": 70,
    "radiatorArea": 1.0, "radiatorEffectiveness": 12000, "radiatorFanType": "mechanical", "radiatorFanMaxAirSpeed": 5,
    "thermostatTemperature": 90, "oilRadiatorArea": 0.4, "oilRadiatorEffectiveness": 2000, "oilThermostatTemperature": 95,
    "radiatorFanLoopEvent": "event:>Vehicle>Cooling Fan>Mechanical_01", "radiatorFanVolume": 0.75,
    "waterDamage": {"[engineGroup]:": ["engine_intake"]},
    "radiator": {"[engineGroup]:": ["g8dd_radiator"]},
    "engineBlock": {"[engineGroup]:": ["engine_block"]},
})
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

# Opticruise GRS895R (12 marchas) simulado com o automatico do jogo: conversor de torque que trava ja na
# 1a (arrancada macia, depois liga direto como embreagem), troca de 0,6 a 0,9 s (0,4-0,8 s ficou rapido demais, 0,8-1,2 s lento demais em 15/11/2026;
# usuario 14/11/2026) com o acelerador cortado a zero (35% parecia travado, usuario 15/11/2026)
# (throttleCoefWhileShifting), como o corte de torque do automatizado, mas suave. Troca sozinho em qualquer modo.
# gearRatios: [R, N, 1..12]; a re e a R1 (11,00). A R2 (8,91) nao entra: o automatico do jogo so troca uma re.
GRS895R = [-11.00, 0, 11.32, 9.16, 7.21, 5.83, 4.63, 3.75, 3.02, 2.44, 1.92, 1.56, 1.24, 1.00]


def _per_gear(fwd, rev=0):
    """lista por marcha no formato do automaticGearbox: [R, N, 1..12]"""
    return [rev, 0] + list(fwd)


trans = Part(P + "_transmission", P + "_transmission", "Scania Opticruise GRS895R 12 marchas + retarder", 30000)
trans.d["powertrain"] = [["type", "name", "inputName", "inputIndex"],
                         ["torqueConverter", "torqueConverter", "mainEngine", 1],
                         ["automaticGearbox", "gearbox", "torqueConverter", 1],
                         ["differential", "transOutput", "gearbox", 1,
                          {"diffType": "locked", "lockTorque": 50000, "friction": 0.44, "dynamicFriction": 0.00048,
                           "torqueLossCoef": 0.012, "uiName": "Saida do cambio", "defaultVirtualInertia": 0.1}],
                         ["hydrodynamicRetarder", "retarder", "transOutput", 2],
                         ["torsionReactor", "torsionReactorR", "transOutput", 1, {}],
                         ["shaft", "driveshaft", "torsionReactorR", 1, {"uiName": "Cardan", "electricsName": "driveshaft", "friction": 1}]]
trans.d["torsionReactorR"] = {"torqueReactionNodes:": ["en1l", "en1r", "en3l"]}
# conversor "duro" e de pouca multiplicacao (no automatizado de verdade e a embreagem que patina na saida)
trans.d["torqueConverter"] = {"uiName": "Embreagem automatizada", "converterDiameter": 0.43, "converterStiffness": 11,
                              "couplingAVRatio": 0.9, "stallTorqueRatio": 1.6, "lockupClutchTorque": 4500,
                              "additionalEngineInertia": 2.0}
trans.d["gearbox"] = {"uiName": "Opticruise", "gearRatios": GRS895R,
                      "friction": 5.9, "dynamicFriction": 0.00582, "torqueLossCoef": 0.014, "gearboxNode:": ["tra1"],
                      "gearChangeTime": 0.6, "parkLockTorque": 50000, "oneWayViscousCoef": 100,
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
_dn_hi = [0, 950, 1000, 1000, 1050, 1050, 1100, 1100, 1100, 1150, 1150, 1150]   # era 1050-1300: o pulo de marcha cai a ~1150 rpm e reduzia de volta; o DC13 tem torque maximo de 1000 a 1300 rpm
# Pula marchas (Opticruise): logica propria lua/controller/shiftLogic-g8_opticruise.lua (copia do automatico do jogo,
# editada a mao). No plano pula 1 marcha, na descida ate 2, se o motor fica >= 1050 rpm e o onibus ainda acelera
# >= 0,25 m/s2 na marcha nova, com o giro 5% acima do ponto de reducao dela (senao pula e reduz); com meio acelerador segura a marcha ate 1700 rpm para poder pular. Em subida (rampa > 1%) troca uma a uma (usuario 15/11/2026).
trans.d["vehicleController"] = {
    "shiftLogicName": "g8_opticruise", "skipShiftMinRPM": 1050, "skipShiftMaxGrade": 0.01, "skipShiftDownhillGrade": -0.02,
    "skipShiftMinAccel": 0.25, "skipShiftMaxJump": 2, "skipShiftMaxJumpDownhill": 3, "skipShiftDownshiftMargin": 1.05, "skipShiftHoldRPM": 1700,
    "automaticModes": "PRNDM", "useSmartAggressionCalculation": False, "calculateOptimalLoadShiftPoints": False,
    "minGearChangeTime": 0.6, "maxGearChangeTime": 0.9, "throttleCoefWhileShifting": 0.0,
    "transmissionGearChangeDelay": 1.2, "gearboxDecisionSmoothingUp": 1.5, "gearboxDecisionSmoothingDown": 1.5,
    "torqueConverterLockupMinGear": 1, "torqueConverterLockupRPM": 750, "torqueConverterLockupRange": 150,
    "torqueConverterLockupRatioWhileShifting": 0.3, "partialLockupTipInThreshold": 1.0,
    "lowShiftUpRPM": _per_gear(_up_lo), "highShiftUpRPM": _per_gear(_up_hi),
    "lowShiftDownRPM": _per_gear(_dn_lo), "highShiftDownRPM": _per_gear(_dn_hi),
    "topSpeedLimit": 27.8,   # limitador de fabrica de 100 km/h (m/s)
}
trans.d["actionsEnabled"] = [["id"], ["g8dd_retarder_up"], ["g8dd_retarder_down"], ["g8dd_retarder_modo"],
                             ["increaseRetarderLevel"], ["decreaseRetarderLevel"]]

# ================================================================== CHASSI (Scania ou Mercedes-Benz)  15/11/2026
# Slot g8dd_chassi no main: cada peca de chassi traz os slots do motor e do cambio dela e a relacao do diferencial
# ($relDif, usada no eixo de tracao). Carroceria, estrutura, eixos, suspensao a ar, tanque e massas sao comuns.
# Scania: as pecas g8dd_engine / g8dd_transmission de sempre (os slots mantem o nome, as .pc antigas continuam valendo).
# Mercedes-Benz O 500 RSD 2445 6x2 (BlueTec 6, versao para High Deck e Double Deck; pesquisa 15/11/2026, fontes no LEIA-ME):
#   OM 460 LA 12,8 L, 449 cv a 1.600 rpm, 2.200 Nm a 1.100 rpm; ZF TraXon 12TX overdrive 12,92 ... 0,77;
#   eixo 2,846; Intarder ZF (opcional) ate 4.000 Nm / 600 kW.  Sem dado oficial: curva fora dos picos e Top Brake.
# Os 3D de cada chassi (rodas/cubos, painel, logos) entram depois: veja "Chassi Scania e Mercedes-Benz" no LEIA-ME.
def _chassi(name, info, value, slots, rel_dif):
    c = Part(P + "_chassi_" + name, P + "_chassi", info, value)
    c.d["slots2"] = [["name", "allowTypes", "denyTypes", "default", "description"]] + \
        [[t, [t], [], d, desc, {"coreSlot": True}] for t, d, desc in slots]
    c.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                        ["$relDif", "range", ":1", "Differentials", rel_dif, 2.4, 3.6, "Relacao do diferencial",
                         "Reducao do eixo de tracao (padrao = a do chassi de fabrica)", {"stepDis": 0.001}]]
    return c


chassi_sc = _chassi("scania", "Chassi Scania K 450 6x2", 0, [(P + "_engine", P + "_engine", "Motor"),
                                                              (P + "_transmission", P + "_transmission", "Cambio")], 2.92)
chassi_mb = _chassi("mercedes", "Chassi Mercedes-Benz O 500 RSD 2445 6x2", 0,
                    [(P + "_engine_mb", P + "_engine_om460", "Motor"),
                     (P + "_transmission_mb", P + "_transmission_traxon", "Cambio")], 2.846)

# ---- motor Mercedes-Benz OM 460 LA (BlueTec 6): mesmos nos/vigas/turbo/som do DC13 (I6 12,8 L, mesma massa), outra curva
# Curva liquida no volante (Nm): 2.200 Nm de 1.100 a 1.400 rpm (pico oficial a 1.100), 330 kW de 1.500 a 1.700
# (449 cv a 1.600 rpm, oficial), resto estimado; corte em 2.150 rpm.
OM460_TORQUE = [(600, 1100), (700, 1450), (800, 1800), (900, 2050), (1000, 2170), (1100, 2200), (1200, 2200),
                (1300, 2200), (1400, 2200), (1500, 2100), (1600, 1970), (1700, 1850), (1800, 1700), (1900, 1520),
                (2000, 1300), (2100, 950), (2200, 500), (2300, 100)]
eng_mb = copy.deepcopy(eng)
eng_mb.name = P + "_engine_om460"
eng_mb.d["information"]["name"] = "Mercedes-Benz OM 460 LA 449 cv BlueTec 6"
eng_mb.d["slotType"] = P + "_engine_mb"
eng_mb.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                         ["$somMotorG8", "range", "dB", "Engine", -3, -15, 0, "Volume do motor (OM 460)", "Volume do motor e do escape.", {"stepDis": 1}],
                         ["$somEstouroG8", "range", "dB", "Engine", -4, -12, 6, "Estouro do diesel (OM 460)", "Ganho dos medios e agudos (estouro da combustao).", {"stepDis": 1}]]
eng_mb.d["mainEngine"].update({
    "torque": _base_torque(OM460_TORQUE),
    # freio-motor Top Brake (valvula de descompressao + escape): sem dado oficial, estimado ~300 kW a 2.300 rpm
    "torqueCompressionBrake": [["rpm", "torque"], [0, 0], [600, 180], [1000, 400], [1400, 650], [1800, 900],
                               [2200, 1150], [2400, 1250], [2700, 1300]],
    "revLimiterRPM": 2150, "uiName": "Mercedes-Benz OM 460 LA"})

# ---- cambio ZF TraXon 12TX overdrive (12TX2610 TO): mesma simulacao do Opticruise (automatico do jogo + conversor duro,
# troca 0,6-0,9 s com acelerador a zero, pula marchas pela shiftLogic g8_opticruise); so mudam relacoes e pontos de troca.
# A re e a R1 (12,03); a R2 (9,29) nao entra (o automatico do jogo so usa uma re).
TRAXON_12TX_OD = [-12.03, 0, 12.92, 9.98, 7.69, 5.94, 4.57, 3.53, 2.83, 2.19, 1.68, 1.30, 1.00, 0.77]
trans_mb = copy.deepcopy(trans)
trans_mb.name = P + "_transmission_traxon"
trans_mb.d["information"]["name"] = "ZF TraXon 12 marchas (overdrive) + Intarder"
trans_mb.d["slotType"] = P + "_transmission_mb"
trans_mb.d["gearbox"].update({"uiName": "TraXon", "gearRatios": TRAXON_12TX_OD})
# Intarder ZF: 4.000 Nm no cardan ate 600 kW (Scania R4100: 4.100 Nm / ~500 kW). Mesma tabela no rotor (x 0,4914)
# escalada para 4.000 Nm, patamar ate 600 kW (rotor a 2.914 rpm = cardan a 1.432 rpm, ~98 km/h) e potencia constante depois.
_INT_T = 4000 * 0.4914
_INT_RPM = 600000 / _INT_T * 30 / math.pi
trans_mb.d["retarder"]["brakeTorque"] = [["rpm", "torque"]] + \
    [[r, round(t * _INT_T / 2015)] for r, t in trans.d["retarder"]["brakeTorque"][1:] if r <= 1500] + \
    [[round(_INT_RPM), round(_INT_T)]] + [[r, round(_INT_T * _INT_RPM / r)] for r in (3500, 4000, 5000, 6000, 7000, 8000)]
# pontos de troca do OM 460: torque maximo 1.100-1.400, potencia maxima 1.500-1.700. A 12a (0,77) cruza a 100 km/h a
# ~1.120 rpm: a reducao dela fica abaixo disso (850/900) para nao cacar marcha em cruzeiro.
trans_mb.d["vehicleController"].update({
    "lowShiftUpRPM": _per_gear([1200, 1200, 1200, 1250, 1250, 1250, 1300, 1300, 1300, 1300, 1300, 1300]),
    "highShiftUpRPM": _per_gear([1700, 1750, 1800, 1800, 1800, 1800, 1800, 1800, 1800, 1800, 1800, 1800]),
    "lowShiftDownRPM": _per_gear([0, 750, 800, 850, 850, 850, 900, 900, 900, 900, 900, 850]),
    "highShiftDownRPM": _per_gear([0, 950, 1000, 1000, 1050, 1050, 1050, 1050, 1050, 1050, 1050, 900])})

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
# Overlay lights (16/11/2026): DRL / front signal strip, rear LED strip (reverse + signal), brake LEDs and side
# markers, which the PBSU model only drew as sprites.  Mesh g8dd_luzes.dae, its materials and glowMap entries
# come from gen_luzes.py (run it first).  The DRL electrics (g8_drl_L/R) follow the stock vivace.
_luz_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luzes.json")
if os.path.exists(_luz_path):
    _luz = json.load(open(_luz_path, encoding="utf-8"))
    lfb = lights.sec("flexbodies", ["mesh", "[group]:", "nonFlexMaterials"])
    for m in _luz["meshes"]:
        lfb.add(m, [P + "_body"])
    glow.update(_luz["glowMap"])            # same dict as body.d["glowMap"], rendered at write time
    lights.d["components"] = {"electrics": {"customValues": [["electricsName", "electricsFunction", "electricsDefault"]]
                                            + _luz["customValues"]}}

# ================================================================== SKINS
skin_objs = []
for pname, label, s in skin_parts:
    sp = Part(pname, "paint_design", label, 500)
    sp.d["information"]["authors"] = "Pedro Fernandes (Skins PBSU/R)"
    sp.d["globalSkin"] = s
    skin_objs.append(sp)

# ================================================================== MASS TRIM + AIR SUSPENSION (static load)
# Shell node weights are scaled (with a linear gradient along the bus) so the total and the front axle load
# hit TARGET_TOTAL / TARGET_AXLE_F.  Then the bag pressures are set from the static load of each axle.
WHEEL_KG = 16 * 2 * 2.5 + 16 * 2 * 1.3          # pressureWheels hub + tyre nodes per wheel
FUEL_KG, FUEL_Y = 510.0, -0.55                  # full tank: the game adds this mass to the fuel nodes
N_WHEELS = {"F": 2, "D": 4, "T": 2}
AXLE_Y = {"F": AX_F, "D": AX_D, "T": AX_T}
unsprung_kg = {k: N_WHEELS[k] * WHEEL_KG for k in "FDT"}
for nm in unsprung:
    key = {"f": "F", "d": "D", "t": "T"}[nm[0]]
    unsprung_kg[key] += node_mass[nm]
# rear bags: drive + tag of one side share one circuit, so the rear load splits by bag area
bag_area = {}
for part_, key, s, seat, top, nb in bag_rows:
    bag_area[key] = bag_area.get(key, 0) + BAG_A[key]
A_R = bag_area["D"] + bag_area["T"]
Y_R = (bag_area["D"] * AX_D + bag_area["T"] * AX_T) / A_R
shell = {nm for nm, _ in body_nodes}
fixed = {k: v for k, v in node_mass.items() if k not in unsprung and k not in shell}      # engine, mounts, props...
M_fixed = sum(fixed.values()) + FUEL_KG
Y_fixed = (sum(node_mass[k] * nodes_pos[k][1] for k in fixed) + FUEL_KG * FUEL_Y)
Ms = TARGET_TOTAL - sum(unsprung_kg.values())                  # sprung mass target
F_sprung = TARGET_AXLE_F - unsprung_kg["F"]
y_cg = Y_R - F_sprung / Ms * (Y_R - AX_F)                      # sprung CG that gives the front axle load
M_shell = Ms - M_fixed
Y_shell = (Ms * y_cg - Y_fixed) / M_shell                      # required shell CG
w0 = sum(w for _, w in body_nodes)
ym0 = sum(w * nodes_pos[nm][1] for nm, w in body_nodes) / w0
yy = sum(w * (nodes_pos[nm][1] - ym0) ** 2 for nm, w in body_nodes) / w0
grad = (Y_shell - ym0) / yy                                    # w_i * (1 + grad*(y-ym0)) moves the CG by grad*var
for nm, w in body_nodes:
    f = max(0.4, min(2.0, 1 + grad * (nodes_pos[nm][1] - ym0)))
    nw = round(w * f * M_shell / w0, 2)
    node_opt[nm]["nodeWeight"] = nw
    node_mass[nm] = nw
sprung = {k: v for k, v in node_mass.items() if k not in unsprung}
M = sum(sprung.values()) + FUEL_KG
cy = (sum(node_mass[k] * nodes_pos[k][1] for k in sprung) + FUEL_KG * FUEL_Y) / M
cz = (sum(node_mass[k] * nodes_pos[k][2] for k in sprung) + FUEL_KG * 0.62) / M
LOAD_F = M * 9.81 * (Y_R - cy) / (Y_R - AX_F)                 # sprung load on the front bags (N)
LOAD_R = M * 9.81 - LOAD_F
corner = {"F": LOAD_F / 2, "D": LOAD_R * bag_area["D"] / A_R / 2, "T": LOAD_R * bag_area["T"] / A_R / 2}
gauge = {"F": LOAD_F / bag_area["F"], "D": LOAD_R / A_R, "T": LOAD_R / A_R}      # Pa
PSI = 6894.757
air_info = {"sprung_kg": round(M), "cg_y": round(cy, 2), "cg_z": round(cz, 2),
            "axle_kg": {k: round(corner[k] * 2 / 9.81 + unsprung_kg[k]) for k in "FDT"},
            "psi": {k: round(gauge[k] / PSI, 1) for k in "FDT"}}
# bag + stops + droop limit
BAG_GROUP = {("F", "l"): "frontLeft", ("F", "r"): "frontRight", ("D", "l"): "rearLeft", ("D", "r"): "rearRight",
             ("T", "l"): "rearLeft", ("T", "r"): "rearRight"}
bag_data = [["beamName", "groupName"]]
bag_len = {}            # design (= ride height) length of each bag: the levelling target
TRAVEL_BUMP, TRAVEL_DROOP = 0.11, 0.10
RIDE_TRIM = 0.004       # levelling target = design + 4 mm: the height STEER_TRIM and $toe_F were tuned at (until 14/11/2026
                        # the game's levelling locked the bag length of the first step after spawn, ~4 mm above design).
                        # The straight line is sensitive to it: at design height the loaded bus pulled left, 8.4 km at 50 km/h
RIDE_MIN_MM, RIDE_MAX_MM = 40, 60      # $alturaRodagem range: the stops stay fixed to the axle, so +60 mm leaves 40 mm
                                       # of droop and -40 mm leaves the bag 10 mm above the first rubber stop (50 mm)
for part_, key, s, seat, top, nb in bag_rows:
    L0 = dist(seat, top)
    nm = "airbag_%s%s%s" % (key, s.upper(), "" if nb == 1 else str(len([r for r in bag_data[1:] if r[0].startswith("airbag_%s%s" % (key, s.upper()))]) + 1))
    bag_data.append([nm, BAG_GROUP[(key, s)], {"crossFlowTag": BAG_GROUP[(key, s)]}])
    bag_len[nm] = L0
    b = beams_sec(part_)
    b.opt(beamPrecompression=1, beamType="|PRESSURED", beamLongBound=1, beamShortBound=1)
    b.opt(beamSpring=100, beamDamp=0, beamDeform=150000, beamStrength=400000, beamLimitSpring=0, beamLimitDamp=0)
    beam(part_, seat, top, name=nm, pressurePSI=round(gauge[key] / PSI, 2), surface=BAG_A[key], volumeCoef=1,
         pressureLimitPSI=300)
    # progressive rubber stops inside the bag (from ride height) and the droop limit; rates per side / nb
    kc = corner[key] / 9.81 / 2700 / nb          # scale to a 2.7 t corner
    b.opt(beamPrecompression=1, beamType="|BOUNDED", beamLongBound=1, beamShortBound=1)
    b.opt(beamSpring=0, beamDamp=0, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
    for k_, (trav, rate) in enumerate(((0.05, 250000), (0.075, 600000), (0.095, 1500000))):
        beam(part_, seat, top, beamShortBound=round(trav / L0, 4), beamLongBound=5,
             beamLimitSpring=round(rate * kc), beamLimitDamp=round(rate * kc * 0.02))
    beam(part_, seat, top, beamShortBound=1, beamLongBound=round(TRAVEL_DROOP / L0, 4),
         beamLimitSpring=round(3000000 * kc), beamLimitDamp=round(30000 * kc))
    b.opt(beamType="|SUPPORT", beamLongBound=5)
    b.opt(beamSpring=round(15001000 * kc), beamDamp=1000, beamDeform=400000, beamStrength=2000000)
    beam(part_, seat, top, beamPrecompression=round(1 - TRAVEL_BUMP / L0, 4))
    b.opt(**BEAM_RESET)
    b.opt(beamLimitSpring="", beamLimitDamp="")
# tuning variables (part g8dd_air, menu Tuning): ride height offset (mm), damper and anti-roll bar multipliers
def damp_expr(c):
    return "$=%d*$amortecimento" % round(c)


# shocks: damping per side from c_crit of the corner (bag rate estimated isothermal P_abs*A/L), split over the
# shocks of that side and corrected for their incline
shock_info = {}
for key in "FDT":
    rows_ = [r for r in shock_rows if r[1] == key and r[2] == "l"]
    bags = [r for r in bag_rows if r[1] == key and r[2] == "l"]
    k_side = sum((gauge[key] + 101325) * BAG_A[key] / dist(r[3], r[4]) for r in bags)
    m_side = corner[key] / 9.81
    c_side = 2 * math.sqrt(k_side * m_side) * ZETA
    shock_info[key] = {"k_side": round(k_side), "f_hz": round(math.sqrt(k_side / m_side) / 2 / math.pi, 2),
                       "c_side": round(c_side)}
    for part_, key_, s, bot, top in [r for r in shock_rows if r[1] == key]:
        pb, pt = nodes_pos[bot], nodes_pos[top]
        cosz = abs(pt[2] - pb[2]) / dist(bot, top)
        c = c_side / len(rows_) / cosz ** 2
        b = beams_sec(part_)
        b.opt(beamPrecompression=1, beamType="|BOUNDED", beamLongBound=1, beamShortBound=1)
        b.opt(beamSpring=0, beamDeform=150000, beamStrength=400000, beamLimitSpring=0, beamLimitDamp=0)
        beam(part_, bot, top, beamDamp=damp_expr(1.0 * c), beamDampRebound=damp_expr(1.6 * c),
             beamDampFast=damp_expr(0.65 * c), beamDampReboundFast=damp_expr(1.1 * c), beamDampVelocitySplit=0.12,
             dampCutoffHz=500)
        b.opt(**BEAM_RESET)
# anti-roll bars: dihedral torsion bars about the axle line, arms = the lower links
arb_info = {}
for part_, key, n1, n2, n3, n4 in arb_rows:
    half = abs(nodes_pos[n2][0])
    arm = math.hypot(nodes_pos[n1][1] - nodes_pos[n2][1], nodes_pos[n1][2] - nodes_pos[n2][2])
    k = ARB_ROLL[key] / (2 * half / arm) ** 2
    arb_info[key] = round(k)
    tb = part_.sec("torsionbars", ["id1:", "id2:", "id3:", "id4:"])
    tb.opt(spring="$=%d*$barraEstab" % round(k), damp="$=%d*$barraEstab" % round(k * 0.01), deform="FLT_MAX", strength="FLT_MAX")
    tb.add(n1, n2, n3, n4)

# ================================================================== AIR SYSTEM (tank, compressor, levelling)
air = Part(P + "_air", P + "_air", "Suspensao a ar com nivelamento", 6000)
air.d["variables"] = [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                      ["$startAir", "range", "psi", "Chassis", 120, 0, 130, "Pressao do reservatorio", "Pressao inicial do ar", {"stepDis": 1}],
                      ["$alturaRodagem", "range", "mm", "Suspension", 0, -RIDE_MIN_MM, RIDE_MAX_MM, "Altura de rodagem",
                       "Altura que o nivelamento a ar mantem, em relacao a altura de projeto (0). Negativo abaixa, positivo levanta",
                       {"stepDis": 5}],
                      ["$amortecimento", "range", "", "Suspension", 1, 0.6, 1.6, "Amortecedores",
                       "Multiplica a carga dos amortecedores dos tres eixos (1 = padrao, zeta ~0,3)", {"stepDis": 0.05}],
                      ["$barraEstab", "range", "", "Suspension", 1, 0.5, 1.5, "Barras estabilizadoras",
                       "Multiplica a rigidez das barras estabilizadoras (1 = padrao, ~5 graus de rolagem por g)", {"stepDis": 0.05}]]
air.d["energyStorage"] = [["type", "name"], ["pressureTank", "mainAirTank"]]
air.d["mainAirTank"] = {"isPrimarySupply": True, "capacity": 0.12, "startingPressure": "$=$startAir*6895"}
air.d["powertrain"] = [["type", "name", "inputName", "inputIndex"], ["compressor", "airCompressor1", "mainEngine", 2]]
air.d["airCompressor1"] = {"energyStorage": "mainAirTank", "pumpDisplacement": 0.0006}
air.d["mainEngine"] = {"numberOfOutputPorts": 2}
air.d["controller"] = [["fileName"], ["pneumatics/actuators", {"name": "airbags"}],
                       ["pneumatics/autoLevelSuspension", {"name": "airSuspension"}],
                       # ajoelhar e subir/descer (lua/controller/g8_nivel.lua, mantido a mao)
                       ["g8_nivel", {"name": "nivel", "rideOffset": "$=$alturaRodagem/1000", "minOffset": -RIDE_MIN_MM / 1000,
                                     "maxOffset": RIDE_MAX_MM / 1000, "step": 0.02, "kneelDrop": 0.07, "kneelMin": -0.08}]]
# acoes de teclado do g8_nivel (g8_1800dd.interaction.json); a lista de actionsEnabled das partes se soma
air.d["actionsEnabled"] = [["id"], ["g8dd_susp_subir"], ["g8dd_susp_descer"], ["g8dd_ajoelhar"]]
air.d["airSuspension"] = {"actuationStartDistance": 0.006, "actuationEndDistance": 0.03, "actuationDelay": 3,
                          "actuatorGroups": "airSuspensionData"}
ctl = {g: next(r[0] for r in bag_data[1:] if r[1] == g and ("_F" in r[0] or "_D" in r[0])) for g in
       ("frontLeft", "frontRight", "rearLeft", "rearRight")}
air.d["airSuspensionData"] = [["beamGroup", "controlBeamName", "controlGroupName"]] + \
    [[g, ctl[g], g, {"defaultTargetLength": "$=%.4f+$alturaRodagem/1000" % (bag_len[ctl[g]] + RIDE_TRIM)}] for g in ("frontLeft", "frontRight", "rearLeft", "rearRight")]
air.d["airbags"] = {"airTankName": "mainAirTank", "supplyHoseRadius": 0.012, "pressureDumpFlowRate": 0.008,
                    "maxSupplyPressurePSI": 110, "crossFlowBetweenBeams": True, "pressuredBeams": "airbagBeamData",
                    "crossFlowGroups": "airbagCrossFlow", "groupSounds": "airbagBeamSoundData"}
air.d["airbagBeamData"] = bag_data
air.d["airbagCrossFlow"] = [["crossFlowTag", "virtualBufferCapacity"],
                            ["frontLeft", 0.004], ["frontRight", 0.004], ["rearLeft", 0.006], ["rearRight", 0.006]]
air.d["airbagBeamSoundData"] = [["groupName", "soundIncrease", "soundDecrease", "volumeIncrease", "volumeDecrease", "node:"],
                                {"flowRateVolumeFactor": 500}, {"startFlowRateThreshold": 0.003, "stopFlowRateThreshold": 0.0001},
                                ["frontLeft", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "fstl"],
                                ["frontRight", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "fstr"],
                                ["rearLeft", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "dst1l"],
                                ["rearRight", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "dst1r"]]

# ================================================================== PASSENGER + LUGGAGE LOAD (optional part)
load_full = Part(P + "_carga_cheio", P + "_carga", "Lotado (passageiros + bagagem, %.1f t)" % (LOAD_TOTAL / 1000), 0)
load_empty = Part(P + "_carga_vazio", P + "_carga", "Vazio", 0)
LOAD_PTS = [(0.0, -4.4, 2.60, "n"), (0.0, -2.6, 2.60, "n"), (0.0, -0.8, 2.60, "n"), (0.0, 1.0, 2.60, "n"),
            (0.0, 2.8, 2.60, "n"), (0.0, 4.6, 2.60, "n"), (0.0, 6.3, 2.60, "n"),
            (0.0, -1.6, 1.00, "k"), (0.0, 0.6, 1.00, "k"), (0.0, 2.5, 1.10, "k")]
y_load = Y_R - LOAD_AXLE_F / LOAD_TOTAL * (Y_R - AX_F)
ws_ = [1.0] * len(LOAD_PTS)
ym_ = sum(p_[1] for p_ in LOAD_PTS) / len(LOAD_PTS)
vy_ = sum((p_[1] - ym_) ** 2 for p_ in LOAD_PTS) / len(LOAD_PTS)
g_ = (y_load - ym_) / vy_
ws_ = [max(0.2, 1 + g_ * (p_[1] - ym_)) for p_ in LOAD_PTS]
sw_ = sum(ws_)
nl = nodes_sec(load_full)
nl.opt(collision=False)
nl.opt(selfCollision=False)
nl.opt(group="")
bl = beams_sec(load_full)
bl.opt(**BEAM_RESET)
bl.opt(beamSpring=3001000, beamDamp=2500, beamDeform="FLT_MAX", beamStrength="FLT_MAX")
for j, ((x, y, z, rowk), w) in enumerate(zip(LOAD_PTS, ws_)):
    nm = "carga%d" % j
    node(load_full, nm, x, y, z, round(LOAD_TOTAL * w / sw_, 1))
    targets = sorted([q for q in nodes_pos if re.fullmatch(r"[%s]\d\da?(ll|rr|l|r)" % ("mn" if rowk == "n" else "fk"), q)],
                     key=lambda q: abs(nodes_pos[q][1] - y))[:8]
    for t in targets:
        beam(load_full, nm, t)
for nm in [q for q in nodes_pos if q.startswith("carga")]:
    del node_mass[nm]           # optional part: not in the empty mass

# ================================================================== MAIN PART FILL
main.d["slots2"] = [
    ["name", "allowTypes", "denyTypes", "default", "description"],
    [P + "_body", [P + "_body"], [], P + "_body", "Carroceria", {"coreSlot": True}],
    [P + "_axle_F", [P + "_axle_F"], [], P + "_axle_F", "Eixo dianteiro", {"coreSlot": True}],
    [P + "_axle_D", [P + "_axle_D"], [], P + "_axle_D", "Eixo de tracao", {"coreSlot": True}],
    [P + "_axle_T", [P + "_axle_T"], [], P + "_axle_T", "Terceiro eixo", {"coreSlot": True}],
    [P + "_chassi", [P + "_chassi"], [], P + "_chassi_scania", "Chassi (Scania ou Mercedes-Benz)", {"coreSlot": True}],
    [P + "_fueltank", [P + "_fueltank"], [], P + "_fueltank", "Tanque", {"coreSlot": True}],
    [P + "_air", [P + "_air"], [], P + "_air", "Suspensao a ar", {"coreSlot": True}],
    [P + "_carga", [P + "_carga"], [], P + "_carga_vazio", "Carga (passageiros e bagagem)"],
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

# ================================================================== MIRRORS (15/11/2026)
# Glass meshes in g8dd_espelhos.dae and camera data in espelhos.json, both from gen_espelhos_dae.py (run it first).
# The mirror camera rides on three nose nodes; refBaseTranslation = camera - idRef in vehicle axes.
MIRROR_NODES = {"L": ("m00l", "r00l", "m00al"), "R": ("m00r", "r00r", "m00ar")}
_esp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "espelhos.json")
if os.path.exists(_esp_path):
    mir = body.sec("mirrors", ["mesh", "idRef:", "id1:", "id2:"])
    for e in json.load(open(_esp_path, encoding="utf-8")):
        ref, id1, id2 = MIRROR_NODES[e["side"]]
        fb.add(e["mesh"], [P + "_body"])
        off = {k: r3(e["camera"][i] - r3(nodes_pos[ref][i])) for i, k in enumerate("xyz")}
        mir.add(e["mesh"], ref, id1, id2, {"refBaseTranslation": off, "baseRotationGlobal": e["baseRotationGlobal"],
                                           "label": e["label"], "icon": e["icon"], "UiColumn": e["UiColumn"], "UiRow": 0})


# ================================================================== CABINE: VOLANTE E PAINEL DE CADA CHASSI (20/11/2026)
# Scania: o volante e os ponteiros de sempre, agora na peca g8dd_chassi_scania (mesmas linhas e nos sw/gs/gr do body).
# Mercedes-Benz: volante e cluster do Millenium V O 500 U do usuario (mod mi_v2), copiados por gen_cabine_mb.py (rode
# antes; grava g8dd_cabine_mb.dae, cabine_mb.materials.json e cabine_mb.json). O volante usa a moldura, o giro e o
# multiplicador do volante Scania; os ponteiros usam a moldura gs0/gsx/gsy (mesma normal do mostrador) com o pivo em
# baseTranslationGlobal: nenhum no ou viga novo. O cluster Scania (material g8dd_instrumental_scania_euro_6: face,
# caixa e g8dd_painel_tela) e trocado por um material invisivel pelo glowMap desta peca, com a electric g8dd_chassi_mb
# que o g8_painel.lua liga quando acha a secao "g8dd_painel_cfg" (so a peca Mercedes a declara).
_sp = chassi_sc.sec("props", PROPS_HDR)
for _r in scania_props:
    _sp.add(*_r)
_cab_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cabine_mb.json")
if os.path.exists(_cab_path):
    _cab = json.load(open(_cab_path, encoding="utf-8"))
    _mp = chassi_mb.sec("props", PROPS_HDR)
    _sw = [r for r in scania_props if r[0] == "steering"][0]
    _mp.add(*([_sw[0], _cab["volante"]["mesh"]] + _sw[2:]))
    for _p in _cab["ponteiros"]:
        _mp.add(_p["func"], _p["mesh"], "gs0", "gsx", "gsy", {"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 0, "z": PROP_SPIN},
                {"x": 0, "y": 0, "z": 0}, 0, _p["max"], 0, _p["mult"],
                {"baseTranslationGlobal": dict(zip("xyz", _p["pivot"]))})
    _mfb = chassi_mb.sec("flexbodies", ["mesh", "[group]:", "nonFlexMaterials"])
    _mfb.add(_cab["painel"], [P + "_body"])
    _mfb.add(_cab["fundo"], [P + "_body"])
    chassi_mb.d["glowMap"] = {P + "_instrumental_scania_euro_6": {"simpleFunction": {"g8dd_chassi_mb": 1},
                                                                   "off": P + "_instrumental_scania_euro_6",
                                                                   "on": P + "_mb_oculto"}}
    chassi_mb.d["g8dd_painel_cfg"] = {"marca": "mercedes", "modelo": "O 500 RSD 2445", "cambio": "TraXon"}

# ================================================================== WRITE
def write(fname, parts):
    txt = "{\n" + ",\n".join(p.render() for p in parts) + "\n}\n"
    json.loads(txt)   # strict JSON sanity check (jbeam is a superset)
    with open(os.path.join(veh_dir, fname), "w", encoding="utf-8") as f:
        f.write(txt)


write(P + ".jbeam", [main, body, lights])
write(P + "_suspension.jbeam", [axle_parts["F"], axle_parts["D"], axle_parts["T"], air, load_empty, load_full])
write(P + "_powertrain.jbeam", [chassi_sc, chassi_mb, eng, trans, eng_mb, trans_mb, fuel])
write(P + "_skins.jbeam", skin_objs)
total = sum(node_mass.values()) + 8 * WHEEL_KG + FUEL_KG
print(json.dumps({"nodes": len(nodes_pos), "sprung_mass": round(M), "total_mass_est": round(total),
                  "cg_y": round(cy, 2), "cg_z": round(cz, 2), "air": air_info, "shocks": shock_info,
                  "arb_spring": arb_info, "steering": steer_info,
                  "beams": {p.name: len(p.secs["beams"].rows) for p in [main, body, lights, eng, fuel] + list(axle_parts.values()) if "beams" in p.secs}}, indent=1))
