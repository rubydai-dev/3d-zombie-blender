"""Giai đoạn (f): biểu cảm khuôn mặt (há miệng, gầm, gằn, nhắm mắt) -> blend/f_character.blend
Dùng: chọn Zombie_Rig > Object Properties > Custom Properties, kéo Roar / Snarl / Jaw_Open / Blink (0..1),
Look_Side (-1 = sang phải nhân vật, 1 = sang trái nhân vật), Look_Vertical (-1 = xuống, 1 = lên).
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from pose_tools import *
from mathutils.bvhtree import BVHTree

# ---------- CHỈNH Ở ĐÂY ----------  "LR:" = cả hai bên
EXPR = {
    "Jaw_Open": {"mouth-open": 1.0},
    "Roar": {"mouth-open": 1.08, "mouth-upward-retraction": .55, "mouth-retraction": .35, "mouth-depression": .35, "LR:nose-*-elevation": .85, "LR:nose-*-dilatation": .7,
             "LR:eyebrows-*-down": .95, "LR:eye-*-slit": .25, "neck-platysma": .9},
    "Snarl": {"mouth-open": .22, "mouth-upward-retraction": .85, "mouth-parling": .5, "nose-left-elevation": 1.0, "nose-right-elevation": .45, "LR:nose-*-dilatation": .5,
              "eyebrows-left-down": 1.0, "eyebrows-right-down": .7, "eye-left-slit": .45, "eye-right-slit": .2, "neck-platysma": .4},
    "Blink": {"LR:eye-*-closure": 1.0},
    "Look_Left": {}, "Look_Right": {},                              # nhãn cầu xoay ở dưới
    "Look_Up": {"LR:eye-*-opened-up": .30}, "Look_Down": {"LR:eye-*-closure": .30},      # mí đi theo mắt
}
SIDE_DEG, VERT_DEG = 30, 20                    # góc liếc tối đa
# tên shape key -> biểu thức từ thanh trượt trên rig
AXES = {"Look_Left": ("Look_Side", "max(v, 0)"), "Look_Right": ("Look_Side", "max(-v, 0)"), "Look_Up": ("Look_Vertical", "max(v, 0)"), "Look_Down": ("Look_Vertical", "max(-v, 0)")}
LIP_LIFT = {"Roar": .0085, "Snarl": .0070}      # nhấc môi trên để lộ răng, mét
TEETH_STAIN = (.20, .135, .060); GUM = (.050, .010, .011); TONGUE = (.070, .026, .034)
SAMPLES = 64
# ---------------------------------
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "d_rigged.blend"))
sc = bpy.context.scene; O = bpy.data.objects; body, rig = O["Zombie_Body"], O["Zombie_Rig"]
ClothesService = services.ClothesService
kids = [o for o in O if o.name.startswith("Zombie_Body.")]; keys = lambda: body.data.shape_keys.key_blocks


def mix_coords():
    k = body.shape_key_add(name="_mix", from_mix=True); a = np.zeros(len(k.data) * 3, np.float32); k.data.foreach_get("co", a); body.shape_key_remove(k)
    return a


def fitted(o):
    c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); c.modifiers.clear()
    ClothesService.fit_clothes_to_human(c, body, set_parent=False); a = coords(c.data).ravel().copy(); me = c.data; O.remove(c); bpy.data.meshes.remove(me)
    return a


udir = os.path.join(LocationService.get_mpfb_data("targets"), "expression", "units", "asian")
base = mix_coords(); kb = {o.name: fitted(o) for o in kids}; result = {}
for ex, units in EXPR.items():
    made = []
    for u, w in units.items():
        for n in ([u[3:].replace("*", s) for s in ("left", "right")] if u.startswith("LR:") else [u]):
            k = TargetService.load_target(body, os.path.join(udir, n + ".target.gz"), weight=0.0, name="unit_" + n); k.slider_max = 2; k.value = w; made.append(k.name)
    result[ex] = (mix_coords() - base, {o.name: fitted(o) - kb[o.name] for o in kids})
    for n in made:
        body.shape_key_remove(keys()[n])
    print("NOTE", ex, "body max mm %.1f" % (np.abs(result[ex][0]).max() * 1000), {k.split(".")[1]: round(float(np.abs(v).max() * 1000), 1) for k, v in result[ex][1].items()})


# răng trên cố định theo sọ; răng dưới + lưỡi xoay cứng theo xương hàm
T_, G_ = O["Zombie_Body.teeth_base"], O["Zombie_Body.tongue01"]; A = kb[T_.name].reshape(-1, 3).astype(np.float64); D = result["Jaw_Open"][1][T_.name].reshape(-1, 3).astype(np.float64)
e = np.zeros(len(T_.data.edges) * 2, np.int32); T_.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); lab = np.arange(len(A))
while True:
    m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
    if (new == lab).all():
        break
    lab = new
zt = A[:, 2].min(); lw = np.zeros(len(A)); low = np.zeros(len(A), bool)      # lw = mức đi theo hàm dưới
for l in np.unique(lab):
    q = lab == l
    if q.sum() > 200:                                  # khối nướu liền: chia theo độ cao
        lw[q] = 1 - smooth(zt + .0325, zt + .0375, A[q, 2])
    elif A[q, 2].max() < zt + .0425:                   # răng dưới
        lw[q] = 1; low |= q
front = np.linalg.norm(D, axis=1) > .45 * np.linalg.norm(D, axis=1).max(); fitv = low & front
ca, cb = A[fitv].mean(0), (A + D)[fitv].mean(0); U_, _, Vt = np.linalg.svd((A[fitv] - ca).T @ ((A + D)[fitv] - cb)); sg = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U_.T))]); Rj = Vt.T @ sg @ U_.T
rigid = lambda Q: (Q - ca) @ Rj.T + cb - Q
print("NOTE lower teeth verts", int(low.sum()), "/", len(A), "jaw angle", round(math.degrees(math.acos((np.trace(Rj) - 1) / 2)), 1))
for ex, units in EXPR.items():
    w = units.get("mouth-open", 0); d = w * rigid(A) * lw[:, None]; result[ex][1][T_.name] = d.astype(np.float32).ravel()
    result[ex][1][G_.name] = (w * rigid(kb[G_.name].reshape(-1, 3).astype(np.float64))).astype(np.float32).ravel()


B0 = base.reshape(-1, 3); jm = np.linalg.norm(result["Jaw_Open"][0].reshape(-1, 3), axis=1); mz = A[low][:, 2].max() - .001; my = A[:, 1].min()
wl = np.exp(-(B0[:, 0] / .021) ** 2 - ((B0[:, 2] - mz - .003) / .0125) ** 2) * (1 - smooth(.05, .30, jm / jm.max())) * (B0[:, 1] < my + .016) * (B0[:, 2] > mz - .010)
for ex, h in LIP_LIFT.items():
    result[ex][0].reshape(-1, 3)[:] += (wl[:, None] * np.array([0, -.62, 1.0]) * h).astype(np.float32)


# nhãn cầu: tìm tâm từng mắt (khớp mặt cầu) rồi xoay
EY = O["Zombie_Body.high-poly"]; E0 = kb[EY.name].reshape(-1, 3).astype(np.float64); turnd = {k: np.zeros_like(E0) for k in AXES}
for s in (1, -1):
    q = E0[:, 0] * s > 0; Q = E0[q]; bk = Q[Q[:, 1] > np.median(Q[:, 1])]
    sol = np.linalg.lstsq(np.c_[2 * bk, np.ones(len(bk))], (bk ** 2).sum(1), rcond=None)[0]; c = sol[:3]; rad = math.sqrt(sol[3] + c @ c)
    print("NOTE eye", "L" if s > 0 else "R", "centre", c.round(4), "radius mm %.2f" % (rad * 1000), "fit err mm %.3f" % (np.abs(np.linalg.norm(bk - c, axis=1) - rad).max() * 1000))
    for k, ax, deg in (("Look_Left", "Z", SIDE_DEG), ("Look_Right", "Z", -SIDE_DEG), ("Look_Up", "X", -VERT_DEG), ("Look_Down", "X", VERT_DEG)):
        turnd[k][q] = (Q - c) @ np.array(Matrix.Rotation(math.radians(deg), 3, ax)).T + c - Q
for k, d in turnd.items():
    result[k][1][EY.name] = d.astype(np.float32).ravel()


def add_key(o, name, delta):
    if not o.data.shape_keys:
        o.shape_key_add(name="Basis")
    ref = o.data.shape_keys.reference_key; a = np.zeros(len(ref.data) * 3, np.float32); ref.data.foreach_get("co", a)
    k = o.shape_key_add(name=name, from_mix=False); k.data.foreach_set("co", a + delta); k.value = 0
    v = k.driver_add("value").driver; prop, expr = AXES.get(name, (name, None)); q = v.variables.new(); q.name = "v"; q.type = "SINGLE_PROP"; q.targets[0].id = rig; q.targets[0].data_path = f'["{prop}"]'
    v.type = "SCRIPTED" if expr else "AVERAGE"
    if expr:
        v.expression = expr


for ex, (bd, kd) in result.items():
    pn = AXES.get(ex, (ex,))[0]; lo = -1.0 if ex in AXES else 0.0
    rig[pn] = 0.0; rig.id_properties_ui(pn).update(min=lo, max=1.0, soft_min=lo, soft_max=1.0, description="Biểu cảm")
    if np.abs(bd).max() > 1e-6:
        add_key(body, ex, bd)
    for o in kids:
        if np.abs(kd[o.name]).max() > 1e-5:
            add_key(o, ex, kd[o.name])

# ---------- khoang miệng ----------
co = body_coords(body); P = np.zeros((len(body.data.vertices), 3), np.float32)
for i, c in co.items():
    P[i] = c
polys = [tuple(p.vertices) for p in body.data.polygons if all(i in co for i in p.vertices)]; bvh = BVHTree.FromPolygons([Vector(p) for p in P], polys)
t = O["Zombie_Body.teeth_base"]; tp = coords(t.data); tc = tp.mean(0); inside = np.zeros(len(P), np.float32)
for i in co:
    p = P[i]
    if abs(p[0]) < .040 and tp[:, 2].min() - .022 < p[2] < tp[:, 2].max() + .010 and p[1] < tp[:, 1].max() + .05:
        # nằm trong miệng = bị thịt che ở phía trước, trên và dưới
        inside[i] = float(all(bvh.ray_cast(Vector(p) + Vector(d) * .0012, Vector(d), r)[0] for d, r in (((0, -1, 0), .08), ((0, 0, 1), .06), ((0, 0, -1), .055))))
# khi há miệng, thành trong không được đâm xuyên ra mặt ngoài: đẩy lùi vào sau lớp da
deep = np.flatnonzero(inside > 0); outer = [f for f in polys if inside[list(f)].max() == 0]; on = np.zeros((len(P), 3), np.float32)
for ex in ("Roar", "Snarl", "Jaw_Open"):
    kb_ = keys()[ex]; ref = body.data.shape_keys.reference_key; a_ = np.zeros(len(P) * 3, np.float32); kb_.data.foreach_get("co", a_); r_ = np.zeros_like(a_); ref.data.foreach_get("co", r_)
    Q = P + (a_ - r_).reshape(-1, 3); tr_ = BVHTree.FromPolygons([Vector(q) for q in Q], outer); fixed = 0
    for i in deep:
        loc, nn, _, d_ = tr_.find_nearest(Vector(Q[i]))
        depth = -(Vector(Q[i]) - loc).dot(nn)
        if d_ < .02 and depth < .0022:
            Q[i] = np.array(loc - nn * .0022); fixed += 1
    kb_.data.foreach_set("co", (r_.reshape(-1, 3) + Q - P).ravel()); print("NOTE mouth wall pushed", ex, fixed, "/", len(deep))
ring = np.zeros_like(inside)
for f in polys:                                      # lan thêm một vòng đỉnh cho mép trong môi
    ring[list(f)] = np.maximum(ring[list(f)], inside[list(f)].max() * .8)
inside = np.maximum(inside, ring)
print("NOTE mouth interior verts", int(inside.sum()), "teeth", tp.min(0), tp.max(0))
body.data.attributes.new("mouth_in", "FLOAT", "POINT").data.foreach_set("value", inside)


def tint(mat, color, fac, attr=None, rough=None):
    nt = mat.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    def link(sock, val, is_col):
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA" if is_col else "FLOAT"; ia, ib, io = (6, 7, 2) if is_col else (2, 3, 0)
        if attr:
            a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr; nt.links.new(a.outputs["Fac"], x.inputs[0])
        else:
            x.inputs[0].default_value = fac
        if sock.is_linked:
            nt.links.new(sock.links[0].from_socket, x.inputs[ia])
        else:
            x.inputs[ia].default_value = sock.default_value
        x.inputs[ib].default_value = (*val, 1) if is_col else val; nt.links.new(x.outputs[io], sock)
        return x
    m = link(b.inputs["Base Color"], color, True)
    if rough is not None:
        link(b.inputs["Roughness"], rough, False)
    return nt, b, m


tint(bpy.data.materials["Zombie_Skin"], GUM, 1, "mouth_in", .28)
for nm, colr, f, r in (("teeth_base", TEETH_STAIN, .62, .30), ("tongue01", TONGUE, .93, .30)):
    nt, b, m = tint(O["Zombie_Body." + nm].data.materials[0], colr, f, None, r)
    if nm == "teeth_base":                              # máu khô bám kẽ răng
        g = nt.nodes.new("ShaderNodeNewGeometry"); tcn = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 130; n.inputs["Detail"].default_value = 5
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs[1].default_value = .50; mr.inputs[2].default_value = .64; mr.inputs[4].default_value = .85
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[7].default_value = (.045, .008, .005, 1)
        tex = m.inputs[6].links[0].from_socket if m.inputs[6].is_linked else None
        if tex:                                          # nướu (vùng đỏ trong texture) chuyển đỏ bầm
            sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex, sp.inputs[0]); sb = nt.nodes.new("ShaderNodeMath"); sb.operation = "SUBTRACT"; nt.links.new(sp.outputs[0], sb.inputs[0]); nt.links.new(sp.outputs[1], sb.inputs[1])
            gr = nt.nodes.new("ShaderNodeMapRange"); gr.inputs[1].default_value = .07; gr.inputs[2].default_value = .17; nt.links.new(sb.outputs[0], gr.inputs[0])
            gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.inputs[7].default_value = (.085, .020, .022, 1); nt.links.new(gr.outputs[0], gm.inputs[0]); nt.links.new(m.outputs[2], gm.inputs[6]); m = gm
        nt.links.new(tcn.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], x.inputs[0]); nt.links.new(m.outputs[2], x.inputs[6]); nt.links.new(x.outputs[2], b.inputs["Base Color"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "f_character.blend"))

# ---------- render duyệt ----------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "f_character.blend"))      # mở lại để driver hoạt động
sc = bpy.context.scene; O = bpy.data.objects; rig = O["Zombie_Rig"]
cf = O["Cam_Face"].location; camera("Cam_Mouth", (.10, -.75, cf.z - .03), (0, -.12, cf.z - .055), 130); camera("Cam_Eyes", (0, -.62, cf.z - .10 + .114), (0, -.12, cf.z - .10 + .114), 120); setup_cycles(SAMPLES); O["Bite_Light"].hide_render = O["Feet_Light"].hide_render = True; O["Rim"].data.energy = 15; O["Fill"].data.energy = 14
for name, ex, cn in (("f_roar_front", {"Roar": 1}, "Cam_Face"), ("f_roar_34", {"Roar": 1}, "Cam_34"), ("f_snarl", {"Snarl": 1}, "Cam_Face"), ("f_jaw_half", {"Jaw_Open": .5}, "Cam_Face"), ("f_blink", {"Blink": 1}, "Cam_Face"), ("f_mouth", {"Roar": 1}, "Cam_Mouth"), ("f_mouth_snarl", {"Snarl": 1}, "Cam_Mouth"),
                     ("g_look_left", {"Look_Side": 1}, "Cam_Eyes"), ("g_look_right", {"Look_Side": -1}, "Cam_Eyes"), ("g_look_up", {"Look_Vertical": 1}, "Cam_Eyes"), ("g_look_down", {"Look_Vertical": -1}, "Cam_Eyes"),
                     ("g_look_diag", {"Look_Side": -.6, "Look_Vertical": -.5, "Snarl": .6}, "Cam_Face")):
    if args and name[2:] not in args:
        continue
    for k in ("Roar", "Snarl", "Jaw_Open", "Blink", "Look_Side", "Look_Vertical"):
        rig[k] = float(ex.get(k, 0))
    rig.update_tag(); sc.frame_set(1); render(O[cn], name + ".png", *((640, 260) if cn == "Cam_Eyes" else (560, 630)))
