"""(e) Ghép 3 nhân vật vào phông studio -> blend/nhom_song.blend, renders/nhom_song.png.   Dùng: ... -- [rộng ảnh] [số mẫu]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
a = args(); W = int(a[0]) if a else 1344; S = int(a[1]) if len(a) > 1 else 64
X = dict(to_con=-.875, dan_anh=.02, deo_kinh=.86)          # chỗ đứng
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene
for c in IDS:
    with bpy.data.libraries.load(os.path.join(BLEND, c + ".blend")) as (src, dst): dst.objects = [o for o in src.objects if o.startswith(c)]
    col = bpy.data.collections.new(c); sc.collection.children.link(col)
    for o in dst.objects:
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
        else: col.objects.link(o)
    bpy.data.objects[c + "_Khung_xuong"].location.x += X[c]
# phông cong liền nền
p = [(-6, 0)] + [(1.6 + 1.4 * math.sin(t), 1.4 - 1.4 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 16)] + [(3.0, 6)]
me = bpy.data.meshes.new("Phong"); me.from_pydata([(x, y, z) for y, z in p for x in (-9, 9)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(p) - 1)]); me.shade_smooth()
m = Mat("Phong", None); me.materials.append(m.out((.60, .595, .575), .85)); obj("Phong_nen", me)
world((.80, .82, .86), .32)
area("Chinh", (-2.6, -3.6, 3.3), (0, 0, 1.15), 1.4, 165, (1, .965, .92)); area("Phu", (3.4, -3.6, 1.9), (0, 0, 1.1), 2.2, 38, (.93, .96, 1)); area("Ven_1", (-2.4, 1.5, 2.9), (0, 0, 1.3), .8, 45); area("Ven_2", (2.6, 1.5, 2.9), (0, 0, 1.3), .8, 45); area("Nen", (0, .8, 4.2), (0, 2.6, 1.2), 3, 70)
cam = camera("May_quay", (0, -8.2, 1.12), (0, 0, .915), 80); sc.camera = cam
cycles(S); sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .28; sc.render.resolution_x, sc.render.resolution_y = W, W * 9 // 16
bpy.context.view_layer.update(); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "nhom_song.blend"))
shoot(cam, os.path.join(RENDERS, "nhom_song.png"), W, W * 9 // 16)
if "mat" in a:
    for c in IDS:
        rig = bpy.data.objects[c + "_Khung_xuong"]; h = rig.matrix_world @ rig.pose.bones["mixamorig:Head"].matrix.translation + Vector((0, -.05, .06)); shoot(camera("Mat_" + c, h + Vector((.10, -1.5, .02)), h - Vector((0, 0, .02)), 92), os.path.join(RENDERS, f"mat_{c}.png"), 600, 640)
