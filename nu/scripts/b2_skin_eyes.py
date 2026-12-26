"""Giai đoạn (b), bước 2: vật liệu da zombie, mắt đục, render duyệt.
Chạy sau b1_bake_masks.py. Chỉ đổi màu thì chỉ cần chạy lại file này.
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

# ---------- CHỈNH Ở ĐÂY ----------
SKIN = dict(
    saturation=0.62, value=0.66,          # hút màu da gốc
    pallor=(0.20, 0.235, 0.205), pallor_mix=0.38,      # xám tái
    livor=(0.135, 0.075, 0.105), livor_mix=0.42,        # mảng tím bầm dưới da
    vein=(0.040, 0.075, 0.095), vein_mix=0.45,       # gân xanh
    socket=(0.070, 0.038, 0.050), socket_mix=0.72,   # quầng mắt
    lip=(0.085, 0.055, 0.075), lip_mix=0.42,         # môi thâm
    bruise=(0.095, 0.035, 0.065), bruise_mix=0.75,   # bầm quanh vết cắn
    flesh=(0.105, 0.012, 0.010), blood=(0.030, 0.006, 0.004),
    nail=(0.10, 0.085, 0.065), pore=0.00008, sss=0.16)
EYE = dict(EyeWhiteColor=(0.33, 0.285, 0.21, 1), IrisMajorColor=(0.15, 0.165, 0.155, 1),
           IrisMinorColor=(0.060, 0.068, 0.066, 1), IrisSection4Color=(0.022, 0.024, 0.024, 1),
           PupilColor=(0.010, 0.012, 0.013, 1), PupilSize=0.24)
EYE_HAZE = 0.13          # độ đục của giác mạc
SAMPLES = 32
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b0_shape.blend"))
body = bpy.data.objects["Zombie_Body"]; me = body.data


class NT:
    """Trợ giúp nối node."""
    def __init__(s, mat):
        mat.use_nodes = True; s.t = mat.node_tree; s.t.nodes.clear()

    def n(s, kind, props=None, **ins):
        x = s.t.nodes.new(kind)
        for k, v in (props or {}).items():
            setattr(x, k, v)
        for k, v in ins.items():
            s.set(x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k.replace("_", " ")], v)
        return x

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        else:
            sock.default_value = v

    def mix(s, a, b, f, mode="MIX"):
        x = s.t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
        s.set(x.inputs[0], f); s.set(x.inputs[6], a if isinstance(a, bpy.types.NodeSocket) else (*a[:3], 1)); s.set(x.inputs[7], b if isinstance(b, bpy.types.NodeSocket) else (*b[:3], 1))
        return x.outputs[2]

    def m(s, op, a, b=0.0, c=0.0, clamp=False):
        x = s.t.nodes.new("ShaderNodeMath"); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            s.set(x.inputs[i], v)
        return x.outputs[0]

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        x = s.t.nodes.new("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"
        for i, q in enumerate((v, lo, hi, a, b)):
            s.set(x.inputs[i], q)
        return x.outputs[0]

    def img(s, path, data=True, uv=None):
        i = bpy.data.images.load(path, check_existing=True)
        if data:
            i.colorspace_settings.name = "Non-Color"
        x = s.t.nodes.new("ShaderNodeTexImage"); x.image = i
        return x.outputs[0]


mat = bpy.data.materials.new("Zombie_Skin"); g = NT(mat); S = SKIN
tex = lambda n: os.path.join(ROOT, "textures", n)
sep = lambda c: g.n("ShaderNodeSeparateColor", i0=c).outputs
base = g.img(asset("skins", "young_asian_female", "young_lightskinned_female_diffuse3.png"), data=False)
vein, blood, bruise = sep(g.img(tex("mask_a.png")))[:3]
lip, flesh, sock = sep(g.img(tex("mask_b.png")))[:3]
hs = sep(g.img(tex("height.exr"))); height, nail = hs[0], hs[1]
rest = g.n("ShaderNodeAttribute", dict(attribute_name="rest_co")).outputs["Vector"]


def noise(scale, detail=4, rough=0.55, dist=0.0):
    return g.n("ShaderNodeTexNoise", None, Vector=rest, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]


n_big, n_mid, n_fine = noise(9, 5, .6, .4), noise(38, 5, .62), noise(260, 4, .6)
# màu
hsv = g.n("ShaderNodeHueSaturation", None, Saturation=S["saturation"], Value=S["value"], Color=base).outputs[0]
c = g.mix(hsv, S["pallor"], S["pallor_mix"])
c = g.mix(c, (0.27, 0.23, 0.13), g.ramp(n_mid, .46, .70, 0, .42))                 # loang vàng
c = g.mix(c, S["livor"], g.m("MULTIPLY", g.ramp(n_big, .45, .66), S["livor_mix"]))
c = g.mix(c, (0.17, 0.055, 0.05), g.ramp(noise(75, 5, .7), .54, .72, 0, .38))      # vỡ mao mạch
c = g.mix(c, S["socket"], g.m("MULTIPLY", sock, S["socket_mix"]))
c = g.mix(c, S["vein"], g.m("MULTIPLY", vein, g.m("MULTIPLY", g.ramp(n_mid, .30, .55, .55, 1), S["vein_mix"])))
lipc = g.mix(S["lip"], (0.17, 0.105, 0.105), g.ramp(n_fine, .42, .66))
c = g.mix(c, lipc, g.m("MULTIPLY", lip, S["lip_mix"]))
c = g.mix(c, S["nail"], g.m("MULTIPLY", nail, .7))
c = g.mix(c, S["bruise"], g.m("MULTIPLY", bruise, S["bruise_mix"]))
# đốm nâu li ti phá vẻ mịn
c = g.mix(c, g.mix((.62, .62, .62), (1.22, 1.20, 1.16), n_fine), .75, "MULTIPLY")
fl = g.mix(S["flesh"], (0.022, 0.004, 0.004), g.ramp(noise(330, 5, .65), .40, .62))
c = g.mix(c, fl, flesh)
c = g.mix(c, g.mix(S["blood"], (0.075, 0.016, 0.009), g.ramp(n_fine, .40, .68)), g.m("MULTIPLY", blood, .93))
# độ nhám
r = g.ramp(n_mid, .3, .7, .34, .52)
r = g.m("ADD", r, g.m("MULTIPLY", lip, .06))
r = g.n("ShaderNodeMix", i0=blood, i2=r, i3=g.ramp(n_fine, .35, .65, .38, .72)).outputs[0]
r = g.n("ShaderNodeMix", i0=flesh, i2=r, i3=.52).outputs[0]
# gồ ghề (mét)
vor = g.n("ShaderNodeTexVoronoi", None, Vector=g.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=rest, i1=g.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=g.n("ShaderNodeTexNoise", None, Vector=rest, Scale=500.0).outputs[1], Scale=.0012).outputs[0]).outputs[0], Scale=1250.0).outputs[0]
pore = g.m("MULTIPLY", g.ramp(vor, .0, .55), S["pore"])
wr = g.m("MULTIPLY", noise(620, 5, .65, .5), .00020)
lump = g.m("MULTIPLY", n_mid, .0008)
vh = g.m("MULTIPLY", vein, .00030)
crust = g.m("MULTIPLY", blood, g.m("ADD", .00015, g.m("MULTIPLY", n_fine, .0007)))
crack = g.m("MULTIPLY", lip, g.m("MULTIPLY", g.n("ShaderNodeTexNoise", None, Vector=g.n("ShaderNodeMapping", None, Vector=rest, Scale=(1, .5, .22)).outputs[0], Scale=520.0, Detail=4.0).outputs[0], .0008))
wound = g.m("MULTIPLY", g.m("SUBTRACT", height, .5), .01 * 1.0)
h = wound
for x in (pore, wr, lump, vh, crust, crack):
    h = g.m("ADD", h, x)
bump = g.n("ShaderNodeBump", None, Strength=1.0, Distance=1.0, Height=h).outputs[0]
bs = g.n("ShaderNodeBsdfPrincipled", dict(subsurface_method="RANDOM_WALK"), Base_Color=c, Roughness=r, Normal=bump, Specular_IOR_Level=g.ramp(g.m("MAXIMUM", blood, flesh), 0, .8, .42, .16))
g.set(bs.inputs["Subsurface Weight"], g.m("MULTIPLY", g.m("SUBTRACT", 1.0, blood), S["sss"]))
bs.inputs["Subsurface Radius"].default_value = (1.0, .45, .35); bs.inputs["Subsurface Scale"].default_value = .006
bs.inputs["Coat Weight"].default_value = .0
g.set(bs.inputs["Coat Weight"], g.m("MULTIPLY", flesh, .12)); bs.inputs["Coat Roughness"].default_value = .2
g.n("ShaderNodeOutputMaterial", i0=bs.outputs[0])
for i in range(len(me.materials)):
    me.materials[i] = mat

body.cycles.shadow_terminator_geometry_offset = 0.2   # hết răng cưa ở viền sáng
body.cycles.shadow_terminator_offset = 0.2

# ---------- Mắt ----------
eo = next(o for o in bpy.data.objects if "high-poly" in o.name); em = eo.data.materials[0]; nt = em.node_tree
eg = next(n for n in nt.nodes if n.type == "GROUP"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
for k, v in EYE.items():
    eg.inputs[k].default_value = v
if EYE_HAZE:
    hz = nt.nodes.new("ShaderNodeBsdfPrincipled"); hz.inputs["Base Color"].default_value = (.34, .37, .35, 1)
    hz.inputs["Roughness"].default_value = .16
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = EYE_HAZE
    src = out.inputs[0].links[0].from_socket
    nt.links.new(src, mx.inputs[1]); nt.links.new(hz.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])

# ---------- Đèn trung tính, camera, render ----------
setup_cycles(SAMPLES)
bpy.data.objects["Fill"].data.energy = 16
bc, bn = Vector(body["bite_center"]), Vector(body["bite_normal"])
v = Vector((bn.x, bn.y, 0)).normalized()
camera("Cam_Bite", bc + v * .55 + Vector((0, 0, .06)), bc, 75)
area("Bite_Light", bc + v * .8 + Vector((-.5, -.3, .5)), bc, .3, 4)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend"))
for f, cn, x, y in (("b_body.png", "Cam_Body", 640, 960), ("b_face_front.png", "Cam_Face", 800, 900),
                    ("b_face_34.png", "Cam_34", 800, 900), ("b_bite.png", "Cam_Bite", 720, 720)):
    if not only or f[2:-4] in only:
        bpy.data.objects["Bite_Light"].hide_render = cn != "Cam_Bite"
        bpy.data.objects["Rim"].data.energy = 10 if cn == "Cam_Body" else 35   # viền quá sáng gây răng cưa ở ảnh nhỏ
        render(bpy.data.objects[cn], f, x, y)
