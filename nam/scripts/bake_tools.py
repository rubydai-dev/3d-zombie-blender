"""Công cụ numpy: noise 3D và raster hóa UV -> tọa độ 3D."""
import numpy as np, bpy
LAT = np.random.default_rng(3).random((64, 64, 64)).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(p, freq, octaves=3):
    p = np.asarray(p, np.float32); out = np.zeros(len(p), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        q = p * np.asarray(freq, np.float32) * 2 ** o + 17.3 * (o + 1); i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f); r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    r = r + (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2]) * LAT[(i[:, 0] + dx) & 63, (i[:, 1] + dy) & 63, (i[:, 2] + dz) & 63]
        out += amp * r; tot += amp; amp *= .5
    return out / tot


def raster(me, P, uvname, RES, pad=3):
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[uvname].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * RES
    pos = np.zeros((RES, RES, 3), np.float32); state = np.zeros((RES, RES), np.uint8)
    for p in me.polygons:
        L, V = list(p.loop_indices), list(p.vertices)
        for k in range(1, len(L) - 1):
            A, B, C = uv[L[0]], uv[L[k]], uv[L[k + 1]]
            x0 = max(int(min(A[0], B[0], C[0])) - pad, 0); y0 = max(int(min(A[1], B[1], C[1])) - pad, 0)
            x1 = min(int(max(A[0], B[0], C[0])) + pad + 1, RES); y1 = min(int(max(A[1], B[1], C[1])) + pad + 1, RES)
            den = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
            if abs(den) < 1e-6 or x1 <= x0 or y1 <= y0:
                continue
            X = np.arange(x0, x1)[None, :] + .5; Y = np.arange(y0, y1)[:, None] + .5
            w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / den
            w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / den; w0 = 1 - w1 - w2
            m = np.minimum(np.minimum(w0, w1), w2); e = pad * max(np.hypot(*(B - A)), np.hypot(*(C - B)), np.hypot(*(A - C))) / abs(den)
            st = state[y0:y1, x0:x1]; put = ((m >= 0) & (st < 2)) | ((m >= -e) & (st == 0))
            if put.any():
                q = w0[..., None] * P[V[0]] + w1[..., None] * P[V[k]] + w2[..., None] * P[V[k + 1]]
                pos[y0:y1, x0:x1][put] = q[put]; st[put] = np.where(m[put] >= 0, 2, 1)
    idx = np.flatnonzero(state)
    return idx, pos.reshape(-1, 3)[idx]


def save_png(path, RES, idx, chans):
    a = np.zeros((RES * RES, 4), np.float32); a[:, 3] = 1
    for i, c in enumerate(chans):
        a[idx, i] = c
    im = bpy.data.images.new("tmp", RES, RES, alpha=False, is_data=True); im.pixels.foreach_set(a.ravel())
    im.file_format = "PNG"; im.filepath_raw = path; im.save(); bpy.data.images.remove(im)


def coords(me):
    a = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)
