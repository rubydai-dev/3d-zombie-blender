"""Giai đoạn (b), bước 1: tính mask 4K (gân, máu, vết cắn, môi, quầng mắt) theo tọa độ 3D của da.
Kết quả: textures/mask_a.png, mask_b.png, height.exr và blend/b0_shape.blend
"""
import bpy, os, sys, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils.bvhtree import BVHTree

# ---------- CHỈNH Ở ĐÂY ----------
RES = 4096
SEED = 7
BITE_SIDE = 1          # 1 = cẳng tay trái của nhân vật, -1 = tay phải
BITE_ALONG = 0.40      # vị trí trên cánh tay: 0 = đầu ngón tay, 1 = vai
BITE_SIZE = (0.027, 0.018)   # bán trục vết cắn (dọc tay, ngang tay), mét
MOUTH_BLOOD = 0.8      # 0 = không máu quanh miệng
VEIN_DENSITY = 0.8
CLAVICLE = 0.0035      # độ nổi xương đòn, mét
# ---------------------------------
random.seed(SEED); rng = np.random.default_rng(SEED)
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "a_body_face.blend"))
body = bpy.data.objects["Zombie_Body"]
me = body.data
co = body_coords(body)
P = np.zeros((len(me.vertices), 3), np.float32)
for i, c in co.items():
    P[i] = c
polys = [p for p in me.polygons if all(i in co for i in p.vertices)]
tris = [(p.vertices[0], p.vertices[k], p.vertices[k + 1]) for p in polys for k in range(1, len(p.vertices) - 1)]
bvh = BVHTree.FromPolygons([Vector(p) for p in P], tris)
slot = {m.name.split(".")[-1]: i for i, m in enumerate(me.materials)}


def verts_of(s):
    return P[sorted({v for p in polys if p.material_index == slot[s] for v in p.vertices})]


lips = verts_of("lips")
mouth = lips.mean(0); cornL = lips[lips[:, 0].argmax()]; cornR = lips[lips[:, 0].argmin()]
eo = next(o for o in bpy.data.objects if "high-poly" in o.name)
ev = np.array([v.co[:] for v in eo.data.vertices], np.float32)
eyeL, eyeR = ev[ev[:, 0] > 0].mean(0), ev[ev[:, 0] < 0].mean(0)
top = P[:, 2].max()
print("NOTE mouth", mouth, "eyes", eyeL, eyeR)


def snap(p):
    loc, nor, _, _ = bvh.find_nearest(Vector(p))
    return loc, nor


def shoot(origin, direction):
    loc, nor, _, _ = bvh.ray_cast(Vector(origin), Vector(direction).normalized())
    return loc, nor


# vết cắn: lấy tâm lát cắt ngang cẳng tay, bắn tia từ phía trước-ngoài vào
arm = P[P[:, 0] * BITE_SIDE > 0.20]; atip = arm[(arm[:, 0] * BITE_SIDE).argmax()]
ash = np.array([.16 * BITE_SIDE, 0, mouth[2] - .16]); aax = (ash - atip) / np.linalg.norm(ash - atip)
at_ = (arm - atip) @ aax; sec = arm[np.abs(at_ - BITE_ALONG * np.linalg.norm(ash - atip)) < .012]
ac = (sec.min(0) + sec.max(0)) / 2; ARM = Vector(aax)
bdir = Vector((BITE_SIDE * .45, -1, .35)); bdir = (bdir - ARM * bdir.dot(ARM)).normalized()
bc, bn = shoot(Vector(ac) + bdir * .15, -bdir)
bn = bn if bn.dot(bdir) > 0 else -bn
bu = (ARM - bn * ARM.dot(bn)).normalized(); bv = bn.cross(bu).normalized()
print("NOTE bite", bc, bn)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


LAT = rng.random((64, 64, 64)).astype(np.float32)


def noise(p, freq, octaves=3):
    """Value noise 3D 0..1"""
    out = np.zeros(len(p), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        q = p * freq * 2 ** o + 17.3 * o; i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f)
        r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    r = r + w * LAT[(i[:, 0] + dx) & 63, (i[:, 1] + dy) & 63, (i[:, 2] + dz) & 63]
        out += amp * r; tot += amp; amp *= 0.5
    return out / tot


# ---------- Hình khối: xương đòn + lõm vết cắn (shape key) ----------
delta = np.zeros_like(P)
nrm = np.array([v.normal[:] for v in me.vertices], np.float32)
sh_z = mouth[2] - 0.155; clav = []
for s in (1, -1):
    a, _ = shoot((0.020 * s, -0.5, sh_z), (0, 1, 0)); b, _ = shoot((0.135 * s, -0.5, sh_z + 0.022), (0, 1, 0))
    if a is None or b is None:
        continue
    a, b = np.array(a), np.array(b); ab = b - a; clav.append((a, b))
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); q = P - (a + t[:, None] * ab); d = np.linalg.norm(q, axis=1)
    delta += nrm * (CLAVICLE * np.exp(-(d / 0.010) ** 2))[:, None]
    up = P - (a + t[:, None] * ab) - np.array([0, 0, 0.024]); d2 = np.linalg.norm(up, axis=1)
    delta -= nrm * (CLAVICLE * 1.1 * np.exp(-(d2 / 0.015) ** 2))[:, None]
r = P - np.array(bc); ell = np.sqrt((r @ np.array(bu) / BITE_SIZE[0]) ** 2 + (r @ np.array(bv) / BITE_SIZE[1]) ** 2)
near = (np.linalg.norm(r, axis=1) < 0.05) & (r @ np.array(bn) > -.022)   # không ăn sang mặt bên kia cánh tay
delta -= nrm * (near * 0.0035 * np.exp(-(ell / 0.75) ** 2))[:, None]
sk = body.shape_key_add(name="zombie_shape", from_mix=False)
basis = me.shape_keys.reference_key
for i in co:
    sk.data[i].co = basis.data[i].co + Vector(delta[i])
sk.value = 1.0

# ---------- Raster hóa UV -> tọa độ 3D ----------
uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * RES
pos = np.zeros((RES, RES, 3), np.float32); state = np.zeros((RES, RES), np.uint8); sl = np.zeros((RES, RES), np.uint8)
for p in polys:
    L = list(p.loop_indices); V = list(p.vertices)
    for k in range(1, len(L) - 1):
        A, B, C = uv[L[0]], uv[L[k]], uv[L[k + 1]]
        x0, y0 = np.floor(np.minimum(np.minimum(A, B), C) - 3).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(A, B), C) + 3).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, RES), min(y1, RES)
        den = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
        if abs(den) < 1e-6 or x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / den
        w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / den; w0 = 1 - w1 - w2
        m = np.minimum(np.minimum(w0, w1), w2)
        e = 3.0 * max(np.linalg.norm(B - A), np.linalg.norm(C - B), np.linalg.norm(A - C)) / abs(den)
        st = state[y0:y1, x0:x1]
        put = ((m >= 0) & (st < 2)) | ((m >= -e) & (st == 0))
        if not put.any():
            continue
        q = w0[..., None] * P[V[0]] + w1[..., None] * P[V[k]] + w2[..., None] * P[V[k + 1]]
        pos[y0:y1, x0:x1][put] = q[put]; st[put] = np.where(m[put] >= 0, 2, 1); sl[y0:y1, x0:x1][put] = p.material_index
idx = np.flatnonzero(state); T = pos.reshape(-1, 3)[idx]; S = sl.ravel()[idx]
print("NOTE texels", len(idx))

# băm ô 4 mm để tra nhanh
CELL = 0.004; org = T.min(0) - CELL * 2; dims = np.ceil((T.max(0) - org) / CELL).astype(np.int64) + 3
key = lambda c: (c[..., 0] * dims[1] + c[..., 1]) * dims[2] + c[..., 2]
K = key(np.floor((T - org) / CELL).astype(np.int64)); order = np.argsort(K, kind="stable"); Ks = K[order]
OFF = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)])


def stamp(dst, points, radii, strengths, halo=1.0):
    """dst = max(dst, strength*exp(-(d/r)^2)) quanh từng điểm; r tối đa ~2 mm"""
    for p, r, s in zip(points, radii, strengths):
        ks = key(np.floor((np.array(p) - org) / CELL).astype(np.int64) + OFF)
        lo, hi = np.searchsorted(Ks, ks), np.searchsorted(Ks, ks, side="right")
        c = np.concatenate([order[a:b] for a, b in zip(lo, hi)])
        if len(c):
            d2 = ((T[c] - np.array(p, np.float32)) ** 2).sum(1)
            dst[c] = np.maximum(dst[c], s * np.exp(-d2 / (r * halo) ** 2))


def walk(p, d, length, r, s, out, wander=0.42, branch=0.12, depth=0, step=0.0009, pull=None):
    p, n = snap(p); d = Vector(d).normalized(); d0 = d.copy(); n0 = int(length / step); turn = 0.0
    for i in range(n0):
        turn = turn * 0.85 + random.gauss(0, wander) * 0.20
        d = (d - n * d.dot(n)).normalized()
        d = (d + n.cross(d) * turn + d0 * 0.07 + (Vector(pull) * 0.06 if pull else Vector())).normalized()
        p, n = snap(p + d * step); f = 1 - i / n0
        out.append((p[:], r * (0.45 + 0.55 * f), s * (0.35 + 0.65 * min(1, f * 1.6))))
        if depth < 3 and random.random() < branch * step / 0.002 and i > 5:
            a = random.choice((-1, 1)) * random.uniform(0.35, 0.75)
            walk(p, d + n.cross(d) * a, length * f * random.uniform(.35, .7), r * 0.68, s * 0.85, out, wander, branch, depth + 1, step, pull)


veins = []
for s in (1, -1):
    e = Vector(eyeL if s > 0 else eyeR); out = Vector((s, 0, 0)); up = Vector((0, 0, 1))
    temple = e + Vector((0.040 * s, 0.03, 0.012))
    jobs = [(temple, up + out * .2, .085, .0011, .9), (temple + up * -.01, up * .7 + Vector((0, 1, 0)), .08, .0010, .8),
            (e + Vector((.018 * s, -.02, .028)), up + out * .25, .06, .0008, .65),
            (e + Vector((.012 * s, -.02, -.022)), -up + out * .6, .05, .0007, .7),
            (e + Vector((.030 * s, 0, -.018)), -up + out * .2, .055, .0008, .7),
            (e + Vector((-.008 * s, -.02, -.020)), -up + out * .3, .035, .0006, .55),
            (Vector((.045 * s, mouth[1] + .02, mouth[2] - .01)), -up + out * .4, .06, .0009, .7),
            (Vector((.050 * s, mouth[1] + .07, mouth[2] - .055)), -up + Vector((0, -.25, 0)), .12, .0017, .9),
            (Vector((.040 * s, mouth[1] + .05, mouth[2] - .060)), -up, .10, .0012, .75),
            (Vector((.06 * s, -.1, mouth[2] - .17)), -up + out * .7, .15, .0014, .6),
            (Vector((.10 * s, -.1, mouth[2] - .18)), -up, .13, .0012, .5)]
    # tay: đi theo hướng cổ tay -> khuỷu
    side = P[(P[:, 0] * s) > 0.30]; tip = side[(side[:, 0] * s).argmax()]; sh = np.array([.20 * s, tip[1] * .3, mouth[2] - .20])
    ax = Vector(sh - tip).normalized()
    for k in range(3):
        jobs.append((Vector(tip) + ax * (.09 + .025 * k) + Vector((random.uniform(-.02, .02), -.03 if k % 2 else .03, .02)), ax, .24, .0016, .75))
    for k in range(4):   # bàn chân, cẳng chân
        jobs.append((Vector((.12 * s + random.uniform(-.03, .03), -.10, .07)), up, .22, .0015, .55))
    for p, d, L, r, a in jobs:
        for _ in range(max(1, round(VEIN_DENSITY))):
            walk(p, d, L, r, a, veins)
print("NOTE vein points", len(veins))
N = len(T); vein = np.zeros(N, np.float32); halo = np.zeros(N, np.float32)
vp, vr, vs = zip(*veins)
stamp(vein, vp, vr, vs); stamp(halo, vp[::2], vr[::2], vs[::2], halo=2.2)
vein = np.clip(.72 * vein + .38 * halo, 0, 1)

# ---------- Máu khô ----------
blood = np.zeros(N, np.float32); face = np.flatnonzero(np.linalg.norm(T - mouth, axis=1) < 0.10); F = T[face]
n1, n2 = noise(F, 90, 4), noise(F, 420, 3)
dl = np.full(len(F), 9., np.float32)
for v in lips[::2]:
    dl = np.minimum(dl, np.linalg.norm(F - v, axis=1))
below = smooth(.012, -.012, F[:, 2] - mouth[2])
reach = .0015 + .0085 * below * (.55 + .9 * noise(F, 28, 2))
edge = reach * (0.25 + 1.5 * n1) - dl
m = smooth(-.0015, .004, edge) * smooth(.40, .60, .50 * n2 + .50 * n1 + .10 * below)
onlip = smooth(.0025, .0, dl)
blood[face] = MOUTH_BLOOD * m * (.95 - .80 * onlip * smooth(.66, .46, n1))
drips = []
down = Vector((0, 0, -1))
for c, L, r in ((cornL, .046, .0015), ((mouth[0] - .004, mouth[1], mouth[2] - .008), .019, .0012)):
    walk(Vector(c) + Vector((0, -.012, -.006)), down, L, r, .95 * MOUTH_BLOOD, drips, wander=.05, branch=0, pull=(0, 0, -3))
for k in range(10):
    a = random.uniform(-.9, .9)
    walk(bc + bv * a * BITE_SIZE[1] - bu * BITE_SIZE[0] * .75, -bu, random.uniform(.04, .13), random.uniform(.0011, .0020), .95, drips, wander=.05, branch=0, pull=-ARM * 3)      # máu chảy về phía bàn tay
dp, dr, ds = zip(*drips); dv = np.zeros(N, np.float32); stamp(dv, dp, dr, ds)
dv = smooth(.25, .75, dv); act = np.flatnonzero(dv > 0); dv[act] *= (.72 + .28 * smooth(.35, .55, noise(T[act], 330, 3)))
blood = np.maximum(blood, dv)

# ---------- Vết cắn ----------
flesh = np.zeros(N, np.float32); height = np.zeros(N, np.float32); bruise = np.zeros(N, np.float32)
W = np.flatnonzero(np.linalg.norm(T - np.array(bc), axis=1) < 0.075); Q = T[W]; r = Q - np.array(bc)
U, V_ = r @ np.array(bu) / BITE_SIZE[0], r @ np.array(bv) / BITE_SIZE[1]
wa, wb, wc = noise(Q, 130, 4), noise(Q, 500, 3), noise(Q, 45, 3)
deep = smooth(.018, .030, -(r @ np.array(bn))) * 4                     # loại mặt bên kia cánh tay
rad = np.sqrt(U ** 2 + V_ ** 2) + (wa - .5) * .75 + deep
core = smooth(.80, .62, rad)                      # mảng da bị giật mất
teeth = np.zeros(len(W), np.float32)
for arc in (1, -1):                               # hai cung răng
    for k in range(8):
        a = math.radians(-68 + k * 136 / 7 + random.uniform(-5, 5)); rr = random.uniform(1.10, 1.24)
        tu, tv = rr * math.sin(a), arc * rr * math.cos(a)
        ca, sa = math.cos(a * arc), math.sin(a * arc); du, dv2 = (U - tu) * BITE_SIZE[0], (V_ - tv) * BITE_SIZE[1]
        x, y = du * ca - dv2 * sa, du * sa + dv2 * ca; w_, h_ = random.uniform(.0022, .0031), random.uniform(.0013, .0021)
        teeth = np.maximum(teeth, random.uniform(.7, 1) * np.exp(-((x / w_) ** 2 + (y / h_) ** 2) ** 1.6))
teeth *= deep < .5
flesh[W] = np.maximum(core, smooth(.35, .7, teeth))
rim = np.exp(-((rad - .90) / .13) ** 2)
height[W] = -.0036 * core * (.85 + .3 * wb) - .0024 * teeth + .0013 * rim + .0008 * core * (wa - .5) * 4
bruise[W] = np.clip(1.15 * np.exp(-(np.maximum(rad - .7, 0) / 1.05) ** 2) * (.55 + .8 * wc), 0, 1)
blood[W] = np.maximum(blood[W], smooth(1.55, .95, rad + (wb - .5) * .9) * smooth(.36, .55, .5 * wa + .5 * wb) * .9)

for a, b in clav:                                 # xương đòn
    c = np.flatnonzero(np.linalg.norm(T - (a + b) / 2, axis=1) < .12); ab = b - a
    t = ((T[c] - a) @ ab) / (ab @ ab); tc = np.clip(t, 0, 1)
    q = T[c] - (a + tc[:, None] * ab); q[:, 2] -= .005 * np.sin(tc * 2 * np.pi); d = np.linalg.norm(q, axis=1)
    q2 = q - np.array([0, 0, .019]); d2 = np.linalg.norm(q2 * np.array([.8, .5, 1]), axis=1)
    height[c] += .0048 * np.exp(-(d / .0075) ** 2) * (.6 + .4 * np.cos(tc * np.pi)) - .0036 * np.exp(-(d2 / .013) ** 2)

# ---------- Quầng mắt, môi, móng ----------
sock = np.zeros(N, np.float32)
for e in (eyeL, eyeR):
    d = (T - (e + np.array([0, -.012, -.004]))) / np.array([.026, .03, .019]); d = np.linalg.norm(d, axis=1)
    sock = np.maximum(sock, np.exp(-(d / 1.05) ** 4))
lip = np.zeros(N, np.float32); lip[S == slot["lips"]] = 1
nail = np.isin(S, [slot["fingernails"], slot["toenails"]]).astype(np.float32)


def full(v):
    a = np.zeros(RES * RES, np.float32); a[idx] = v
    return a.reshape(RES, RES)


def blur(a, k):
    w = full(1.0)
    for ax in (0, 1):
        n = sum(np.roll(a, s, ax) for s in range(-k, k + 1)); m = sum(np.roll(w, s, ax) for s in range(-k, k + 1))
        a, w = n / np.maximum(m, 1e-6), (m > 0).astype(np.float32)
    return a


def save(name, chans, fmt="PNG"):
    im = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=fmt != "PNG", is_data=True)
    a = np.ones((RES, RES, 4), np.float32)
    for i, c in enumerate(chans):
        a[..., i] = c
    im.pixels.foreach_set(a.ravel()); im.file_format = fmt
    im.filepath_raw = os.path.join(ROOT, "textures", name + (".png" if fmt == "PNG" else ".exr"))
    if fmt == "PNG":
        im.save()
    else:   # EXR half-float nén ZIP cho nhẹ
        s = bpy.context.scene.render.image_settings; old = (s.file_format, s.color_depth)
        s.file_format, s.color_depth, s.exr_codec = "OPEN_EXR", "16", "ZIP"
        im.save_render(im.filepath_raw); s.file_format = old[0]
    bpy.data.images.remove(im)


save("mask_a", (full(vein), full(blood), full(bruise)))
save("mask_b", (blur(full(lip), 5), full(flesh), full(sock)))
hh = full(height); save("height", (hh * 100 + .5, full(nail), hh * 0), "OPEN_EXR")
# tọa độ nghỉ, để noise trong shader không trượt khi nhân vật cử động
at = me.attributes.new("rest_co", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", P.ravel())
body["bite_center"], body["bite_normal"] = bc[:], bn[:]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "b0_shape.blend"))
