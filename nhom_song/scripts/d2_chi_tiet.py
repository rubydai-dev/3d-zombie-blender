"""(d2) Chi tiết may mặc, ba lô, đế ủng, kính, vật liệu; đưa mọi thứ về rig -> blend/<id>.blend.   Dùng: ... -- <id> [duyet]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da import *
from vu_khi import grid, ribbon, tube, box, loft, m_steel, m_plain
from mathutils.kdtree import KDTree
cid = args()[0]; t0 = time.time()
# ---------- CHỈNH Ở ĐÂY ----------  màu tuyến tính (không phải sRGB)
D = dict(
    to_con=dict(top=(.064, .064, .036), top2=(.041, .042, .025), pants=(.0125, .0130, .0150), tee=(.060, .062, .042), boot=(.040, .031, .024), strap=.150, thread=(.10, .105, .055)),
    dan_anh=dict(top=(.112, .062, .035), top2=(.070, .038, .022), pants=(.021, .022, .024), tee=(.042, .043, .046), boot=(.042, .031, .024), strap=.133, thread=(.17, .10, .06)),
    deo_kinh=dict(top=(.0085, .0115, .030), top2=(.006, .008, .021), pants=(.235, .165, .095), tee=(.055, .055, .055), boot=(.062, .034, .020), strap=.128, thread=(.016, .02, .045)))[cid]
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, cid + "_d1.blend")); O = bpy.data.objects; body, rig = O["Body"], O["Rig"]; SK = Skin(body, rig); H = SK.P[:, 2].max(); Z = H + .03
G = {n: O[n] for n in ("Top", "Pants", "Tee", "Boots")}; XY = {n: coords(o.data).copy() for n, o in G.items()}; WT = {n: SK.read(o) for n, o in G.items() if n != "Boots"}
def getf(me, n): a = np.zeros(len(me.vertices), np.float32); me.attributes[n].data.foreach_get("value", a); return a
bone = lambda W, *k: W[:, [SK.bi["mixamorig:" + x] for x in k]].sum(1)
wt = WT["Top"]; armw = bone(wt, "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand"); fore = bone(wt, "LeftForeArm", "RightForeArm", "LeftHand", "RightHand")
def subtree(me, ok): return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons if all(ok[i] for i in p.vertices)])
tm = G["Top"].data; T_TORSO, T_SHO = subtree(tm, armw < .5), subtree(tm, fore < .35); T_PANTS, T_BOOT = tree(G["Pants"].data), tree(G["Boots"].data)

# ---------- vật liệu ----------
def fabric(name, c1, c2, thread, weave=900, wv=.00010, dirt=.25, worn=.35, rib=False):
    g = Mat(name); n1, n2, n3 = g.noise(7), g.noise(45, 6), g.noise(weave, 2, .5); c = g.mix(c1, c2, g.ramp(n1, .35, .68)); pt = g.n("ShaderNodeNewGeometry", 7)
    c = g.mix(c, tuple(min(x * 1.75 + .006, 1) for x in c1), g.m("MULTIPLY", g.ramp(pt, .505, .56), worn)); c = g.mix(c, tuple(x * .45 for x in c2), g.ramp(pt, .485, .42, 0, .7))
    c = g.mix(c, (.060, .048, .034), g.m("MULTIPLY", g.ramp(n2, .52, .80), dirt)); c = g.mix(c, g.mix((.72, .72, .72), (1.25, 1.25, 1.25), n3), .8, "MULTIPLY")
    h = g.add(g.m("MULTIPLY", n3, wv), g.m("MULTIPLY", n2, .0006))
    for at, d, w in (("edge", .0042, .0008), ("edge", .0098, .0008), ("hemd", .018, .0009), ("hemd", .022, .0009), ("cuffd", .046, .0009), ("cuffd", .050, .0009)):
        if rib and at != "edge": continue
        a = g.attr(at); ln = g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", a, d)), w, w * .4); dash = g.ramp(g.noise(520, 0, 0), .40, .48); ln = g.m("MULTIPLY", ln, dash)
        c = g.mix(c, thread, g.m("MULTIPLY", ln, .75)); h = g.add(h, g.m("MULTIPLY", ln, .0006)); h = g.add(h, g.m("MULTIPLY", g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", a, d)), .004, 0), -.0006))
    if rib:
        z = g.m("MAXIMUM", g.ramp(g.attr("hemd"), .056, .054), g.ramp(g.attr("cuffd"), .052, .050)); r = g.m("SINE", g.m("MULTIPLY", g.attr("ribu"), 2 * math.pi / .0052)); h = g.add(h, g.m("MULTIPLY", g.m("MULTIPLY", r, z), .0010)); c = g.mix(c, (.55, .55, .55), g.m("MULTIPLY", z, g.ramp(r, .2, -.7, 0, .8)), "MULTIPLY")
    return g.out(c, g.ramp(n2, .3, .7, .80, .93), h, Specular_IOR_Level=.22, Sheen_Weight=.12, Sheen_Roughness=.5)
M_TOP = fabric("Vai_ao", D["top"], D["top2"], D["thread"], worn=.35 if cid != "deo_kinh" else .22, dirt=.34 if cid != "deo_kinh" else .05, rib=cid == "deo_kinh"); M_PANTS = fabric("Vai_quan", D["pants"], tuple(x * .72 for x in D["pants"]), tuple(x * 1.7 for x in D["pants"]), 1100, dirt=.30)
M_TEE = fabric("Vai_thun", D["tee"], tuple(x * .8 for x in D["tee"]), D["tee"], 1400, .00006, .05, .1); NYL = m_plain("Nylon", (.019, .019, .020), .62, .00035, 1100); WEB = m_plain("Dai_vai", (.010, .010, .011), .72, .0004, 1500)
PLA = m_plain("Nhua", (.008, .008, .009), .35); MET = m_steel("Kim_loai", (.20, .19, .17), .32, .2); BTN = m_steel("Cuc", (.060, .045, .030), .42, .4) if cid == "dan_anh" else m_plain("Cuc", tuple(x * .55 for x in D["top2"]), .45)
SOLE_M = m_plain("De_ung", (.012, .011, .010), .82, .0006, 160); LACE = m_plain("Day_giay", (.020, .017, .014), .85, .0004, 1600)
g = Mat("Da_ung"); a, b, f = g.noise(16, 6), g.noise(110, 5), g.noise(520, 3); pt = g.n("ShaderNodeNewGeometry", 7); c = g.mix(D["boot"], tuple(x * .45 for x in D["boot"]), g.ramp(a, .38, .66)); c = g.mix(c, tuple(x * 2.0 + .01 for x in D["boot"]), g.m("MULTIPLY", g.ramp(g.add(pt, g.m("MULTIPLY", b, .04)), .53, .60), .6))
zz = g.n("ShaderNodeSeparateXYZ", 2, {0: g.p}); c = g.mix(c, (.085, .066, .046), g.m("MULTIPLY", g.ramp(g.add(b, g.ramp(zz, .10, .02, 0, .25)), .52, .80), .55)); M_BOOT = g.out(c, g.ramp(a, .3, .7, .50, .72), g.add(g.m("MULTIPLY", b, .0009), g.m("MULTIPLY", f, .00025)), Specular_IOR_Level=.35)

# ---------- gom các mảnh ----------
PARTS = []                                                   # (nhóm, mesh, vật liệu, edge, nguồn trọng số)
def put(grp, me, mt, edge=None, src="Top"): PARTS.append((grp, me, mt, np.full(len(me.vertices), 9., np.float32) if edge is None else np.asarray(edge, np.float32), src)); return me
def sm(A, it, fix=False):
    A = np.array(A, float)
    for _ in range(it):
        B = np.pad(A, [(1, 1), (1, 1)] + [(0, 0)] * (A.ndim - 2), "edge"); S = (B[:-2, 1:-1] + B[2:, 1:-1] + B[1:-1, :-2] + B[1:-1, 2:]) / 4; r = A[0].copy(); A = .4 * A + .6 * S
        if fix: A[0] = r
    return A
def panel(T, o, R, U, w, h, th=.0022, point=0., puff=0., slant=0., n=(26, 26), it=14):
    """Miếng vải đắp: chiếu từ ngoài vào bề mặt T. o = giữa cạnh dưới, R = phải, U = lên, hướng chiếu = U x R."""
    o, R, U = Vector(o), Vector(R).normalized(), Vector(U).normalized(); dr = U.cross(R).normalized(); dr = dr if dr.dot(Vector((0, 0, 1)).cross(R)) >= 0 else -dr; nu, nv = n; X = np.zeros((nv, nu, 3)); dep = np.full((nv, nu), np.nan); E = np.zeros((nv, nu))
    for j in range(nv):
        for i in range(nu):
            u, v = 2 * i / (nu - 1) - 1, j / (nv - 1); p = o + R * (u * w / 2 + slant * (v - .5)) + U * (v * h - point * (1 - abs(u)) * (1 - v)); X[j, i] = p; q, _, _, d = T.ray_cast(p - dr * .35, dr, .6); dep[j, i] = d if q else np.nan
            E[j, i] = min((1 - abs(u)) * w / 2, v * h, (1 - v) * h)
    if np.isnan(dep).all(): print("NOTE !!! panel truot", o); return
    dep = np.where(np.isnan(dep), np.nanmedian(dep), dep); med = np.median(dep); dep = np.clip(dep, med - .06, med + .06); s_ = np.minimum(sm(dep, it), sm(dep, 1) - .0006); t_ = th * (1 - np.exp(-E / .0016)) + puff * (1 - np.exp(-(E / .018) ** 1.5))
    Y = X + np.array(dr) * (s_ - t_ - .35)[..., None]; ring = [(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] + [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]
    V = Y.reshape(-1, 3).tolist(); F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]; b0 = len(V); V += [(Y[k] + np.array(dr) * (.005 + th)).tolist() for k in ring]; m = len(ring)
    F += [(b0 + k, b0 + (k + 1) % m, ring[(k + 1) % m][0] * nu + ring[(k + 1) % m][1], ring[k][0] * nu + ring[k][1]) for k in range(m)]; me = bpy.data.meshes.new("p"); me.from_pydata(V, [], F); me.update()
    if (me.polygons[len(F) // 3].normal).dot(dr) > 0: me.flip_normals()
    return me, np.r_[E.ravel(), np.zeros(m)], BVHTree.FromPolygons([Vector(v) for v in V], F)
def patch(grp, mt, src, *a, **k):
    r = panel(*a, **k)
    if r:
        put(grp, r[0], mt, r[1], src); M_ = G[src].data; v = [x.co.copy() for x in M_.vertices]; f = [p.vertices[:] for p in M_.polygons if src != "Top" or all(armw[i] < .5 for i in p.vertices)]; b = len(v)
        return BVHTree.FromPolygons(v + [x.co.copy() for x in r[0].vertices], f + [[b + i for i in p.vertices] for p in r[0].polygons])
def hit(T, x, z, back=False):
    s = -1 if not back else 1; q, n, _, _ = T.ray_cast(Vector((x, s * .6, z)), Vector((0, -s, 0)), 1.0)
    if q is None: return None, None
    return q, (n if n.y * s > 0 else -n)
def button(T, x, z, r=.0075, mt=None, grp="Ao_chi_tiet", src="Top"):
    q, n = hit(T, x, z)
    if q is None: return
    me = loft([(-.001, 0, r, r), (.0018, 0, r, r), (.0030, 0, r * .86, r * .86), (.0024, 0, r * .6, r * .6), (.0022, 0, r * .1, r * .1)], 18); me.transform(Matrix.Translation(q) @ n.to_track_quat("X", "Z").to_matrix().to_4x4()); put(grp, me, mt or BTN, None, src)
def seam(T, pts, mt, hw=.0035, th=.0011, grp="Ao_chi_tiet", src="Top"):
    P, N = [], []
    for x, z in pts:
        q, n = hit(T, x, z)
        if q: P.append(q); N.append(n)
    if len(P) > 3:
        A = np.array(P); A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4; put(grp, ribbon(A.tolist(), N, hw, th), mt, None, src)
line = lambda a, b, n=30: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, n)]
X_, Z_, UP = (1, 0, 0), (0, 0, 1), Vector((0, 0, 1))
nkf = getf(tm, "neck") > .5; NK = XY["Top"][nkf]; zf = NK[NK[:, 1] < -.03][:, 2].min(); hemz = XY["Top"][getf(tm, "hemd") < .01][:, 2]; hz = np.median(hemz); print("NOTE neck front z", zf, "hem", hz)

# ---------- chi tiết áo ----------
cx = lambda t, a, b: a + (b - a) * t
if cid == "to_con":
    patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (.004, 0, hz + .004), X_, Z_, .058, zf - hz - .002, .0026, n=(14, 90))
    for z in np.linspace(hz + .07, zf - .03, 6): button(T_TORSO, .004, z, .0068)
    zt_ = .772 * Z
    for s in (1, -1):
        x = s * .088; bv = patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (x, 0, zt_ - .165), X_, Z_, .102, .155, .0026, puff=.007); patch("Ao_chi_tiet", M_TOP, "Top", bv, (x, 0, zt_ - .052), X_, Z_, .108, .056, .003, point=.014)
        button(T_TORSO, x, zt_ - .044, .001); x2 = s * .108; bv = patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (x2, 0, hz + .035), X_, Z_, .130, .165, .0026, puff=.008); patch("Ao_chi_tiet", M_TOP, "Top", bv, (x2, 0, hz + .150), X_, Z_, .136, .056, .003, point=.010)
        r = T_SHO.ray_cast(Vector((s * .20, .01, 3)), Vector((0, 0, -1)), 3)[0]
        pts = [T_SHO.ray_cast(Vector((s * x_, .005, 3)), Vector((0, 0, -1)), 3) for x_ in np.linspace(.125, .235, 22)]; pts = [q for q in pts if q[0]]
        put("Ao_chi_tiet", ribbon([q[0] + UP * .001 for q in pts], [UP] * len(pts), .020, .0028), M_TOP)                      # cầu vai
    seam(T_TORSO, line((-.20, zt_ + .035), (-.03, zt_ + .035)), M_TOP); seam(T_TORSO, line((.035, zt_ + .035), (.20, zt_ + .035)), M_TOP)
elif cid == "dan_anh":
    zt_ = .748 * Z
    for s in (1, -1):
        patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (s * .0725, 0, hz + .004), X_, Z_, .036, zf + .006 - hz, .0024, n=(10, 90)); x = s * .112
        bv = patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (x, 0, zt_ - .125), X_, Z_, .076, .118, .0022, puff=.004); patch("Ao_chi_tiet", M_TOP, "Top", bv or T_TORSO, (x, 0, zt_ - .038), X_, Z_, .084, .042, .0030, point=.016); button(bv or T_TORSO, x, zt_ - .040, .0062)
        seam(T_TORSO, line((s * .062, zt_ + .008), (s * .20, zt_ + .008)), M_TOP, .0045, .0014)
        for a, b in ((.090, .100), (.140, .128)): seam(T_TORSO, line((s * a, zt_ - .125), (s * b, hz + .045)), M_TOP, .0035, .0012)
        seam(T_TORSO, line((s * .055, hz + .042), (s * .165, hz + .042)), M_TOP, .0045, .0014)
    for z in np.linspace(hz + .022, zf - .01, 6): button(T_TORSO, -.0725, z, .0074)
else:
    zs = np.linspace(hz + .004, zf + .002, 80); C, N = [], []
    for z in zs:
        q, n = hit(T_TORSO, 0, z)
        if q: C.append(q); N.append(n)
    A = np.array([c[:] for c in C])
    for _ in range(10): A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
    A[:, 1] -= .0022; put("Ao_chi_tiet", ribbon(A.tolist(), N, .0135, .0022), M_TOP); put("Ao_chi_tiet", ribbon((A - [0, .0014, 0]).tolist(), N, .0062, .0014), PLA); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
    for i, t in enumerate(np.arange(.002, d[-1], .0030)): p = [np.interp(t, d, A[:, k]) for k in range(3)]; put("Ao_chi_tiet", box((p[0] + (.0011 if i % 2 else -.0011), p[1] - .0036, p[2]), (.0046, .0016, .0017), 0), MET)
    e = A[-6]; put("Ao_chi_tiet", box((0, e[1] - .0060, e[2]), (.0085, .0045, .013), .001), MET); put("Ao_chi_tiet", box((0, e[1] - .0066, e[2] - .020), (.0052, .0014, .026), .0006), MET)
    for s in (1, -1):
        patch("Ao_chi_tiet", M_TOP, "Top", T_TORSO, (s * .084, 0, hz + .058), X_, Z_, .128, .150, .0030, puff=.006, slant=-s * .040)
        x0 = s * .036; pts = []
        for i, z in enumerate(np.linspace(zf + .012, zf - (.19 if s > 0 else .165), 26)):
            q, n = hit(T_TORSO, x0 + s * .006 * math.sin(i * .28), z); pts.append((q.x, q.y - .0055 - (.012 if i < 3 else 0) , q.z))
        P = np.array(pts)
        for _ in range(5): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        put("Ao_chi_tiet", tube(P.tolist(), .0026, 8), WEB); put("Ao_chi_tiet", tube([P[-1], P[-1] - [0, 0, .016]], .0033, 10), MET); put("Ao_chi_tiet", loft([(-.001, 0, .006, .006), (.002, 0, .006, .006)], 16), MET) if False else None

def merged(me, ok, grp):
    v, f = [x.co.copy() for x in me.vertices], [p.vertices[:] for p in me.polygons if all(ok[i] for i in p.vertices)]
    for p in PARTS:
        if p[0] == grp: b = len(v); v += [x.co.copy() for x in p[1].vertices]; f += [[b + i for i in q.vertices] for q in p[1].polygons]
    return BVHTree.FromPolygons(v, f)
T_SHO, T_TORSO = merged(tm, fore < .35, "Ao_chi_tiet"), merged(tm, armw < .5, "Ao_chi_tiet")

# ---------- ba lô + dây ----------
sx = D["strap"]; shz = max(q[0].z for q in [T_SHO.ray_cast(Vector((s * sx, y, 3)), Vector((0, 0, -1)), 4) for s in (1, -1) for y in (-.02, 0, .02, .04)] if q[0]); PV = shz - .19; strap_bvh = []
for s in (1, -1):
    n, m = 60, 9; hw = .029; X = np.zeros((n, m, 3)); De = np.zeros((n, m)); Ds = np.zeros((n, m, 3))
    for i, th in enumerate(np.linspace(math.radians(152), math.radians(-14), n)):
        dr = Vector((0, -math.cos(th), math.sin(th)))
        for j in range(m):
            o = Vector((s * (sx + .012 * smooth(1.2, .2, th) - .035 * smooth(1.7, 2.6, th)) + (j / (m - 1) * 2 - 1) * hw, .0, PV)); q, _, _, d = T_SHO.ray_cast(o + dr * .6, -dr, .6); X[i, j] = o; Ds[i, j] = dr; De[i, j] = .6 - d if q else np.nan
    for j in range(m): k = np.isnan(De[:, j]); De[k, j] = np.interp(np.flatnonzero(k), np.flatnonzero(~k), De[~k, j])
    De = np.maximum(sm(De, 14), De * .5 + sm(De, 3) * .5 - .002) + .0015; ed = 1 - np.abs(np.linspace(-1, 1, m)); tk = .0095 * np.minimum(ed * 3, 1) ** .5; rows = []
    for i in range(n): outr = [X[i, j] + Ds[i, j] * (De[i, j] + tk[j] + .0015) for j in range(m)]; rows.append(outr + [X[i, j] + Ds[i, j] * (De[i, j] - .001) for j in range(m - 1, -1, -1)])
    me = put("Ba_lo", grid(rows), NYL); strap_bvh.append(me)
    C = [Vector((np.array(r[m // 2]))) for r in rows]; Nn = [Vector(Ds[i, m // 2]) for i in range(n)]
    put("Ba_lo", ribbon([c + k * .0005 for c, k in zip(C, Nn)], Nn, .0125, .0016), WEB)                                 # dải webbing may giữa quai
    e = C[-1]; k = Nn[-1]; yc = .0; ph0 = math.atan2(abs(e.x), -(e.y - yc)); W_, Nw = [], []
    for t in np.linspace(0, 1, 46):                                                                                      # dây rút vòng ra sau lưng
        ph = ph0 + (math.radians(128) - ph0) * float(smooth(.18, 1, t)); z = e.z + (.63 * Z - e.z) * float(1 - (1 - t) ** 1.4); dd = Vector((s * math.sin(ph), -math.cos(ph), 0)); q, _, _, d = T_TORSO.ray_cast(Vector((0, yc, z)) + dd * .6, -dd, .6)
        if q: W_.append(q + dd * .004); Nw.append(dd)
    A = np.array([w[:] for w in W_]); A[0] = e
    for _ in range(6): A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
    put("Ba_lo", ribbon(A.tolist(), Nw, .0115, .0018), WEB); b_ = box((0, 0, 0), (.040, .036, .008), .0025); M = Matrix((Vector((1, 0, 0)), (e - C[-4]).normalized(), k)).transposed().to_4x4(); M.translation = e + k * .004; b_.transform(M); put("Ba_lo", b_, PLA)
    put("Ba_lo", ribbon([Vector(p) + Vector((s * .004, -.004, 0)) - Vector((0, 0, .015 * i + .0)) + Vector((0, -.002 * i, 0)) for i, p in enumerate([A[2]] * 8)], [Vector((0, -1, 0))] * 8, .009, .0014), WEB)     # đuôi dây thừa
by = np.median([hit(T_TORSO, x, .72 * Z, True)[0].y for x in (-.06, 0, .06)]); hwx = .150 if cid == "to_con" else .138; zb, zt = .565 * Z, shz - .015
def pack(cx, cy, hx, hy, z0, z1, e=3.4, rnd=.05, n=44, m=26):
    rows = []
    for k in range(m):
        t = k / (m - 1); z = z0 + (z1 - z0) * (.5 - .5 * math.cos(math.pi * t)); q = min(z - z0, z1 - z) / rnd; f = math.sqrt(max(1 - max(1 - q, 0) ** 2, .02)); a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); wob = .004 * math.sin(z * 60)
        rows.append([(cx + (hx + wob) * (.72 + .28 * f) * np.sign(p) * abs(p) ** (2 / e), cy + hy * f * np.sign(r) * abs(r) ** (2 / e), z) for p, r in zip(c, s)])
    return grid(rows)
put("Ba_lo", pack(0, by + .078, hwx, .076, zb, zt), NYL, None, "Spine2"); put("Ba_lo", pack(0, by + .158, hwx * .80, .034, zb + .03, zb + .24, rnd=.035), NYL, None, "Spine2")
for s in (1, -1): put("Ba_lo", pack(s * (hwx + .012), by + .075, .026, .052, zb + .02, zb + .17, rnd=.025), NYL, None, "Spine2")
arc = [Vector((hwx * .97 * math.cos(a) * 1.0, by + .115, zt - .10 + .085 * math.sin(a))) for a in np.linspace(0, math.pi, 40)]; put("Ba_lo", ribbon(arc, [Vector((math.cos(a), 0, math.sin(a))) for a in np.linspace(0, math.pi, 40)], .006, .002), PLA, None, "Spine2")
put("Ba_lo", tube([(.045 * math.cos(a), by + .03, zt - .005 + .040 * math.sin(a)) for a in np.linspace(0, math.pi, 16)], .008, 10, .5), WEB, None, "Spine2")
allv, allf = [v.co.copy() for v in tm.vertices], [p.vertices[:] for p in tm.polygons if all(fore[i] < .35 for i in p.vertices)]
for me in strap_bvh: b0 = len(allv); allv += [v.co.copy() for v in me.vertices]; allf += [[b0 + i for i in p.vertices] for p in me.polygons]
T_ALL = BVHTree.FromPolygons(allv, allf)

# ---------- cổ áo / mũ ----------
nc = np.array([0, (NK[:, 1].min() + NK[:, 1].max()) / 2, 0]); ph = np.arctan2(NK[:, 0], -(NK[:, 1] - nc[1])); o_ = np.argsort(ph)
def loop(f): return np.array([np.interp(f, ph[o_], NK[o_, k], period=2 * np.pi) for k in range(3)])
def drape(f0, m, prof):
    """prof(front 0..1) -> (cao đứng, dài rủ, độ phồng, độ ngả ra)."""
    fs = np.linspace(f0, 2 * np.pi - f0, m); base = np.array([loop(f if f <= np.pi else f - 2 * np.pi) for f in fs]); rows = []
    for _ in range(4): base[1:-1] = (base[:-2] + 2 * base[1:-1] + base[2:]) / 4
    for f, p0 in zip(fs, base):
        fr = .5 + .5 * math.cos(f); st, L, R, a = prof(fr); r = Vector((math.sin(f), -math.cos(f), 0)); p = Vector(p0) - UP * .004; row = [p]; n1, n2, n3 = 5, 5, 22
        for _ in range(n1): p = p + (UP + r * a).normalized() * (st / n1); row.append(p)
        rad = .006 + R * .35
        for k in range(n2): an = math.pi * (k + 1) / (n2 + 1); p = p + (UP * math.cos(an) + r * math.sin(an)).normalized() * rad * .6; row.append(p)
        for k in range(n3):
            t = (k + 1) / n3; p = p + (r * .55 - UP * .84).normalized() * (L / n3); q, nn, _, d = T_ALL.find_nearest(p); nn = nn if nn.dot(r + UP * .8) > 0 else -nn; cl = .0045 + R * math.sin(math.pi * min(t * .96 + .04, 1)) ** .7
            if (p - q).dot(nn) < cl: p = q + nn * cl
            row.append(p)
        rows.append([x[:] for x in row])
    return np.array(rows)
def shell(grp, A, mt, th, edge=True):
    m, n, _ = A.shape; me = grid(A.tolist(), close=False, caps=False); E = np.full((m, n), 9.)
    if edge: ln = np.cumsum(np.linalg.norm(np.diff(A[:, ::-1], axis=1), axis=2), 1); E[:, ::-1][:, 1:] = ln; E[:, -1] = 0; sd = np.minimum(np.arange(m), np.arange(m)[::-1])[:, None] * np.linalg.norm(A[1:, n // 2] - A[:-1, n // 2], axis=1).mean(); E = np.minimum(E, np.where(np.arange(n)[None] > 4, sd, 9))
    o = obj("t", me); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = th; s.offset = 0; attr(me, "e", E); r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); O.remove(o); return put(grp, r, mt, getf(r, "e"))
if cid != "deo_kinh":
    k = dict(to_con=(.52, .034, .066, .020), dan_anh=(.56, .032, .058, .016))[cid]; A = drape(k[0], 90, lambda fr: (k[1] * (1 - .35 * fr ** 3), k[2] + k[3] * fr ** 4, .004, .10)); A = sm(A, 7, False); shell("Ao_chi_tiet", A, M_TOP, .0032)
else:
    A = drape(.10, 120, lambda fr: (.036 - .010 * fr, .030 + .175 * (1 - fr) ** 2.6, .010 + .042 * (1 - fr) ** 1.8, .20)); w = np.linspace(0, 1, A.shape[1])[None, :]; f_ = np.linspace(0, 1, A.shape[0])[:, None]
    A[..., 2] += .0045 * np.sin(f_ * 46 + 5 * w) * np.sin(np.pi * w) * np.sin(np.pi * f_) ** 1.0; A = sm(A, 6, False); shell("Ao_chi_tiet", A, M_TOP, .005)

# ---------- quần túi hộp ----------
for s in (1, -1):
    d = Vector((-s * .80, .60, 0)); R = Vector((d.y, -d.x, 0)) * 1.0; zc = .36 * Z; q = XY["Pants"]; q = q[(q[:, 0] * s > 0) & (np.abs(q[:, 2] - zc) < .02)]; c = Vector(((q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2, 0)); R = UP.cross(d) * -1
    bv = patch("Quan_chi_tiet", M_PANTS, "Pants", T_PANTS, c + UP * (zc - .085), R, Z_, .120, .160, .0026, puff=.007, it=5); patch("Quan_chi_tiet", M_PANTS, "Pants", bv or T_PANTS, c + UP * (zc + .022), R, Z_, .126, .058, .0030, point=.006, it=4)
    kz = .285 * Z; x_ = float((lambda q: (q[:, 0].min() + q[:, 0].max()) / 2)(XY["Pants"][(XY["Pants"][:, 0] * s > 0) & (np.abs(XY["Pants"][:, 2] - kz) < .02)]))
    for z in (kz + .055, kz - .085): seam(T_PANTS, line((x_ - .062, z), (x_ + .062, z)), M_PANTS, .0035, .0011, "Quan_chi_tiet", "Pants")
seam(T_PANTS, [(.012 - .012 * smooth(.09, 0, t), .535 * Z - t) for t in np.linspace(0, .10, 20)], M_PANTS, .003, .001, "Quan_chi_tiet", "Pants")

# ---------- ủng ----------
Bv = XY["Boots"]; TALL = Bv[:, 2].max() > .16
for s, side in ((1, "Left"), (-1, "Right")):
    q = Bv[Bv[:, 0] * s > 0]; lo = q[q[:, 2] < .075]; c = lo[:, :2].mean(0); u, sv, vt = np.linalg.svd(lo[:, :2] - c, full_matrices=False); f = vt[0] if vt[0][1] < 0 else -vt[0]; l = np.array([-f[1], f[0]]); src = side + "Foot"
    low = q[q[:, 2] < .055]; t, w = (low[:, :2] - c) @ f, (low[:, :2] - c) @ l; ts = np.linspace(t.min(), t.max(), 44); a_, b_ = [], []
    for k in ts: m = np.abs(t - k) < .008; a_.append(w[m].min()); b_.append(w[m].max())
    a_, b_ = np.array(a_), np.array(b_)
    for _ in range(3): a_[1:-1] = (a_[:-2] + 2 * a_[1:-1] + a_[2:]) / 4; b_[1:-1] = (b_[:-2] + 2 * b_[1:-1] + b_[2:]) / 4
    ol = np.array([(x, y) for x, y in zip(ts, b_)] + [(x, y) for x, y in zip(ts[::-1], a_[::-1])]); dd = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[ol, ol[:1]], axis=0), axis=1))]; n = 220; ol = np.array([[np.interp(k, dd, np.r_[ol[:, i], ol[0, i]]) for i in (0, 1)] for k in np.linspace(0, dd[-1], n, endpoint=False)])
    for _ in range(6): ol = (np.roll(ol, 1, 0) + 2 * ol + np.roll(ol, -1, 0)) / 4
    tg = np.roll(ol, -1, 0) - np.roll(ol, 1, 0); nr = np.stack([tg[:, 1], -tg[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]; nr *= np.sign(((ol - ol.mean(0)) * nr).sum()); lug = ((np.arange(n) // 6) % 2).astype(float); rows = []
    for z, off, lg in ((0, -.002, 1), (.0045, .0015, 1), (.0095, .002, 1), (.0100, .0025, 0), (.019, .0035, 0), (.0225, .0045, 0), (.026, .0035, 0), (.030, .001, 0), (.031, -.006, 0)):
        o2 = ol + nr * (off - .0055 * lug * lg)[:, None]; X = c + o2[:, :1] * f + o2[:, 1:] * l; spring = .010 * smooth(.6, 1, (o2[:, 0] - ts[0]) / np.ptp(ts)); rows.append([(x, y, z + sp) for (x, y), sp in zip(X, spring)])
    put("Ung_chi_tiet", grid(rows), SOLE_M, None, src)
    top_ = q[q[:, 2] > (.15 if TALL else .095)]; pt0 = ((top_[:, :2].mean(0)) - c) @ f; pw = (top_[:, :2].mean(0) - c) @ l
    def ridge(th, lat, up_=.0):
        dr = Vector((f[0] * math.cos(th), f[1] * math.cos(th), math.sin(th))); ax_ = f * pt0 + l * (lat + pw * float(smooth(.5, 1.1, th))) + c; pv = Vector((*ax_, .062)); h, nn, _, _ = T_BOOT.ray_cast(pv + dr * .35, -dr, .35); return (h + dr * up_, dr) if h else (None, dr)
    th = np.radians(np.linspace(27, 69 if TALL else 50, 9 if TALL else 6)); fine = np.linspace(th[0] - .06, th[-1] + .05, 40); R_ = [ridge(k, 0, .0008) for k in fine]; R_ = [r for r in R_ if r[0]]
    put("Ung_chi_tiet", ribbon([r[0] for r in R_], [r[1] for r in R_], .0165, .0022), WEB, None, src)
    for s2 in (1, -1):
        R_ = [ridge(k, s2 * .023, .0006) for k in fine]; R_ = [r for r in R_ if r[0]]; put("Ung_chi_tiet", ribbon([r[0] for r in R_], [r[1] for r in R_], .0075, .0030), M_BOOT, None, src)
    for i, k in enumerate(th):
        for (l0, k0), (l1, k1) in ([((-1, k), (1, k))] if i == 0 else [((-1, th[i - 1]), (1, k)), ((1, th[i - 1]), (-1, k))]):
            P = [ridge(k0 + (k1 - k0) * t, (l0 + (l1 - l0) * t) * .021, .0042 + .0022 * math.sin(math.pi * t))[0] for t in np.linspace(0, 1, 9)]; P = [p for p in P if p]
            if len(P) > 3: put("Ung_chi_tiet", tube(P, .0019, 8), LACE, None, src)
        for s2 in (1, -1):
            h, dr = ridge(k, s2 * .0225, .0034)
            if h: me = loft([(-.001, 0, .0036, .0036), (.0010, 0, .0036, .0036), (.0014, 0, .0024, .0024)], 14); me.transform(Matrix.Translation(h) @ dr.to_track_quat("X", "Z").to_matrix().to_4x4()); put("Ung_chi_tiet", me, MET, None, src)
    if not TALL or True:                                                                                                    # nơ dây giày
        h, dr = ridge(th[-1], 0, .007); lt = Vector((*l, 0)); fw = Vector((*f, 0))
        for s2 in (1, -1):
            put("Ung_chi_tiet", tube([h + lt * s2 * .034 * math.sin(a) + (fw * .010 - UP * .022) * (1 - math.cos(a)) * .5 + lt * s2 * .010 * (1 - math.cos(a)) for a in np.linspace(0, 2 * math.pi, 18)], .0018, 7), LACE, None, src); put("Ung_chi_tiet", tube([h, h + lt * s2 * .012 + fw * .012 - UP * .014, h + lt * s2 * .020 + fw * .014 - UP * .038], .0018, 7), LACE, None, src)

# ---------- kính ----------
if cid == "deo_kinh":
    HM = Matrix(SK.M[SK.bi["mixamorig:Head"]].tolist()); ex, ey, ez = body["eye"]; GOLD = m_steel("Gong_kinh", (.30, .235, .15), .24, .1); yf = ey - .0165; face = SK.bvh; pp = []
    def lens(s, r, n=48, y=0): return [Vector((s * (ex + .0015) + r * 1.06 * np.sign(math.cos(a)) * abs(math.cos(a)) ** .9, yf + y + .10 * (abs(s * (ex + .0015) + r * 1.06 * math.cos(a)) ** 2) * 6, ez - .003 + r * .95 * np.sign(math.sin(a)) * abs(math.sin(a)) ** .9)) for a in np.linspace(0, 2 * math.pi, n + 1)]
    LG = bpy.data.materials.new("Trong_kinh"); LG.use_nodes = True; nt = LG.node_tree; nt.nodes.clear(); a, b, mx, fr = (nt.nodes.new("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfGlossy", "MixShader", "LayerWeight")); b.inputs["Roughness"].default_value = .02; fr.inputs[0].default_value = .12
    m_ = nt.nodes.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; m_.inputs[1].default_value = .35; nt.links.new(fr.outputs[0], m_.inputs[0]); nt.links.new(m_.outputs[0], mx.inputs[0]); nt.links.new(a.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    for s in (1, -1):
        pp.append((tube(lens(s, .0222), .00085, 8, 1, (0, 1, .01)), GOLD)); L = lens(s, .0220); me = bpy.data.meshes.new("l"); me.from_pydata([p[:] for p in L[:-1]], [], [list(range(len(L) - 1))]); pp.append((me, LG))
        x1 = ex + .0015 + .0236; e = Vector((s * x1, yf + .10 * x1 ** 2 * 6, ez + .004)); earx = .0755 * H / 1.72; pts = [e, Vector((s * (x1 + .010), e.y + .004, ez + .004)), Vector((s * (earx - .004), ey + .045, ez + .004)), Vector((s * earx, -.052, ez + .005)), Vector((s * (earx + .001), -.040, ez + .001)), Vector((s * earx, -.028, ez - .018))]; pp.append((tube(pts, .0009, 8), GOLD))
        nb = Vector((s * .0098, yf + .008, ez - .008)); pp.append((tube([Vector((s * (ex - .0205), yf + .002, ez - .006)), Vector((s * .0105, yf + .004, ez - .004)), nb], .0005, 6), GOLD)); b_ = loft([(-.0008, 0, .0048, .0026), (.0008, 0, .0048, .0026)], 14); b_.transform(Matrix.Translation(nb) @ Vector((s, -.6, 0)).to_track_quat("X", "Z").to_matrix().to_4x4()); pp.append((b_, LG))
    pp.append((tube([Vector((x, yf + .001 - .0015 * (1 - (x / .0095) ** 2), ez + .001 + .0028 * (1 - (x / .0095) ** 2))) for x in np.linspace(-.0095, .0095, 11)], .0009, 8), GOLD))
    for me, mt in pp: me.transform(HM); put("Kinh", me, mt, None, "Head")

# ---------- gộp mảnh, đưa về tư thế nghỉ, gắn xương ----------
KD = {}
for n in ("Top", "Pants"):
    k = KDTree(len(XY[n])); [k.insert(p, i) for i, p in enumerate(XY[n]) if n == "Pants" or fore[i] < .35]; k.balance(); KD[n] = k
def finish(o, X, W, edge=None):
    W = SK.trim(W); R = SK.unpose(X, W); setco(o.data, R); attr(o.data, "rest_co", R, "FLOAT_VECTOR"); SK.groups(o, W); m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.parent = rig; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
    if edge is not None: attr(o.data, "edge", edge)
    o.cycles.shadow_terminator_geometry_offset = .1
for grp in dict.fromkeys(p[0] for p in PARTS):
    ps = [p for p in PARTS if p[0] == grp]; mats = list(dict.fromkeys(p[2] for p in ps)); V, F, M, E, W = [], [], [], [], []
    for _, me, mt, e, src in ps:
        b = len(V); v = [x.co[:] for x in me.vertices]; V += v; F += [[b + i for i in p.vertices] for p in me.polygons]; M += [mats.index(mt)] * len(me.polygons); E.append(e)
        if src in KD: W.append(np.mean([[WT[src][i] for _, i, _ in KD[src].find_n(p, 4)] for p in v], 1))
        else: w = np.zeros((len(v), len(SK.names)), np.float32); w[:, SK.bi["mixamorig:" + src]] = 1; W.append(w)
    W = np.vstack(W)
    if grp == "Ba_lo":                                       # dây ba lô chỉ theo thân, không theo tay
        W[:, [i for b, i in SK.bi.items() if "Arm" in b or "Hand" in b]] = 0; z_ = W.sum(1) < .05; W[z_] = 0; W[z_, SK.bi["mixamorig:Spine2"]] = 1; W /= W.sum(1)[:, None]
    me = bpy.data.meshes.new(grp); me.from_pydata(V, [], F); me.polygons.foreach_set("material_index", M); [me.materials.append(m) for m in mats]; me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(48)); o = obj(grp, me); finish(o, np.array(V), W, np.concatenate(E)); attr(me, "hemd", np.full(len(V), 9.)); attr(me, "cuffd", np.full(len(V), 9.)); print("NOTE", grp, len(ps), "manh", len(V), "dinh")
R0 = np.zeros(len(tm.vertices) * 3, np.float32); tm.attributes["rest_co"].data.foreach_get("vector", R0); R0 = R0.reshape(-1, 3); cu = getf(tm, "cuffd") < 5; an = np.where(cu, np.arctan2(R0[:, 1] + .02, R0[:, 2] - .95 * 0 - np.interp(np.abs(R0[:, 0]), [0, 1], [0, 0]) - np.median(R0[cu & (getf(tm, "cuffd") < .05)][:, 2])) * .035, np.arctan2(R0[:, 0], -R0[:, 1]) * .165); attr(tm, "ribu", an)
for n, mt, th in (("Top", M_TOP, .0024), ("Pants", M_PANTS, .0022), ("Tee", M_TEE, .0015)):
    o = G[n]; e = np.full(len(XY[n]), 9.); o.data.materials.clear(); o.data.materials.append(mt); W = WT[n]; o.vertex_groups.clear(); finish(o, XY[n], W, e); m = o.modifiers.new("Day_vai", "SOLIDIFY"); m.thickness = th; m.offset = -1
    if n != "Top": attr(o.data, "cuffd", np.full(len(XY[n]), 9.)); zz = XY[n][:, 2]; attr(o.data, "hemd", (zz - zz.min()) if n == "Tee" else np.full(len(zz), 9.))
o = G["Boots"]; o.data.materials.clear(); o.data.materials.append(M_BOOT); W = np.zeros((len(Bv), len(SK.names)), np.float32); sd = Bv[:, 0] > 0; leg = smooth(.12, .20, Bv[:, 2])
for m, S in ((sd, "Left"), (~sd, "Right")): W[m, SK.bi[f"mixamorig:{S}Foot"]] = 1 - leg[m]; W[m, SK.bi[f"mixamorig:{S}Leg"]] = leg[m]
finish(o, Bv, W); o.data.shade_smooth()
# giấu da nằm trong quần áo
far = np.abs(R0[:, 0]).max(); neck_z = R0[getf(tm, "neck") > .5][:, 2].min(); vis = body.vertex_groups.new(name="Da_lo_ra"); show = [int(i) for i, p in zip(SK.ids, SK.P) if abs(p[0]) > far - .09 or (p[2] > .80 * H and abs(p[0]) < .13)]; vis.add(show, 1, "REPLACE")
m = body.modifiers.new("Giau_da", "MASK"); m.vertex_group = "Da_lo_ra"; body.modifiers.move(len(body.modifiers) - 1, 0)
for a, b in (("Top", "Ao_khoac"), ("Pants", "Quan"), ("Tee", "Ao_thun"), ("Boots", "Ung"), ("Hair", "Toc"), ("Eyes", "Mat"), ("Teeth", "Rang"), ("Tongue", "Luoi"), ("Eyelashes", "Long_mi"), ("Body", "Co_the"), ("Rig", "Khung_xuong")): O[a].name = f"{cid}_{b}"
for o in list(O):
    if not o.name.startswith(cid): o.name = f"{cid}_{o.name}"
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, cid + ".blend")); print(f"NOTE total {time.time()-t0:.0f}s")
if "duyet" in args():
    cycles(20); world((.75, .76, .78), .55); area("K", (-1.8, -3, 2.8), (0, 0, 1), 1.2, 120); area("F", (2.5, -3, 1.6), (0, 0, 1), 1.6, 45)
    for i, (l, a, f, w, h) in enumerate((((0, -6.5, 1), (.0, 0, .90), 118, 460, 640), ((.2, -3.0, 1.35), (.02, 0, 1.22), 95, 640, 640), ((-2.2, 5.6, 1.4), (0, 0, .92), 115, 460, 640), ((.25, -1.7, 1.05), (.08, -.2, 1.02), 95, 640, 640))): shoot(camera("a", l, a, f), os.path.join(RENDERS, f"d2_{cid}_{i}.png"), w, h)
