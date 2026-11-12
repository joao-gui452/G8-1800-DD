"""Run inside Blender: the game's texture cooker only imports power-of-two textures, at least 16x16.

UVs are normalised, so resizing does not move anything on the model.
Usage: blender -b --factory-startup --python resize_pot.py -- <textures_dir>
"""
import bpy, sys, os, math
import numpy as np

folder = sys.argv[sys.argv.index("--") + 1]


def pot(n):
    return max(16, 2 ** int(round(math.log2(max(n, 1)))))


changed = 0
for fn in sorted(os.listdir(folder)):
    if not fn.lower().endswith(".png"):
        continue
    p = os.path.join(folder, fn)
    img = bpy.data.images.load(p, check_existing=False)
    w, h = img.size
    nw, nh = pot(w), pot(h)
    if (nw, nh) != (w, h):
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        a0 = float(px[3::4].mean())
        img.scale(nw, nh)
        px = np.empty(nw * nh * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        a1 = float(px[3::4].mean())
        img.filepath_raw = p
        img.file_format = "PNG"
        img.save()
        changed += 1
        print("RESULT %s %dx%d -> %dx%d alpha %.3f -> %.3f" % (fn, w, h, nw, nh, a0, a1))
    bpy.data.images.remove(img)
print("RESULT resized", changed)
