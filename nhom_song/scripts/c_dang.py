"""(c) Rig Mixamo, dáng đứng cầm vũ khí -> blend/<id>_c.blend.   Dùng: ... -- <id> [duyet]
Hệ trục: nhân vật nhìn về -Y, bên trái nhân vật = +X, đơn vị mét."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import vu_khi
cid = args()[0]; PRE = "mixamorig:"
# ---------- CHỈNH Ở ĐÂY ----------  at = vị trí tay cầm chính; d = hướng nòng/mũi; h = hướng bàn tay; n = hướng lòng bàn tay; pole = hướng khuỷu tay
POSE = {
    "to_con": dict(d=(.74, -.17, -.62), at=(-.020, -.275, 1.150),
        R=dict(c=(-.060, 0, -.012), h=(.90, .05, -.22), n=(.05, .90, -.42), pole=(-1, .35, -.55), idx=.75, thumb=(-.045, .014, .026)),
        L=dict(c=(.215, 0, -.004), h=(-.50, -.56, -.62), n=(-.30, -.50, .80), pole=(1, .45, -.55), thumb=(.235, -.010, .056)),
        rows=[("LeftUpLeg", "Y", -1.5), ("RightUpLeg", "Y", 1.5), ("Spine1", "X", 1), ("Neck", "X", 2), ("Head", "Z", 2), ("LeftShoulder", "Y", 5), ("RightShoulder", "Y", -5)], toe=(20, -16)),
    "dan_anh": dict(d=(.60, -.10, -.80), at=(.105, -.225, .985),
        L=dict(c=(.066, 0, 0), h=(-.86, -.36, -.28), n=(-.30, .92, -.10), pole=(1, .5, -.35), thumb=(.024, .013, .030)),
        R=dict(free=(-.285, -.045, .865), h=(.06, -.14, -1), n=(.96, .25, 0), pole=(-.6, 1, 0)),
        rows=[("LeftUpLeg", "Y", 1.0), ("RightUpLeg", "Y", -.5), ("Spine1", "X", 1), ("Neck", "X", 1), ("Head", "Z", -2), ("LeftShoulder", "Y", 5), ("RightShoulder", "Y", -6)], toe=(16, -20)),
    "deo_kinh": dict(d=(.62, -.20, -.74), at=(-.020, -.235, 1.125),
        R=dict(c=(-.022, 0, -.034), h=(.86, -.12, -.36), n=(.10, .97, -.10), pole=(-1, .35, -.55), idx=.3, thumb=(.012, .022, .040)),
        L=dict(c=(.235, 0, .022), h=(-.50, -.56, -.60), n=(-.30, -.50, .80), pole=(1, .45, -.55), thumb=(.275, -.024, .046)),
        rows=[("LeftUpLeg", "Y", 0.5), ("RightUpLeg", "Y", -.5), ("Spine1", "X", 2), ("Neck", "X", 3), ("Head", "X", -1), ("Head", "Z", -2), ("LeftShoulder", "Y", 4), ("RightShoulder", "Y", -4)], toe=(14, -14)),
}[cid]
SOLE = .030            # đế giày
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, cid + "_b.blend")); O = bpy.data.objects; body = O["Body"]
# khung quần áo, giày CC0 đã vừa người (d1 sẽ dùng)
for n, a in (("src_top", "male_casualsuit02"), ("src_shoe", "shoes02")):
    o = mpfb().HumanService.add_mhclo_asset(asset("clothes", a, a + ".mhclo"), body, asset_type="Clothes", subdiv_levels=0, material_type="MAKESKIN"); o.modifiers.clear(); o.name = n; o.hide_render = o.hide_viewport = True
for m in [m for m in body.modifiers if m.name.startswith("Delete")]: body.modifiers.remove(m)
rig = mpfb().HumanService.add_builtin_rig(body, "mixamo", import_weights=True); rig.name = "Rig"
for o in O:                                                     # bỏ parent rườm rà, chỉ giữ rig
    if o.type == "MESH" and o != body: m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
bones = {b.name for b in rig.data.bones}; print("NOTE bones", len(bones), sorted(b[10:] for b in bones if "LeftHand" in b))
def bind(o, bone=None):
    for m in [m for m in o.modifiers if m.type == "ARMATURE"]: o.modifiers.remove(m)
    if bone:
        for g in [g for g in o.vertex_groups if g.name in bones]: o.vertex_groups.remove(g)
        o.vertex_groups.new(name=PRE + bone).add(range(len(o.data.vertices)), 1, "REPLACE")
    m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.modifiers.move(len(o.modifiers) - 1, 0); o.parent = rig
bind(body)
for n in ("Eyes", "Teeth", "Tongue", "Eyelashes"): bind(O[n], "Head")
up = bpy.context.view_layer.update; pb = rig.pose.bones; B = lambda n: pb[PRE + n]
hair = O["Hair"]; hair.parent = rig; hair.parent_type = "BONE"; hair.parent_bone = PRE + "Head"; up(); hair.matrix_world = Matrix()
rig.location.z = SOLE; up()
MW = rig.matrix_world.copy(); INV = MW.inverted()
def turn(b, ax, deg):
    up(); p = B(b); h = p.matrix.translation.copy(); p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h) @ p.matrix; up()
def rotate(b, q):
    up(); p = B(b); h = p.matrix.translation.copy(); p.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ p.matrix; up()
for r in POSE["rows"]: turn(*r)
for S, a in zip(("Left", "Right"), POSE["toe"]):                 # xoay cả chân ra ngoài
    turn(S + "UpLeg", "Z", a * .6); turn(S + "Foot", "Z", a * .4)
    y = B(S + "Foot").matrix.to_quaternion() @ rig.data.bones[PRE + S + "Foot"].matrix_local.to_quaternion().inverted()   # bàn chân giữ phẳng
    z = Quaternion((0, 0, 1), math.radians(a)); rotate(S + "Foot", z @ y.inverted())
# vũ khí
wp, info = vu_khi.BUILD[cid](); d = Vector(POSE["d"]).normalized(); zz = (Vector((0, 0, 1)) - d * d.z).normalized(); yy = zz.cross(d)
M = Matrix((d, yy, zz)).transposed().to_4x4(); M.translation = Vector(POSE["at"]); wp.matrix_world = M; up()
wv = [M @ v.co for v in wp.data.vertices]; WT = BVHTree.FromPolygons(wv, [p.vertices[:] for p in wp.data.polygons])

def hand_frame(S):
    w, i, m, k = (B(S + n).head.copy() for n in ("Hand", "HandIndex1", "HandMiddle1", "HandPinky1"))
    h = (m - w).normalized(); n = (i - w).cross(k - w).normalized() * (1 if S == "Right" else -1)
    return w, h, n, (m - w).length
def ortho(h, n): h = Vector(h).normalized(); n = Vector(n); n = (n - h * n.dot(h)).normalized(); return Matrix((h, n, h.cross(n))).transposed()
th_ = {}
for S, K in (("Right", "R"), ("Left", "L")):
    Q = POSE[K]; w, h0, n0, L = hand_frame(S); F0 = ortho(h0, n0); F1 = ortho(Q["h"], Q["n"])
    if K == "R": print("NOTE palm normal rest", tuple(round(x, 2) for x in n0))
    if "free" in Q: T = Vector(Q["free"])
    else: T = M @ Vector(Q["c"]) - F1.col[0] * L * .82 - F1.col[1] * (info["r"] + .015)
    T = INV @ T; sh = B(S + "Arm").head.copy(); a, b = B(S + "Arm").length, B(S + "ForeArm").length; v = T - sh; D = min(v.length, (a + b) * .995); v.normalize()
    if (T - sh).length > a + b: print("NOTE !!! voi khong toi", S, (T - sh).length, a + b)
    x = (a * a - b * b + D * D) / (2 * D); p = Vector(Q["pole"]); p = (p - v * p.dot(v)).normalized(); E_ = sh + v * x + p * math.sqrt(max(a * a - x * x, 0))
    rotate(S + "Arm", (B(S + "Arm").tail - B(S + "Arm").head).rotation_difference(E_ - sh)); rotate(S + "ForeArm", (B(S + "ForeArm").tail - B(S + "ForeArm").head).rotation_difference(T - B(S + "ForeArm").head))
    w, h1, n1, _ = hand_frame(S); q = (F1 @ ortho(h1, n1).inverted()).to_quaternion(); ax = (B(S + "ForeArm").tail - B(S + "ForeArm").head).normalized()
    if q.w < 0: q.negate()
    tw = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi; print("NOTE", S, "elbow", tuple(round(x, 2) for x in MW @ E_), "twist %.0f" % math.degrees(tw))
    rotate(S + "ForeArm", Quaternion(ax, tw * .6)); w, h1, n1, _ = hand_frame(S); rotate(S + "Hand", (F1 @ ortho(h1, n1).inverted()).to_quaternion())
    # ngón tay
    _, _, pn_, _ = hand_frame(S)
    for F in ("Index", "Middle", "Ring", "Pinky"):
        f1 = B(f"{S}Hand{F}1"); ax = (f1.tail - f1.head).normalized().cross(pn_).normalized()      # trục gập: quay ngón về phía lòng bàn tay
        for j, lim, free in ((1, 78, 14), (2, 95, 20), (3, 60, 10)):
            nm = f"{S}Hand{F}{j}"; ang = 0
            if "free" in Q: rotate(nm, Quaternion(ax, math.radians(free + dict(Index=0, Middle=4, Ring=7, Pinky=9)[F]))); continue
            mx = lim * (Q.get("idx", 1) if F == "Index" else 1)
            def touch():
                for k in range(j, 4):
                    q_ = B(f"{S}Hand{F}{k}")
                    for t in (.35, .7, 1.0):
                        if (k, t) != (1, .35) and WT.find_nearest(MW @ q_.head.lerp(q_.tail, t))[3] < (.0085 if k < 3 else .0070): return True
            while ang < mx:
                rotate(nm, Quaternion(ax, math.radians(4)))
                if touch(): rotate(nm, Quaternion(ax, math.radians(-4))); break
                ang += 4
            if j == 1 and F != "Pinky": continue
        if "free" not in Q: print("NOTE ngon", S, F, "cach vu khi mm", round(min(WT.find_nearest(MW @ B(f"{S}Hand{F}{k}").tail)[3] for k in (1, 2, 3)) * 1000))
    if "free" not in Q:                                          # ngón cái khép về phía thân vũ khí
        tp = INV @ (M @ Vector(Q["thumb"]))
        for _ in range(24):
            for j, lim in ((1, 75), (2, 45), (3, 30)):
                p_ = B(f"{S}HandThumb{j}"); tip = B(f"{S}HandThumb3").tail.copy(); q_ = (tip - p_.head).rotation_difference(tp - p_.head); used = th_.get((S, j), 0)
                st = min(q_.angle * .5, math.radians(4), math.radians(lim) - used)
                if st > .002: rotate(f"{S}HandThumb{j}", Quaternion(q_.axis, st)); th_[(S, j)] = used + st
        print("NOTE thumb", S, "cach dich mm", round((B(f"{S}HandThumb3").tail - tp).length * 1000))
HB = PRE + ("LeftHand" if cid == "dan_anh" else "RightHand"); mw = wp.matrix_world.copy(); wp.parent = rig; wp.parent_type = "BONE"; wp.parent_bone = HB; up(); wp.matrix_world = mw; up()
for p in pb: p.rotation_mode = "QUATERNION"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, cid + "_c.blend"))
if "duyet" in args():
    cycles(16); world((.6, .6, .62), .6); area("K", (-1.5, -3, 3), (0, 0, 1), 1.5, 110); H = body["eye"][2] + .12
    HP = MW @ B(("Left" if cid == "dan_anh" else "Right") + "HandMiddle1").head
    for i, v in enumerate(((0, -.9, .1), (.2, -.5, .75), (-.7, -.6, .2) if cid != "dan_anh" else (-.6, -.6, .3))): shoot(camera("a", HP + Vector(v), HP, 95), os.path.join(RENDERS, f"c_{cid}_{i}.png"), 420, 420)
