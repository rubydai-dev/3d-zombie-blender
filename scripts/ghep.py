"""Ghép hai zombie vào một cảnh: blend/nam.blend + blend/part_nu.blend -> blend/h_demo.blend"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "nam.blend")); sc = bpy.context.scene
col = bpy.data.collections.new("Zombie_Nu"); sc.collection.children.link(col)
with bpy.data.libraries.load(os.path.join(BLEND, "part_nu.blend")) as (src, dst): dst.objects = list(src.objects)
for o in dst.objects: col.objects.link(o)
bpy.context.view_layer.update(); rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
for f in (1, 108, 201, 272, 401, 508):
    sc.frame_set(f); print("NOTE", f, [(r.name, [round(v, 2) for v in r.matrix_world @ r.pose.bones["mixamorig:Head"].head]) for r in rigs])
for o in dst.objects:                                # driver biểu cảm phải trỏ về đúng rig nữ
    k = getattr(o.data, "shape_keys", None)
    if k and k.animation_data:
        assert all(t.id in dst.objects for d in k.animation_data.drivers for v in d.driver.variables for t in v.targets), o.name
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "h_demo.blend")); print("NOTE objects", len(dst.objects))
