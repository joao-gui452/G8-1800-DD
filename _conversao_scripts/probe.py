import bpy, addon_utils, sys, os
mods = [m.__name__ for m in addon_utils.modules() if '3ds' in m.__name__.lower()]
print("RESULT version", bpy.app.version_string)
print("RESULT 3ds modules", mods)
print("RESULT has max3ds op", hasattr(bpy.ops.import_scene, "max3ds"))
for m in mods:
    print("RESULT check", m, addon_utils.check(m))
