"""Zombie nam với trang phục CC0 (không cần ghi công): mặc thử và render ảnh duyệt.
Dùng: Blender -b --python scripts/c1_outfits.py -- <somi_trang|ao_thun|somi_soc|vest> [save]
Thêm "save": không render ảnh duyệt mà lưu blend/c_hair_clothes.blend cho d_rig.py
"""
import bpy, bmesh, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bake_tools import *
# tên: (asset CC0, màu áo hoặc None = giữ vải gốc, hệ số màu quần)
OUTFITS = {"somi_trang": ("male_casualsuit03", (.50, .485, .43), (.10, .10, .115)), "ao_thun": ("male_casualsuit06", (.52, .51, .47), (.55, .62, .74)),
           "somi_soc": ("male_casualsuit03", None, (.55, .62, .74)), "vest": ("male_elegantsuit01", None, (.75, .75, .75))}
args = sys.argv[sys.argv.index("--") + 1:]; kind = args[0]; suit, top_col, leg_tint = OUTFITS[kind]
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "b_skin_eyes.blend")); sc = bpy.context.scene; O = bpy.data.objects; body = O["Zombie_Body"]; O.remove(O["Temp_Shorts"])
o = HumanService.add_mhclo_asset(asset("clothes", suit, suit + ".mhclo"), body, asset_type="Clothes", subdiv_levels=2, material_type="MAKESKIN"); me = o.data
P = coords(me); me.attributes.new("rest_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())
e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); lab = np.arange(len(P))
while True:
    m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
    if (new == lab).all(): break
    lab = new
leg = np.zeros(len(P), np.float32)
for l in np.unique(lab):
    if P[lab == l][:, 2].min() < .5: leg[lab == l] = 1          # khối chạm tới cổ chân = quần
me.attributes.new("leg", "FLOAT", "POINT").data.foreach_set("value", leg); print("NOTE", suit, len(P), "leg", int(leg.sum()))
for f in ("part_sandals.blend", "part_hair.blend"):
    with bpy.data.libraries.load(os.path.join(BLEND, f)) as (src, dst): dst.objects = list(src.objects)
    for q in dst.objects: sc.collection.objects.link(q)

imgs = [n.image for m in me.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
dif = next(i for i in imgs if "diffuse" in i.name.lower()); nrm = next((i for i in imgs if "normal" in i.name.lower()), None)


class T:
    def __init__(s, name): s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear(); s.rest = s.n("ShaderNodeAttribute", "Vector", attribute_name="rest_co")
    def put(s, k, v): s.t.links.new(v, k) if isinstance(v, bpy.types.NodeSocket) else setattr(k, "default_value", (*v, 1) if isinstance(v, tuple) and len(v) == 3 and k.type == "RGBA" else v)
    def n(s, kind, out=0, ins=None, **pr):
        x = s.t.nodes.new(kind)
        for k, v in pr.items(): setattr(x, k, v)
        for k, v in (ins or {}).items(): s.put(x.inputs[k], v)
        return x.outputs[out]
    def mix(s, a, b, f, mode="MIX"): return s.n("ShaderNodeMix", 2, {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=mode)
    def m(s, op, a, b=0.0): return s.n("ShaderNodeMath", 0, {0: a, 1: b}, operation=op)
    def ramp(s, v, lo, hi, a=0.0, b=1.0): return s.n("ShaderNodeMapRange", 0, {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP")
    def noise(s, sc_, d=5.0, r=.62): return s.n("ShaderNodeTexNoise", 0, {"Vector": s.rest, "Scale": sc_, "Detail": d, "Roughness": r})
    def out(s, c, r, h, nm=None):
        ins = {"Strength": 1.0, "Distance": 1.0, "Height": h}
        if nm: nm.colorspace_settings.name = "Non-Color"; ins["Normal"] = s.n("ShaderNodeNormalMap", 0, {"Color": s.n("ShaderNodeTexImage", 0, image=nm)})
        b = s.n("ShaderNodeBsdfPrincipled", 0, {"Base Color": c, "Roughness": r, "Specular IOR Level": .2, "Normal": s.n("ShaderNodeBump", 0, ins)}); s.t.links.new(b, s.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return s.mat


g = T("Outfit"); tex = g.n("ShaderNodeTexImage", 0, image=dif); lg = g.n("ShaderNodeAttribute", "Fac", attribute_name="leg"); n1, n2, n3 = g.noise(8), g.noise(36, 6), g.noise(300, 3)
top = tex if top_col is None else g.mix(top_col, (.40, .355, .235), g.ramp(n1, .40, .68, 0, .7))
c = g.mix(top, g.mix(tex, leg_tint, 1.0, "MULTIPLY"), lg)
z = g.n("ShaderNodeSeparateXYZ", 2, {0: g.rest}); hem = g.m("MULTIPLY", g.ramp(z, .35, .03, 0, .28), lg)
c = g.mix(c, (.105, .080, .052), g.m("MULTIPLY", g.ramp(g.m("ADD", n2, hem), .54, .84), .75))
bc = Vector(body["bite_center"]); d = g.n("ShaderNodeVectorMath", 1, {0: g.n("ShaderNodeVectorMath", 0, {0: g.n("ShaderNodeVectorMath", 0, {0: g.rest, 1: bc}, operation="SUBTRACT"), 1: (1, 1, .48)}, operation="MULTIPLY")}, operation="LENGTH")
bl = g.ramp(g.m("ADD", d, g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), -.16), g.m("MULTIPLY", g.m("SUBTRACT", n1, .5), -.10))), .135, .085)       # máu loang từ vết cắn ở cổ
sp = g.m("MULTIPLY", g.ramp(g.noise(120, 2, .5), .69, .72), g.ramp(d, .34, .16)); bl = g.m("MAXIMUM", bl, sp)
c = g.mix(c, g.mix((.026, .006, .004), (.065, .013, .007), g.ramp(n2, .38, .68)), g.m("MULTIPLY", bl, .94)); c = g.mix(c, g.mix((.8, .8, .8), (1.14, 1.14, 1.14), n3), .8, "MULTIPLY")
me.materials.clear(); me.materials.append(g.out(c, .88, g.m("ADD", g.m("MULTIPLY", g.noise(24, 3, .5), .004), g.m("MULTIPLY", n2, .0010)), nrm))
g = T("Sandal"); n1 = g.noise(30, 6); mt = g.out(g.mix((.47, .40, .25), (.10, .075, .05), g.ramp(n1, .45, .75, 0, .85)), .6, g.m("MULTIPLY", n1, .0006))
for q in O:
    if q.name.startswith("Sandal_"): q.data.materials.clear(); q.data.materials.append(mt)
hm = bpy.data.materials.new("Hair_Black"); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.model = "CHIANG"; hb.parametrization = "ABSORPTION"
hb.inputs["Absorption Coefficient"].default_value = (5.0, 5.2, 5.4); hb.inputs["Roughness"].default_value = .4; nt.links.new(hb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); O["Hair"].data.materials.clear(); O["Hair"].data.materials.append(hm)
if "save" in args:
    trousers = o.copy(); trousers.data = me.copy(); sc.collection.objects.link(trousers); o.name, trousers.name = "Shirt", "Trousers"
    for q, want in ((o, 0), (trousers, 1)):                         # tách áo và quần
        bm = bmesh.new(); bm.from_mesh(q.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if leg[v.index] != want], context="VERTS"); bm.to_mesh(q.data); bm.free()
    for q in O:
        if q.name in ("Shirt", "Trousers", "Hair") or q.name.startswith("Sandal_"): q.parent = body
    body.data.attributes.new("scalp", "FLOAT", "POINT").data.foreach_set("value", np.load(os.path.join(ROOT, "textures", "scalp.npy")))
    nt = bpy.data.materials["Zombie_Skin"].node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); src = bs.inputs["Base Color"].links[0].from_socket
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "scalp"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mf = nt.nodes.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = .90
    nt.links.new(at.outputs["Fac"], mf.inputs[0]); nt.links.new(mf.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.035, .032, .032, 1); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    area("Feet_Light", (.7, -1.0, .9), (.1, 0, 0), .6, 9); setup_cycles(40); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "c_hair_clothes.blend")); print("NOTE saved", [(q.name, len(q.data.vertices)) for q in (o, trousers)]); sys.exit(0)
setup_cycles(40); O["Bite_Light"].hide_render = True; O["Rim"].data.energy = 12
camera("Cam_Torso", (.55, -2.0, 1.33), (0, 0, 1.27), 70); camera("Cam_Back", (-1.6, 4.3, 1.3), (0, 0, .86), 80)
render(O["Cam_Body"], kind + "_body.png", 640, 960); render(O["Cam_Torso"], kind + "_torso.png", 800, 960)
