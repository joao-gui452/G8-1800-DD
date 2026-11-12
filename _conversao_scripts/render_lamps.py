"""Debug render: colour lamp materials by category, everything else grey."""
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir, views = argv[0], argv[1:]
COL = {"tail": (1, 0, 0), "tailbrake": (1, 0.45, 0), "signal_L": (1, 1, 0), "signal_R": (0.6, 1, 0),
       "reverse": (1, 1, 1), "lowbeam": (0, 1, 1), "highbeam": (0, 0.3, 1), "marker": (0, 1, 0)}
for m in bpy.data.materials:
    col = (0.25, 0.25, 0.25)
    if "_lamp_" in m.name:
        cat = m.name.split("_lamp_")[1]
        for k in sorted(COL, key=len, reverse=True):
            if cat.startswith(k):
                col = COL[k]
                break
    m.diffuse_color = (*col, 1.0)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "FLAT"
scene.display.shading.color_type = "MATERIAL"
scene.render.resolution_x, scene.render.resolution_y = 1400, 800
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
for v in views:
    name, ex, ey, ez, tx, ty, tz, lens = v.split(":")
    eye, tgt = Vector((float(ex), float(ey), float(ez))), Vector((float(tx), float(ty), float(tz)))
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = float(lens)
    scene.render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RESULT rendered", name)
