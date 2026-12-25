"""Giai đoạn (c2): dép tổ ong dựng theo đúng bàn chân -> blend/part_sandals.blend"""
import bpy, bmesh, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from mathutils.bvhtree import BVHTree

# ---------- CHỈNH Ở ĐÂY ----------
SOLE = 0.024            # độ dày đế, mét
PITCH, HOLE = 0.0100, 0.0066   # bước ô tổ ong và cỡ lỗ
UPPER = (0.40, 0.80)    # quai che từ đâu đến đâu dọc bàn chân (0 = gót, 1 = mũi)
THICK = 0.0038
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend"))
body = bpy.data.objects["Zombie_Body"]; co = body_coords(body)
Z0 = min(c.z for c in co.values()); ft = {i: c for i, c in co.items() if c.x > 0 and c.z < Z0 + .16}
mp = {i: n for n, i in enumerate(ft)}
tree = BVHTree.FromPolygons(list(ft.values()), [[mp[i] for i in p.vertices] for p in body.data.polygons if all(i in mp for i in p.vertices)])
A = np.array([c[:] for c in ft.values() if c.z < Z0 + .045], np.float64); xy = A[:, :2]; cen = xy.mean(0)
_, _, vt = np.linalg.svd(xy - cen); ax = vt[0] * (-1 if vt[0][1] > 0 else 1); sd = np.array([-ax[1], ax[0]]); sd *= np.sign(sd[0])
u, v = (xy - cen) @ ax, (xy - cen) @ sd; u0, u1 = u.min() - .010, u.max() + .010; LEN = u1 - u0
print("NOTE foot length", LEN, "axis", ax)
W = lambda a, b, z: Vector((*(cen + ax * a + sd * b), z))
# đường viền đế
st = np.linspace(u0, u1, 61); lo, hi = [], []
for s in st:
    m = np.abs(u - s) < .016
    lo.append(v[m].min() if m.any() else np.nan); hi.append(v[m].max() if m.any() else np.nan)
lo, hi = (np.interp(st, st[~np.isnan(a)], np.array(a)[~np.isnan(a)]) for a in (np.array(lo), np.array(hi)))
k = np.ones(13) / 13; sm = lambda a: np.convolve(np.pad(a, 6, "edge"), k, "valid")
lo, hi = sm(sm(lo)) - .007, sm(sm(hi)) + .007
t = (st - u0) / LEN; rnd = np.sqrt(np.clip(1 - np.clip((t - .84) / .16, 0, 1) ** 2.4, 0, 1)) * np.sqrt(np.clip(1 - np.clip((.13 - t) / .13, 0, 1) ** 2.4, 0, 1))
mid, half = (lo + hi) / 2, (hi - lo) / 2 * np.maximum(rnd, .04)
bm = bmesh.new()
loop = [(st[i], mid[i] + half[i]) for i in range(61)] + [(st[i], mid[i] - half[i]) for i in range(60, -1, -1)]
prof = [(-.0025, 0), (0, .003), (0, .0075), (-.0016, .0088), (-.0016, .0100), (0, .0113), (0, .0165), (-.0016, .0178), (-.0016, .019), (0, .0203), (0, SOLE - .002), (-.003, SOLE)]
rings = []
for off, z in prof:
    rings.append([bm.verts.new(W(a, mid[min(i, 121 - i)] + (b - mid[min(i, 121 - i)]) * (1 + off / max(half[min(i, 121 - i)], .012)), Z0 - SOLE + z + (.006 * float(smooth(.30, .0, (a - u0) / LEN)) if z < .001 and False else 0))) for i, (a, b) in enumerate(loop)])
n = len(loop)
for a, b in zip(rings, rings[1:]):
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
for r in (rings[0], rings[-1]):
    for i in range(60):
        f = (r[i], r[i + 1], r[120 - i], r[121 - i])
        if len(set(f)) == 4:
            bm.faces.new(f)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
sole = bpy.data.meshes.new("Sandal_Sole"); bm.to_mesh(sole); bm.free()

# quai: lưới mịn quấn quanh mu bàn chân rồi khoét lỗ lục giác
NU, NV = 230, 330; us = u0 + LEN * np.linspace(*UPPER, NU); R = np.zeros((NU, 61)); th = np.linspace(0, math.pi, 61)
ce = np.interp(us, st, mid); hf = np.interp(us, st, half)
for i, a in enumerate(us[::5]):
    i *= 5; o = W(a, ce[i], Z0 + .004)
    for j, h in enumerate(th):
        d = Vector((*(sd * math.cos(h)), math.sin(h))); far = o + d * .16
        hit = tree.ray_cast(far, -d, .16)[0]; R[i, j] = (hit - o).length if hit else 0
R[:, :] = np.array([np.interp(np.arange(NU), np.arange(0, NU, 5), R[::5, j]) for j in range(61)]).T
k2 = np.ones(41) / 41
for _ in range(2):                              # phủ mượt qua các khe ngón
    R = np.maximum(R, np.apply_along_axis(lambda a: np.convolve(np.pad(a, 20, "edge"), k2, "valid"), 0, R))
    R = np.maximum(R, np.apply_along_axis(lambda a: np.convolve(np.pad(a, 3, "edge"), np.ones(7) / 7, "valid"), 1, R))
R += .0030; tt = np.linspace(0, math.pi, NV)
edge = hf[:, None] - .002; w = np.clip(np.sin(tt) / .30, 0, 1)[None, :]; w = w * w * (3 - 2 * w)
RR = np.array([np.interp(tt, th, r) for r in R]); RR = np.maximum(RR, .0) * w + np.maximum(edge, RR * .0) * (1 - w)
X = RR * np.cos(tt); Zz = RR * np.sin(tt) + .004 - .006 * (1 - w)
G = np.zeros((NU, NV, 3)); G[..., :2] = cen + us[:, None, None] * ax + (ce[:, None] + X)[..., None] * sd; G[..., 2] = Z0 + Zz
# khoảng cách thật trên bề mặt để ô tổ ong đều
du = np.vstack([np.zeros((1, NV)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]); dv = np.hstack([np.zeros((NU, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)])
vm = dv[:, -1:]; v_c = dv - vm / 2
cu = lambda a: (a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:]) / 4
dum = np.repeat(du.mean(1)[:, None], NV, 1); vlen = float(vm.mean()); fr = (dv / vm - .5) * vlen   # tọa độ đều để lỗ không méo
U, Vv = cu(dum), cu(fr); lim = np.full(U.shape, vlen); UL = np.full(U.shape, dum[-1, 0])
rowh = PITCH * math.sqrt(3) / 2


def hexd(a, b):
    best = np.full(a.shape, 9.); okc = np.zeros(a.shape, bool)
    r0 = np.round(b / rowh)
    for dr in (-1, 0, 1):
        r = r0 + dr; sh = (np.mod(r, 2)) * PITCH / 2
        cb = r * rowh; ca = np.round((a - sh) / PITCH) * PITCH + sh
        x, y = np.abs(a - ca), np.abs(b - cb); d = np.maximum(x, x * .5 + y * math.sqrt(3) / 2)
        good = (ca > .0105) & (ca < UL - .0105) & (np.abs(cb) < lim / 2 - .013)
        m = d < best; best = np.where(m, d, best); okc = np.where(m, good, okc)
    return best, okc


hd, okc = hexd(U, Vv); keep = ~((hd < HOLE / 2) & okc)
bm = bmesh.new(); vv = [[bm.verts.new(G[i, j]) for j in range(NV)] for i in range(NU)]
for i in range(NU - 1):
    for j in range(NV - 1):
        if keep[i, j]:
            bm.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
rim = [x for x in bm.verts if x.is_boundary]
for _ in range(5):                              # làm trơn mép lỗ
    new = {x: sum((e.other_vert(x).co for e in x.link_edges if e.is_boundary), Vector()) / max(1, sum(e.is_boundary for e in x.link_edges)) for x in rim}
    for x, c in new.items():
        x.co = x.co.lerp(c, .5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
if sum(f.normal.z for f in bm.faces) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
up = bpy.data.meshes.new("Sandal_Upper"); bm.to_mesh(up); bm.free()
objs = []
for me in (sole, up):
    for p in me.polygons:
        p.use_smooth = True
    L = bpy.data.objects.new(me.name + "_L", me); bpy.context.scene.collection.objects.link(L)
    if me is up:
        m = L.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = THICK; m.offset = 1
        b = L.modifiers.new("Bevel", "BEVEL"); b.width = .0006; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = 1.0
    d = bpy.data.meshes.new_from_object(L.evaluated_get(bpy.context.evaluated_depsgraph_get())); L.modifiers.clear(); L.data = d
    P = coords(d); d.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())
    r = d.copy(); r.vertices.foreach_set("co", (P * np.array([-1, 1, 1], np.float32)).ravel()); r.flip_normals()
    Rr = bpy.data.objects.new(me.name + "_R", r); bpy.context.scene.collection.objects.link(Rr); objs += [L, Rr]
    print("NOTE", me.name, len(d.vertices))
bpy.data.libraries.write(os.path.join(BLEND, "part_sandals.blend"), set(objs))
