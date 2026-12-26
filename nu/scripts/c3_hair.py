"""Giai đoạn (c3): tóc nhuộm vàng ngang vai bằng hair curves -> blend/part_hair.blend, textures/scalp.npy"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
from mathutils.bvhtree import BVHTree

# ---------- CHỈNH Ở ĐÂY ----------
STRANDS, GUIDES, PTS = 75000, 3200, 22
DROP = 0.158           # đuôi tóc thấp hơn mắt bao nhiêu, mét (ngang vai, không chạm vai)
RAGGED = 0.032         # đuôi tóc so le
PART = 0.014           # vị trí đường ngôi
VOLUME = 0.011         # độ phồng
WAVE = 0.16            # gợn sóng
CLUMP, MESS = 0.62, 1.0
RADIUS = 0.000060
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


polys = [p for p in me.polygons if all(i in co and P[i, 2] > ez - .30 for i in p.vertices)]
tris = np.array([(p.vertices[0], p.vertices[k], p.vertices[k + 1]) for p in polys for k in range(1, len(p.vertices) - 1)])
bvh = BVHTree.FromPolygons([Vector(p) for p in P], tris.tolist())
A, B, C = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]; nr = np.cross(B - A, C - A); ar = np.linalg.norm(nr, axis=1); nr /= ar[:, None] + 1e-12
cen_h = np.array([0, P[[i for i in co if P[i, 2] > ez], 1].mean(), ez + .03])
flip = ((A - cen_h) * nr).sum(1) < 0; nr[flip] *= -1


END = ez - DROP; ar = ar * (np.maximum(np.maximum(A[:, 2], B[:, 2]), C[:, 2]) > ez - .10)       # chỉ gieo tóc trên đầu; phần cổ vai chỉ để tránh xuyên


def sample(n):
    out = np.zeros((0, 3), np.float32); nn = out
    while len(out) < n:
        t = rng.choice(len(tris), n * 2, p=ar / ar.sum()); r = rng.random((n * 2, 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]
        q = A[t] + r[:, :1] * (B[t] - A[t]) + r[:, 1:] * (C[t] - A[t]); s = scalp(q)
        k = (rng.random(len(q)) < smooth(-.001, .009, s)) & ~((np.abs(q[:, 0]) > .081) & (q[:, 2] < ez1 - .001) & (q[:, 1] < ey1 + .004))
        out = np.vstack([out, q[k]]); nn = np.vstack([nn, nr[t][k]])
    return out[:n].astype(np.float32), nn[:n].astype(np.float32)


GR, GN = sample(GUIDES)
side = np.where(GR[:, 0] > PART + rng.normal(0, .003, GUIDES), 1., -1.)
mass = lambda z: np.array([0, cen_h[1], min(z, ez + .03)])            # trục đầu-cổ, để biết phía nào là ngoài
cols = np.floor(np.c_[GR[:, 0], GR[:, 1]] / .012).astype(int)       # các chân tóc gần nhau dùng chung độ dài và độ phồng
key_ = (cols[:, 0] * 73 + cols[:, 1] * 151) % 997; tab = rng.uniform(0, 1, (997, 3))[key_]
G = np.zeros((GUIDES, PTS, 3), np.float32); LEN = np.zeros(GUIDES, np.float32); ST = .005
for g in range(GUIDES):
    p = Vector(GR[g]); s_ = side[g]; path = [np.array(p)]; zend = END + (tab[g, 0] - .5) * RAGGED + rng.normal(0, .004)
    front = float(smooth(.0, -.09, GR[g, 1])); high = float(smooth(ez + .02, ez + .09, GR[g, 2])); layer = .0035 + VOLUME * (.25 + .75 * high) * (.35 + .65 * tab[g, 1]); ph = tab[g, 2] * 6.28
    d = Vector(GN[g])
    for k in range(110):
        L_ = k * ST; up = float(np.exp(-L_ / .014))
        loc, nn, _, _ = bvh.find_nearest(p); o = (Vector(np.array(loc) - mass(loc.z))).normalized(); nn = nn if nn.dot(o) > 0 else -nn
        above = float(smooth(ez - .01, ez + .07, p.z))
        want = Vector((s_ * (.95 * above + .02), (.55 * front + .20) * above + .06, -1.0 + .35 * above))        # rẽ ngôi: ra hai bên, vòng qua thái dương rồi buông xuống
        want += Vector((math.sin(L_ * 55 + ph), math.cos(L_ * 48 + ph), 0)) * WAVE * float(smooth(.05, .16, L_))
        close = float(smooth(layer * 2.5, layer, (p - loc).length)); want -= nn * min(0, want.dot(nn)) * close
        d = (d * .55 + want.normalized() * .45 + Vector(GN[g]) * up * .30).normalized(); p = p + d * ST
        loc, nn, _, _ = bvh.find_nearest(p); o = (Vector(np.array(loc) - mass(loc.z))).normalized(); nn = nn if nn.dot(o) > 0 else -nn
        dist = (p - loc).dot(nn); need = layer * min(1, L_ / .02 + .15)
        if p.z < ez - .11 and dist < need and nn.z > .35: break                          # chạm vai thì dừng
        if dist < need: p = loc + nn * need
        elif above > 0: p = p - nn * (dist - need) * .55 * min(1, above * 2.5)          # tóc nằm ôm theo đầu, chỉ buông tự do từ dưới tai
        path.append(np.array(p))
        if p.z < zend: break
    path = np.array(path); s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; LEN[g] = s0[-1]
    q = np.linspace(0, s0[-1], PTS)
    for a_ in range(3): G[g, :, a_] = np.interp(q, s0, path[:, a_])
print("NOTE length", LEN.min(), LEN.mean(), LEN.max())
R, N = sample(STRANDS); sr = np.where(R[:, 0] > PART + rng.normal(0, .003, STRANDS), 1., -1.)
near = np.zeros((STRANDS, 3), np.int32); dd = np.zeros((STRANDS, 3), np.float32)
for i in range(0, STRANDS, 4000):
    d = ((R[i:i + 4000, None] - GR[None]) ** 2).sum(2) + 1.0 * (sr[i:i + 4000, None] != side[None]); o = np.argpartition(d, 3, 1)[:, :3]; q = np.take_along_axis(d, o, 1); s = np.argsort(q, 1)
    near[i:i + 4000] = np.take_along_axis(o, s, 1); dd[i:i + 4000] = np.take_along_axis(q, s, 1)
wt = 1 / (dd + 1e-6); wt /= wt.sum(1)[:, None]; rel = G - G[:, :1]
S = R[:, None] + (rel[near] * wt[:, :, None, None]).sum(1)
t = np.linspace(0, 1, PTS)[None, :, None]; cl = np.clip(CLUMP * t ** 1.1 * rng.uniform(.4, 1.2, (STRANDS, 1, 1)), 0, .95)
S = S * (1 - cl) + G[near[:, 0]] * cl
fly = (rng.random((STRANDS, 1, 1)) < .06) * 2.2 + .6                    # vài sợi bay lòa xòa
S += rng.normal(0, 1, (STRANDS, 1, 3)) * .0030 * fly * MESS * t ** 1.3
S[:, 1:] += (np.cumsum(rng.normal(0, .00035, S.shape), 1) * t)[:, 1:]
slen = LEN[near[:, 0]]
hc = bpy.data.hair_curves.new("Hair"); hc.add_curves([PTS] * STRANDS)
hc.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel())
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
ra.data.foreach_set("value", (RADIUS * (1 - .75 * np.tile(np.linspace(0, 1, PTS), STRANDS) ** 2) * np.repeat(rng.uniform(.8, 1.2, STRANDS), PTS)).astype(np.float32))
along = (np.linspace(0, 1, PTS)[None] * slen[:, None]).astype(np.float32); hc.attributes.new("along", "FLOAT", "POINT").data.foreach_set("value", along.ravel())
hc.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", smooth(ez + .03, END, S[:, :, 2]).astype(np.float32).ravel())      # phần buông lơi, đung đưa ở scripts/h_nu.py
hc.attributes.new("tone", "FLOAT", "CURVE").data.foreach_set("value", rng.random(STRANDS).astype(np.float32))
o = bpy.data.objects.new("Hair", hc); bpy.context.scene.collection.objects.link(o)
np.save(os.path.join(ROOT, "textures", "scalp.npy"), np.where(P[:, 2] > ez - .13, smooth(-.006, .006, scalp(P)), 0).astype(np.float32))
bpy.data.libraries.write(os.path.join(BLEND, "part_hair.blend"), {o}); print("NOTE hair", STRANDS)
