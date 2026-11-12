"""Find self-collision trouble at spawn: collidable nodes resting on or very near collidable triangles."""
import sys, os, json, glob
import numpy as np

veh = sys.argv[1]
parts = {}
for f in glob.glob(os.path.join(veh, "*.jbeam")):
    parts.update(json.load(open(f, encoding="utf-8")))
nodes = {}
for pn, p in parts.items():
    st = {"collision": True, "selfCollision": True}
    for r in p.get("nodes", [])[1:]:
        if isinstance(r, dict):
            st.update(r)
        else:
            o = dict(st)
            if len(r) > 4 and isinstance(r[4], dict):
                o.update(r[4])
            nodes[r[0]] = (np.array(r[1:4], dtype=float), o.get("collision") and o.get("selfCollision"))
tris = []
for pn, p in parts.items():
    st = {"triangleType": "NORMALTYPE"}
    for r in p.get("triangles", [])[1:]:
        if isinstance(r, dict):
            st.update(r)
        elif st.get("triangleType") == "NORMALTYPE":
            tris.append(tuple(r[:3]))


def closest(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return a
    bp = p - b
    d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return a + ab * (d1 / (d1 - d3))
    cp = p - c
    d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return a + ac * (d2 / (d2 - d6))
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0:
        return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))
    den = 1 / (va + vb + vc)
    return a + ab * (vb * den) + ac * (vc * den)


hits, small = [], []
for t in tris:
    a, b, c = (nodes[n][0] for n in t)
    area = np.linalg.norm(np.cross(b - a, c - a)) / 2
    if area < 0.01:
        small.append((t, round(float(area), 4)))
    for n, (p, sc) in nodes.items():
        if not sc or n in t:
            continue
        d = np.linalg.norm(p - closest(p, a, b, c))
        if d < 0.06:
            hits.append((round(float(d), 3), n, t))
hits.sort(key=lambda h: h[0])
print("collidable triangles", len(tris), "self-colliding nodes", sum(1 for v in nodes.values() if v[1]))
print("nodes within 6 cm of a triangle they do not belong to:", len(hits))
for h in hits[:25]:
    print("  ", h)
print("tiny triangles:", small[:10])
