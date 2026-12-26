"""Hàm dùng chung cho 3 nhân vật chưa nhiễm bệnh."""
import bpy, os, sys, importlib, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND, RENDERS = os.path.join(ROOT, "blend"), os.path.join(ROOT, "renders")
sys.path.insert(1, os.path.join(os.path.dirname(ROOT), "nam", "scripts"))
from bake_tools import smooth, noise, coords          # dùng lại công cụ numpy của zombie nam
MPFB = "bl_ext.blender_org.mpfb"
IDS = ("to_con", "dan_anh", "deo_kinh")


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def mpfb():
    bpy.context.preferences.filepaths.save_version = 0
    if MPFB not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module=MPFB)
    return importlib.import_module(MPFB + ".services")


def asset(*parts):
    p = os.path.join(mpfb().LocationService.get_user_data(), *parts)
    if not os.path.exists(p):
        sys.exit("Thiếu asset: " + p)
    return p


def target(body, rel, w):
    s = mpfb()
    s.TargetService.load_target(body, os.path.join(s.LocationService.get_mpfb_data("targets"), rel + ".target.gz"), weight=w)


def cycles(samples=48):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == kind
        if any(d.use for d in prefs.devices):
            break
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.device = "GPU"; s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"


def _aim(o, loc, look):
    bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def area(name, loc, look, size, watts, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA"); d.size, d.energy, d.color = size, watts, color
    return _aim(bpy.data.objects.new(name, d), loc, look)


def camera(name, loc, look, lens):
    d = bpy.data.cameras.new(name); d.lens = lens
    return _aim(bpy.data.objects.new(name, d), loc, look)


def world(color, strength):
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w; w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = strength


def shoot(cam, path, w, h):
    s = bpy.context.scene; s.camera = cam; r = s.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "PNG"; r.filepath = path
    bpy.ops.render.render(write_still=True)


def body_coords(body):
    """Đỉnh thuộc nhóm 'body' (bỏ helper) sau shape key, tắt modifier."""
    gi = body.vertex_groups["body"].index
    keep = {v.index for v in body.data.vertices if any(g.group == gi for g in v.groups)}
    mods = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in mods: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    co = {i: v.co.copy() for i, v in enumerate(body.evaluated_get(dg).data.vertices) if i in keep}
    for m, st in mods: m.show_viewport = st
    dg.update()
    return co


def obj(name, me, parent=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o


def attr(me, name, data, kind="FLOAT"):
    a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(data, np.float32).ravel())


class Mat:
    """Dựng vật liệu bằng node, gọn."""
    def __init__(s, name, coord="rest_co"):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear()
        s.p = s.n("ShaderNodeAttribute", "Vector", attribute_name=coord) if coord else s.n("ShaderNodeTexCoord", "Object")

    def put(s, k, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, k)
        else: k.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and k.type == "RGBA" else v

    def n(s, kind, out=0, ins=None, **pr):
        x = s.t.nodes.new(kind)
        for k, v in pr.items(): setattr(x, k, v)
        for k, v in (ins or {}).items(): s.put(x.inputs[k], v)
        return x.outputs[out]

    def attr(s, name): return s.n("ShaderNodeAttribute", "Fac", attribute_name=name)
    def mix(s, a, b, f, mode="MIX"): return s.n("ShaderNodeMix", 2, {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=mode)
    def m(s, op, a, b=0.0): return s.n("ShaderNodeMath", 0, {0: a, 1: b}, operation=op)
    def add(s, *v):
        r = v[0]
        for x in v[1:]: r = s.m("ADD", r, x)
        return r
    def ramp(s, v, lo, hi, a=0.0, b=1.0): return s.n("ShaderNodeMapRange", 0, {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP")
    def scaled(s, sc): return s.n("ShaderNodeMapping", 0, {"Vector": s.p, "Scale": sc})
    def noise(s, sc, d=5.0, r=.6, p=None): return s.n("ShaderNodeTexNoise", 0, {"Vector": p or s.p, "Scale": sc, "Detail": d, "Roughness": r})
    def bump(s, h, normal=None):
        ins = {"Strength": 1.0, "Distance": 1.0, "Height": h}
        if normal: ins["Normal"] = normal
        return s.n("ShaderNodeBump", 0, ins)
    def out(s, color, rough, height=None, normal=None, **kw):
        ins = {"Base Color": color, "Roughness": rough, **{k.replace("_", " "): v for k, v in kw.items()}}
        if height is not None: ins["Normal"] = s.bump(height, normal)
        elif normal: ins["Normal"] = normal
        b = s.n("ShaderNodeBsdfPrincipled", 0, ins); s.t.links.new(b, s.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        return s.mat
