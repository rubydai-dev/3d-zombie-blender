"""Giai đoạn (c3): tóc đen ngắn bằng hair curves -> blend/part_hair.blend, textures/scalp.npy"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from mathutils.bvhtree import BVHTree

# ---------- CHỈNH Ở ĐÂY ----------
STRANDS, GUIDES, PTS = 60000, 2600, 9
LEN_TOP, LEN_SIDE = 0.044, 0.014      # độ dài tóc đỉnh đầu / hai bên, mét
CLUMP, MESS = 0.55, 0.42              # tóc bết thành lọn / rối
RADIUS = 0.000055
# ---------------------------------
rng = np.random.default_rng(11)
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend"))
body = bpy.data.objects["Zombie_Body"]; me = body.data; co = body_coords(body)
P = np.zeros((len(me.vertices), 3), np.float32)
for i, c in co.items():
    P[i] = c
slot = {}
eo = next(o for o in bpy.data.objects if "high-poly" in o.name); ez = np.mean([v.co.z for v in eo.data.vertices])
a = bpy.data.meshes  # vị trí tai: lấy từ file giai đoạn (a) vì (b) đã gộp vật liệu
import json
cand = [i for i in co if abs(P[i, 0]) > .068 and ez - .07 < P[i, 2] < ez + .03]
ear = P[[i for i in cand if abs(P[i, 0]) > np.percentile(np.abs(P[cand, 0]), 55)]]
ey0, ey1, ez0, ez1 = ear[:, 1].min(), ear[:, 1].max(), ear[:, 2].min(), ear[:, 2].max()
print("NOTE eye z", ez, "ear y", ey0, ey1, "z", ez0, ez1, "top", P[:, 2].max())


def scalp(p):
    """>0 = có tóc (mét tính từ đường chân tóc)"""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    front = ez + .066 + .012 * smooth(.030, .050, x) - .004 * smooth(.02, 0, x)
    line = np.interp(y, [-.20, ey0 - .062, ey0 - .034, ey0 - .022, ey0 - .006, ey0 + .006, ey1 + .002, ey1 + .014, .20],
                     [0, 0, .5, 1, 1.12, 1.0, 1.0, 2, 2])
    side = np.where(line <= 1, front * (1 - np.clip(line, 0, 1)) + (ez - .022) * np.clip(line, 0, 1), 0)
    over_ear = ez1 - .010; nape = ez0 - .030
    zmin = np.where(line <= 1, side, np.interp(y, [ey1 + .002, ey1 + .014], [over_ear, nape]))
    zmin = np.where((y > ey0 - .006) & (y < ey1 + .004), over_ear, zmin)
    return z - zmin + (noise(p, 260, 2) - .5) * .010


polys = [p for p in me.polygons if all(i in co and P[i, 2] > ez - .13 for i in p.vertices)]
tris = np.array([(p.vertices[0], p.vertices[k], p.vertices[k + 1]) for p in polys for k in range(1, len(p.vertices) - 1)])
bvh = BVHTree.FromPolygons([Vector(p) for p in P], tris.tolist())
A, B, C = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]; nr = np.cross(B - A, C - A); ar = np.linalg.norm(nr, axis=1); nr /= ar[:, None] + 1e-12
cen_h = np.array([0, P[[i for i in co if P[i, 2] > ez], 1].mean(), ez + .03])
flip = ((A - cen_h) * nr).sum(1) < 0; nr[flip] *= -1


def sample(n):
    out = np.zeros((0, 3), np.float32); nn = out
    while len(out) < n:
        t = rng.choice(len(tris), n * 2, p=ar / ar.sum()); r = rng.random((n * 2, 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]
        q = A[t] + r[:, :1] * (B[t] - A[t]) + r[:, 1:] * (C[t] - A[t]); s = scalp(q)
        k = (rng.random(len(q)) < smooth(-.001, .009, s)) & ~((np.abs(q[:, 0]) > .081) & (q[:, 2] < ez1 - .001) & (q[:, 1] < ey1 + .004))
        out = np.vstack([out, q[k]]); nn = np.vstack([nn, nr[t][k]])
    return out[:n].astype(np.float32), nn[:n].astype(np.float32)


GR, GN = sample(GUIDES); top = P[:, 2].max()
h = smooth(ez + .055, ez + .100, GR[:, 2]); L = (LEN_SIDE + (LEN_TOP - LEN_SIDE) * h) * rng.uniform(.72, 1.15, GUIDES) * (.75 + .5 * noise(GR, 32, 2))
# tóc tỏa ra từ xoáy ở đỉnh đầu, xoắn nhẹ, rối theo từng mảng
crown = np.array([.012, .030]); rv = GR[:, :2] - crown; rr = np.linalg.norm(rv, axis=1)[:, None] + 1e-5; rv = rv / rr
tw = .25 + 1.1 * np.exp(-(rr / .03) ** 2)
fl = rv + np.stack([-rv[:, 1], rv[:, 0]], 1) * tw; fl += 1.0 * np.stack([noise(GR, 26, 2) - .5, noise(GR + 3, 26, 2) - .5], 1)
fl[:, 1] -= .45 * smooth(.02, -.06, GR[:, 1]); fl[:, 0] += .22 * smooth(.02, -.06, GR[:, 1])      # mái chải tới trước, hơi lệch
flow_top = np.concatenate([fl, np.full((GUIDES, 1), -.35)], 1)
flow_side = np.stack([np.zeros(GUIDES), np.full(GUIDES, .28), np.full(GUIDES, -1.)], 1)
flow = flow_top * h[:, None] + flow_side * (1 - h[:, None]) + rng.normal(0, MESS * .55, (GUIDES, 3))
flow /= np.linalg.norm(flow, axis=1)[:, None]
G = np.zeros((GUIDES, PTS, 3), np.float32); G[:, 0] = GR
lift = .38 + .42 * h + rng.normal(0, .12, GUIDES)
for g in range(GUIDES):
    p = Vector(GR[g]); n = Vector(GN[g]); f = Vector(flow[g]); st = L[g] / (PTS - 1)
    for k in range(1, PTS):
        t = k / (PTS - 1); d = (n * lift[g] * (1 - t) ** 1.4 + f * (.35 + t) + Vector((0, 0, -(.45 + .75 * (1 - h[g])) * t))).normalized()
        p = p + d * st; loc, nn, _, _ = bvh.find_nearest(p); out = (p - loc)
        sgn = 1 if out.dot(Vector(np.array(loc) - cen_h)) > 0 else -1; dist = out.length * sgn; want = .0010 + .0040 * min(t * 1.5, 1) * (.4 + h[g])
        if dist < want:
            o = (Vector(np.array(loc) - cen_h)).normalized(); nn = nn if nn.dot(o) > 0 else -nn
            p = loc + nn * want
        G[g, k] = p
R, N = sample(STRANDS)
near = np.zeros((STRANDS, 3), np.int32); dd = np.zeros((STRANDS, 3), np.float32)
for i in range(0, STRANDS, 4000):
    d = ((R[i:i + 4000, None] - GR[None]) ** 2).sum(2); o = np.argpartition(d, 3, 1)[:, :3]; q = np.take_along_axis(d, o, 1); s = np.argsort(q, 1)
    near[i:i + 4000] = np.take_along_axis(o, s, 1); dd[i:i + 4000] = np.take_along_axis(q, s, 1)
wt = 1 / (dd + 1e-6); wt /= wt.sum(1)[:, None]; rel = G - G[:, :1]
S = R[:, None] + (rel[near] * wt[:, :, None, None]).sum(1) * rng.uniform(.70, 1.08, (STRANDS, 1, 1))
t = np.linspace(0, 1, PTS)[None, :, None]; cl = CLUMP * t ** 1.3 * rng.uniform(.5, 1.2, (STRANDS, 1, 1))
S = S * (1 - cl) + G[near[:, 0]] * cl
S += rng.normal(0, 1, (STRANDS, 1, 3)) * .0022 * t ** 1.5 + rng.normal(0, .00022, S.shape) * t
hc = bpy.data.hair_curves.new("Hair"); hc.add_curves([PTS] * STRANDS)
hc.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel())
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
ra.data.foreach_set("value", (RADIUS * (1 - .75 * np.tile(np.linspace(0, 1, PTS), STRANDS) ** 2) * np.repeat(rng.uniform(.8, 1.2, STRANDS), PTS)).astype(np.float32))
o = bpy.data.objects.new("Hair", hc); bpy.context.scene.collection.objects.link(o)
np.save(os.path.join(ROOT, "textures", "scalp.npy"), np.where(P[:, 2] > ez - .13, smooth(-.006, .006, scalp(P)), 0).astype(np.float32))
bpy.data.libraries.write(os.path.join(BLEND, "part_hair.blend"), {o}); print("NOTE hair", STRANDS)
