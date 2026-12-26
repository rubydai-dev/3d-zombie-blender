"""Chuyển động 3 cảnh của zombie nữ (theo sau), tóc đung đưa -> blend/part_nu.blend
Dùng: Blender -b --python scripts/h_nu.py   (chạy cả chuỗi: build.sh)
Cảnh 1 khung 1-108, cảnh 2 khung 201-272, cảnh 3 khung 401-508 (cách nhau để motion blur không dính qua chỗ cắt)
"""
import bpy, os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from pose_tools import WALK, FINGERS, PRE
from mathutils import Matrix, Vector, noise
W, SAMPLES = 1280, 48                              # chỉ là mặc định trong file, render_frames.py đặt lại khi render
os.makedirs(BLEND, exist_ok=True)
# ---------- CHỈNH Ở ĐÂY ----------
FPS, CYCLE, STRIDE = 24, 1.5, .60                 # nhịp bước (giây), sải một chu kỳ (mét)
SHOTS = [(1, 108, "wide"), (201, 272, "medium"), (401, 508, "close")]
BITE_SHOW = (24, 14)                              # độ hạ cánh tay / cẳng tay trái ở hai cảnh đi
TRE = .4                                          # nữ trễ nhịp hơn nam, giây (khớp h_sound.py)
SAU = {"wide": (.36, 1.30), "medium": (.42, 1.05), "close": (.34, .85)}      # lệch phải, lùi sau (mét) ở từng cảnh
T_BLINK, T_GLANCE, T_LOCK, T_SNARL, T_ROAR = .75, 1.35, 2.15, 2.5, 3.15      # giây trong cảnh 3
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "nu", "blend", "e_alley_night.blend"))
sc = bpy.context.scene; O = bpy.data.objects; rig = O["Zombie_Rig"]; pb = rig.pose.bones
sc.timeline_markers.clear(); sc.render.fps = FPS
order = []
def walk_tree(b):
    order.append(b.name)
    for c in b.children: walk_tree(c)
for b in rig.data.bones:
    if not b.parent: walk_tree(b)
REST = {b.name: b.matrix_local.copy() for b in rig.data.bones}; PAR = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
REL = {n: (REST[PAR[n]].inverted() @ REST[n]) if PAR[n] else REST[n] for n in REST}
KIDS = {n: [] for n in REST}
for n, p in PAR.items():
    if p: KIDS[p].append(n)

ss = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (v - lo) / (hi - lo))))
nz = lambda t, k, f=1.0: noise.noise(Vector((t * f, k * 13.7, 4.2)))
R = lambda ax, d: Matrix.Rotation(math.radians(d), 4, ax)


class Pose:
    def __init__(s):
        s.M = {n: REST[n].copy() for n in order}

    def apply(s, n, T):                            # T (4x4, không gian rig) tác động lên xương và mọi xương con
        s.M[n] = T @ s.M[n]
        for c in KIDS[n]: s.apply(c, T)

    def turn(s, n, ax, d):
        h = Matrix.Translation(s.M[PRE + n].translation); s.apply(PRE + n, h @ R(ax, d) @ h.inverted())

    def aim(s, n, child, target):                  # xoay xương để khớp con hướng về target
        h = s.M[PRE + n].translation.copy(); q = (s.M[PRE + child].translation - h).rotation_difference(target - h).to_matrix().to_4x4()
        T = Matrix.Translation(h); s.apply(PRE + n, T @ q @ T.inverted())

    def key(s, f):
        for n in order:
            p = PAR[n]; base = (s.M[p] @ REL[n]) if p else REL[n]; l, q, _ = (base.inverted() @ s.M[n]).decompose()
            b = pb[n]; b.rotation_mode = "QUATERNION"
            if n in PREVQ and PREVQ[n].dot(q) < 0: q.negate()
            PREVQ[n] = q; b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=f)
            if not p: b.location = l; b.keyframe_insert("location", frame=f)


PREVQ = {}; LOC0 = rig.location.copy()
def foot(S, t, moving):
    """vị trí mũi bàn chân (m, theo hướng đi), độ nhấc, góc nhấc gót"""
    left = S == "Left"; sw = .36 if left else .46; u = t / CYCLE + (0 if left else .5); k = math.floor(u); p = u - k
    if not moving: return (.10 if left else -.16), 0, 0 if left else 14
    if p < sw:
        q = p / sw; e = q * q * (3 - 2 * q) if left else q ** 1.5 * (2.5 - 1.5 * q)
        lift = (.085 if left else .036) * math.sin(math.pi * q); pitch = (30 * (1 - ss(0, .7, q)) - 12 * math.sin(math.pi * max(0, q - .5) / .5) if left else 38 * (1 - ss(.55, 1, q)))
    else:
        q = (p - sw) / (1 - sw); e = 1; lift = 0; pitch = (30 if left else 38) * ss(.62, 1, q)
    off = (k + e) * STRIDE - (0 if left else .5) * STRIDE          # bàn chân đứng yên khi trụ
    return off - STRIDE * (.36 if left else .27), lift, pitch


def body(t, y0, moving, tc=None):
    """t: giây; y0: điểm bắt đầu; trả về Pose. tc: giây trong cảnh cận"""
    P = Pose(); ph = 2 * math.pi * t / CYCLE; roar = snarl = 0; pre = 0
    amp = 1.0 if moving else .30 * (1 - ss(0, .8, tc))
    if tc is not None:
        roar = ss(T_ROAR, T_ROAR + .26, tc); pre = ss(T_ROAR - .55, T_ROAR - .08, tc) * (1 - ss(T_ROAR, T_ROAR + .2, tc)); snarl = ss(T_SNARL, T_SNARL + .35, tc)
    fwd = (t / CYCLE) * STRIDE + .035 * math.sin(2 * ph + .6) if moving else 0
    br = math.sin(2 * math.pi * t / 2.6)
    hips = Vector((.030 * amp * math.sin(ph + .5) + .008 * nz(t, 1, .7), y0 - fwd - .12 * roar + .035 * pre, -.042 + .014 * amp * math.sin(2 * ph - .4) - .02 * roar))
    P.apply(PRE + "Hips", Matrix.Translation(hips))
    P.turn("Hips", "Z", 6 * amp * math.sin(ph)); P.turn("Hips", "Y", 3.5 * amp * math.sin(ph + .5) - 2)
    ext = {}
    def add(b, ax, d): ext[(b, ax)] = ext.get((b, ax), 0) + d
    add("Spine", "X", 2.5 * amp * math.sin(2 * ph + .3) + 9 * roar - 3 * pre); add("Spine1", "Z", -11 * amp * math.sin(ph - .35)); add("Spine2", "X", 1.2 * br - 6 * roar + 5 * pre + 2 * snarl)
    add("Neck", "X", -2 * roar + 6 * pre); jerk = max(0, nz(t, 5, 1.1) - .12) * 26
    add("Head", "Y", -6 * roar + 7 * math.sin(ph - .9) * amp + jerk + 3 * nz(t, 2, .8)); add("Head", "X", -5 * roar + 9 * pre + 4 * amp * math.sin(2 * ph - .8) + 3 * nz(t, 3, .9) + 2.2 * roar * nz(t, 9, 11))
    add("LeftArm", "X", 11 * amp * math.sin(ph - .6) + 3 * nz(t, 6, .9) - 14 * roar); add("RightArm", "X", -8 * amp * math.sin(ph - .8) + 3 * nz(t, 7, .9) - 26 * roar)
    add("LeftForeArm", "X", 7 * amp * math.sin(ph - 1.2) + 4 * nz(t, 8, 1.2)); add("RightForeArm", "X", -6 * amp * math.sin(ph - 1.4) - 14 * roar); add("LeftHand", "X", 9 * amp * math.sin(ph - 1.8)); add("RightHand", "X", -8 * amp * math.sin(ph - 2.0))
    if moving: add("LeftArm", "X", BITE_SHOW[0]); add("LeftForeArm", "X", BITE_SHOW[1]); add("RightArm", "Y", 13); add("RightArm", "X", 10)      # tay trái buông thấp để vết cắn hướng về máy quay
    for n, d in FINGERS:
        P_f.setdefault(n, d)
    for b, ax, d in WALK:
        if "Leg" in b or "Foot" in b: continue
        P.turn(b, ax, d + ext.pop((b, ax), 0))
    for (b, ax), d in ext.items(): P.turn(b, ax, d)
    # chân: IK hai khúc, bàn chân bám đất
    for S, sx in (("Left", 1), ("Right", -1)):
        off, lift, pitch = foot(S, t, moving); A0, B0 = REST[PRE + S + "Foot"].translation, REST[PRE + S + "ToeBase"].translation
        rel = Matrix.Rotation(math.radians(pitch), 3, "X") @ (A0 - B0) if pitch else A0 - B0
        ball = Vector((B0.x * .92, B0.y + y0 - off, B0.z + lift)); ank = ball + rel
        h = P.M[PRE + S + "UpLeg"].translation.copy(); l1 = (REST[PRE + S + "Leg"].translation - REST[PRE + S + "UpLeg"].translation).length; l2 = (A0 - REST[PRE + S + "Leg"].translation).length
        d = ank - h; L = min(d.length, (l1 + l2) * .998); 
        if d.length > L + .012: WARN.append((round(t, 2), S, round(d.length - L, 3)))
        d.normalize(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); pole = Vector((sx * .10, -1, 0)); pole = (pole - d * pole.dot(d)).normalized()
        P.aim(S + "UpLeg", S + "Leg", h + d * x + pole * math.sqrt(max(0, l1 * l1 - x * x))); P.aim(S + "Leg", S + "Foot", h + d * L)
        f = PRE + S + "Foot"; want = Matrix.Translation(P.M[f].translation) @ R("X", pitch) @ REST[f].to_3x3().to_4x4(); P.apply(f, want @ P.M[f].inverted())
        if pitch > 0 and lift < .004: P.turn(S + "ToeBase", "X", -pitch * .9)
    for n, d in P_f.items():
        d = d + 4 * nz(t, d, 1.3) + 22 * roar * (1 if n[-1] != "1" else .1)
        m = P.M[PRE + n]; P.apply(PRE + n, m @ R("X", d) @ m.inverted())
    return P


P_f, WARN = {}, []
def prop(name, f, v): rig[name] = float(v); rig.keyframe_insert(f'["{name}"]', frame=f)
def blink(tc, at): return ss(at - .07, at, tc) * (1 - ss(at + .06, at + .19, tc))


# ---------- tóc: phần buông lơi rủ theo trọng lực, trễ và nảy như lò xo ----------
HAIR_K, HAIR_C, HAIR_LEN, HAIR_FOLLOW = 90.0, 9.0, .17, .55       # độ cứng, cản, độ dài buông, mức rủ (1 = rủ hết)
hair = O["Hair"]; ng = bpy.data.node_groups.new("Hair_Sway", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go, sp_ = (ng.nodes.new(k) for k in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeSetPosition")); vec = ng.nodes.new("ShaderNodeCombineXYZ"); vec.name = "Sway"
na = ng.nodes.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "sway"; pw = ng.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.4
scl = ng.nodes.new("ShaderNodeVectorMath"); scl.operation = "SCALE"; L_ = ng.links.new
L_(na.outputs["Attribute"], pw.inputs[0]); L_(vec.outputs[0], scl.inputs[0]); L_(pw.outputs[0], scl.inputs["Scale"]); L_(gi.outputs[0], sp_.inputs["Geometry"]); L_(scl.outputs[0], sp_.inputs["Offset"]); L_(sp_.outputs[0], go.inputs[0])
hair.modifiers.new("Sway", "NODES").node_group = ng; HS = {}


def hair_sway(P, f, t, first):
    H = PRE + "Head"; Rm = (P.M[H] @ REST[H].inverted()).to_3x3(); down = Rm.inverted() @ Vector((0, 0, -1)); head = P.M[H].translation.copy()
    want = (down - Vector((0, 0, -1))) * HAIR_LEN * HAIR_FOLLOW
    if first: HS.update(x=want.copy(), v=Vector(), p=head.copy(), pv=Vector(), ph=want.copy())
    vel = (head - HS["p"]) * FPS; acc = Rm.inverted() @ (vel - HS["pv"]) * FPS if not first and t > .05 else Vector(); HS["p"], HS["pv"] = head, vel
    for _ in range(4):
        dt = 1 / FPS / 4; HS["v"] += (HAIR_K * (want - HS["x"]) - HAIR_C * HS["v"] - acc * .5) * dt; HS["x"] += HS["v"] * dt
    o_ = HS["x"] + Vector((nz(t, 41, .8), nz(t, 42, .7), 0)) * .006; o_ = o_ * min(1, .085 / max(o_.length, 1e-6))
    for i in range(3): vec.inputs[i].default_value = o_[i]; vec.inputs[i].keyframe_insert("default_value", frame=f)


eye = O["Eye_Light"]; CAM = {k: O["Cam_" + k.capitalize()] for k in ("wide", "medium", "close")}
def keycam(c, f, loc, look, focus, fst, shake, t):
    loc = Vector(loc) + Vector((nz(t, 21, .9), nz(t, 22, .8), nz(t, 23, 1.0))) * .018; look = Vector(look) + Vector((nz(t, 24, 1.1), 0, nz(t, 25, 1.2))) * .02 + Vector((nz(t, 26, 13), 0, nz(t, 27, 14))) * shake
    q = (look - loc).to_track_quat("-Z", "Y"); c.rotation_mode = "QUATERNION"; c.location = loc; c.rotation_quaternion = q
    c.data.dof.focus_distance = (Vector(focus) - loc).length; c.data.dof.aperture_fstop = fst
    c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f); c.data.dof.keyframe_insert("focus_distance", frame=f)


for f0, f1, kind in SHOTS:
    PREVQ.clear(); mk = sc.timeline_markers.new(kind, frame=f0 - 1); mk.camera = CAM[kind]
    for f in range(f0 - 1, f1 + 2):
        s = (f - f0) / FPS; T = (f1 - f0) / FPS
        if kind == "wide": P = body(s + .2 - TRE, 2.0, True)
        elif kind == "medium": P = body(s + 5.0 - TRE, 2.7 - .16, True)
        else: P = body(s + 8.3 - TRE, 0.0, False, s)
        rig.location = LOC0 + Vector((*SAU[kind], 0)); rig.keyframe_insert("location", frame=f); P.key(f); hair_sway(P, f, s, f == f0 - 1); face = rig.matrix_world @ P.M[PRE + "Head"].translation + Vector((0, -.09, .07)); r = 0
        base = Vector((face.x * .4, face.y, 0))
        if kind == "wide":
            prop("Blink", f, blink(s, 2.6)); prop("Look_Side", f, .3 * nz(s, 31, .6)); prop("Look_Vertical", f, -.25); prop("Jaw_Open", f, .18 + .1 * nz(s, 32, 1)); prop("Snarl", f, 0); prop("Roar", f, 0)
            e = ss(0, 1, s / T) * .5 + s / T * .5; keycam(CAM[kind], f, (.42 - .12 * e, -5.4 + .75 * e, .55 + .12 * e), (-.03, 0, 1.02 + .03 * e), face, 4.0, 0, s)
        elif kind == "medium":
            prop("Blink", f, blink(s, 1.9)); prop("Look_Side", f, -.7 * ss(.5, .62, s) + 1.0 * ss(1.5, 1.6, s)); prop("Look_Vertical", f, -.2 * (1 - ss(1.4, 1.6, s))); prop("Jaw_Open", f, .22 + .12 * nz(s, 33, 1.2)); prop("Snarl", f, .35 * ss(1.7, 2.3, s)); prop("Roar", f, 0)
            keycam(CAM[kind], f, (-.52 + .10 * s / T, .36 - 2.75 - .75 * s / T, 1.10), (.06, .36 - .1 - 1.04 * s / T, 1.11), face, 2.8, 0, s + 20)
        else:
            r = ss(T_ROAR, T_ROAR + .16, s); prop("Roar", f, r * (1 + .06 * nz(s, 34, 12))); prop("Snarl", f, .85 * ss(T_SNARL, T_SNARL + .35, s) * (1 - r)); prop("Jaw_Open", f, .12 * (1 - ss(T_SNARL, T_ROAR, s)))
            prop("Blink", f, max(blink(s, T_BLINK), blink(s, T_BLINK + .30) * .8, blink(s, T_LOCK - .02) * .9)); prop("Look_Side", f, -.85 * ss(T_GLANCE, T_GLANCE + .09, s) + 1.25 * ss(T_LOCK, T_LOCK + .1, s)); prop("Look_Vertical", f, -.35 * (1 - ss(T_LOCK, T_LOCK + .1, s)) + .1 * r)
            if f == f0 - 1: F0 = face.copy()
            lunge = ss(T_ROAR - .04, T_ROAR + .45, s)
            tr = F0.lerp(face, .75); keycam(CAM[kind], f, (F0.x + .40 - .06 * s / T - .10 * lunge, F0.y - 1.42 + .10 * s / T + .24 * lunge, F0.z - .06 - .04 * lunge), (tr.x + .01, tr.y, tr.z - .035), face, 2.8, .022 * r, s + 40)
        eye.location = face + Vector((.20, -1.60, .02)); eye.rotation_euler = (face - eye.location).to_track_quat("-Z", "Y").to_euler(); eye.keyframe_insert("location", frame=f); eye.keyframe_insert("rotation_euler", frame=f)
print("NOTE reach", len(WARN), WARN[:12])

setup_cycles(SAMPLES); c = sc.cycles; c.adaptive_threshold = .05; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.use_animated_seed = True
sc.render.use_persistent_data = True; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, W * 9 // 16, 100; sc.render.image_settings.file_format = "PNG"
rig.show_in_front = False; sc.frame_start, sc.frame_end = SHOTS[0][0], SHOTS[-1][1]
bpy.data.libraries.write(os.path.join(BLEND, "part_nu.blend"), {rig, *rig.children_recursive}); print("NOTE nu", len(rig.children_recursive))
