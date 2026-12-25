"""Đặt tư thế cho rig Mixamo bằng góc xoay theo trục thế giới (nhân vật nhìn về -Y)."""
import bpy, math
from mathutils import Matrix, Vector
PRE = "mixamorig:"
FINGERS = [(f"{S}Hand{F}{k}", d) for S in ("Left", "Right") for F, d in (("Index", 14), ("Middle", 20), ("Ring", 26), ("Pinky", 30)) for k in (1, 2, 3)]
WALK = [("Hips", "X", 5), ("Hips", "Y", -3), ("Spine", "X", 8), ("Spine1", "Z", 8), ("Spine2", "X", 8), ("Neck", "X", -10), ("Head", "Y", 15), ("Head", "X", -9),
        ("LeftUpLeg", "Y", 5), ("RightUpLeg", "Y", -5), ("LeftUpLeg", "X", -28), ("LeftLeg", "X", 22), ("RightUpLeg", "X", 12), ("RightLeg", "X", 24), ("RightFoot", "X", 6),
        ("LeftArm", "Y", 36), ("LeftArm", "X", -38), ("LeftForeArm", "X", -30), ("LeftHand", "X", 26), ("RightArm", "Y", -36), ("RightArm", "X", -8), ("RightForeArm", "X", -26), ("RightHand", "X", 24)]

# gầm: ngửa đầu, ưỡn ngực, hai tay vồ tới
ROAR = [r for r in WALK if r[0] not in ("Neck", "Head", "Spine2")] + [("Spine2", "X", 2), ("Neck", "X", -12), ("Head", "Y", 9), ("Head", "X", -14), ("LeftArm", "X", -14), ("RightArm", "X", -26), ("RightForeArm", "X", -14)]


def pose(rig, rows):
    pb = rig.pose.bones; up = bpy.context.view_layer.update
    for p in pb:
        p.matrix_basis = Matrix()
    for n, d in FINGERS:
        pb[PRE + n].rotation_mode = "QUATERNION"; pb[PRE + n].rotation_quaternion = Matrix.Rotation(math.radians(d), 3, "X").to_quaternion()
    for b, ax, deg in rows:
        up(); p = pb[PRE + b]; h = p.matrix.translation.copy()
        p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h) @ p.matrix
    up(); dg = bpy.context.evaluated_depsgraph_get(); lo = 9
    for o in bpy.data.objects:                       # hạ người để dép chạm đất
        if o.name.startswith("Sandal_Sole"):
            e = o.evaluated_get(dg); me = e.to_mesh(); lo = min(lo, min((e.matrix_world @ v.co).z for v in me.vertices)); e.to_mesh_clear()
    h = pb[PRE + "Hips"]; h.matrix = Matrix.Translation((0, 0, -lo)) @ h.matrix; up()
