"""(b) Tóc bằng hair curves -> blend/<id>_b.blend.   Dùng: ... -- <id> [duyet]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from nhan_vat import CHARS
cid = args()[0]; K = CHARS[cid]["hair"]; GUIDES, PTS, RADIUS = 2600, 10, .000072; STR = K["strands"]
rng = np.random.default_rng(21)
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, cid + "_a.blend")); body = bpy.data.objects["Body"]; me = body.data; co = body_coords(body)
P = np.zeros((len(me.vertices), 3), np.float32)
for i, c in co.items(): P[i] = c
ez = body["eye"][2]
cand = [i for i in co if abs(P[i, 0]) > .066 and ez - .07 < P[i, 2] < ez + .03 and abs(P[i, 0]) < .12]
ear = P[[i for i in cand if abs(P[i, 0]) > np.percentile(np.abs(P[cand, 0]), 55)]]
ey0, ey1, ez0, ez1 = ear[:, 1].min(), ear[:, 1].max(), ear[:, 2].min(), ear[:, 2].max(); print("NOTE ear", ey0, ey1, ez0 - ez, ez1 - ez, "top", P[:, 2].max() - ez)

def scalp(p):
    """>0 = có tóc (mét tính từ đường chân tóc)"""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    front = ez + .066 + K["line"] + .010 * smooth(.030, .050, x) - .004 * smooth(.02, 0, x)
    line = np.interp(y, [-.20, ey0 - .062, ey0 - .034, ey0 - .022, ey0 - .006, ey0 + .006, ey1 + .002, ey1 + .014, .20], [0, 0, .5, 1, 1.12, 1, 1, 2, 2])
    side = front * (1 - np.clip(line, 0, 1)) + (ez - .012) * np.clip(line, 0, 1)
    zm = np.where(line <= 1, side, np.interp(y, [ey1 + .002, ey1 + .014], [ez1 - .010, ez0 - .030]))
    zm = np.where((y > ey0 - .006) & (y < ey1 + .004), ez1 - .010, zm)
    return z - zm + (noise(p, 260, 2) - .5) * .010

polys = [p for p in me.polygons if all(i in co and P[i, 2] > ez - .13 for i in p.vertices)]
tris = np.array([(p.vertices[0], p.vertices[k], p.vertices[k + 1]) for p in polys for k in range(1, len(p.vertices) - 1)])
bvh = BVHTree.FromPolygons([Vector(p) for p in P], tris.tolist())
A, B, C = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]; nr = np.cross(B - A, C - A); ar = np.linalg.norm(nr, axis=1); nr /= ar[:, None] + 1e-12
cen = np.array([0, P[[i for i in co if P[i, 2] > ez], 1].mean(), ez + .03]); nr[((A - cen) * nr).sum(1) < 0] *= -1

def sample(n):
    out = np.zeros((0, 3), np.float32); nn = out
    while len(out) < n:
        t = rng.choice(len(tris), n * 2, p=ar / ar.sum()); r = rng.random((n * 2, 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]
        q = A[t] + r[:, :1] * (B[t] - A[t]) + r[:, 1:] * (C[t] - A[t])
        k = (rng.random(len(q)) < smooth(-.001, .010, scalp(q))) & ~((np.abs(q[:, 0]) > .081) & (q[:, 2] < ez1 - .001) & (q[:, 1] < ey1 + .004))
        out = np.vstack([out, q[k]]); nn = np.vstack([nn, nr[t][k]])
    return out[:n].astype(np.float32), nn[:n].astype(np.float32)

GR, GN = sample(GUIDES); h = smooth(ez + .050, ez + .098, GR[:, 2]); F = K["fringe"]
L = (K["side"] + (K["top"] - K["side"]) * h) * rng.uniform(.78, 1.12, GUIDES) * (.8 + .4 * noise(GR, 32, 2))
crown = np.array([.012, .035]); rv = GR[:, :2] - crown; rr = np.linalg.norm(rv, axis=1)[:, None] + 1e-5; rv = rv / rr
fl = rv + np.stack([-rv[:, 1], rv[:, 0]], 1) * (.2 + np.exp(-(rr / .03) ** 2)) + K["spread"] * np.stack([noise(GR, 26, 2) - .5, noise(GR + 3, 26, 2) - .5], 1) * 1.6
fw = smooth(.03, -.06, GR[:, 1]); fl[:, 1] -= .5 * fw; fl[:, 0] += (.20 - .55 * F * smooth(-.012, -.03, GR[:, 0])) * fw          # mái rẽ ngôi lệch
flow = np.concatenate([fl, np.full((GUIDES, 1), -.35)], 1) * h[:, None] + np.stack([np.zeros(GUIDES), np.full(GUIDES, .28), np.full(GUIDES, -1.)], 1) * (1 - h[:, None])
flow += rng.normal(0, K["mess"] * .5, (GUIDES, 3)); flow /= np.linalg.norm(flow, axis=1)[:, None]
lift = K["lift"] * (.45 + .55 * h) + rng.normal(0, .10, GUIDES); G = np.zeros((GUIDES, PTS, 3), np.float32); G[:, 0] = GR
grav = .15 + .75 * (1 - K["lift"]) + 1.1 * F ** 2
for q in range(GUIDES):
    p, n, f = Vector(GR[q]), Vector(GN[q]), Vector(flow[q]); st = L[q] / (PTS - 1)
    for k in range(1, PTS):
        t = k / (PTS - 1); d = (n * lift[q] * 1.5 * (1 - t * (1 - K["lift"] * .7)) ** 1.4 + f * (.35 + t) + Vector((0, 0, -grav * (1.2 - .4 * h[q]) * t))).normalized()
        p = p + d * st; loc, nn, _, _ = bvh.find_nearest(p); o = (Vector(np.array(loc) - cen)).normalized(); out = p - loc
        want = .0010 + (.0035 + .006 * F) * min(t * 1.5, 1) * (.35 + h[q]) * min(L[q] / .03, 1) * (.4 + 1.2 * noise(GR[q:q+1], 40, 1)[0])
        if out.length * (1 if out.dot(o) > 0 else -1) < want: p = loc + (nn if nn.dot(o) > 0 else -nn) * want
        G[q, k] = p
R, _ = sample(STR); near = np.zeros((STR, 3), np.int32); dd = np.zeros((STR, 3), np.float32)
for i in range(0, STR, 4000):
    d = ((R[i:i + 4000, None] - GR[None]) ** 2).sum(2); o = np.argpartition(d, 3, 1)[:, :3]; q = np.take_along_axis(d, o, 1); s = np.argsort(q, 1)
    near[i:i + 4000] = np.take_along_axis(o, s, 1); dd[i:i + 4000] = np.take_along_axis(q, s, 1)
wt = 1 / (dd + 1e-6); wt /= wt.sum(1)[:, None]; rel = G - G[:, :1]
S = R[:, None] + (rel[near] * wt[:, :, None, None]).sum(1) * rng.uniform(.72, 1.06, (STR, 1, 1))
t = np.linspace(0, 1, PTS)[None, :, None]; cl = K["clump"] * t ** 1.3 * rng.uniform(.5, 1.2, (STR, 1, 1)); S = S * (1 - cl) + G[near[:, 0]] * cl
S += rng.normal(0, 1, (STR, 1, 3)) * .055 * K["top"] * t ** 1.5 + rng.normal(0, .00015, S.shape) * t
# lông mày và ria: sợi ngắn nằm sát da
def short(Q, D, ln, lay=.30):
    out = np.zeros((len(Q), PTS, 3), np.float32)
    for i in range(len(Q)):
        p, nn, _, _ = bvh.find_nearest(Vector(Q[i])); o = Vector((0, -1, 0)); nn = nn if nn.dot(o) > 0 else -nn; d = Vector(D[i]); d = (d - nn * d.dot(nn)).normalized(); out[i, 0] = p
        for k in range(1, PTS):
            t = k / (PTS - 1); p = p + (d + nn * lay * (1 - 1.3 * t)).normalized() * ln[i] / (PTS - 1); q, m_, _, _ = bvh.find_nearest(p)
            if (p - q).dot(o) < .0003 and (p - q).length < .004: p = q + nn * .0003
            out[i, k] = p
    return out
bo = bpy.data.objects["Eyebrows"]; bm_ = bo.data; bm_.calc_loop_triangles(); BP = coords(bm_); T_ = np.array([t.vertices[:] for t in bm_.loop_triangles]); BA = np.linalg.norm(np.cross(BP[T_[:, 1]] - BP[T_[:, 0]], BP[T_[:, 2]] - BP[T_[:, 0]]), axis=1)
nb = int(1000 * CHARS[cid]["brow"]); t = rng.choice(len(T_), nb, p=BA / BA.sum()); w = rng.dirichlet((1, 1, 1), nb); Q = (BP[T_[t]] * w[:, :, None]).sum(1)
sx = np.sign(Q[:, 0]); u = (np.abs(Q[:, 0]) - np.abs(BP[:, 0]).min()) / np.ptp(np.abs(BP[:, 0])); print("NOTE brow", BP.min(0), BP.max(0))
mid_ = np.array([np.median(Q[np.abs(u - k) < .08, 2]) if (np.abs(u - k) < .08).any() else 0 for k in u]); Q[:, 2] = mid_ + (Q[:, 2] - mid_) * 1.15
D = np.stack([sx * (.35 + .65 * smooth(0, .25, u)), 0 * u, .85 * (1 - smooth(0, .35, u)) - .30 * smooth(.45, 1, u) + (mid_ - Q[:, 2]) * 60], 1) + rng.normal(0, .10, (nb, 3))
ex_ = [short(Q, D, (.0075 - .002 * u) * rng.uniform(.7, 1.15, nb))]
ns = CHARS[cid]["stubble"]
if ns:
    bd = np.array([a.value for a in me.attributes["beard"].data]); f_ = [p for p in polys if bd[list(p.vertices)].mean() > .25]; tt = np.array([(p.vertices[0], p.vertices[k], p.vertices[k + 1]) for p in f_ for k in range(1, len(p.vertices) - 1)])
    w_ = np.linalg.norm(np.cross(P[tt[:, 1]] - P[tt[:, 0]], P[tt[:, 2]] - P[tt[:, 0]]), axis=1) * bd[tt].mean(1) ** 1.5; t = rng.choice(len(tt), ns, p=w_ / w_.sum()); w = rng.dirichlet((1, 1, 1), ns); q = (P[tt[t]] * w[:, :, None]).sum(1)
    ex_.append(short(q, np.stack([np.sign(q[:, 0]) * .45, 0 * q[:, 0], -np.ones(ns)], 1) + rng.normal(0, .2, (ns, 3)), rng.uniform(.0018, .0040, ns)))
bpy.data.objects.remove(bo); S = np.concatenate([S] + ex_); STR = len(S)
hc = bpy.data.hair_curves.new("Hair"); hc.add_curves([PTS] * STR); hc.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel())
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
ra.data.foreach_set("value", (RADIUS * (1 - .75 * np.tile(np.linspace(0, 1, PTS), STR) ** 2) * np.repeat(rng.uniform(.8, 1.2, STR), PTS)).astype(np.float32))
hm = bpy.data.materials.new("Hair_Black"); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.model = "CHIANG"; hb.parametrization = "ABSORPTION"
hb.inputs["Absorption Coefficient"].default_value = (7.0, 7.6, 8.2); hb.inputs["Roughness"].default_value = .35; nt.links.new(hb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
hc.materials.append(hm); obj("Hair", hc)
attr(me, "scalp", np.where(P[:, 2] > ez - .13, smooth(-.004, .008, scalp(P)), 0))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, cid + "_b.blend")); print("NOTE hair ok")
if "duyet" in args():
    H = P[:, 2].max(); hd = (0, 0, H - .13); cycles(32); world((.5, .51, .52), .55)
    area("Key", (-1.3, -2.2, H + .5), hd, 1.2, 36); area("Fill", (1.8, -2, H), hd, 1.6, 14); area("Rim", (1, 1.8, H + .5), hd, .8, 20)
    for n, l in ((1, (0, -1.35, H - .12)), (2, (.86, -1.03, H - .08))): shoot(camera("C", l, hd, 95), os.path.join(RENDERS, f"b_{cid}_{n}.png"), 440, 500)
