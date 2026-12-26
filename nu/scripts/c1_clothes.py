"""Giai đoạn (c1): áo croptop (mô phỏng vải), quần jean, giày, mask bẩn/máu/sờn -> blend/c0_clothes.blend"""
import bpy, bmesh, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *

# ---------- CHỈNH Ở ĐÂY ----------
TOP, JEANS, SHOES = "female_sportsuit01", "female_casualsuit01", "shoes05"
LOOSE = 0.045       # vải rộng hơn người bao nhiêu
LONGER = 0.045      # kéo dài gấu áo, mét
FLARE = 0.10        # gấu áo xòe ra cho suông
FRAMES = 30
SOCK_TOP = 0.118    # cắt cổ tất ở độ cao này, phần trên nằm trong ống quần
CHECK = 0.050       # một chu kỳ ô caro, mét
RES = 4096
# ---------------------------------
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend"))
sc = bpy.context.scene; body = bpy.data.objects["Zombie_Body"]
bpy.data.objects.remove(bpy.data.objects["Temp_Shorts"])
co = body_coords(body)
add = lambda n: HumanService.add_mhclo_asset(asset("clothes", n, n + ".mhclo"), body, asset_type="Clothes", subdiv_levels=1, material_type="MAKESKIN")
shirt, trousers, shoes = add(TOP), add(JEANS), add(SHOES)
shirt.name, trousers.name = "Shirt", "Trousers"
body.modifiers.remove(body.modifiers["Delete." + TOP])         # áo ngắn và rộng: da phía trong phải còn nguyên
only_top = 1.0 * max(c.z for c in co.values()) * .60


JEANS_TOP = None


def obj(name, me):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


def islands(bm):
    seen, parts = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, cur = [v], []; seen.add(v)
        while st:
            x = st.pop(); cur.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        parts.append(cur)
    return parts


# bộ jeans CC0 gồm áo thun + quần: chỉ giữ phần quần, và chỉ ẩn phần da nằm trong ống quần
bm = bmesh.new(); bm.from_mesh(trousers.data); ps = islands(bm); low_ = min(ps, key=lambda p: min(v.co.z for v in p))
bmesh.ops.delete(bm, geom=[v for p in ps if p is not low_ for v in p], context="VERTS"); JEANS_TOP = max(v.co.z for v in bm.verts); bm.to_mesh(trousers.data); bm.free()
# chia mịn lưới quần rồi đẩy mọi điểm ra ngoài da ít nhất CLEAR mét, để da không bao giờ lòi qua vải
from mathutils.bvhtree import BVHTree
CLEAR = .0045
trousers.vertex_groups.clear(); tq = obj("tq", trousers.data); m = tq.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 2
fine = bpy.data.meshes.new_from_object(tq.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tq); trousers.data = fine; fine.shade_smooth()
bi = sorted(co); bm_ = {i: n for n, i in enumerate(bi)}; stree = BVHTree.FromPolygons([co[i] for i in bi], [[bm_[i] for i in p.vertices] for p in body.data.polygons if all(i in bm_ for i in p.vertices)])
for it in range(3):
    fixed = 0
    for v in fine.vertices:
        loc, nn, _, _ = stree.find_nearest(v.co); d = (v.co - loc).dot(nn)
        if d < CLEAR: v.co = v.co + nn * (CLEAR - d); fixed += 1
    print("NOTE jeans pushed", fixed, "/", len(fine.vertices))
# mép cạp theo từng hướng quanh eo (cạp trước thấp hơn cạp sau): chỉ ẩn da nằm hẳn dưới mép cạp
jv = coords(trousers.data).copy(); wy = jv[jv[:, 2] > JEANS_TOP - .06][:, 1].mean(); ang = lambda q: np.arctan2(q[:, 0], q[:, 1] - wy)
e_ = np.zeros(len(trousers.data.edges) * 2, np.int32); trousers.data.edges.foreach_get("vertices", e_)
use = np.zeros(len(trousers.data.edges), np.int32); em = {tuple(sorted(e.vertices)): e.index for e in trousers.data.edges}
for p in trousers.data.polygons:
    for k in p.edge_keys: use[em[tuple(sorted(k))]] += 1
rim = np.unique(e_.reshape(-1, 2)[use == 1]); rim = rim[jv[rim, 2] > JEANS_TOP * .8]; o_ = np.argsort(ang(jv[rim])); ra, rz = ang(jv[rim])[o_], jv[rim, 2][o_]
edge_z = lambda q: np.interp(ang(q), ra, rz, period=2 * np.pi)
if trousers.data.shape_keys: raise SystemExit("jeans co shape key")
BI = np.array(sorted(co)); BQ = np.array([co[i][:] for i in BI]); dg = body.vertex_groups["Delete." + JEANS]
dg.remove([int(i) for i in BI[BQ[:, 2] > edge_z(BQ) - .050]]); print("NOTE jeans", len(jv), "rim", len(rim), "z", rz.min(), rz.max())

# bộ asset gồm áo + quần bó: chỉ giữ phần áo
bm = bmesh.new(); bm.from_mesh(shirt.data)
bmesh.ops.delete(bm, geom=[v for p in islands(bm) if max(v.co.z for v in p) < only_top + .15 and min(v.co.z for v in p) < only_top for v in p], context="VERTS")
hem = min(v.co.z for v in bm.verts); hc = np.mean([v.co[:] for v in bm.verts if v.co.z < hem + .02], 0)
for v in bm.verts:
    f = float(smooth(hem + .10, hem, v.co.z)) if abs(v.co.x) < .17 else 0
    v.co.z -= LONGER * f; v.co.x *= 1 + FLARE * f; v.co.y = hc[1] + (v.co.y - hc[1]) * (1 + FLARE * f)
edge = [v for v in bm.verts if v.is_boundary]; print("NOTE top verts", len(bm.verts), "boundary", len(edge), "hem", hem)
low = bpy.data.meshes.new("low"); bm.to_mesh(low); bm.free()
ob = obj("ShirtSim", low); m = ob.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 2
pre = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = pre
P0 = coords(pre).copy(); print("NOTE sim verts", len(P0))
ids = sorted(co); mp = {i: n for n, i in enumerate(ids)}
sk = bpy.data.meshes.new("skin"); sk.from_pydata([co[i] for i in ids], [], [[mp[i] for i in p.vertices] for p in body.data.polygons if all(i in mp for i in p.vertices)])
skin = obj("Collider", sk)
for o in (skin, trousers):
    o.modifiers.new("Collision", "COLLISION"); o.collision.thickness_outer = .003; o.collision.cloth_friction = 15
# ghim quanh cổ áo và đường vai
ztop = P0[:, 2].max(); pin = ob.vertex_groups.new(name="pin"); npin = 0
for i, p in enumerate(P0):
    w = float(smooth(ztop - .075, ztop - .025, p[2])) * float(smooth(.150, .105, abs(p[0])))
    if w > 0: pin.add([i], w, "REPLACE"); npin += 1
c = ob.modifiers.new("Cloth", "CLOTH"); s = c.settings
s.quality = 7; s.mass = .2; s.tension_stiffness = s.compression_stiffness = 15; s.shear_stiffness = 5; s.bending_stiffness = .6
s.shrink_min = -LOOSE; s.air_damping = 2; s.vertex_group_mass = "pin"
c.collision_settings.distance_min = .003; c.collision_settings.collision_quality = 3; c.collision_settings.use_self_collision = False
c.point_cache.frame_start, c.point_cache.frame_end = 1, FRAMES; sc.frame_start, sc.frame_end = 1, FRAMES
for f in range(1, FRAMES + 1): sc.frame_set(f)
post = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); post.name = "Shirt"
P = coords(post).copy(); print(f"NOTE sim {time.time()-t0:.0f}s pins {npin} max move {np.linalg.norm(P-P0,axis=1).max():.3f} z", P[:, 2].min(), P[:, 2].max())
sc.frame_set(1); sc.frame_start = 1; sc.frame_end = 250
for o in (ob, skin): bpy.data.objects.remove(o)
trousers.modifiers.remove(trousers.modifiers["Collision"])
shirt.modifiers.clear(); shirt.vertex_groups.clear(); shirt.data = post; post.materials.clear(); post.shade_smooth()

# ---------- tọa độ caro: quấn quanh thân và quanh tay áo, tính trên áo chưa nhăn nên ô đi theo nếp vải ----------
ax = np.abs(P0[:, 0]); sleeve = ax > .165; u = np.zeros(len(P0)); v_ = P0[:, 2].copy(); tor = np.flatnonzero(~sleeve)
cy = (P0[tor, 1].min() + P0[tor, 1].max()) / 2
zb_ = np.linspace(P0[tor, 2].min(), P0[tor, 2].max(), 24); w_ = zb_[1] - zb_[0]
pick = [tor[np.abs(P0[tor, 2] - z) < w_] for z in zb_]                  # tiết diện áo theo độ cao
A_ = np.array([np.abs(P0[q, 0]).max() for q in pick]); Y0 = np.array([P0[q, 1].min() for q in pick]); Y1 = np.array([P0[q, 1].max() for q in pick])
z = P0[tor, 2]; a_, y0_, y1_ = (np.interp(z, zb_, k) for k in (A_, Y0, Y1)); b_ = np.maximum((y1_ - y0_) / 2, .02); dy = P0[tor, 1] - (y0_ + y1_) / 2
psi = np.arctan2(np.abs(P0[tor, 0]) / a_, np.abs(dy) / b_); arc = np.zeros(len(tor))
for k in range(24):                                                      # độ dài cung tính từ giữa ngực / giữa lưng, gặp nhau ở đường may hông
    q = psi * (k + .5) / 24; arc += np.hypot(a_ * np.cos(q), b_ * np.sin(q)) * psi / 24
u[tor] = np.sign(P0[tor, 0]) * arc
for sgn in (1, -1):
    q = sleeve & (P0[:, 0] * sgn > 0); A = P0[q]; far = A[np.abs(A[:, 0]) > np.quantile(np.abs(A[:, 0]), .8)].mean(0); nr = A[np.abs(A[:, 0]) < np.quantile(np.abs(A[:, 0]), .2)].mean(0)
    d = (far - nr) / np.linalg.norm(far - nr); e1 = np.array([0, 1., 0]); e1 -= d * (e1 @ d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); r = A - nr
    u[q] = np.arctan2(r @ e2, r @ e1) * .060; v_[q] = r @ d
post.attributes.new("plaid", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (np.stack([u, v_, v_ * 0], 1) / CHECK).astype(np.float32).ravel())

post.uv_layers.new(name="Mask"); post.uv_layers.active = post.uv_layers["Mask"]
bpy.ops.object.select_all(action="DESELECT"); shirt.select_set(True); bpy.context.view_layer.objects.active = shirt
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
post.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())
idx, T = raster(post, P, "Mask", RES); print("NOTE shirt texels", len(idx), f"{time.time()-t0:.0f}s")
n1, n2 = noise(T, 70, 3), noise(T, 420, 2); zb = P[:, 2].min()
# gấu áo sờn tua, không rách ở thân trên
hole = np.where(np.abs(T[:, 0]) < .17, .006 + (n1 - .5) * .030 - (T[:, 2] - zb), -1).astype(np.float32)
near = np.flatnonzero(hole > -.001); fib = noise(T[near], (1500, 1500, 45), 1); alpha = np.ones(len(T), np.float32); hn = hole[near]
alpha[near] = np.where(hn <= 0, 1, (fib > .52 + .35 * np.clip(hn / .012, 0, 1)).astype(np.float32))
fray = smooth(-.012, 0, hole)
fr = np.flatnonzero((np.abs(T[:, 0]) < .12) & (T[:, 1] < cy)); blood = np.zeros(len(T), np.float32)     # máu nhỏ giọt từ miệng
zt = P[:, 2].max(); blood[fr] = smooth(.78, .84, noise(T[fr], (190, 190, 120), 1) + .10 * smooth(zt - .25, zt - .05, T[fr, 2]) - .8 * np.abs(T[fr, 0]))
sd = np.flatnonzero(T[:, 0] > .02); blood[sd] = np.maximum(blood[sd], smooth(.60, .72, noise(T[sd], (24, 24, 12), 4) + .20 * smooth(zb + .12, zb, T[sd, 2])))   # vệt máu quệt từ tay trái
save_png(os.path.join(ROOT, "textures", "shirt_mask.png"), RES, idx, (alpha, blood, fray))

# ---------- quần, giày ----------
tm = trousers.data; tm.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", coords(tm).ravel())
for sgn, n in ((1, "Shoe_L"), (-1, "Shoe_R")):
    o = shoes.copy(); o.data = shoes.data.copy(); o.name = n; sc.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x * sgn < 0 or v.co.z > SOCK_TOP], context="VERTS"); bm.to_mesh(o.data); bm.free()
    big = coords(o.data); o.data.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", big.ravel()); lab = np.zeros(len(big), np.float32)
    bm = bmesh.new(); bm.from_mesh(o.data); parts = islands(bm); sock = min(parts, key=lambda p: -max(v.co.z for v in p))
    lab[[v.index for v in sock]] = 1; bm.free()
    o.data.attributes.new("sock", "FLOAT", "POINT").data.foreach_set("value", lab); o.parent = body
    # dây giày: các sợi bắt chéo nằm sát mu giày
    from mathutils.bvhtree import BVHTree
    keep = [p.vertices[:] for p in o.data.polygons if lab[p.vertices[0]] < .5]; tree = BVHTree.FromPolygons([Vector(p) for p in big], keep); up = big[lab < .5]; y0, y1 = up[:, 1].min(), up[:, 1].max()
    def cx(y): q = up[(np.abs(up[:, 1] - y) < .012) & (up[:, 2] > .025)]; return (q[:, 0].min() + q[:, 0].max()) / 2
    cu = bpy.data.curves.new("Lace", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0021; cu.bevel_resolution = 2
    ys = [y0 + (y1 - y0) * f for f in (.30, .355, .41, .465, .52)]
    for k, y in enumerate(ys):
        for a_, b_ in (((-1, 0), (1, 0)),) + ((((-1, 0), (1, 1)), ((1, 0), (-1, 1))) if k + 1 < len(ys) else ()):
            pts = []
            for t_ in np.linspace(0, 1, 9):
                yy = y + (a_[1] + (b_[1] - a_[1]) * t_) * (ys[1] - ys[0]); xx = cx(yy) + (a_[0] + (b_[0] - a_[0]) * t_) * .019
                h, _, _, _ = tree.ray_cast(Vector((xx, yy, .3)), Vector((0, 0, -1)))
                if h: pts.append(h + Vector((0, 0, .0012 + .0016 * math.sin(math.pi * t_))))
            if len(pts) > 2:
                sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
                for q_, p_ in zip(sp.points, pts): q_.co = (*p_, 1)
    tmp = bpy.data.objects.new("tmp", cu); sc.collection.objects.link(tmp); lme = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp)
    lme.materials.clear(); lme.shade_smooth(); lo = obj("Lace" + n[-2:], lme); lo.parent = body
    lme.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", coords(lme).ravel()); print("NOTE lace", len(lme.vertices))
bpy.data.objects.remove(shoes)
for o in (shirt, trousers): o.parent = body
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "c0_clothes.blend")); print(f"NOTE total {time.time()-t0:.0f}s")
