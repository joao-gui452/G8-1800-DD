import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds

path, out = sys.argv[1], sys.argv[2]
objects, materials = read3ds.read(path)
res = {"objects": [], "materials": materials}
gmin = [1e9] * 3
gmax = [-1e9] * 3
for o in objects:
    vs = o["verts"]
    if vs:
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        for i in range(3):
            gmin[i] = min(gmin[i], mn[i])
            gmax[i] = max(gmax[i], mx[i])
    else:
        mn = mx = None
    res["objects"].append({
        "name": o["name"], "nv": len(vs), "nf": len(o["faces"]), "nuv": len(o["uvs"]),
        "min": mn, "max": mx,
        "mats": [(m, len(i)) for m, i in o["facemats"]],
    })
res["bbox"] = [gmin, gmax]
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)
print("objects", len(objects), "materials", len(materials), "bbox", gmin, gmax)
print("verts", sum(len(o["verts"]) for o in objects), "faces", sum(len(o["faces"]) for o in objects))
