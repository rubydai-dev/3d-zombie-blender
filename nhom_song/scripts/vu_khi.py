"""Đạo cụ: súng trường, katana, shotgun ngắn. Hệ trục riêng: +X = đầu nòng/mũi kiếm, +Z = trên, gốc = chỗ tay cầm chính."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *


def grid(rows, close=True, caps=True):
    """Lưới từ các vòng điểm rows[i][j]."""
    m, k = len(rows), len(rows[0]); V = [tuple(p) for r in rows for p in r]; F = []
    for i in range(m - 1):
        for j in range(k if close else k - 1):
            a, b = i * k + j, i * k + (j + 1) % k; F.append((a, b, b + k, a + k))
    if caps and close: F += [tuple(range(k))[::-1], tuple(range((m - 1) * k, m * k))]
    me = bpy.data.meshes.new("m"); me.from_pydata(V, [], F); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me


def loft(secs, n=28, e=2.0, sub=0):
    """secs: (x, tâm z, nửa cao, nửa rộng[, tâm y]); e = độ vuông của tiết diện. Nội suy mượt nếu sub > 0."""
    S = np.array([(*s, 0)[:5] if len(s) == 4 else s for s in secs], float)
    if sub:
        t = np.r_[0, np.cumsum(np.maximum(np.abs(np.diff(S[:, 0])), 1e-4))]; tt = np.unique(np.r_[np.linspace(0, t[-1], sub), t])
        m = np.gradient(S, t, axis=0); out = []
        for q in tt:
            i = min(max(np.searchsorted(t, q) - 1, 0), len(t) - 2); h = t[i + 1] - t[i]; u = (q - t[i]) / h
            out.append((2*u**3-3*u**2+1)*S[i] + (u**3-2*u**2+u)*h*m[i] + (-2*u**3+3*u**2)*S[i+1] + (u**3-u**2)*h*m[i+1])
        S = np.array(out)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a)
    cy, sz = np.sign(c) * np.abs(c) ** (2 / e), np.sign(s) * np.abs(s) ** (2 / e)
    return grid([[(x, y0 + w * p, z + h * q) for p, q in zip(cy, sz)] for x, z, h, w, y0 in S])


def tube(pts, r, n=10, flat=1.0, up=(0, 0, 1)):
    """Ống dọc theo đường pts; r số hoặc danh sách; flat < 1 = dẹt theo 'up'."""
    P = [Vector(p) for p in pts]; rr = r if hasattr(r, "__len__") else [r] * len(P); rows = []; U = Vector(up)
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = U[i] if hasattr(up[0], "__len__") else U
        s = d.cross(u); s = s.normalized() if s.length > 1e-5 else d.orthogonal().normalized(); w = s.cross(d)
        rows.append([p + s * math.cos(a) * rr[i] + w * math.sin(a) * rr[i] * flat for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    return grid(rows)


def box(c, s, bev=.0015):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=s, verts=bm.verts); bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=3, profile=.6, affect="EDGES")
    me = bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free(); return me


def join(name, parts, angle=35):
    """parts: [(mesh, vật liệu)] -> một object, có rest_co."""
    mats = []; V, F, M = [], [], []
    for me, mt in parts:
        if mt not in mats: mats.append(mt)
        b = len(V); V += [v.co[:] for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons]; M += [mats.index(mt)] * len(me.polygons)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set("material_index", M)
    for m in mats: me.materials.append(m)
    me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); attr(me, "rest_co", V, "FLOAT_VECTOR")
    return obj(name, me)


def m_wood(name="Go", a=(.150, .052, .020), b=(.055, .018, .008)):
    g = Mat(name); gr = g.noise(9, 6, .65, g.scaled((1.2, 14, 14))); f = g.noise(60, 4, .7, g.scaled((.8, 16, 16)))
    c = g.mix(a, b, g.ramp(gr, .35, .68)); c = g.mix(c, (.03, .010, .005), g.m("MULTIPLY", g.ramp(f, .52, .75), .6)); c = g.mix(c, (.21, .10, .05), g.m("MULTIPLY", g.ramp(g.noise(35), .58, .8), .5))
    return g.out(c, g.ramp(g.noise(50), .3, .7, .30, .46), g.m("MULTIPLY", f, .00025), Coat_Weight=.25, Coat_Roughness=.25)


def m_steel(name="Thep", a=(.030, .031, .034), rough=.34, wear=.5):
    g = Mat(name); n = g.noise(70); w = g.ramp(g.noise(28, 7, .7), .60, .78, 0, wear)
    return g.out(g.mix(a, (.17, .165, .155), w), g.ramp(n, .3, .7, rough - .06, rough + .12), g.m("MULTIPLY", g.noise(900, 2), .00003), Metallic=.92)


def m_plain(name, c, r, bump=.0002, sc=300, **k):
    g = Mat(name); n = g.noise(sc, 4); return g.out(g.mix(c, tuple(x * .55 for x in c), g.ramp(g.noise(30), .4, .75)), r, g.m("MULTIPLY", n, bump), **k)


def sung_truong():
    W, S, R = m_wood(), m_steel(), m_plain("Cao_su", (.018, .017, .016), .75); br = m_steel("Thep_sang", (.28, .27, .26), .28, .2); P = []
    P.append((loft([(-.325, -.052, .062, .0195), (-.27, -.046, .056, .0205), (-.19, -.036, .045, .020), (-.11, -.024, .033, .0185), (-.055, -.012, .0235, .0165), (0, -.004, .0205, .0165),
                    (.045, -.002, .023, .019), (.09, -.002, .026, .0225), (.20, -.002, .025, .0225), (.30, 0, .0205, .0195), (.40, .002, .0175, .0175), (.455, .004, .013, .014), (.462, .005, .008, .009)], 32, 2.5, 70), W))
    P.append((loft([(-.345, -.053, .061, .019), (-.323, -.052, .063, .0200)], 32, 2.5), R))
    P.append((loft([(.035, .024, .010, .011), (.05, .026, .0145, .0150), (.20, .026, .0150, .0155), (.235, .026, .0140, .0145), (.245, .026, .013, .013)], 28, 2.6), S))
    P.append((loft([(.24, .026, .0125, .0125), (.30, .026, .0105, .0105), (.40, .026, .0088, .0088), (.695, .026, .0074, .0074), (.698, .026, .0066, .0066)], 24), S))
    P.append((loft([(.6985, .026, .0042, .0042), (.6992, .026, .0042, .0042)], 16), R))
    P.append((loft([(-.012, .029, .0085, .0085), (.04, .029, .0095, .0095)], 20), br))                                            # khóa nòng
    P.append((tube([(.012, -.006, .030), (.010, -.022, .026), (.004, -.040, .012), (-.002, -.052, -.002)], [.0045, .0042, .0038, .0045], 12), br))
    P.append((loft([(-.013, -.008, .0085, .0085, -.055), (-.009, -.008, .0105, .0105, -.055), (-.001, -.008, .0112, .0112, -.055), (.008, -.008, .0085, .0085, -.055)], 16), br))
    P.append((tube([(.030, 0, -.022), (.034, 0, -.046), (.055, 0, -.054), (.085, 0, -.053), (.104, 0, -.040), (.108, 0, -.022)], .0042, 10, .45, (0, 0, 1)), S))
    P.append((tube([(.075, 0, -.018), (.072, 0, -.030), (.066, 0, -.041)], [.0035, .003, .0022], 10), br)); P.append((box((.15, 0, -.030), (.085, .026, .012)), S))
    P.append((box((.31, 0, .040), (.034, .010, .008)), S)); P.append((box((.322, 0, .046), (.004, .012, .010), .0008), S))
    P.append((loft([(.655, .026, .0105, .0105), (.690, .026, .0105, .0105)], 20), S)); P.append((box((.673, 0, .043), (.022, .0028, .016), .001), S))
    P.append((loft([(.405, .011, .021, .0185), (.420, .011, .021, .0185)], 28, 2.4), S))                                            # đai ốp nòng
    P.append((tube([(-.26, 0, -.100), (-.262, 0, -.112), (-.250, 0, -.118), (-.238, 0, -.110), (-.240, 0, -.098)], .002, 8), S))
    return join("Sung_truong", P), dict(muzzle=.70, r=.019, fore=.26)


def katana():
    K = m_plain("Vo_kiem", (.010, .009, .009), .22, .00004, 200, Coat_Weight=.7, Coat_Roughness=.12); H = m_plain("Day_quan", (.014, .013, .014), .82, .0003, 900)
    sk = m_plain("Da_ca", (.20, .175, .13), .6, .0005, 700); br = m_steel("Dong", (.115, .075, .035), .38, .5); S = m_steel("Tsuba", (.024, .023, .022), .42, .5)
    z = lambda x: -.075 * (x + .02) ** 2; P = []
    xs = np.linspace(.004, .69, 34); P.append((loft([(x, z(x), .0190 - .0035 * max(x, 0) / .69, .0125 - .002 * x) for x in xs], 26, 2.3), K))
    for x0, l in ((.004, .012), (.672, .030)): P.append((loft([(x, z(x), .0200 - .0033 * x / .69, .0136 - .002 * x) for x in np.linspace(x0, x0 + l, 4)], 26, 2.3), br))
    P.append((loft([(-.006, 0, .036, .034), (-.0045, 0, .038, .036), (-.0005, 0, .038, .036), (.001, 0, .036, .034)], 40, 2.5), S))
    P.append((loft([(x, z(x), .0165, .0115) for x in np.linspace(-.262, -.010, 14)], 24, 2.3), sk))
    P.append((loft([(-.022, 0, .0185, .0135), (-.006, 0, .0195, .0145)], 26, 2.3), br)); P.append((loft([(-.276, z(-.27), .0150, .0105), (-.272, z(-.27), .0185, .0132), (-.248, z(-.25), .0188, .0134)], 26, 2.3), br))
    for ph in (0, math.pi):                                                   # dây quấn chuôi bắt chéo
        for sg in (1, -1):
            pts, ups = [], []
            for t in np.linspace(0, 1, 170):
                x = -.247 + .224 * t; a = sg * (t * 6.0 * 2 * math.pi) + ph; bulge = 1 + .05 * math.cos(2 * a) * sg
                pts.append((x, .0132 * bulge * math.cos(a), z(x) + .0180 * bulge * math.sin(a))); ups.append((0, math.cos(a) / .0132, math.sin(a) / .018))
            P.append((ribbon(pts, ups, .0058, .0011), H))
    P.append((box((.105, .0145, z(.1)), (.022, .010, .012), .003), K))
    for k in range(7): P.append((loft([(.085 + k * .006 - .0032, z(.09), .0215, .0155), (.085 + k * .006, z(.09), .0232, .0172), (.085 + k * .006 + .0032, z(.09), .0215, .0155)], 26, 2.3), H))   # sageo quấn
    return join("Katana", P), dict(muzzle=.70, r=.017, fore=0)


def ribbon(pts, ups, hw, th):
    """Dải dẹt: nửa rộng hw, dày th, pháp tuyến ups."""
    P = [Vector(p) for p in pts]; rows = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = Vector(ups[i]); u = (u - d * u.dot(d)).normalized(); s = d.cross(u); w = hw[i] if hasattr(hw, "__len__") else hw
        rows.append([p + s * w * a + u * th * b for a, b in ((-1, 0), (-1, .7), (-.88, 1), (0, 1.12), (.88, 1), (1, .7), (1, 0), (.8, -.1), (-.8, -.1))])
    return grid(rows)


def shotgun():
    S, W, R = m_steel(), m_wood(), m_plain("Nhua_den", (.020, .020, .021), .55, .0004, 900); br = m_steel("Thep_sang", (.22, .21, .20), .3, .2); P = []
    P.append((loft([(-.040, .036, .017, .012), (-.030, .040, .026, .0155), (.02, .040, .028, .0165), (.135, .040, .028, .0165), (.145, .040, .024, .0155)], 28, 4.5), S))
    g = [(-.004, 0, .022), (-.016, 0, -.010), (-.030, 0, -.045), (-.042, 0, -.080), (-.046, 0, -.092)]; rows = []                 # báng súng ngắn
    for (x, _, zc), (hx, hy) in zip(g, ((.024, .0145), (.021, .0155), (.0205, .0165), (.021, .0165), (.020, .0145))):
        a = np.linspace(0, 2 * np.pi, 28, endpoint=False); rows.append([(x + hx * np.sign(math.cos(q)) * abs(math.cos(q)) ** .8, hy * np.sign(math.sin(q)) * abs(math.sin(q)) ** .8, zc) for q in a])
    P.append((grid(rows), R))
    P.append((tube([(.016, 0, .014), (.020, 0, -.008), (.040, 0, -.016), (.066, 0, -.012), (.074, 0, .012)], .0045, 10, .5), S)); P.append((tube([(.044, 0, .014), (.041, 0, .002), (.034, 0, -.008)], [.0035, .003, .002], 10), br))
    P.append((loft([(.14, .054, .0118, .0118), (.395, .054, .0112, .0112), (.398, .054, .0104, .0104)], 24), S)); P.append((loft([(.3982, .054, .0085, .0085), (.3988, .054, .0085, .0085)], 20), R))
    P.append((loft([(.14, .026, .0112, .0112), (.355, .026, .0112, .0112), (.360, .026, .0125, .0125), (.374, .026, .0125, .0125), (.377, .026, .010, .010)], 24), S))
    fs = [(.185, .024, .017, .0165)]
    for k in range(9): fs += [(.194 + k * .013, .024, .0215, .0205), (.1985 + k * .013, .024, .0195, .0188)]
    P.append((loft(fs + [(.315, .024, .0205, .0195), (.322, .024, .016, .0155)], 30, 2.6), W)); P.append((box((.365, 0, .040), (.014, .020, .030), .002), S))
    P.append((loft([(.384, .0675, .0028, .0028), (.390, .0675, .0028, .0028)], 12), br)); P.append((box((.075, -.0162, .046), (.060, .0025, .020), .001), br))
    for x in (.0, .11): P.append((tube([(x, -.0185, .026), (x, .0185, .026)], .003, 12), br))
    P.append((box((.05, 0, .0695), (.17, .010, .004), .001), S))
    return join("Shotgun", P), dict(muzzle=.40, r=.019, fore=.25)


BUILD = dict(to_con=sung_truong, dan_anh=katana, deo_kinh=shotgun)
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); cycles(24); world((.6, .6, .62), .7); area("K", (-.5, -1.5, 1.5), (0, 0, 0), 1, 40)
    for i, f in enumerate((sung_truong, katana, shotgun)): f()[0].location.z = -.24 * i
    shoot(camera("c", (.2, -1.9, -.1), (.2, 0, -.25), 62), os.path.join(RENDERS, "vu_khi.png"), 1300, 800)
