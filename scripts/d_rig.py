"""Giai đoạn (d): rig Mixamo, gắn trọng số cho da/quần áo/dép/tóc, xuất FBX để tải lên Mixamo.
Kết quả: blend/d_rigged.blend (tư thế nghỉ), export/zombie_mixamo_upload.fbx, renders/d_*.png
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix

# ---------- CHỈNH Ở ĐÂY ----------
SAMPLES = 48
PRESERVE = False       # True giữ thể tích nhưng làm vai phồng
SHOULDER_SOFT = 30     # làm mượt khớp vai (0 = giữ nguyên, vai sẽ vuông)
SMOOTH_CLOTH = 6       # số lần làm mượt trọng số áo quần (tăng nếu vải gãy góc)
# ---------------------------------
PRE = "mixamorig:"
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "c_hair_clothes.blend"))
sc = bpy.context.scene; O = bpy.data.objects; body = O["Zombie_Body"]
kids = [o for o in O if o.parent == body]
for o in kids:
    m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
co = body_coords(body); Z0 = min(c.z for c in co.values())
rig = HumanService.add_builtin_rig(body, "mixamo", import_weights=True); rig.name = "Zombie_Rig"
bones = [b.name for b in rig.data.bones]; bi = {b: i for i, b in enumerate(bones)}
print("NOTE bones", len(bones), "height", max(c.z for c in co.values()) - Z0)

# ---------- trọng số da ----------
gname = {g.index: g.name for g in body.vertex_groups}
ids = sorted(co); mp = {i: n for n, i in enumerate(ids)}
W = np.zeros((len(ids), len(bones)), np.float32)
for i in ids:
    for g in body.data.vertices[i].groups:
        n = gname[g.group]
        if n in bi:
            W[mp[i], bi[n]] = g.weight
s = W.sum(1); print("NOTE skin verts without weight", int((s < 1e-4).sum())); W /= np.maximum(s, 1e-6)[:, None]
SP = np.array([co[i][:] for i in ids], np.float32)
tris = [(mp[p.vertices[0]], mp[p.vertices[k]], mp[p.vertices[k + 1]]) for p in body.data.polygons if all(i in mp for i in p.vertices) for k in range(1, len(p.vertices) - 1)]
bvh = BVHTree.FromPolygons([Vector(p) for p in SP], tris)


def from_skin(P):
    out = np.zeros((len(P), len(bones)), np.float32)
    for n, p in enumerate(P):
        loc, _, f, _ = bvh.find_nearest(Vector(p)); t = tris[f]; a, b, c = SP[t[0]], SP[t[1]], SP[t[2]]
        v0, v1, v2 = b - a, c - a, np.array(loc) - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01 + 1e-20; v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1 - v)
        out[n] = (1 - v - w) * W[t[0]] + v * W[t[1]] + w * W[t[2]]
    return out


def relax(me, w, it):
    e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    deg = np.bincount(e.ravel(), minlength=len(w)).astype(np.float32)[:, None]
    for _ in range(it):
        a = np.zeros_like(w); np.add.at(a, e[:, 0], w[e[:, 1]]); np.add.at(a, e[:, 1], w[e[:, 0]]); w = .5 * w + .5 * a / np.maximum(deg, 1)
    return w


def bind(o, w):
    k = np.argsort(-w, 1)[:, :4]; keep = np.zeros_like(w); np.put_along_axis(keep, k, np.take_along_axis(w, k, 1), 1)
    keep[keep < .01] = 0; keep /= keep.sum(1)[:, None]
    for g in [g for g in o.vertex_groups if g.name in bi]:
        o.vertex_groups.remove(g)
    for j, b in enumerate(bones):
        nz = np.flatnonzero(keep[:, j])
        if len(nz):
            g = o.vertex_groups.new(name=b)
            q = np.round(keep[nz, j], 3)
            for val in np.unique(q):
                g.add(nz[q == val].tolist(), float(val), "REPLACE")
    attach(o)


def attach(o):
    for m in [m for m in o.modifiers if m.type == "ARMATURE"]:
        o.modifiers.remove(m)
    m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; m.use_deform_preserve_volume = PRESERVE
    o.modifiers.move(len(o.modifiers) - 1, 0); o.parent = rig


single = lambda n, b: np.eye(len(bones), dtype=np.float32)[np.full(n, bi[PRE + b])]
# làm mượt vùng vai trên da, rồi áo lấy theo
ax = np.abs(SP[:, 0]); zone = (smooth(.075, .115, ax) * smooth(.330, .270, ax) * smooth(1.20, 1.27, SP[:, 2] - Z0))[:, None]


ed = np.array([(mp[e.vertices[0]], mp[e.vertices[1]]) for e in body.data.edges if e.vertices[0] in mp and e.vertices[1] in mp], np.int32)
deg = np.bincount(ed.ravel(), minlength=len(W)).astype(np.float32)[:, None]
for _ in range(SHOULDER_SOFT):
    a = np.zeros_like(W); np.add.at(a, ed[:, 0], W[ed[:, 1]]); np.add.at(a, ed[:, 1], W[ed[:, 0]])
    W = W * (1 - .6 * zone) + .6 * zone * a / np.maximum(deg, 1)
W /= W.sum(1)[:, None]
for j, b in enumerate(bones):
    g = body.vertex_groups.get(b)
    if g:
        for n in np.flatnonzero((zone[:, 0] > 0) & ((W[:, j] > .004) | (ax < 0))):
            g.add([ids[n]], float(W[n, j]), "REPLACE")
attach(body)
for name, it in (("Shirt", SMOOTH_CLOTH * 2), ("Trousers", SMOOTH_CLOTH)):
    o = O[name]; w = relax(o.data, from_skin(coords(o.data)), it); bind(o, w)
    if name == "Shirt":
        SW, SPt = w, coords(o.data).copy()
# cúc: mỗi cúc cứng, theo điểm vải gần nhất
o = O["Shirt_Buttons"]; P = coords(o.data); e = np.zeros(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
lab = np.arange(len(P))
while True:
    m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
    if (new == lab).all():
        break
    lab = new
w = np.zeros((len(P), len(bones)), np.float32)
for l in np.unique(lab):
    c = P[lab == l].mean(0); w[lab == l] = SW[((SPt - c) ** 2).sum(1).argmin()]
bind(o, w)
# mắt, răng, lưỡi, lông mày, lông mi: theo xương đầu
for o in kids:
    if o.name.startswith("Zombie_Body."):
        bind(o, single(len(o.data.vertices), "Head"))
# dép: cứng theo bàn chân, chỉ gập nhẹ ở khớp ngón
for sd, S in (("L", "Left"), ("R", "Right")):
    tb = rig.data.bones[PRE + S + "ToeBase"].head_local
    for part in ("Sandal_Sole_", "Sandal_Upper_"):
        o = O[part + sd]; P = coords(o.data); t = smooth(.012, -.030, P[:, 1] - tb.y)[:, None] * .85
        bind(o, single(len(P), S + "Foot") * (1 - t) + single(len(P), S + "ToeBase") * t)
# tóc: gắn cứng vào xương đầu
hair = O["Hair"]; m = hair.matrix_world.copy(); hair.parent = rig; hair.parent_type = "BONE"; hair.parent_bone = PRE + "Head"
bpy.context.view_layer.update(); hair.matrix_world = m
for o in O:
    if o.type == "MESH":
        o.cycles.shadow_terminator_geometry_offset = .1
rig.location.z += SOLE_LIFT if (SOLE_LIFT := .024 - Z0) else 0      # đế dép chạm đất z = 0
for o in O:
    if o.type in ("CAMERA", "LIGHT"):
        o.location.z += SOLE_LIFT
rig.show_in_front = True; rig.data.display_type = "STICK"; bpy.context.view_layer.update()
print("NOTE mods", [(m.type) for m in body.modifiers], [(m.type) for m in O["Trousers"].modifiers])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "d_rigged.blend"))

# ---------- bản rút gọn để tải lên Mixamo ----------
dm = bpy.data.meshes.new("Zombie_Mixamo"); dm.from_pydata([Vector(p) for p in SP], [], [[mp[i] for i in p.vertices] for p in body.data.polygons if all(i in mp for i in p.vertices)])
doll = O.new("Zombie_Mixamo", dm); sc.collection.objects.link(doll); bind(doll, W)
bpy.ops.object.select_all(action="DESELECT"); doll.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
fbx = os.path.join(ROOT, "export", "zombie_mixamo_upload.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
O.remove(doll); print("NOTE fbx", os.path.getsize(fbx))

# ---------- thử tư thế ----------
pb = rig.pose.bones


def turn(b, axis, deg):
    bpy.context.view_layer.update(); p = pb[PRE + b]; h = p.matrix.translation.copy()
    p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ p.matrix


FINGERS = [(f"{S}Hand{F}{k}", d) for S in ("Left", "Right") for F, d in (("Index", 14), ("Middle", 20), ("Ring", 26), ("Pinky", 30)) for k in (1, 2, 3)]


def pose(rows):
    for p in pb:
        p.matrix_basis = Matrix()
    for n, d in FINGERS:                        # ngón tay co nhẹ
        pb[PRE + n].rotation_mode = "QUATERNION"; pb[PRE + n].rotation_quaternion = Matrix.Rotation(math.radians(d), 3, "X").to_quaternion()
    for r in rows:
        turn(*r)
    bpy.context.view_layer.update()
    lo = min(min((o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world @ Vector(c)).z for c in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box) for o in O if o.name.startswith("Sandal_Sole"))
    pb[PRE + "Hips"].matrix = Matrix.Translation((0, 0, -lo)) @ pb[PRE + "Hips"].matrix; bpy.context.view_layer.update()


STAND = [("LeftUpLeg", "Y", 4), ("RightUpLeg", "Y", -4), ("Spine", "X", 6), ("Spine2", "X", 6), ("Neck", "X", 8), ("Head", "Y", 12),
         ("LeftArm", "Y", 44), ("RightArm", "Y", -40), ("LeftForeArm", "X", -14), ("RightForeArm", "X", -22), ("LeftShoulder", "Y", 6)]
WALK = [("Hips", "X", 5), ("Hips", "Y", -3), ("Spine", "X", 8), ("Spine1", "Z", 8), ("Spine2", "X", 8), ("Neck", "X", -6), ("Head", "Y", 18), ("Head", "X", -4),
        ("LeftUpLeg", "Y", 5), ("RightUpLeg", "Y", -5), ("LeftUpLeg", "X", -32), ("LeftLeg", "X", 24), ("RightUpLeg", "X", 12), ("RightLeg", "X", 26), ("RightFoot", "X", 6),
        ("LeftArm", "Y", 40), ("LeftArm", "X", -58), ("LeftForeArm", "X", -26), ("LeftHand", "X", 28), ("RightArm", "Y", -44), ("RightArm", "X", -16), ("RightForeArm", "X", -48), ("RightHand", "X", 30)]
BEND = [("LeftUpLeg", "Y", 4), ("RightUpLeg", "Y", -4), ("LeftUpLeg", "X", -75), ("LeftLeg", "X", 95), ("RightUpLeg", "X", -20), ("RightLeg", "X", 80), ("LeftArm", "Y", -35), ("LeftForeArm", "Y", -80),
        ("RightArm", "Y", -42), ("RightArm", "X", -70), ("RightForeArm", "X", -70), ("Spine1", "X", 20), ("Head", "Z", 45)]
setup_cycles(SAMPLES); O["Bite_Light"].hide_render = O["Feet_Light"].hide_render = True; O["Rim"].data.energy = 14
camera("Cam_Pose", (-2.6, -4.6, 1.25), (0, -.05, .86), 72); camera("Cam_PoseS", (4.6, -2.4, 1.2), (0, -.1, .86), 72); camera("Cam_Close", (.75, -1.75, 1.62), (.02, -.10, 1.42), 70)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for f, rows, cn, x, y in (("d_stand.png", STAND, "Cam_Body", 512, 768), ("d_walk.png", WALK, "Cam_Pose", 512, 768), ("d_walk_side.png", WALK, "Cam_PoseS", 512, 768),
                          ("d_stress.png", BEND, "Cam_Pose", 512, 768), ("d_close.png", WALK, "Cam_Close", 720, 720)):
    if not only or f[2:-4] in only:
        pose(rows); render(O[cn], f, x, y)
