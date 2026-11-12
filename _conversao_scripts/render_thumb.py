"""Render the vehicle selector thumbnail (JPEG) from the build .blend."""
import bpy, sys, os, shutil
from mathutils import Vector

out_paths = sys.argv[sys.argv.index("--") + 1:]
scene = bpy.context.scene
for ob in scene.objects:
    if "_steer" in ob.name or "_needle" in ob.name:
        ob.hide_render = True
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"
scene.display.shading.show_cavity = True
scene.display.shading.show_shadows = True
scene.render.resolution_x, scene.render.resolution_y = 500, 281
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
world = scene.world or bpy.data.worlds.new("w")
scene.world = world
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
eye, tgt = Vector((9.5, -15.0, 4.0)), Vector((0, 0.6, 1.9))
cam.location = eye
cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 38
scene.render.filepath = out_paths[0]
bpy.ops.render.render(write_still=True)
for p in out_paths[1:]:
    shutil.copyfile(out_paths[0], p)
print("RESULT thumb", out_paths)
