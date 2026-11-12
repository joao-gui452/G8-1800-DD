"""Run inside Blender on the build .blend: render preview views with workbench texture shading.

Usage: blender -b file.blend --python render_views.py -- <out_dir> <view>[,<view>...]
views: name:eye_x:eye_y:eye_z:tgt_x:tgt_y:tgt_z:lens
"""
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0]
views = argv[1:]
os.makedirs(out_dir, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"
scene.display.shading.show_backface_culling = True
scene.render.resolution_x = 1400
scene.render.resolution_y = 800
scene.render.film_transparent = False
scene.world = scene.world or bpy.data.worlds.new("w")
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
    cam_data.clip_start = 0.01
    scene.render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RESULT rendered", name)
