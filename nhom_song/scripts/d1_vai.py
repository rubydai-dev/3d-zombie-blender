"""(d1) Cắt áo/quần, làm khối ủng, mô phỏng vải khi cơ thể đi từ tư thế nghỉ vào dáng -> blend/<id>_d1.blend (lưới đang ở DÁNG)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from da import *
cid = args()[0]; t0 = time.time()
# ---------- CHỈNH Ở ĐÂY ----------  ease = độ rộng áo; hem = độ cao gấu áo (tỉ lệ chiều cao); drop = cổ trước khoét sâu; gap = nửa khe hở trước ngực
V = dict(to_con=dict(ease=.017, hem=.485, drop=.075, gap=0, loose=.07, rib=0, leg=(.004, .009, .013, .014), boot=.225, neck=.092, cut=.180),
         dan_anh=dict(ease=.014, hem=.490, drop=.050, gap=.050, loose=.07, rib=0, leg=(.004, .009, .012, .014), boot=.215, neck=.084, cut=.170),
         deo_kinh=dict(ease=.024, hem=.488, drop=.035, gap=0, loose=.07, rib=.055, leg=(.004, .013, .019, .020), boot=.120, neck=.084, cut=.085))[cid]
F1, F2 = 26, 40         # khung hình vào dáng xong / kết thúc
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, cid + "_c.blend")); O = bpy.data.objects; sc = bpy.context.scene; body, rig = O["Body"], O["Rig"]; SK = Skin(body, rig); H = SK.P[:, 2].max(); print("NOTE H", H)
def take(name, mask_fn):
    me = O[name].data.copy(); mask_ = mask_fn(coords(me), islands(me)); keep(me, mask_); me.materials.clear(); return me
def by_low(P, lab, leg): lo = {l: P[lab == l][:, 2].min() for l in np.unique(lab)}; return np.array([(lo[l] < .5) == leg for l in lab])
top, pants = take("src_top", lambda P, l: by_low(P, l, False)), take("src_top", lambda P, l: by_low(P, l, True))

def cut(me, F, tag=None, near=None):
    """Cắt lưới trơn theo đường F = 0 (bỏ phần F > 0)."""
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); fl = bm.verts.layers.float.new("F"); nl = bm.verts.layers.float.get(tag) or bm.verts.layers.float.new(tag) if tag else None; n_ = len(F)
    for v in bm.verts: v[fl] = F[v.index] if abs(F[v.index]) > 2e-4 else -2e-4
    for e in [e for e in bm.edges if e.verts[0][fl] * e.verts[1][fl] < 0 and min(e.verts[0][fl], e.verts[1][fl]) > -.9]:
        v0, v1 = e.verts; f0, f1 = v0[fl], v1[fl]; hot = near is not None and max(near[v0.index] if 0 <= v0.index < n_ else -1, near[v1.index] if 0 <= v1.index < n_ else -1) > -.02; _, nv = bmesh.utils.edge_split(e, v0, f0 / (f0 - f1)); nv[fl] = 0
        if tag: nv[nl] = float(hot)
    for f in bm.faces[:]:
        z_ = [v for v in f.verts if v[fl] == 0]
        if len(z_) == 2 and any(v[fl] > 0 for v in f.verts) and any(v[fl] < 0 for v in f.verts): bmesh.utils.face_split(f, z_[0], z_[1])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[fl] > 0], context="VERTS"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.verts.layers.float.remove(bm.verts.layers.float["F"]); bm.to_mesh(me); bm.free()
ARM = {s: (rig.data.bones[f"mixamorig:{n}Hand"].head_local.copy(), (rig.data.bones[f"mixamorig:{n}Hand"].head_local - rig.data.bones[f"mixamorig:{n}ForeArm"].head_local).normalized()) for s, n in ((1, "Left"), (-1, "Right"))}
def past(P):
    """Khoảng cách tới cổ tay dọc cẳng tay (dương = quá cổ tay)."""
    r = np.full(len(P), -9., np.float32)
    for s, (w_, d_) in ARM.items(): m_ = P[:, 0] * s > .2; r[m_] = (P[m_] - np.array(w_)) @ np.array(d_)
    return r
CUFF = .020

# ---------- áo thun trong ----------
tee = subdiv(top, 1); P = coords(tee); P += normals(tee) * (-.002 + .013 * smooth(.64 * H, .57 * H, P[:, 2]))[:, None]; w = SK.trim(relax(tee, SK.weights(P), 3)); setco(tee, SK.pose(P, w)); sl = w[:, [i for b, i in SK.bi.items() if "Arm" in b or "Hand" in b]].sum(1)
to = obj("Tee", tee); SK.groups(to, w); attr(tee, "rest_co", P, "FLOAT_VECTOR"); mask_ = sl < .5; b2 = bmesh.new(); b2.from_mesh(tee); b2.verts.ensure_lookup_table(); bmesh.ops.delete(b2, geom=[v for v in b2.verts if not mask_[v.index]], context="VERTS"); b2.to_mesh(tee); b2.free()

# ---------- áo khoác: rộng, dài, khoét cổ, mở ngực ----------
top = subdiv(top, 2); P = coords(top); N = normals(top); arm = np.abs(P[:, 0]) > .19 * H / 1.72 + .02; z0 = P[~arm][:, 2].min(); zw = .60 * H; q = ~arm & (P[:, 2] < zw)
bodyx = np.abs(P[:, 0]) < .30
pa = past(P); P += N * (.005 + (V["ease"] * (.55 + .45 * smooth(.86 * H, .78 * H, P[:, 2])) - .005) * smooth(-.03, -.10, pa))[:, None]
P[q, 2] = zw - (zw - P[q, 2]) * (zw - V["hem"] * H) / (zw - z0); setco(top, P); attr(top, "arm", arm)
nk = P[(np.abs(P[:, 0]) < .1) & (P[:, 2] > .80 * H)]; bk = nk[nk[:, 1] > 0]; bk = bk[bk[:, 2].argmax()]; ft = nk[(nk[:, 1] < -.02) & (np.abs(nk[:, 0]) < .012)]; ft = ft[ft[:, 2].argmax()]; print("NOTE neck", bk, ft)
a, b = Vector((0, bk[1], bk[2] - .006)), Vector((0, ft[1], ft[2] - V["drop"])); d = (b - a).normalized(); pn = Vector((0, -d.z, d.y)); pn = pn if pn.z > 0 else -pn
mid = (a + b) / 2; rs = (b - a).length / 2; NP = P - np.array(mid); u_ = NP @ np.array(d) / rs; h_ = NP @ np.array(pn); rx = V["neck"] * (1 - .38 * smooth(-.1, 1, u_) * (V["drop"] > .04))
F = np.where((np.abs(h_) < .09) & (P[:, 2] > .78 * H), 1 - np.sqrt((P[:, 0] / rx) ** 2 + u_ ** 2), -1.)                        # >0 = cắt bỏ
F = np.where(u_ < .2, np.minimum(F, (h_ + .010) * 12), F); isn = F.copy(); F = np.maximum(F * V["neck"], np.where((P[:, 1] < -.02) & (np.abs(P[:, 0]) < .2), V["gap"] - np.abs(P[:, 0]), -1.)) if V["gap"] else F * V["neck"]
cut(top, np.maximum(F, np.where(P[:, 2] < .78 * H, past(P) - CUFF, -1.)), "neck", isn)
P = coords(top)

# ---------- ủng: gộp giày + ống, đang ở dáng ----------
sh = O["src_shoe"].data.copy(); lab = islands(sh); P_ = coords(sh); hi = {l: P_[lab == l][:, 2].max() for l in np.unique(lab)}; sock = np.array([hi[l] > .15 for l in lab]); print("NOTE shoe islands", {int(l): (round(float(v), 3), int((lab == l).sum())) for l, v in hi.items()}, "z", P_[:, 2].min())
P_ = P_ + normals(sh) * np.where(sock, .0180 if V["boot"] > .15 else .012, .0060)[:, None]; w = SK.trim(SK.weights(P_)); setco(sh, SK.pose(P_, w)); keep(sh, coords(sh)[:, 2] < V["boot"] + .02)
bm = bmesh.new(); bm.from_mesh(sh); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(sh); bm.free(); sh.materials.clear()
bo = obj("Boots", sh); m = bo.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .0042; m.use_smooth_shade = True; m = bo.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 9
bo.data = bpy.data.meshes.new_from_object(bo.evaluated_get(bpy.context.evaluated_depsgraph_get())); bo.modifiers.clear(); print("NOTE boots", len(bo.data.vertices), coords(bo.data).min(0), coords(bo.data).max(0))

# ---------- quần: rộng dần xuống dưới ----------
pants = subdiv(pants, 2); cut(pants, V["cut"] - coords(pants)[:, 2]); Q = coords(pants); hl = np.array([.60, .42, .22, .05]) * H; ez = np.interp(Q[:, 2], hl[::-1], V["leg"][::-1]); Nq = normals(pants)
for _ in range(2): Nq = relax(pants, Nq, 4)
Nq /= np.linalg.norm(Nq, axis=1)[:, None] + 1e-9; Q = Q + Nq * ez[:, None]
inner = smooth(.03, .0, np.abs(Q[:, 0])) * (Q[:, 2] < .5 * H); setco(pants, Q)

# ---------- mô phỏng ----------
def key(f, rest):
    st = {p.name: p.matrix_basis.copy() for p in rig.pose.bones}
    for p in rig.pose.bones:
        if rest: p.matrix_basis = Matrix()
        p.keyframe_insert("rotation_quaternion", frame=f); p.keyframe_insert("location", frame=f)
    for p in rig.pose.bones: p.matrix_basis = st[p.name]
key(1, True); key(F1, False); sc.frame_start, sc.frame_end = 1, F2
cm = bpy.data.meshes.new("col"); cm.from_pydata(SK.P.tolist(), [], SK.F); col = obj("Col", cm, rig); SK.groups(col, SK.trim(SK.W)); col.modifiers.new("a", "ARMATURE").object = rig
def collide(o, t=.003): o.modifiers.new("Collision", "COLLISION"); o.collision.thickness_outer = t; o.collision.cloth_friction = 12
collide(col); collide(bo)
def sim(name, me, P, W, pin, loose, bend, tight):
    o = obj(name, me, rig); SK.groups(o, W); attr(me, "rest_co", P, "FLOAT_VECTOR"); g = o.vertex_groups.new(name="pin")
    k_ = o.vertex_groups.new(name="giu_khit"); [k_.add([int(i)], float(tight[i]), "REPLACE") for i in np.flatnonzero(tight > .01)]      # chỗ này vải không dôi ra
    for i in np.flatnonzero(pin > .01): g.add([int(i)], float(pin[i]), "REPLACE")
    o.modifiers.new("Armature", "ARMATURE").object = rig; c = o.modifiers.new("Cloth", "CLOTH"); s = c.settings
    s.quality = 6; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = bend; s.shrink_min = -loose; s.shrink_max = .0; s.vertex_group_shrink = "giu_khit"; s.air_damping = 2; s.vertex_group_mass = "pin"; s.pin_stiffness = 1
    s.tension_damping = s.compression_damping = 8; s.bending_damping = .6
    k = c.collision_settings; k.distance_min = .003; k.collision_quality = 2; k.use_self_collision = False; c.point_cache.frame_start, c.point_cache.frame_end = 1, F2
    for f in range(1, F2 + 1): sc.frame_set(f)
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); X = np.array([(o.matrix_world @ v.co)[:] for v in r.vertices], np.float32); L = SK.pose(P, W); free = 1 - np.clip(pin * 1.5, 0, 1)[:, None]; X = X * (1 - free) + free * relax(r, X, 1)
    print(f"NOTE {name} {len(P)} verts {time.time()-t0:.0f}s lech max {np.linalg.norm(X-L,axis=1).max():.3f} tb {np.linalg.norm(X-L,axis=1).mean():.3f}"); o.modifiers.clear(); sc.frame_set(1); o.parent = None; o.matrix_world = Matrix(); setco(me, X); me.shade_smooth(); return o
Wq = SK.trim(relax(pants, SK.weights(Q), 5)); zq = Q[:, 2]; po = sim("Pants", pants, Q, Wq, np.maximum(smooth(.555 * H, .575 * H, zq), .85 * smooth(zq.min() + .02, zq.min(), zq)), .06, .8, np.maximum(smooth(zq.min() + .05, zq.min() + .015, zq), smooth(.52 * H, .56 * H, zq)))
collide(po); collide(to, .004); Wt = SK.trim(relax(top, SK.weights(P), 10)); fa = np.maximum(Wt[:, SK.bi["mixamorig:LeftHand"]], Wt[:, SK.bi["mixamorig:RightHand"]])
arm = np.abs(P[:, 0]) > .27; far = np.abs(P[:, 0]).max(); pa = past(P); cuff = smooth(-.05, -.025, pa); neck = np.array([a.value for a in top.attributes["neck"].data])
pin = np.maximum(cuff, smooth(.125, .085, np.abs(P[:, 0])) * smooth(ft[2] - V["drop"] - .01, ft[2] - V["drop"] + .03, P[:, 2])); pin = np.maximum(pin, neck > .5)
if V["gap"]: pin = np.maximum(pin, .10 * ((P[:, 1] < -.02) & (np.abs(P[:, 0]) < V["gap"] + .03)))
zh = P[~arm][:, 2].min(); attr(top, "hemd", np.where(arm, 9, P[:, 2] - zh)); attr(top, "cuffd", np.where(arm, CUFF - pa, 9))
if not V["gap"]: pin = np.maximum(pin, .15 * smooth(.03, .012, np.abs(P[:, 0])) * (P[:, 1] < -.02))        # nẹp cúc / khóa kéo cứng hơn
if V["rib"]: pin = np.maximum(pin, .35 * smooth(zh + V["rib"], zh + V["rib"] * .5, P[:, 2]) * ~arm)
sim("Top", top, P, Wt, pin, V["loose"], 1.2, np.maximum(np.maximum(smooth(-.09, -.045, pa), neck), smooth(zh + max(V["rib"], .02) + .02, zh + max(V["rib"], .02), P[:, 2]) * ~arm))
for n in ("Col", "src_top", "src_shoe"): O.remove(O[n])
for o in (po, bo, to): o.modifiers.clear()
sc.frame_set(F1); rig.animation_data_clear(); sc.frame_end = 250; bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, cid + "_d1.blend")); print(f"NOTE total {time.time()-t0:.0f}s")
if "duyet" in args():
    cycles(12); world((.6, .6, .62), .5); area("K", (-1.8, -3, 2.6), (0, 0, 1), 1, 130)
    for i, (n, c) in enumerate((("Top", (.2, .25, .12)), ("Pants", (.06, .06, .07)), ("Tee", (.3, .3, .3)), ("Boots", (.1, .06, .04)))):
        m = Mat(n, None); O[n].data.materials.append(m.out(c, .8))
    for i, l in enumerate(((0, -6.5, 1), (3, -5.6, 1.2), (0, 6.5, 1))): shoot(camera("a", l, (.0, 0, .90), 118), os.path.join(RENDERS, f"d1_{cid}_{i}.png"), 460, 640)
