"""Run inside Blender: write grayscale opacity maps (<name>_o.data.png) from PNG alpha channels.

Usage: blender -b --python gen_opacity.py -- <jobs.json>   (jobs: [[src_png, dst_png], ...])
"""
import bpy, sys, json
import numpy as np

jobs = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8-sig"))
for src, dst in jobs:
    img = bpy.data.images.load(src, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    a = px[3::4]
    out = np.empty_like(px)
    out[0::4] = a
    out[1::4] = a
    out[2::4] = a
    out[3::4] = 1.0
    o = bpy.data.images.new("op", w, h, alpha=False)
    o.pixels.foreach_set(out)
    o.filepath_raw = dst
    o.file_format = "PNG"
    o.save()
    bpy.data.images.remove(o)
    bpy.data.images.remove(img)
    print("RESULT opacity", dst)
