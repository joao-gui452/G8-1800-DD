"""Run inside Blender: write downscaled previews (alpha shown over magenta) side by side."""
import bpy, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
out, size, paths = argv[0], int(argv[1]), argv[2:]
tiles = []
for p in paths:
    img = bpy.data.images.load(p, check_existing=False)
    img.scale(size, size)
    px = np.empty(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(size, size, 4)
    a = px[..., 3:4]
    bg = np.zeros_like(px[..., :3])
    bg[..., 0] = 1.0
    bg[..., 2] = 1.0
    rgb = px[..., :3] * a + bg * (1 - a)
    tiles.append(np.concatenate([rgb, np.ones_like(a)], axis=2))
    bpy.data.images.remove(img)
sheet = np.concatenate(tiles, axis=1)
h, w = sheet.shape[:2]
res = bpy.data.images.new("sheet", w, h, alpha=True)
res.pixels.foreach_set(sheet.ravel())
res.filepath_raw = out
res.file_format = "PNG"
res.save()
print("RESULT saved", out)
