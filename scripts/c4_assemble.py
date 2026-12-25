"""Giai đoạn (c4): ghép quần áo + dép + tóc, vật liệu, render duyệt -> blend/c_hair_clothes.blend
Chạy sau c1, c2, c3. Chỉ đổi màu thì chỉ cần chạy lại file này. Render một phần: ... -- body face_front
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *

# ---------- CHỈNH Ở ĐÂY ----------
SHIRT_WHITE = (0.50, 0.485, 0.43); SHIRT_DIRT = (0.115, 0.085, 0.052); DIRT = 0.80
BLOOD_DRY = (0.026, 0.006, 0.004)
PANTS = (0.017, 0.019, 0.026); DUST = (0.105, 0.085, 0.062)
SANDAL = (0.47, 0.40, 0.25)
SAMPLES = 64
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "c0_clothes.blend"))
sc = bpy.context.scene; O = bpy.data.objects; body = O["Zombie_Body"]
for f in ("part_sandals.blend", "part_hair.blend"):
    with bpy.data.libraries.load(os.path.join(BLEND, f)) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        sc.collection.objects.link(o); o.parent = body


class G:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear()
        s.rest = s.n("ShaderNodeAttribute", "Vector", attribute_name="rest_co"); x = s.t.nodes.new("ShaderNodeSeparateXYZ"); s.t.links.new(s.rest, x.inputs[0]); s.x, s.y, s.z = x.outputs

    def put(s, sock, v):
        if sock.type == "RGBA" and isinstance(v, tuple) and len(v) == 3:
            v = (*v, 1)
        s.t.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, "default_value", v)

    def n(s, kind, out=0, ins=None, **props):
        x = s.t.nodes.new(kind)
        for k, v in props.items():
            setattr(x, k, v)
        for k, v in (ins or {}).items():
            s.put(x.inputs[k], v)
        return x.outputs[out]

    def mix(s, a, b, f, mode="MIX"):
        x = s.t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; s.put(x.inputs[0], f)
        for i, v in ((6, a), (7, b)):
            s.put(x.inputs[i], v if isinstance(v, bpy.types.NodeSocket) else (*v, 1))
        return x.outputs[2]

    def m(s, op, a, b=0.0, clamp=False):
        return s.n("ShaderNodeMath", 0, {0: a, 1: b}, operation=op, use_clamp=clamp)

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        return s.n("ShaderNodeMapRange", 0, {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP")

    def noise(s, sc, det=4.0, rough=.55, vec=None):
        return s.n("ShaderNodeTexNoise", 0, {"Vector": vec or s.rest, "Scale": sc, "Detail": det, "Roughness": rough})

    def scaled(s, v):
        return s.n("ShaderNodeVectorMath", 0, {0: s.rest, 1: v}, operation="MULTIPLY")

    def out(s, col, rough, h, **extra):
        nb = s.n("ShaderNodeBump", 0, {"Strength": 1.0, "Distance": 1.0, "Height": h})
        b = s.t.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in {"Base Color": col, "Roughness": rough, "Normal": nb, **extra}.items():
            s.put(b.inputs[k], v)
        s.t.links.new(b.outputs[0], s.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        return s.mat


# ---------- Sơ mi ----------
g = G("Shirt_Dirty")
im = bpy.data.images.load(os.path.join(ROOT, "textures", "shirt_mask.png")); im.colorspace_settings.name = "Non-Color"
uv = g.n("ShaderNodeUVMap", 0, uv_map="Mask"); tx = g.n("ShaderNodeTexImage", 0, {0: uv}, image=im)
sp = g.t.nodes.new("ShaderNodeSeparateColor"); g.t.links.new(tx, sp.inputs[0]); alpha, blood, fray = sp.outputs
n1, n2, n3 = g.noise(7, 6, .62), g.noise(34, 6, .65), g.noise(300, 3)
c = g.mix(SHIRT_WHITE, (.40, .355, .235), g.ramp(n1, .40, .68, 0, .75))                      # ố vàng
low = g.ramp(g.z, 1.02, .82, 0, .19); cuff = g.ramp(g.m("ABSOLUTE", g.x), .40, .51, 0, .22)
dirt = g.m("MULTIPLY", g.ramp(g.m("ADD", g.m("ADD", n2, low), cuff), .52, .86), DIRT)
c = g.mix(c, SHIRT_DIRT, dirt)
smear = g.ramp(g.noise(5, 5, .7, g.scaled((1, 1, .35))), .56, .70, 0, .55); c = g.mix(c, (.15, .125, .09), smear)
c = g.mix(c, (.13, .095, .055), g.m("MULTIPLY", fray, .55))
c = g.mix(c, (.20, .105, .058), g.ramp(blood, .02, .45, 0, .85))      # quầng loang nhạt
c = g.mix(c, g.mix(BLOOD_DRY, (.060, .013, .007), g.ramp(n2, .38, .68)), g.m("MULTIPLY", g.ramp(g.m("ADD", blood, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .5)), .30, .85), .95))
c = g.mix(c, g.mix((.80, .80, .80), (1.12, 1.12, 1.12), n3), .8, "MULTIPLY")
w = g.m("ADD", g.n("ShaderNodeTexWave", 1, {"Vector": g.rest, "Scale": 260.0}, bands_direction="X"), g.n("ShaderNodeTexWave", 1, {"Vector": g.rest, "Scale": 260.0}, bands_direction="Z"))
crease = g.noise(26, 3, .5, g.scaled((1.0, 1.0, .55)))
h = g.m("ADD", g.m("MULTIPLY", w, .00006), g.m("ADD", g.m("MULTIPLY", crease, .0075), g.m("MULTIPLY", n2, .0014)))
shirt_mat = g.out(c, .92, h, Alpha=alpha, **{"Specular IOR Level": .2, "Sheen Weight": .15})
O["Shirt"].data.materials.append(shirt_mat)
g = G("Buttons"); O["Shirt_Buttons"].data.materials.append(g.out((.42, .39, .32), .35, 0.0))

# ---------- Quần ----------
tr = O["Trousers"]; imgs = [n.image for m in tr.data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
g = G("Trousers_Dirty"); print("NOTE trouser images", [i.name for i in imgs])
dif = next(i for i in imgs if "NRM" not in i.name.upper() and "SPEC" not in i.name.upper()); nrm = next((i for i in imgs if "NRM" in i.name.upper()), None)
bw = g.n("ShaderNodeRGBToBW", 0, {0: g.n("ShaderNodeTexImage", 0, image=dif)}); n1, n2 = g.noise(9, 6, .65), g.noise(60, 6, .7)
c = g.mix(PANTS, (.050, .052, .060), g.ramp(bw, .02, .25))
hem = g.ramp(g.z, .34, .02, 0, .34); knee = g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", g.z, .50)), .10, 0, 0, .16)
c = g.mix(c, DUST, g.m("MULTIPLY", g.ramp(g.m("ADD", g.m("ADD", n1, hem), g.m("ADD", knee, g.m("MULTIPLY", n2, .3))), .74, 1.10), .70))
h = g.m("ADD", g.m("MULTIPLY", n2, .0008), g.m("MULTIPLY", g.noise(14, 3, .5), .006))
mt = g.out(c, .88, h, **{"Specular IOR Level": .2, "Sheen Weight": .1})
if nrm:
    nrm.colorspace_settings.name = "Non-Color"; bn = next(n for n in g.t.nodes if n.type == "BUMP")
    g.put(bn.inputs["Normal"], g.n("ShaderNodeNormalMap", 0, {"Color": g.n("ShaderNodeTexImage", 0, image=nrm), "Strength": 1.0}))
tr.data.materials.clear(); tr.data.materials.append(mt)

# ---------- Dép ----------
g = G("Sandal_Plastic"); n1, n2 = g.noise(30, 6, .65), g.noise(240, 4, .6)
c = g.mix(SANDAL, (.27, .19, .10), g.ramp(n1, .42, .70, 0, .8)); c = g.mix(c, (.060, .046, .032), g.ramp(g.m("ADD", n1, g.ramp(g.z, .03, -.02, 0, .22)), .55, .82, 0, .85))
c = g.mix(c, (.10, .08, .055), g.ramp(n2, .58, .72, 0, .5))
mt = g.out(c, g.ramp(n1, .3, .7, .42, .75), g.m("ADD", g.m("MULTIPLY", n2, .00035), g.m("MULTIPLY", n1, .0006)), **{"Subsurface Weight": .12, "Subsurface Scale": .004})
for o in O:
    if o.name.startswith("Sandal_"):
        o.data.materials.clear(); o.data.materials.append(mt)

# ---------- Tóc + da đầu sẫm ----------
hm = bpy.data.materials.new("Hair_Black"); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear()
hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.model = "CHIANG"; hb.parametrization = "ABSORPTION"      # đen trung tính, không ánh cam khi ngược sáng
for k, v in {"Absorption Coefficient": (5.0, 5.2, 5.4), "Roughness": .38, "Radial Roughness": .45, "Random Roughness": .3}.items():
    hb.inputs[k].default_value = v
nt.links.new(hb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
O["Hair"].data.materials.clear(); O["Hair"].data.materials.append(hm)
body.data.attributes.new("scalp", "FLOAT", "POINT").data.foreach_set("value", np.load(os.path.join(ROOT, "textures", "scalp.npy")))
nt = bpy.data.materials["Zombie_Skin"].node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); src = bs.inputs["Base Color"].links[0].from_socket
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "scalp"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
mf = nt.nodes.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = .90; nt.links.new(at.outputs["Fac"], mf.inputs[0]); nt.links.new(mf.outputs[0], mx.inputs[0])
nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.035, .032, .032, 1); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])

# ---------- Render ----------
setup_cycles(SAMPLES); sc.cycles.transparent_max_bounces = 16
H = 1.70; camera("Cam_Torso", (.55, -2.0, 1.28), (0, 0, 1.17), 75); camera("Cam_Feet", (.42, -.85, .42), (.10, -.06, .035), 62); camera("Cam_Back", (-1.6, 4.3, 1.3), (0, 0, .86), 80)
body_l = O["Body"]; area("Feet_Light", (.7, -1.0, .9), (.1, 0, 0), .6, 9)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "c_hair_clothes.blend"))
for f, cn, x, y in (("c_body.png", "Cam_Body", 640, 960), ("c_face_front.png", "Cam_Face", 800, 900), ("c_face_34.png", "Cam_34", 800, 900),
                    ("c_torso.png", "Cam_Torso", 800, 800), ("c_feet.png", "Cam_Feet", 800, 640), ("c_back.png", "Cam_Back", 512, 768)):
    if not only or f[2:-4] in only:
        O["Bite_Light"].hide_render = True; O["Feet_Light"].hide_render = cn != "Cam_Feet"
        O["Rim"].data.energy = 35 if "Face" in cn or cn == "Cam_34" else 12
        render(O[cn], f, x, y)
