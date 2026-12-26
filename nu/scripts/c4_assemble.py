"""Giai đoạn (c4): ghép quần áo + giày + tóc, vật liệu, render duyệt -> blend/c_hair_clothes.blend
Chạy sau c1, c3. Chỉ đổi màu thì chỉ cần chạy lại file này. Render một phần: ... -- body face_front
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *

# ---------- CHỈNH Ở ĐÂY ----------
RED = (0.30, 0.012, 0.014); BLACK = (0.010, 0.009, 0.010); SHIRT_DIRT = (0.085, 0.060, 0.040); DIRT = 0.55
BLOOD_DRY = (0.026, 0.005, 0.004)
JEANS_TINT = (0.52, 0.60, 0.74); DUST = (0.115, 0.092, 0.068)
SHOE_WHITE = (0.62, 0.61, 0.58)
HAIR_ROOT, HAIR_BLOND = (2.2, 2.9, 4.2), (0.045, 0.115, 0.42)       # hệ số hấp thụ: chân tóc đen mọc lại, phần nhuộm vàng
ROOT_LEN = 0.015                                                   # chân tóc đen dài bao nhiêu, mét
SAMPLES = 40
# ---------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "c0_clothes.blend"))
sc = bpy.context.scene; O = bpy.data.objects; body = O["Zombie_Body"]
for f in ("part_hair.blend",):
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


# ---------- Áo caro ----------
g = G("Shirt_Plaid")
im = bpy.data.images.load(os.path.join(ROOT, "textures", "shirt_mask.png")); im.colorspace_settings.name = "Non-Color"
uv = g.n("ShaderNodeUVMap", 0, uv_map="Mask"); tx = g.n("ShaderNodeTexImage", 0, {0: uv}, image=im)
sp = g.t.nodes.new("ShaderNodeSeparateColor"); g.t.links.new(tx, sp.inputs[0]); alpha, blood, fray = sp.outputs
n1, n2, n3 = g.noise(9, 6, .62), g.noise(38, 6, .65), g.noise(420, 3)
pl = g.t.nodes.new("ShaderNodeSeparateXYZ"); g.t.links.new(g.n("ShaderNodeAttribute", "Vector", attribute_name="plaid"), pl.inputs[0])
pu, pv = pl.outputs[0], pl.outputs[1]
tri = lambda q, o=0.0: g.m("PINGPONG", g.m("ADD", q, 100.0 + o), .5)                      # 0..0.5
band = lambda q: g.ramp(tri(q), .235, .265)                                               # sọc rộng nửa chu kỳ
bu_, bv_ = band(pu), band(pv)
tw = g.ramp(g.m("SINE", g.m("MULTIPLY", g.m("ADD", pu, pv), 2 * math.pi * 22)), -.4, .4)   # vân chéo chỗ sọc đỏ đan sọc đen
one = g.m("ABSOLUTE", g.m("SUBTRACT", bu_, bv_)); both = g.m("MULTIPLY", bu_, bv_)
c = g.mix(RED, BLACK, g.m("ADD", both, g.m("MULTIPLY", one, g.m("ADD", .42, g.m("MULTIPLY", tw, .30))), clamp=True))
c = g.mix(c, (.16, .09, .06), g.ramp(n1, .42, .72, 0, .30))                                 # bạc màu
c = g.mix(c, SHIRT_DIRT, g.m("MULTIPLY", g.ramp(n2, .54, .80), DIRT))
c = g.mix(c, (.11, .06, .045), g.m("MULTIPLY", fray, .5))
c = g.mix(c, g.mix(BLOOD_DRY, (.055, .010, .006), g.ramp(n2, .38, .68)), g.m("MULTIPLY", g.ramp(blood, .30, .75), .92))
c = g.mix(c, g.mix((.78, .78, .78), (1.15, 1.15, 1.15), n3), .8, "MULTIPLY")
crease = g.noise(30, 3, .5, g.scaled((1.0, 1.0, .5)))
h = g.m("ADD", g.m("MULTIPLY", n3, .00012), g.m("ADD", g.m("MULTIPLY", crease, .0050), g.m("MULTIPLY", n2, .0010)))
O["Shirt"].data.materials.append(g.out(c, g.ramp(blood, .3, .7, .92, .62), h, Alpha=alpha, **{"Specular IOR Level": .2, "Sheen Weight": .15}))
sol = O["Shirt"].modifiers.new("Thick", "SOLIDIFY"); sol.thickness = .0012; sol.offset = 1

# ---------- Quần jean ----------
tr = O["Trousers"]; imgs = [n.image for m in tr.data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
g = G("Jeans"); print("NOTE jeans images", [i.name for i in imgs])
dif = next(i for i in imgs if "diffuse" in i.name.lower()); nrm = next((i for i in imgs if "norm" in i.name.lower()), None)
n1, n2, n3 = g.noise(9, 6, .65), g.noise(60, 6, .7), g.noise(600, 2)
zt = max(v.co.z for v in tr.data.vertices); knee_z = zt * .50
c = g.mix(g.n("ShaderNodeTexImage", 0, image=dif), JEANS_TINT, 1.0, "MULTIPLY")
fade = g.m("MULTIPLY", g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", g.z, knee_z)), .13, 0), g.ramp(g.y, .0, -.05)); c = g.mix(c, (.20, .29, .42), g.m("MULTIPLY", fade, .45))
c = g.mix(c, g.mix((.72, .72, .72), (1.2, 1.2, 1.2), n3), .8, "MULTIPLY")
hem = g.ramp(g.z, .34, .05, 0, .32); knee = g.m("MULTIPLY", fade, .20)
c = g.mix(c, DUST, g.m("MULTIPLY", g.ramp(g.m("ADD", g.m("ADD", n1, hem), g.m("ADD", knee, g.m("MULTIPLY", n2, .3))), .76, 1.10), .65))
c = g.mix(c, BLOOD_DRY, g.ramp(g.m("ADD", g.noise(16, 6, .7), g.ramp(g.x, .02, .16, 0, .10)), .68, .74, 0, .85))      # vệt máu quệt, nhiều hơn bên trái
h = g.m("ADD", g.m("MULTIPLY", n2, .0006), g.m("MULTIPLY", g.noise(22, 3, .5), .003))
mt = g.out(c, .86, h, **{"Specular IOR Level": .25, "Sheen Weight": .1})
if nrm:
    nrm.colorspace_settings.name = "Non-Color"; bn = next(n for n in g.t.nodes if n.type == "BUMP")
    g.put(bn.inputs["Normal"], g.n("ShaderNodeNormalMap", 0, {"Color": g.n("ShaderNodeTexImage", 0, image=nrm), "Strength": 1.0}))
tr.data.materials.clear(); tr.data.materials.append(mt)

# ---------- Giày trắng ----------
im = next(n.image for m in O["Shoe_L"].data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "norm" not in n.image.name.lower())
g = G("Shoe_White"); bw = g.n("ShaderNodeRGBToBW", 0, {0: g.n("ShaderNodeTexImage", 0, image=im)}); n1, n2 = g.noise(34, 6, .65), g.noise(240, 4, .6)
c = g.mix((.40, .39, .375), SHOE_WHITE, g.ramp(g.z, .012, .015)); c = g.mix(c, (.12, .11, .10), g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", g.z, .0145)), .0016, .0006))                                # giày trắng trơn, đế ngả xám
c = g.mix(c, (.62, .62, .62), g.n("ShaderNodeAttribute", "Fac", attribute_name="sock"))
c = g.mix(c, (.13, .100, .070), g.ramp(g.m("ADD", n1, g.ramp(g.z, .045, -.005, 0, .20)), .56, .84, 0, .75)); c = g.mix(c, (.16, .13, .10), g.ramp(n2, .58, .72, 0, .35))
c = g.mix(c, BLOOD_DRY, g.ramp(g.noise(55, 4, .6), .70, .73, 0, .9))
mt = g.out(c, g.ramp(n1, .3, .7, .45, .75), g.m("ADD", g.m("MULTIPLY", n2, .00030), g.m("MULTIPLY", bw, .0004)))
for n in ("Shoe_L", "Shoe_R"):
    O[n].data.materials.clear(); O[n].data.materials.append(mt); m = O[n].modifiers.new("Smooth", "SUBSURF"); m.levels = 1; m.render_levels = 2; O[n].data.shade_smooth()

g = G("Lace"); lm = g.out((.60, .59, .56), .85, g.m("MULTIPLY", g.noise(900, 2), .0002))
for n in ("Lace_L", "Lace_R"): O[n].data.materials.append(lm)

# ---------- Tóc nhuộm vàng, chân đen ----------
hm = bpy.data.materials.new("Hair_Blond"); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear()
hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.model = "CHIANG"; hb.parametrization = "ABSORPTION"
for k, v in {"Roughness": .34, "Radial Roughness": .45, "Random Roughness": .3}.items():
    hb.inputs[k].default_value = v
al = nt.nodes.new("ShaderNodeAttribute"); al.attribute_name = "along"; tn = nt.nodes.new("ShaderNodeAttribute"); tn.attribute_name = "tone"
wob = nt.nodes.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"; wob.inputs[1].default_value = -.014; nt.links.new(tn.outputs["Fac"], wob.inputs[0]); nt.links.new(al.outputs["Fac"], wob.inputs[2])
mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs[1].default_value = ROOT_LEN * .45; mr.inputs[2].default_value = ROOT_LEN * 1.5; nt.links.new(wob.outputs[0], mr.inputs[0])
cm = nt.nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.clamp_factor = True; cm.inputs[6].default_value = (*HAIR_ROOT, 1); cm.inputs[7].default_value = (*HAIR_BLOND, 1); nt.links.new(mr.outputs[0], cm.inputs[0])
dk = nt.nodes.new("ShaderNodeMapRange"); dk.inputs[3].default_value = .75; dk.inputs[4].default_value = 1.9; nt.links.new(tn.outputs["Fac"], dk.inputs[0])      # sợi đậm sợi nhạt, bết bẩn
sc_ = nt.nodes.new("ShaderNodeVectorMath"); sc_.operation = "SCALE"; nt.links.new(cm.outputs[2], sc_.inputs[0]); nt.links.new(dk.outputs[0], sc_.inputs["Scale"]); nt.links.new(sc_.outputs[0], hb.inputs["Absorption Coefficient"])
nt.links.new(hb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
O["Hair"].data.materials.clear(); O["Hair"].data.materials.append(hm)
body.data.attributes.new("scalp", "FLOAT", "POINT").data.foreach_set("value", np.load(os.path.join(ROOT, "textures", "scalp.npy")))
nt = bpy.data.materials["Zombie_Skin"].node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); src = bs.inputs["Base Color"].links[0].from_socket
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "scalp"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
mf = nt.nodes.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = .90; nt.links.new(at.outputs["Fac"], mf.inputs[0]); nt.links.new(mf.outputs[0], mx.inputs[0])
nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.045, .036, .030, 1); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])

# ---------- Render ----------
setup_cycles(SAMPLES); sc.cycles.transparent_max_bounces = 16
H = 1.70; camera("Cam_Torso", (.75, -2.2, 1.25), (.10, 0, 1.16), 70); camera("Cam_Feet", (.42, -.85, .42), (.10, -.06, .035), 62); camera("Cam_Back", (-1.6, 4.3, 1.3), (0, 0, .86), 80)
body_l = O["Body"]; area("Feet_Light", (.7, -1.0, .9), (.1, 0, 0), .6, 9)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "c_hair_clothes.blend"))
for f, cn, x, y in (("c_body.png", "Cam_Body", 640, 960), ("c_face_front.png", "Cam_Face", 800, 900), ("c_face_34.png", "Cam_34", 800, 900),
                    ("c_torso.png", "Cam_Torso", 800, 800), ("c_feet.png", "Cam_Feet", 800, 640), ("c_back.png", "Cam_Back", 512, 768)):
    if not only or f[2:-4] in only:
        O["Bite_Light"].hide_render = True; O["Feet_Light"].hide_render = cn != "Cam_Feet"
        O["Rim"].data.energy = 35 if "Face" in cn or cn == "Cam_34" else 12
        render(O[cn], f, x, y)
