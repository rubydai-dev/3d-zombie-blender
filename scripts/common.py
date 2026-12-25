"""Hàm dùng chung cho mọi giai đoạn: MPFB, Cycles GPU, đèn, camera, render."""
import bpy, os, sys, importlib, math
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND = os.path.join(ROOT, "blend")
RENDERS = os.path.join(ROOT, "renders")
MPFB = "bl_ext.blender_org.mpfb"

bpy.context.preferences.filepaths.save_version = 0      # không sinh file .blend1 (chỉ trong lúc chạy script)
if MPFB not in bpy.context.preferences.addons:
    bpy.ops.preferences.addon_enable(module=MPFB)
services = importlib.import_module(MPFB + ".services")
HumanService = services.HumanService
TargetService = services.TargetService
LocationService = services.LocationService


def asset(*parts):
    p = os.path.join(LocationService.get_user_data(), *parts)
    if not os.path.exists(p):
        sys.exit("Thiếu asset: " + p)
    return p


def target(body, rel, weight):
    p = os.path.join(LocationService.get_mpfb_data("targets"), rel + ".target.gz")
    TargetService.load_target(body, p, weight=weight)


def setup_cycles(samples=64):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA"):             # Mac dùng METAL, máy NVIDIA dùng OPTIX/CUDA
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
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"


def area(name, loc, look, size, watts, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.size, d.energy, d.color = size, watts, color
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(name, loc, look, lens):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def render(cam, filename, w, h):
    s = bpy.context.scene
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = os.path.join(RENDERS, filename)
    bpy.ops.render.render(write_still=True)


def body_coords(body):
    """Tọa độ các đỉnh thuộc nhóm 'body' (bỏ helper), sau shape key."""
    gi = body.vertex_groups["body"].index
    keep = {v.index for v in body.data.vertices if any(g.group == gi for g in v.groups)}
    deps = bpy.context.evaluated_depsgraph_get()
    mods = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in mods:
        m.show_viewport = False
    deps.update()
    co = {i: v.co.copy() for i, v in enumerate(body.evaluated_get(deps).data.vertices) if i in keep}
    for m, st in mods:
        m.show_viewport = st
    deps.update()
    return co
