import sys, os, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds, pbsu_lights

model, script = sys.argv[1], sys.argv[2]
objects, materials = read3ds.read(model)
mat_tex = {m.get("name"): (m.get("tex") or {}).get("file", "") for m in materials}

cents, info = [], []
for oi, o in enumerate(objects):
    if not o["faces"] or o["name"].startswith("_wipers"):
        continue
    v = np.array(o["verts"], dtype=np.float64)
    f = np.array(o["faces"], dtype=np.int64)
    fm = [""] * len(f)
    for mname, idx in o["facemats"]:
        for i in idx:
            fm[i] = mname
    c = v[f].mean(axis=1)
    cents.append(c)
    for i in range(len(f)):
        info.append((oi, fm[i]))
cents = np.concatenate(cents)

lights = pbsu_lights.parse(script)
summary = collections.defaultdict(collections.Counter)
for L in lights:
    p = np.array(L["raw"])
    d = np.linalg.norm(cents - p, axis=1)
    r = max(0.08, L["scale"] * 0.5)
    near = np.nonzero(d < r)[0]
    texs = collections.Counter()
    for i in near:
        oi, mn = info[i]
        texs[(objects[oi]["name"], mat_tex.get(mn, ""))] += 1
    kind = L["kind"]
    summary[kind].update(texs)
    top = ", ".join("%s|%s:%d" % (k[0][:28], k[1], n) for k, n in texs.most_common(3))
    print("%-22s raw=(%6.2f,%6.2f,%5.2f) r=%.2f pic=%-26s near=%s" % (L["section"], *L["raw"], r, L.get("picture", ""), top))

print("\n=== per kind")
for kind, c in summary.items():
    print(kind, [("%s|%s" % (k[0][:24], k[1]), n) for k, n in c.most_common(6)])
