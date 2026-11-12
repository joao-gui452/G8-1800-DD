"""Offline node/beam stability check for jbeam vehicles (BeamNG runs physics at 2000 Hz).

Usage: physcheck.py <vehicle_dir> <main_part> [--pc file.pc] [--sim]
Metric: largest eigenvalue of M^-1 (K dt^2/4 + C dt/2). An explicit integrator diverges above 1.
"""
import sys, os, re, json, glob, math
import numpy as np

DT = 0.0005
TOKEN = re.compile(r'\s+|,|:|//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"|[\[\]{}]|-?\d+\.?\d*(?:[eE][-+]?\d+)?|true|false|null|FLT_MAX', re.S)


def parse_relaxed(txt):
    """jbeam is JSON with optional commas and comments."""
    toks, i = [], 0
    while i < len(txt):
        m = TOKEN.match(txt, i)
        if not m:
            i += 1
            continue
        t = m.group(0)
        i = m.end()
        if t[0].isspace() or t in (",", ":") or t.startswith("//") or t.startswith("/*"):
            continue
        toks.append(t)
    pos = 0

    def val():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "{":
            d = {}
            while toks[pos] != "}":
                k = val()
                d[k] = val()
            pos += 1
            return d
        if t == "[":
            a = []
            while toks[pos] != "]":
                a.append(val())
            pos += 1
            return a
        if t[0] == '"':
            return t[1:-1]
        if t == "true":
            return True
        if t == "false":
            return False
        if t == "null":
            return None
        if t == "FLT_MAX":
            return "FLT_MAX"
        return float(t)
    return val()


def load_all(veh_dir):
    parts = {}
    for f in glob.glob(os.path.join(veh_dir, "*.jbeam")):
        try:
            parts.update(parse_relaxed(open(f, encoding="utf-8", errors="replace").read()))
        except Exception as e:
            print("parse failed", f, e)
    return parts


def select_parts(parts, main, pc):
    chosen = {}
    overrides = (pc or {}).get("parts", {})

    def visit(name):
        if name not in parts or name in chosen:
            return
        chosen[name] = parts[name]
        for key in ("slots2", "slots"):
            for row in parts[name].get(key, [])[1:]:
                if isinstance(row, list):
                    slot = row[0]
                    default = row[3] if key == "slots2" else row[1]
                    visit(overrides.get(slot, default) or "")
    visit(main)
    return chosen


class Vars:
    def __init__(self, parts, pc):
        self.v = {}
        for p in parts.values():
            for r in p.get("variables", [])[1:]:
                if isinstance(r, list):
                    self.v[r[0]] = r[4]
        self.v.update((pc or {}).get("vars", {}))

    def num(self, x, fallback=None):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return float(x)
        if isinstance(x, str):
            if x == "FLT_MAX":
                return math.inf
            if x.startswith("$="):
                try:
                    return float(eval(re.sub(r"\$(\w+)", lambda m: repr(self.v.get("$" + m.group(1), 1)), x[2:])))
                except Exception:
                    return fallback
            if x.startswith("$"):
                return float(self.v.get(x, fallback if fallback is not None else 0))
        return fallback


class Model:
    def __init__(self):
        self.idx, self.pos, self.mass, self.names = {}, [], [], []
        self.b = []        # a, b, k, c, c_rebound, type, precomp, klimit, long, short

    def add_node(self, name, p, m):
        self.idx[name] = len(self.pos)
        self.names.append(name)
        self.pos.append(p)
        self.mass.append(max(m, 0.01))
        return self.idx[name]

    def add_beam(self, a, b, k, c, cr=None, typ=0, pre=1.0, klim=0.0, lng=1.0, sht=1.0):
        self.b.append((a, b, k, c, c if cr is None else cr, typ, pre, klim, lng, sht))


def build(parts, vars_):
    M = Model()
    # nodes + camera nodes
    for p in parts.values():
        st = {"nodeWeight": 25.0}
        for r in p.get("nodes", [])[1:]:
            if isinstance(r, dict):
                st.update(r)
            else:
                o = dict(st)
                if len(r) > 4 and isinstance(r[4], dict):
                    o.update(r[4])
                M.add_node(r[0], (r[1], r[2], r[3]), vars_.num(o.get("nodeWeight"), 25.0))

    def beam_row(st, r, cols=2):
        o = dict(st)
        for e in r[cols:]:
            if isinstance(e, dict):
                o.update(e)
        ia, ib = M.idx.get(r[0]), M.idx.get(r[1])
        if ia is None or ib is None:
            return
        typ = {"|NORMAL": 0, "|HYDRO": 0, "|BOUNDED": 1, "|SUPPORT": 2, "|PRESSURED": 3}.get(o.get("beamType", "|NORMAL"), 0)
        k = vars_.num(o.get("beamSpring"), 1e7) or 0.0
        c = vars_.num(o.get("beamDamp"), 0.0) or 0.0
        cr = vars_.num(o.get("beamDampRebound"), c) or 0.0
        pre = vars_.num(o.get("beamPrecompression"), 1.0) or 1.0
        klim = vars_.num(o.get("beamLimitSpring"), 0.0) or 0.0
        lng = vars_.num(o.get("beamLongBound"), 1.0)
        sht = vars_.num(o.get("beamShortBound"), 1.0)
        M.add_beam(ia, ib, k, c, cr, typ, pre, klim, lng, sht)

    for p in parts.values():
        for sec in ("beams", "hydros"):
            st = {}
            for r in p.get(sec, [])[1:]:
                if isinstance(r, dict):
                    st.update(r)
                else:
                    beam_row(st, r)
        st = {}
        for r in p.get("camerasInternal", [])[1:]:
            if isinstance(r, dict):
                st.update(r)
            else:
                cam = M.add_node("cam_%s_%d" % (r[0], len(M.pos)), (r[1], r[2], r[3]), vars_.num(st.get("nodeWeight"), 3.0))
                for n in r[5:]:
                    if isinstance(n, str) and n in M.idx:
                        M.add_beam(cam, M.idx[n], vars_.num(st.get("beamSpring"), 900), vars_.num(st.get("beamDamp"), 200))
    # wheels: options may be spread over several parts, so gather them first
    base = {}
    for p in parts.values():
        for r in p.get("pressureWheels", [])[1:]:
            if isinstance(r, dict):
                base.update(r)
    wheels = []
    for p in parts.values():
        st = dict(base)
        for r in p.get("pressureWheels", [])[1:]:
            if isinstance(r, dict):
                st.update(r)
                continue
            o = dict(st)
            if len(r) > 8 and isinstance(r[8], dict):
                o.update(r[8])
            if r[3] in M.idx and r[4] in M.idx:
                wheels.append((r[0], r[3], r[4], o))
    n_core = len(M.pos)
    for name, n1, n2, o in wheels:
        add_wheel(M, name, n1, n2, o, vars_)
    return M, n_core, wheels


def add_wheel(M, name, n1, n2, o, vars_):
    p1, p2 = np.array(M.pos[M.idx[n1]]), np.array(M.pos[M.idx[n2]])
    axis = (p2 - p1) / np.linalg.norm(p2 - p1)
    mid = (p1 + p2) / 2 + axis * (vars_.num(o.get("wheelOffset"), 0.0) or 0.0)
    g = lambda k, d=0.0: vars_.num(o.get(k), d) or 0.0
    rays = int(g("numRays", 10))
    hr, r, hw, tw = g("hubRadius"), g("radius"), g("hubWidth", 0.2), g("tireWidth", 0.2)
    perp = np.cross(axis, [0, 0, 1.0])
    perp /= np.linalg.norm(perp)
    up = np.cross(perp, axis)

    def ring(radius, w, phase, off):
        out = []
        for i in range(rays):
            a = 2 * math.pi * i / rays
            for side, ph in ((-1, 0), (1, 0.5)):
                aa = a + ph * 2 * math.pi / rays + phase
                out.append(mid + axis * side * w / 2 + (perp * math.cos(aa) + up * math.sin(aa)) * radius)
        return out
    hub = [M.add_node("%s_h%d" % (name, i), tuple(q), g("hubNodeWeight", 1)) for i, q in enumerate(ring(hr, hw, 0, 0))]
    tire = [M.add_node("%s_t%d" % (name, i), tuple(q), g("nodeWeight", 1)) for i, q in enumerate(ring(r, tw, 0, 0))]
    a1, a2 = M.idx[n1], M.idx[n2]
    ts, td = g("hubTreadBeamSpring", 1e6), g("hubTreadBeamDamp")
    ps, pd = g("hubPeripheryBeamSpring", 1e6), g("hubPeripheryBeamDamp")
    ss, sd = g("hubSideBeamSpring", 1e6), g("hubSideBeamDamp")
    rs = g("hubReinfBeamSpring", ss) if not (isinstance(o.get("hubReinfBeamSpring"), (int, float)) and o["hubReinfBeamSpring"] < 0) else ss
    rd = g("hubReinfBeamDamp", sd) if not (isinstance(o.get("hubReinfBeamDamp"), (int, float)) and o["hubReinfBeamDamp"] < 0) else sd
    tt, tp, ts2 = g("wheelTreadBeamSpring", 5e5), g("wheelPeripheryBeamSpring", 5e5), g("wheelSideBeamSpringExpansion", 1e6)
    tdp, pdp, sdp = g("wheelTreadBeamDamp"), g("wheelPeripheryBeamDamp"), g("wheelSideBeamDampExpansion", 100)
    rf, rfd = g("wheelReinfBeamSpring"), g("wheelReinfBeamDamp")
    n = 2 * rays
    for i in range(rays):
        oh, ih = hub[2 * i], hub[2 * i + 1]
        noh, nih = hub[2 * ((i + 1) % rays)], hub[2 * ((i + 1) % rays) + 1]
        it, ot = tire[2 * i], tire[2 * i + 1]
        nit, not_ = tire[2 * ((i + 1) % rays)], tire[2 * ((i + 1) % rays) + 1]
        for x, y in ((oh, ih), (ih, noh)):
            M.add_beam(x, y, ts, td)
        for x, y in ((oh, noh), (ih, nih)):
            M.add_beam(x, y, ps, pd)
        M.add_beam(oh, a1, rs, rd)
        M.add_beam(oh, a2, ss, sd)
        M.add_beam(ih, a1, ss, sd)
        M.add_beam(ih, a2, rs, rd)
        for x, y in ((it, ot), (ot, nit)):
            M.add_beam(x, y, tt, tdp)
        for x, y in ((it, nit), (ot, not_)):
            M.add_beam(x, y, tp, pdp)
        for x, y in ((oh, ot), (ot, noh), (ih, it), (ih, nit)):
            M.add_beam(x, y, ts2, sdp)
        if o.get("enableTireReinfBeams"):
            M.add_beam(it, oh, rf, rfd)
            M.add_beam(ih, ot, rf, rfd)


def stability(M, with_limits=False):
    N = len(M.pos)
    P = np.array(M.pos)
    A = np.zeros((3 * N, 3 * N))
    for a, b, k, c, cr, typ, pre, klim, lng, sht in M.b:
        d = P[b] - P[a]
        L = np.linalg.norm(d)
        if L < 1e-6:
            continue
        u = d / L
        ke = k if typ in (0, 2) else 0.0
        if typ == 1:
            ke = k
        if typ == 3:
            ke = 0.0
        if with_limits and typ in (1, 3):
            ke = max(ke, klim)
        e = (ke * DT * DT / 4 + max(c, cr) * DT / 2) * np.outer(u, u)
        ia, ib = 3 * a, 3 * b
        A[ia:ia + 3, ia:ia + 3] += e
        A[ib:ib + 3, ib:ib + 3] += e
        A[ia:ia + 3, ib:ib + 3] -= e
        A[ib:ib + 3, ia:ia + 3] -= e
    s = 1.0 / np.sqrt(np.repeat(np.array(M.mass), 3))
    A = A * s[:, None] * s[None, :]
    w, v = np.linalg.eigh(A)
    out = []
    for j in (-1, -2, -3, -4, -5, -6):
        amp = (v[:, j] ** 2).reshape(-1, 3).sum(axis=1)
        top = np.argsort(amp)[::-1][:4]
        out.append((float(w[j]), [(M.names[t], round(float(amp[t]), 2)) for t in top]))
    return out


def local_report(M, n=20):
    """Worst individual nodes: stiffness + damping seen by each node relative to its own mass."""
    N = len(M.pos)
    P = np.array(M.pos)
    D = np.zeros((N, 3, 3))
    for a, b, k, c, cr, typ, pre, klim, lng, sht in M.b:
        d = P[b] - P[a]
        L = np.linalg.norm(d)
        if L < 1e-6:
            continue
        u = d / L
        ke = k if typ in (0, 1, 2) else 0.0
        e = (ke * DT * DT / 4 + max(c, cr) * DT / 2) * np.outer(u, u)
        D[a] += e
        D[b] += e
    val = [np.linalg.eigvalsh(D[i]).max() / M.mass[i] for i in range(N)]
    order = np.argsort(val)[::-1][:n]
    return [(M.names[i], round(float(val[i]), 3), round(M.mass[i], 1)) for i in order]


def short_beams(M, limit=0.06):
    P = np.array(M.pos)
    return [(M.names[a], M.names[b], round(float(np.linalg.norm(P[a] - P[b])), 3))
            for a, b, *_ in M.b if np.linalg.norm(P[a] - P[b]) < limit]


def simulate(parts, vars_, seconds=8.0, fuel_kg=510.0, kick_at=4.0):
    """Time domain run without tire rings: wheels are vertical contact springs on the hub nodes."""
    M, n_core, wheels = build(parts, vars_)
    idx = M.idx
    N = n_core
    P0 = np.array(M.pos[:N], dtype=np.float64)
    mass = np.array(M.mass[:N], dtype=np.float64)
    fuelnodes = [i for i, n in enumerate(M.names[:N]) if re.fullmatch(r"ft\d+", n)]
    for i in fuelnodes:
        mass[i] += fuel_kg / len(fuelnodes)
    contact = []
    seen_axis = {}
    for name, n1, n2, o in wheels:
        rays = int(vars_.num(o.get("numRays"), 16))
        wm = 2 * rays * (vars_.num(o.get("hubNodeWeight"), 2) + vars_.num(o.get("nodeWeight"), 1))
        mass[idx[n1]] += wm / 2
        mass[idx[n2]] += wm / 2
        contact.append((idx[n1], idx[n2], vars_.num(o.get("radius"), 0.5)))
    B = [b for b in M.b if b[0] < N and b[1] < N]
    a = np.array([b[0] for b in B])
    b_ = np.array([b[1] for b in B])
    k = np.array([b[2] for b in B])
    c = np.array([b[3] for b in B])
    cr = np.array([b[4] for b in B])
    typ = np.array([b[5] for b in B])
    pre = np.array([b[6] for b in B])
    klim = np.array([b[7] for b in B])
    lng = np.array([min(b[8], 10) for b in B])
    sht = np.array([min(b[9], 10) for b in B])
    L = np.linalg.norm(P0[b_] - P0[a], axis=1)
    ground = min(P0[c_[0], 2] - c_[2] for c_ in contact)
    x, v = P0.copy(), np.zeros_like(P0)
    steps = int(seconds / DT)
    ramp = 0.5
    ca = np.array([q[0] for q in contact])
    cb = np.array([q[1] for q in contact])
    cR = np.array([q[2] for q in contact])
    log, blown = [], None
    K_TIRE, C_TIRE = 1.0e6, 4000.0
    for s in range(steps):
        t = s * DT
        p = pre if t >= ramp else 1 + (pre - 1) * (t / ramp)
        L0 = L * p
        d = x[b_] - x[a]
        ln = np.sqrt((d * d).sum(axis=1))
        ln = np.maximum(ln, 1e-6)
        u = d / ln[:, None]
        vr = ((v[b_] - v[a]) * u).sum(axis=1)
        cc = np.where(vr > 0, cr, c)
        ext = ln - L0
        f = np.zeros_like(ln)
        nm = typ == 0
        f[nm] = k[nm] * ext[nm] + cc[nm] * vr[nm]
        bd = typ == 1
        f[bd] = k[bd] * ext[bd] + cc[bd] * vr[bd]
        over = bd & (ln > L * (1 + lng))
        f[over] += klim[over] * (ln[over] - L[over] * (1 + lng[over]))
        under = bd & (ln < L * (1 - sht))
        f[under] += klim[under] * (ln[under] - L[under] * (1 - sht[under]))
        sp = (typ == 2) & (ln < L0)
        f[sp] = k[sp] * ext[sp] + cc[sp] * vr[sp]
        Fv = u * f[:, None]
        F = np.zeros_like(x)
        for ax in range(3):
            F[:, ax] = np.bincount(a, Fv[:, ax], N) - np.bincount(b_, Fv[:, ax], N)
        F[:, 2] -= mass * 9.81
        zc = (x[ca, 2] + x[cb, 2]) / 2
        vzc = (v[ca, 2] + v[cb, 2]) / 2
        pen = cR - (zc - ground)
        fc = np.where(pen > 0, K_TIRE * pen - C_TIRE * vzc, 0.0)
        fc = np.maximum(fc, 0.0)
        np.add.at(F[:, 2], ca, fc / 2)
        np.add.at(F[:, 2], cb, fc / 2)
        for ax in (0, 1):
            damp = np.where(pen > 0, 3000.0, 0.0)
            np.add.at(F[:, ax], ca, -damp * v[ca, ax] / 2)
            np.add.at(F[:, ax], cb, -damp * v[cb, ax] / 2)
        v += F / mass[:, None] * DT
        x += v * DT
        if kick_at and abs(t - kick_at) < DT / 2:
            for q in ("fw1l", "fw1r", "dw1l", "tw1r"):
                if q in idx:
                    v[idx[q], 2] += 1.5
        if s % 200 == 0:
            vm = float(np.abs(v).max())
            log.append((t, vm))
            if not np.isfinite(vm) or vm > 200:
                blown = t
                break
    result = {"blown_at": blown, "max_v_log": [(round(t_, 2), round(m_, 3)) for t_, m_ in log[::max(1, len(log) // 16)]]}
    if blown is not None:
        vmag = np.nan_to_num(np.linalg.norm(v, axis=1), nan=1e9, posinf=1e9)
        top = np.argsort(vmag)[::-1][:12]
        result["fastest_nodes"] = [(M.names[i], float(min(vmag[i], 1e9))) for i in top]
        return result
    disp = x - P0
    names = M.names[:N]
    def dz(n):
        return round(float(disp[idx[n], 2]), 3) if n in idx else None
    result["total_mass"] = round(float(mass.sum()))
    result["body_dz"] = {n: dz(n) for n in ("f00l", "f00r", "f04l", "f04r", "f08l", "f08r", "f13l", "f13r", "r06l", "r06r")}
    result["axle_dz"] = {n: dz(n) for n in ("fa3", "da3", "ta3", "fw1l", "fw1r", "dw1l", "dw1r", "tw1l", "tw1r")}
    tr = {}
    for s_ in ("fasl", "fasr", "dasl", "dasr", "tasl", "tasr"):
        top = s_[0] + "st" + s_[-1]
        if s_ in idx and top in idx:
            tr[s_] = round(float(np.linalg.norm(x[idx[top]] - x[idx[s_]]) - np.linalg.norm(P0[idx[top]] - P0[idx[s_]])), 3)
    result["spring_travel"] = tr
    # final wheel loads by axle
    pen = cR - ((x[ca, 2] + x[cb, 2]) / 2 - ground)
    result["wheel_load_kg"] = {wheels[i][0]: round(float(max(pen[i], 0) * K_TIRE / 9.81)) for i in range(len(wheels))}
    return result


if __name__ == "__main__":
    veh, main = sys.argv[1], sys.argv[2]
    pc = None
    if "--pc" in sys.argv:
        pc = parse_relaxed(open(sys.argv[sys.argv.index("--pc") + 1], encoding="utf-8").read())
    allp = load_all(veh)
    parts = select_parts(allp, main, pc)
    V = Vars(parts, pc)
    M, n_core, wheels = build(parts, V)
    print("parts", len(parts), "nodes", len(M.pos), "beams", len(M.b), "wheels", len(wheels))
    print("mass core %.0f total %.0f" % (sum(M.mass[:n_core]), sum(M.mass)))
    for label, wl in (("normal", False), ("limits active", True)):
        res = stability(M, wl)
        print("-- stability metric (%s), must stay well below 1:" % label)
        for val, top in res[:4 if not wl else 2]:
            print("   %.3f  %s" % (val, top))
    print("-- worst nodes by local metric:")
    for r in local_report(M, 16):
        print("   ", r)
    sb = short_beams(M)
    print("-- very short beams:", sb[:12])
    if "--sim" in sys.argv:
        print(json.dumps(simulate(parts, V), indent=1))
