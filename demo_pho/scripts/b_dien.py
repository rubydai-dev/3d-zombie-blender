"""(b) Phố chiếu ảnh + 3 nhân vật đi, nói -> blend/pho.blend. Không sửa file model gốc."""
import sys, os, json; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(R), "nhom_song", "scripts"))
from lib import *
from lib import BLEND as SRC
# ---------- CHỈNH Ở ĐÂY ----------
FPS, SEC, SPEED, STEP = 24, 11, .55, .74            # tốc độ m/s, giây mỗi bước
F_, VX, VY, IW, IH, CZ = 1290., 680., 405., 1344., 756., 1.6      # máy ảnh của tấm ảnh phố: tiêu cự, điểm tụ, cỡ ảnh, độ cao
CH = dict(to_con=dict(x=-.93, d=3.05, ph=.30, am="2_hoang", t=4.1), dan_anh=dict(x=-.02, d=2.85, ph=0., am="3_minh", t=7.2), deo_kinh=dict(x=.88, d=3.10, ph=.62, am="1_vinh", t=0.))
# hướng nhìn: (giây, xoay đầu trái(+)/phải(-) của nhân vật, ngửa(+)/cúi(-), mắt ngang, mắt dọc)
LOOK = dict(to_con=[(0, -8, 0, -.4, 0), (1.6, 6, 0, .4, 0), (3.6, 14, 0, .5, 0), (5.0, 9, 1, .1, 0), (6.6, 4, 0, 0, 0), (8.2, 8, 7, .1, .4), (10, -14, 1, -.5, 0), (11, -16, 0, -.6, 0)],
            dan_anh=[(0, 4, -1, .3, 0), (2, -8, 0, -.5, 0), (4, -4, 0, -.2, 0), (5.6, 10, 0, .5, 0), (7.0, 3, 1, 0, 0), (7.7, 2, 15, 0, .9), (8.7, 2, 16, 0, .9), (9.4, 0, 2, 0, 0), (11, -3, 0, -.2, 0)],
            deo_kinh=[(0, -8, 0, -.2, 0), (1.5, -13, 0, -.3, 0), (3.6, -9, 0, -.1, 0), (4.8, -15, 0, -.4, 0), (6.4, 8, 0, .5, 0), (8.2, -5, 9, 0, .5), (9.8, 12, 0, .6, 0), (11, 14, 0, .5, 0)])
# ---------------------------------
NF = FPS * SEC; bpy.ops.wm.read_factory_settings(use_empty=True); sv = mpfb(); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF; ANH = os.path.join(R, "anh")
# ---------- phố ----------
def proj(name, img, light=None, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    s = N("ShaderNodeSeparateXYZ"); L(N("ShaderNodeNewGeometry").outputs["Position"], s.inputs[0])
    def ma(op, a, b):
        x = N("ShaderNodeMath"); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L(v, x.inputs[i])
        return x.outputs[0]
    u = ma("ADD", ma("MULTIPLY", ma("DIVIDE", s.outputs[0], s.outputs[1]), F_ / IW), VX / IW); v = ma("ADD", ma("MULTIPLY", ma("DIVIDE", ma("SUBTRACT", s.outputs[2], CZ), s.outputs[1]), F_ / IH), 1 - VY / IH)
    c = N("ShaderNodeCombineXYZ"); L(u, c.inputs[0]); L(v, c.inputs[1]); t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(ANH, img + ".png"), check_existing=True); t.extension = "EXTEND"; L(c.outputs[0], t.inputs[0])
    if light:
        b = N("ShaderNodeBsdfDiffuse"); q = N("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = "MULTIPLY"; q.inputs[0].default_value = 1; L(t.outputs[0], q.inputs[6]); q.inputs[7].default_value = (*[1 / k for k in light], 1); L(q.outputs[2], b.inputs[0]); o = b.outputs[0]
    else: b = N("ShaderNodeEmission"); L(t.outputs[0], b.inputs[0]); o = b.outputs[0]
    if alpha: x = N("ShaderNodeMixShader"); L(t.outputs[1], x.inputs[0]); L(N("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); L(o, x.inputs[2]); o = x.outputs[0]
    L(o, N("ShaderNodeOutputMaterial").inputs[0]); return m
def quad(name, v, m, lit=False):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.materials.append(m); o = obj(name, me)
    if not lit: o.visible_diffuse = o.visible_shadow = o.visible_glossy = False
    return o
EL, SUN, SKY = 48, 4.6, .60; sc_ = SUN * math.sin(math.radians(EL)) / math.pi; SC, KC = (1, .94, .84), (.90, .95, 1.0); K = [sc_ * a + SKY * b for a, b in zip(SC, KC)]
E_ = proj("Pho", "pho_nen"); XL, XR, YF = -5.9, 6.6, 125
quad("Duong", [(XL, 1, 0), (XR, 1, 0), (XR, YF, 0), (XL, YF, 0)], proj("Duong", "pho_nen", K), True)
quad("Nha_trai", [(XL, 1, 0), (XL, YF, 0), (XL, YF, 90), (XL, 1, 90)], E_); quad("Nha_phai", [(XR, 1, 0), (XR, YF, 0), (XR, YF, 90), (XR, 1, 90)], E_); quad("Cuoi_pho", [(-90, YF, -5), (90, YF, -5), (90, YF, 110), (-90, YF, 110)], E_)
for n, x0, x1, y0, y1 in (("xe_may_phai", 850, 1005, 480, 613), ("o_to", 718, 945, 422, 532), ("xe_may_nga", 414, 564, 478, 553), ("xe_tay_ga", 546, 613, 430, 486), ("cot_dien", 440, 476, -40, 508)):
    D = F_ * CZ / (y1 - 2 - VY); w = lambda u, v: ((u - VX) * D / F_, D, CZ - (v - VY) * D / F_); print("NOTE", n, "cach %.1f m" % D); quad("The_" + n, [w(x0, y1), w(x1, y1), w(x1, y0), w(x0, y0)], proj(n, "the_" + n, alpha=True))
world(KC, SKY); sd = bpy.data.lights.new("Nang", "SUN"); sd.energy, sd.angle, sd.color = SUN, .012, SC; so = obj("Nang", sd); a, e = math.radians(38), math.radians(EL); dr = Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); so.rotation_euler = dr.to_track_quat("Z", "Y").to_euler()

# ---------- nhân vật ----------
PRE = "mixamorig:"; UD = os.path.join(sv.LocationService.get_mpfb_data("targets"), "expression", "units", "asian"); sys.modules.setdefault("x", sys); FIT = importlib.import_module(MPFB + ".services").ClothesService
KEYS = dict(Mo={"mouth-open": 1}, Tron={"mouth-pursing": .8, "mouth-protusion": .7}, Rong={"mouth-retraction": .6, "mouth-parling": .5}, Mim={"mouth-compression": .8}, Nham={"eye-left-closure": 1, "eye-right-closure": 1}, May={"eyebrows-left-down": 1, "eyebrows-right-down": 1}, Mi_len={"eye-left-opened-up": .5, "eye-right-opened-up": .5})
def interp(rows, t):
    i = max(k for k, r in enumerate(rows) if r[0] <= t); j = min(i + 1, len(rows) - 1); a, b = rows[i], rows[j]; s = 0 if i == j else float(smooth(0, 1, (t - a[0]) / (b[0] - a[0]))); return [x + (y - x) * s for x, y in zip(a[1:], b[1:])]
ENV = np.load(os.path.join(R, "out", "bien_do.npz"))
def mouth(am, t0):
    """Khẩu hình theo thời điểm từng chữ và biên độ."""
    import unicodedata
    d = json.load(open(os.path.join(R, "am_thanh", am + ".json"))); V = {k: np.zeros(NF + 2) for k in ("Mo", "Tron", "Rong", "Mim")}; inside = False
    T = dict(a=(.62, 0, .15), ă=(.60, 0, .1), â=(.45, 0, .1), e=(.42, 0, .55), ê=(.32, 0, .6), i=(.18, 0, .7), y=(.18, 0, .7), o=(.48, .55, 0), ô=(.34, .8, 0), ơ=(.40, .1, .1), u=(.18, .95, 0), ư=(.20, 0, .45))
    for ch, a, b in zip(d["characters"], d["character_start_times_seconds"], d["character_end_times_seconds"]):
        if ch == "[": inside = True
        if ch == "]": inside = False; continue
        if inside: continue
        q = "".join(c for c in unicodedata.normalize("NFD", ch.lower()) if c not in "\u0300\u0301\u0303\u0309\u0323"); q = unicodedata.normalize("NFC", q); f0, f1 = (t0 + a) * FPS + 1, (t0 + max(b, a + .05)) * FPS + 1
        for f in range(max(int(f0), 1), min(int(math.ceil(f1)), NF) + 1):
            if q in T:
                for k, v in zip(("Mo", "Tron", "Rong"), T[q]): V[k][f] = max(V[k][f], v)
            elif q in "mbp" and q.strip(): V["Mim"][f] = 1
            elif q.strip(" .,"): V["Mo"][f] = max(V["Mo"][f], .10)
    e = ENV[am]; ev = np.zeros(NF + 2); i0 = int(round(t0 * FPS)) + 1
    for i, x in enumerate(e):
        if i0 + i < len(ev): ev[i0 + i] = x
    ker = np.array([.25, .5, .25])
    for k in V: V[k] = np.convolve(V[k], ker, "same") * (1 if k == "Mim" else np.clip(ev * 2.2, .0, 1) ** .6)
    return V, ev
rng = np.random.default_rng(5)
for c, Q in CH.items():
    with bpy.data.libraries.load(os.path.join(SRC, c + ".blend")) as (s_, d_): d_.objects = [o for o in s_.objects if o.startswith(c)]
    col = bpy.data.collections.new(c); sc.collection.children.link(col)
    for o in d_.objects:
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
        else: col.objects.link(o)
    O = lambda n: bpy.data.objects[f"{c}_{n}"]; rig, body = O("Khung_xuong"), O("Co_the")
    # khóa khuôn mặt
    kids = [O(n) for n in ("Rang", "Luoi", "Long_mi")]
    def fit(o):
        k = o.copy(); k.data = o.data.copy(); sc.collection.objects.link(k); k.modifiers.clear(); FIT.fit_clothes_to_human(k, body, set_parent=False); r = coords(k.data).copy(); m = k.data; bpy.data.objects.remove(k); bpy.data.meshes.remove(m); return r
    base = {o.name: fit(o) for o in kids}; B = {}
    for name, us in KEYS.items():
        B[name] = []
        for u, w in us.items(): k = sv.TargetService.load_target(body, os.path.join(UD, u + ".target.gz"), weight=0., name=f"{name}_{u}"); k.value = w; B[name].append((k, w))
        for o in kids:
            if (name, o.name[-4:]) not in (("Mo", "Rang"), ("Mo", "Luoi"), ("Nham", "g_mi")): continue
            dl = fit(o) - base[o.name]; q = coords(o.data).copy()
            if o.name.endswith("Rang"): zm = (q[:, 2].min() + q[:, 2].max()) / 2; dl *= smooth(zm + .002, zm - .002, q[:, 2])[:, None]
            if not o.data.shape_keys: o.shape_key_add(name="Basis")
            kk = o.shape_key_add(name=name, from_mix=False); kk.data.foreach_set("co", (q + dl).ravel()); B[name].append((kk, 1.)); print("NOTE", c, name, o.name, "mm %.1f" % (np.abs(dl).max() * 1000))
        for k, w in B[name]: k.value = 0
    ey = O("Mat"); E0 = coords(ey.data).astype(np.float64); ey.shape_key_add(name="Basis")
    for nm, ax, dg in (("Ngang", "Z", 24), ("Doc", "X", -18)):
        X = E0.copy()
        for s in (1, -1): q = E0[:, 0] * s > 0; cen = (E0[q].min(0) + E0[q].max(0)) / 2; X[q] = (E0[q] - cen) @ np.array(Matrix.Rotation(math.radians(dg), 3, ax)).T + cen
        k = ey.shape_key_add(name=nm, from_mix=False); k.data.foreach_set("co", X.astype(np.float32).ravel()); k.slider_min = -1; B[nm] = [(k, 1.)]
    V, ev = mouth(Q["am"], Q["t"]); blink = np.zeros(NF + 2); t = rng.uniform(.6, 2)
    while t < SEC:
        f = int(t * FPS)
        for i, v in enumerate((.5, 1, .8, .35)): blink[min(f + i, NF + 1)] = v
        t += rng.uniform(2.0, 3.8)
    # xương: FK bằng ma trận
    db = rig.data.bones; pb = rig.pose.bones; order = [b.name for b in db]; par = {b.name: b.parent.name if b.parent else None for b in db}; RL = {b.name: b.matrix_local.copy() for b in db}; off = {n: (RL[par[n]].inverted() @ RL[n]) if par[n] else RL[n] for n in order}; B0 = {n: pb[n].matrix_basis.copy() for n in order}
    for p in pb: p.rotation_mode = "QUATERNION"
    ankz = RL[PRE + "LeftFoot"].translation.z; prev = {}; reach = 0; rot = lambda ax, dg: Matrix.Rotation(math.radians(dg), 4, ax)
    def about(M, Rm): h = M.translation.copy(); return Matrix.Translation(h) @ Rm @ Matrix.Translation(-h) @ M
    for f in range(1, NF + 1):
        t = (f - 1) / FPS; ph = t / (2 * STEP) + Q["ph"]; w2 = 2 * math.pi * ph; hy, hp, gx, gy = interp(LOOK[c], t); talk = ev[f]
        D = {"Spine": [("Z", -2.5 * math.sin(w2)), ("X", 2.0 + .5 * math.sin(2 * w2))], "Spine1": [("Z", -2.0 * math.sin(w2)), ("Y", -1.0 * math.cos(w2))], "Spine2": [("X", 1.0 + .5 * math.sin(2 * math.pi * t / 3.4 + Q["ph"] * 6))],
             "Neck": [("Z", hy * .4), ("X", -hp * .4)], "Head": [("Z", hy * .6 + 1.5 * math.sin(w2)), ("X", -hp * .6 + 2.2 * talk - 1.0)]}
        if c == "dan_anh": D["RightArm"] = [("X", 11 * math.sin(w2) - 2)]; D["RightForeArm"] = [("X", 6 * math.sin(w2) - 6)]
        M = {}
        for n in order:
            s = n[len(PRE):]; M0 = (M[par[n]] if par[n] else Matrix()) @ off[n]; side = 1 if s.startswith("Left") else -1; p = (ph + (0 if side == 1 else .5)) % 1
            if s == "Hips":
                X = M0 @ B0[n]; X = Matrix.Translation((.016 * math.cos(w2 - .97 * math.pi * .62), 0, -.030 + .010 * math.cos(2 * w2 - 3.9))) @ about(X, rot("Z", 3.5 * math.sin(w2)))
            elif s in ("LeftUpLeg", "RightUpLeg"):
                ST, half = .62, SPEED * 2 * STEP * .62 / 2
                if p < ST: q = p / ST; y, lz, pit = -half + 2 * half * q, .0, 0
                else: q = (p - ST) / (1 - ST); y, lz, pit = half - 2 * half * float(smooth(0, 1, q)), .055 * math.sin(math.pi * q), 0
                heel = float(smooth(.42, .62, p) * (1 - smooth(.66, .90, p))); pit = 26 * heel - 8 * float(smooth(.82, .97, p)) * 1 + (-8 * (1 - float(smooth(0, .08, p))) if p < .08 else 0); lz += .055 * heel
                T = Vector((side * .115, RL[n].translation.y + .015 + y, ankz + lz)); H_ = M0.translation; L1 = (RL[PRE + s.replace("UpLeg", "Leg")].translation - RL[n].translation).length; L2 = (RL[PRE + s.replace("UpLeg", "Foot")].translation - RL[PRE + s.replace("UpLeg", "Leg")].translation).length
                v = T - H_; dd = v.length; reach = max(reach, dd / (L1 + L2)); dd = min(dd, (L1 + L2) * .998); v.normalize(); x = (L1 * L1 - L2 * L2 + dd * dd) / (2 * dd); po = Vector((side * .10, -1, 0)); po = (po - v * po.dot(v)).normalized(); knee = H_ + v * x + po * math.sqrt(max(L1 * L1 - x * x, 0)); goal = H_ + v * dd
                loc = off[PRE + s.replace("UpLeg", "Leg")].translation; cur = (M0 @ loc) - H_; X = about(M0, cur.rotation_difference(knee - H_).to_matrix().to_4x4()); prev[side] = (goal, pit)
            elif s in ("LeftLeg", "RightLeg"): goal, pit = prev[side]; cur = (M0 @ off[PRE + s.replace("Leg", "Foot")].translation) - M0.translation; X = about(M0, cur.rotation_difference(goal - M0.translation).to_matrix().to_4x4())
            elif s in ("LeftFoot", "RightFoot"): X = (rot("Z", side * 9) @ rot("X", prev[side][1]) @ RL[n].to_3x3().to_4x4()); X.translation = M0.translation
            else:
                X = M0 @ (Matrix() if "Toe" in s else B0[n])
                for ax, dg in D.get(s, ()): X = about(X, rot(ax, dg))
            M[n] = X
            if s in D or s == "Hips" or "Leg" in s or "Foot" in s or "Toe" in s:
                q = M0.inverted() @ X; Lc, Rq, _ = q.decompose()
                if (n, 0) in prev and prev[(n, 0)].dot(Rq) < 0: Rq.negate()
                prev[(n, 0)] = Rq; pb[n].rotation_quaternion = Rq; pb[n].keyframe_insert("rotation_quaternion", frame=f)
                if s == "Hips": pb[n].location = Lc; pb[n].keyframe_insert("location", frame=f)
        rig.location = (Q["x"], (SEC - t) * SPEED + Q["d"], .03); rig.keyframe_insert("location", frame=f)
        val = dict(Mo=V["Mo"][f] * .62, Tron=V["Tron"][f], Rong=V["Rong"][f] * .8, Mim=V["Mim"][f], Nham=max(blink[f], .06), May=.32 + .12 * math.sin(t * .9 + Q["ph"] * 9), Mi_len=max(gy, 0) * .7, Ngang=gx, Doc=gy)
        for nm, v in val.items():
            for k, w in B[nm]: k.value = v * w; k.keyframe_insert("value", frame=f)
    print("NOTE", c, "duoi chan toi da %.3f" % reach)
# ---------- máy quay ----------
WIN = 1200; cd = bpy.data.cameras.new("May_quay"); cd.sensor_width = 36; cd.lens = F_ / WIN * 36; cd.shift_x = (672 - VX) / WIN; cd.shift_y = -(418.5 - VY) / WIN; cd.clip_end = 500; cam = obj("May_quay", cd); sc.camera = cam
for f in range(1, NF + 1):
    t = (f - 1) / FPS; n = lambda a, b: .6 * math.sin(a * t + b) + .4 * math.sin(a * 1.73 * t + 2 * b + 1)
    cam.location = (.014 * n(2.1, .3), (SEC - t) * SPEED + .01 * n(1.6, 2), CZ + .009 * n(3.6, 1)); cam.rotation_euler = (math.pi / 2 + math.radians(.16 * n(1.9, 4)), math.radians(.14 * n(1.3, 5)), math.radians(.20 * n(1.5, 6))); cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
cycles(10); sc.view_settings.view_transform = "Standard"; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = 480, 270; sc.cycles.max_bounces = 5
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(R, "blend", "pho.blend")); print("NOTE xong")
