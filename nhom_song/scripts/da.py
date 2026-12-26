"""Trọng số xương (LBS) dạng numpy: đưa điểm từ tư thế nghỉ sang dáng và ngược lại."""
from lib import *


class Skin:
    def __init__(s, body, rig):
        s.rig = rig; s.names = [b.name for b in rig.data.bones]; s.bi = {b: i for i, b in enumerate(s.names)}; me = body.data
        gi = body.vertex_groups["body"].index; s.ids = [v.index for v in me.vertices if any(g.group == gi for g in v.groups)]; mp = {i: n for n, i in enumerate(s.ids)}
        R = np.zeros(len(me.vertices) * 3, np.float32); me.attributes["rest_co"].data.foreach_get("vector", R); s.P = R.reshape(-1, 3)[s.ids]
        gn = {g.index: g.name for g in body.vertex_groups}; s.W = np.zeros((len(s.ids), len(s.names)), np.float32)
        for n, i in enumerate(s.ids):
            for g in me.vertices[i].groups:
                k = s.bi.get(gn[g.group])
                if k is not None: s.W[n, k] = g.weight
        s.W /= np.maximum(s.W.sum(1), 1e-6)[:, None]
        s.F = [[mp[i] for i in p.vertices] for p in me.polygons if all(i in mp for i in p.vertices)]
        s.T = np.array([(f[0], f[k], f[k + 1]) for f in s.F for k in range(1, len(f) - 1)]); s.bvh = BVHTree.FromPolygons([Vector(p) for p in s.P], s.T.tolist())
        s.M = np.array([np.array(rig.matrix_world @ rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted()) for b in s.names], np.float64)

    def weights(s, P):
        out = np.zeros((len(P), len(s.names)), np.float32)
        for n, p in enumerate(P):
            loc, _, f, _ = s.bvh.find_nearest(Vector(p)); t = s.T[f]; a, b, c = s.P[t]; v0, v1, v2 = b - a, c - a, np.array(loc) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-20
            v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1 - v); out[n] = (1 - v - w) * s.W[t[0]] + v * s.W[t[1]] + w * s.W[t[2]]
        return out

    def trim(s, W):
        k = np.argsort(-W, 1)[:, :4]; o = np.zeros_like(W); np.put_along_axis(o, k, np.take_along_axis(W, k, 1), 1); o = np.round(o, 3); return o / o.sum(1)[:, None]

    def blend(s, W): return np.einsum("nb,bij->nij", W.astype(np.float64), s.M)
    def pose(s, P, W): M = s.blend(W); return (np.einsum("nij,nj->ni", M[:, :3, :3], P) + M[:, :3, 3]).astype(np.float32)
    def unpose(s, P, W): M = s.blend(W); return np.linalg.solve(M[:, :3, :3], (P - M[:, :3, 3])[..., None])[..., 0].astype(np.float32)

    def groups(s, o, W):
        o.vertex_groups.clear()
        for j, b in enumerate(s.names):
            nz = np.flatnonzero(W[:, j] > 0)
            if len(nz):
                g = o.vertex_groups.new(name=b)
                for v in np.unique(W[nz, j]): g.add(nz[W[nz, j] == v].tolist(), float(v), "REPLACE")

    def read(s, o):
        W = np.zeros((len(o.data.vertices), len(s.names)), np.float32); gn = {g.index: s.bi.get(g.name) for g in o.vertex_groups}
        for v in o.data.vertices:
            for g in v.groups:
                if gn[g.group] is not None: W[v.index, gn[g.group]] = g.weight
        return W / np.maximum(W.sum(1), 1e-6)[:, None]


def edges(me):
    e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); return e.reshape(-1, 2)


def relax(me, w, it, k=.5):
    e = edges(me); d = np.maximum(np.bincount(e.ravel(), minlength=len(w)), 1).astype(np.float32)[:, None]
    for _ in range(it):
        a = np.zeros_like(w); np.add.at(a, e[:, 0], w[e[:, 1]]); np.add.at(a, e[:, 1], w[e[:, 0]]); w = (1 - k) * w + k * a / d
    return w


def islands(me):
    e = edges(me); lab = np.arange(len(me.vertices))
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); n = lab.copy(); np.minimum.at(n, e[:, 0], m); np.minimum.at(n, e[:, 1], m)
        if (n == lab).all(): return lab
        lab = n


def keep(me, mask):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not mask[v.index]], context="VERTS"); bm.to_mesh(me); bm.free()


def subdiv(me, lv):
    o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = lv
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return r


def normals(me):
    n = np.zeros(len(me.vertices) * 3, np.float32); me.vertex_normals.foreach_get("vector", n); return n.reshape(-1, 3)


def setco(me, P): me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); me.update()
def tree(me): return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
