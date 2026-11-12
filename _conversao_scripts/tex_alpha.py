"""Run inside Blender: report size and alpha usage for every PNG in the given folders."""
import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
out_path, folders = argv[0], argv[1:]
res = {}
for folder in folders:
    for fn in sorted(os.listdir(folder)):
        if not fn.lower().endswith(".png"):
            continue
        p = os.path.join(folder, fn)
        try:
            img = bpy.data.images.load(p, check_existing=False)
        except Exception as e:
            res[p] = {"error": str(e)}
            continue
        w, h = img.size
        info = {"w": w, "h": h, "channels": img.channels, "depth": img.depth}
        if img.channels == 4 and w * h > 0:
            px = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            a = px[3::4]
            info["alpha_lt_0.5"] = float((a < 0.5).mean())
            info["alpha_partial"] = float(((a > 0.02) & (a < 0.98)).mean())
            info["alpha_min"] = float(a.min())
        res[p] = info
        bpy.data.images.remove(img)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)
print("RESULT done", len(res))
