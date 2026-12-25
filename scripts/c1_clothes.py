"""Giai đoạn (c1): sơ mi (mô phỏng vải), quần tây, mask rách/bẩn/máu -> blend/c0_clothes.blend"""
import bpy, bmesh, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix

# ---------- CHỈNH Ở ĐÂY ----------
SHIRT, TROUSERS = "elvs_male_shirt_untucked_bd1", "mindfront_male_trousers_2"
LOOSE = 0.07        # vải rộng hơn người bao nhiêu (càng lớn càng nhiều nếp)
WAIST = 0.20        # nới eo cho áo suông
FRAMES = 34         # số khung mô phỏng
RES = 4096
# vết rách: (x, z, dài/2, rộng/2, góc độ so với phương đứng), bắn từ phía trước vào
TEARS = [(-.085, 1.215, .050, .010, 35), (.098, 1.115, .052, .012, -14), (.055, .885, .060, .008, 4),
         (-.355, 1.165, .034, .016, 60), (.265, 1.30, .042, .011, 48), (-.12, .90, .035, .007, -8)]
# ---------------------------------
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend"))
sc = bpy.context.scene; body = bpy.data.objects["Zombie_Body"]
bpy.data.objects.remove(bpy.data.objects["Temp_Shorts"])
co = body_coords(body)
add = lambda n: HumanService.add_mhclo_asset(asset("clothes", n, n + ".mhclo"), body, asset_type="Clothes", subdiv_levels=1, material_type="MAKESKIN")
shirt, trousers = add(SHIRT), add(TROUSERS)
shirt.name, trousers.name = "Shirt", "Trousers"
body.modifiers.remove(body.modifiers["Delete." + SHIRT])       # để da lộ qua chỗ rách


def obj(name, me):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


# tách cúc áo khỏi thân áo
bm = bmesh.new(); bm.from_mesh(shirt.data); bm.verts.ensure_lookup_table()
seen, parts = set(), []
for v in bm.verts:
    if v in seen:
        continue
    st, cur = [v], []; seen.add(v)
    while st:
        x = st.pop(); cur.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y not in seen:
                seen.add(y); st.append(y)
    parts.append(cur)
parts.sort(key=len, reverse=True)
btn = bm.copy(); btn.verts.ensure_lookup_table(); main = {v.index for v in parts[0]}
groups = [[v.index for v in p] for p in parts[1:]]
bmesh.ops.delete(btn, geom=[v for v in btn.verts if v.index in main], context="VERTS")
bmesh.ops.delete(bm, geom=[v for p in parts[1:] for v in p], context="VERTS")
# nới eo
for v in bm.verts:
    if abs(v.co.x) < .23 and v.co.z < 1.27:
        f = 1 + WAIST * float(smooth(1.27, 1.08, v.co.z)) * (1 - .35 * float(smooth(1.0, .86, v.co.z)))
        v.co.x *= f; v.co.y = -.02 + (v.co.y + .02) * (1 + (f - 1) * .8)
low = bpy.data.meshes.new("low"); bm.to_mesh(low)
ob = obj("ShirtSim", low); m = ob.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 2
deps = bpy.context.evaluated_depsgraph_get()
pre = bpy.data.meshes.new_from_object(ob.evaluated_get(deps)); ob.modifiers.clear(); ob.data = pre
P0 = coords(pre).copy(); print("NOTE sim verts", len(P0))

# vật va chạm: da + quần
ids = sorted(co); mp = {i: n for n, i in enumerate(ids)}
sk = bpy.data.meshes.new("skin"); sk.from_pydata([co[i] for i in ids], [], [[mp[i] for i in p.vertices] for p in body.data.polygons if all(i in mp for i in p.vertices)])
skin = obj("Collider", sk)
for o, th in ((skin, .003), (trousers, .003)):
    o.modifiers.new("Collision", "COLLISION"); o.collision.thickness_outer = th; o.collision.cloth_friction = 12
pin = ob.vertex_groups.new(name="pin")
for i, p in enumerate(P0):
    w = max(float(smooth(.105, .080, np.hypot(p[0], p[1] + .03))) if p[2] > 1.37 else 0, float(smooth(.455, .475, abs(p[0]))))
    if w > 0:
        pin.add([i], w, "REPLACE")
c = ob.modifiers.new("Cloth", "CLOTH"); s = c.settings
s.quality = 6; s.mass = .18; s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 4; s.bending_stiffness = .35
s.shrink_min = -LOOSE; s.air_damping = 2; s.vertex_group_mass = "pin"
c.collision_settings.distance_min = .003; c.collision_settings.collision_quality = 2; c.collision_settings.use_self_collision = False
c.point_cache.frame_start, c.point_cache.frame_end = 1, FRAMES
sc.frame_start, sc.frame_end = 1, FRAMES
for f in range(1, FRAMES + 1):
    sc.frame_set(f)
deps = bpy.context.evaluated_depsgraph_get(); post = bpy.data.meshes.new_from_object(ob.evaluated_get(deps)); post.name = "Shirt"
P = coords(post).copy(); print(f"NOTE sim {time.time()-t0:.0f}s max move {np.linalg.norm(P-P0,axis=1).max():.3f}")
sc.frame_set(1); sc.frame_start = 1; sc.frame_end = 250
for o in (ob, skin):
    bpy.data.objects.remove(o)
trousers.modifiers.remove(trousers.modifiers["Collision"])

# gắn lại cúc theo mặt vải gần nhất
faces = [tuple(p.vertices) for p in post.polygons]; tree = BVHTree.FromPolygons([Vector(p) for p in P0], faces)


def frame(Q, f):
    a, b, d = (Vector(Q[f[k]]) for k in (0, 1, 3)); x = (b - a).normalized(); n = x.cross(d - a).normalized(); y = n.cross(x)
    cen = sum((Vector(Q[i]) for i in f), Vector()) / len(f)
    return Matrix.Translation(cen) @ Matrix((x, y, n)).transposed().to_4x4()


shirt_src = shirt.data; bme = bpy.data.meshes.new("Buttons"); vs, fs = [], []
src = [v.co.copy() for v in shirt_src.vertices]
for g in groups:
    cen = sum((src[i] for i in g), Vector()) / len(g)
    if abs(cen.x) < .23 and cen.z < 1.27:      # cúc cũng dời theo phần eo đã nới
        f = 1 + WAIST * float(smooth(1.27, 1.08, cen.z)) * (1 - .35 * float(smooth(1.0, .86, cen.z)))
        off = Vector((cen.x * f, -.02 + (cen.y + .02) * (1 + (f - 1) * .8), cen.z)) - cen
    else:
        off = Vector()
    fi = tree.find_nearest(cen + off)[2]; M = frame(P, faces[fi]) @ frame(P0, faces[fi]).inverted()
    base = {i: len(vs) + n for n, i in enumerate(g)}; vs += [M @ (src[i] + off) for i in g]; gs = set(g)
    fs += [[base[i] for i in p.vertices] for p in shirt_src.polygons if p.vertices[0] in gs]
bme.from_pydata(vs, [], fs); buttons = obj("Shirt_Buttons", bme)
for p in bme.polygons:
    p.use_smooth = True
par = shirt.parent; shirt.modifiers.clear(); shirt.vertex_groups.clear(); shirt.data = post
for p in post.polygons:
    p.use_smooth = True
post.materials.clear()

# UV riêng cho mask
uvn = post.uv_layers.new(name="Mask").name; post.uv_layers.active = post.uv_layers["Mask"]
bpy.ops.object.select_all(action="DESELECT"); shirt.select_set(True); bpy.context.view_layer.objects.active = shirt
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
post.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())
idx, T = raster(post, P, "Mask", RES); print("NOTE shirt texels", len(idx), f"{time.time()-t0:.0f}s")

tree = BVHTree.FromPolygons([Vector(p) for p in P], faces)
n1, n2 = noise(T, 70, 3), noise(T, 420, 2)
hole = np.full(len(T), -1., np.float32)        # >0 = bên trong lỗ, đơn vị mét
bc = np.array(body["bite_center"], np.float32)
q = T - (bc + np.array([.004, -.004, .008])); hole = np.maximum(hole, .053 - np.linalg.norm(q * np.array([1, .9, .85]), axis=1) + (n1 - .5) * .045)
for x, z, L, W, ang in TEARS:
    h, n, _, _ = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
    if h is None:
        print("NOTE tear missed", x, z); continue
    a = math.radians(ang); d = Vector((math.sin(a), 0, math.cos(a))); d = (d - n * d.dot(n)).normalized(); e = n.cross(d)
    q = T - np.array(h); u, v, w = q @ np.array(d), q @ np.array(e), q @ np.array(n)
    f = W * (np.sqrt(np.clip(1 - (u / L) ** 2, 0, 1))) - np.abs(v) + (n1 - .5) * W * 1.1 + (n2 - .5) * .003
    f[(np.abs(u) > L) | (np.abs(w) > .035)] = -1
    hole = np.maximum(hole, f)
near = np.flatnonzero(hole > -.001); fib = np.maximum(noise(T[near], (1500, 1500, 45), 1), noise(T[near] + 5, (45, 45, 1500), 1))
alpha = np.ones(len(T), np.float32); hn = hole[near]
alpha[near] = np.where(hn <= 0, 1, (fib > .70 + .28 * np.clip(hn / .011, 0, 1)).astype(np.float32) * (hn < .011))
fray = smooth(-.010, 0, hole)
q = T - bc; q[:, 2] *= np.where(q[:, 2] < 0, .42, 1.2); d = np.linalg.norm(q, axis=1)
st = noise(T, (60, 60, 9), 3)          # máu thấm chảy theo chiều dọc
blood = smooth(.050, -.040, d - .088 - (n1 - .5) * .07 - (st - .5) * .16 - (n2 - .5) * .03)
fr = (np.abs(T[:, 0]) < .10) & (T[:, 1] < 0) & (T[:, 2] > 1.08); sp = np.flatnonzero(fr)     # giọt rơi từ miệng
spots = smooth(.80, .84, noise(T[sp], (210, 210, 150), 1) + .10 * smooth(1.10, 1.36, T[sp, 2]) - .9 * np.abs(T[sp, 0])); blood[sp] = np.maximum(blood[sp], spots * .85)
save_png(os.path.join(ROOT, "textures", "shirt_mask.png"), RES, idx, (alpha, blood, fray))

tp = bpy.data.meshes.new_from_object(trousers.evaluated_get(bpy.context.evaluated_depsgraph_get())); del tp
tm = trousers.data; tm.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", coords(tm).ravel())
for o in (shirt, buttons, trousers):
    o.parent = body
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "c0_clothes.blend")); print(f"NOTE total {time.time()-t0:.0f}s")
