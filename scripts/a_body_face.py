"""Giai đoạn (a): cơ thể và khuôn mặt.
Chạy: /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/a_body_face.py
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

# ---------- CHỈNH Ở ĐÂY ----------
MACRO = dict(gender=1.0, age=0.5, muscle=0.36, weight=0.04, proportions=0.55, height=0.557,
             cupsize=0.5, firmness=0.5,
             race=dict(asian=0.9, caucasian=0.05, african=0.05))   # age 0.5 = 25 tuổi

FACE = {   # trọng số 0..1; mục bắt đầu bằng "LR:" áp cho cả hai bên
    # hộp sọ, trán
    "head/head-oval": 0.25, "head/head-fat-decr": 0.60,
    "forehead/forehead-scale-vert-decr": 0.22,
    "head/head-back-scale-depth-decr": 0.20, "forehead/forehead-temple-decr": 0.45,
    # má hóp, gò má cao
    "LR:cheek/cheek-bones-incr": 0.55, "LR:cheek/cheek-volume-decr": 0.90,
    "LR:cheek/cheek-inner-decr": 0.35,
    # mắt
    "LR:eyes/eye-epicanthus-in": 0.30, "LR:eyes/eye-eyefold-down": 0.20,
    "LR:eyes/eye-bag-incr": 0.60, "LR:eyes/eye-height2-incr": 0.30,
    "LR:eyes/eye-scale-incr": 0.20,
    # mũi, miệng, hàm
    "nose/nose-scale-horiz-incr": 0.20, "nose/nose-width3-incr": 0.20,
    "nose/nose-trans-up": 0.10,
    "mouth/mouth-scale-horiz-incr": 0.25, "mouth/mouth-upperlip-volume-decr": 0.65,
    "mouth/mouth-lowerlip-volume-decr": 0.60, "mouth/mouth-upperlip-height-decr": 0.35,
    "mouth/mouth-lowerlip-height-decr": 0.30,
    "mouth/mouth-angles-down": 0.25,
    "chin/chin-width-incr": 0.15, "chin/chin-bones-incr": 0.30,
    # cổ gầy
    "neck/neck-scale-horiz-decr": 0.30,
    # lệch nhẹ hai bên cho tự nhiên
    "torso/torso-scale-horiz-decr": 0.20, "torso/torso-muscle-pectoral-decr": 0.40,
    "asym/asym-nose-1-l": 0.45, "asym/asym-mouth-1-r": 0.45, "asym/asym-eye-1-l": 0.40,
    "asym/asym-jaw-1-r": 0.50, "asym/asym-brown-1-l": 0.50, "asym/asym-ear-1-r": 0.50,
    "asym/asym-cheek-1-l": 0.40,
}
SKIN = "young_asian_male"
EYEBROWS = "mindfront_eyebrows_05"
EYELASHES = "eyelashes01"
EYE = dict(IrisMajorColor=(0.075, 0.030, 0.012, 1), IrisMinorColor=(0.022, 0.009, 0.004, 1),
           IrisSection4Color=(0.012, 0.007, 0.005, 1), EyeWhiteColor=(0.80, 0.76, 0.70, 1), PupilSize=0.26)
SKIN_SET = {"Brightness": -0.05, "Contrast": 0.0, "Pore strength": 0.35, "SSS strength": 0.10,
            "Roughness": 0.52, "colorMixIn": (0.45, 0.36, 0.26, 1), "colorMixInStrength": 0.12}
SAMPLES = 64
# ---------------------------------

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module=MPFB)

body = HumanService.create_human(macro_detail_dict=MACRO, feet_on_ground=True)
body.name = "Zombie_Body"
for k, w in FACE.items():
    if w == 0:
        continue
    if k.startswith("LR:"):
        d, n = k[3:].split("/")
        for s in "lr":
            target(body, f"{d}/{s}-{n}", w)
    else:
        target(body, k, w)

HumanService.set_character_skin(asset("skins", SKIN, SKIN + ".mhmat"), body, skin_type="ENHANCED_SSS")

for m in body.data.materials:
    if m.name.split(".")[-1] in ("body", "ears"):
        g = next(n for n in m.node_tree.nodes if n.type == "GROUP")
        for k, v in SKIN_SET.items():
            g.inputs[k].default_value = v


def add(path, kind, mat="MAKESKIN", **kw):
    o = HumanService.add_mhclo_asset(path, body, asset_type=kind, subdiv_levels=1, material_type=mat, **kw)
    print("ASSET", kind, o.name)
    return o


eyes = add(asset("eyes", "high-poly", "high-poly.mhclo"), "Eyes", "PROCEDURAL_EYES")
g = next(n for n in eyes.data.materials[0].node_tree.nodes if n.type == "GROUP")
for k, v in EYE.items():
    g.inputs[k].default_value = v
add(asset("teeth", "teeth_base", "teeth_base.mhclo"), "Teeth")
add(asset("tongue", "tongue01", "tongue01.mhclo"), "Tongue")
add(asset("eyebrows", EYEBROWS, EYEBROWS + ".mhclo"), "Eyebrows")
add(asset("eyelashes", EYELASHES, EYELASHES + ".mhclo"), "Eyelashes")

if not any(m.type == "SUBSURF" for m in body.modifiers):
    m = body.modifiers.new("Subdivision", "SUBSURF")
    m.levels, m.render_levels = 1, 2

co = body_coords(body)
H = max(c.z for c in co.values())
Z0 = min(c.z for c in co.values())
print(f"HEIGHT {H - Z0:.3f} m")

# Quần đùi tạm, chỉ để render duyệt; thay bằng quần tây ở giai đoạn (c)
lo, hi = Z0 + 0.37 * (H - Z0), Z0 + 0.58 * (H - Z0)
faces = [p.vertices[:] for p in body.data.polygons
         if all(i in co and lo - .08 < co[i].z < hi + .08 and abs(co[i].x) < 0.24 for i in p.vertices)]
ids = sorted({i for f in faces for i in f})
mp = {i: n for n, i in enumerate(ids)}
me = bpy.data.meshes.new("Temp_Shorts")
me.from_pydata([co[i] for i in ids], [], [[mp[i] for i in f] for f in faces])
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
for z, up in ((lo, False), (hi, True)):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z),
                           plane_no=(0, 0, 1), clear_outer=up, clear_inner=not up)
bm.to_mesh(me); bm.free()
sh = bpy.data.objects.new("Temp_Shorts", me)
bpy.context.scene.collection.objects.link(sh)
dm = sh.modifiers.new("Offset", "DISPLACE"); dm.strength = 0.008; dm.mid_level = 0
sh.modifiers.new("Smooth", "SUBSURF").render_levels = 2
mt = bpy.data.materials.new("Temp_Shorts"); mt.use_nodes = True
b = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.02, 0.022, 0.028, 1); b.inputs["Roughness"].default_value = 0.9
me.materials.append(mt)

# Ánh sáng trung tính để duyệt hình khối
setup_cycles(SAMPLES)
w = bpy.data.worlds.new("Review"); bpy.context.scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.18, 0.19, 0.2, 1); bg.inputs[1].default_value = 0.6
head = Vector((0, 0, H - 0.12))
area("Key", (-1.6, -2.2, H + 0.6), head, 0.8, 45)
area("Fill", (2.0, -2.0, H - 0.2), head, 1.5, 8)
area("Rim", (1.2, 1.8, H + 0.6), head, 0.8, 35)
area("Body", (-1.5, -3.5, 1.2), (0, 0, 0.8), 2.0, 60)

mid = (0, 0, (H + Z0) / 2)
cams = [("a_body.png", camera("Cam_Body", (0, -4.6, 1.0), mid, 80), 512, 768),
        ("a_face_front.png", camera("Cam_Face", (0, -1.0, H - 0.12), head, 85), 640, 720),
        ("a_face_34.png", camera("Cam_34", (0.66, -0.76, H - 0.10), head, 85), 640, 720),
        ("a_face_side.png", camera("Cam_Side", (1.0, -0.05, H - 0.12), head, 85), 480, 540)]
bpy.context.scene.camera = cams[1][1]
os.makedirs(BLEND, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "a_body_face.blend"))
for f, c, x, y in cams:
    render(c, f, x, y)
