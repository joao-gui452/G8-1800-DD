import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds

objects, materials = read3ds.read(sys.argv[1])
mat = {m.get("name"): m for m in materials}
use = collections.defaultdict(lambda: [0, collections.Counter(), [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]])
for o in objects:
    if o["name"].startswith("_wipers") and not o["name"].endswith("_00_"):
        continue
    for mn, idx in o["facemats"]:
        m = mat.get(mn, {})
        tex = (m.get("tex") or {}).get("file", "<none>")
        u = use[tex]
        u[0] += len(idx)
        u[1][o["name"]] += len(idx)
        for fi in idx:
            for vi in o["faces"][fi]:
                p = o["verts"][vi]
                for k in range(3):
                    u[2][k] = min(u[2][k], p[k])
                    u[3][k] = max(u[3][k], p[k])
for tex, (n, objs, mn, mx) in sorted(use.items(), key=lambda kv: kv[0].lower()):
    tops = "; ".join("%s:%d" % (k[:30], v) for k, v in objs.most_common(3))
    print("%-36s f%7d  x[%5.2f,%5.2f] y[%5.2f,%5.2f] z[%4.2f,%4.2f]  %s" % (tex, n, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], tops))
