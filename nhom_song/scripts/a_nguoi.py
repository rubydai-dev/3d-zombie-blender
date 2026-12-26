"""(a) Cơ thể, khuôn mặt, da, mắt -> blend/<id>_a.blend.   Dùng: Blender -b --python a_nguoi.py -- <id> [duyet]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from nhan_vat import CHARS
cid = args()[0]; C = CHARS[cid]
bpy.ops.wm.read_factory_settings(use_empty=True); HS = mpfb().HumanService
body = HS.create_human(macro_detail_dict=C["macro"], feet_on_ground=True); body.name = "Body"
for k, w in C["face"].items():
    if k.startswith("LR:"):
        d, n = k[3:].split("/")
        for s in "lr": target(body, f"{d}/{s}-{n}", w)
    else: target(body, k, w)
HS.set_character_skin(asset("skins", "young_asian_male", "young_asian_male.mhmat"), body, skin_type="ENHANCED_SSS")
me = body.data; co = body_coords(body); n = len(me.vertices)
P = np.zeros((n, 3), np.float32)
for i, c in co.items(): P[i] = c
# mặt nạ theo vật liệu MPFB (môi, móng)
part = [m.name.split(".")[-1] for m in me.materials]; print("NOTE parts", part, "height %.3f" % (P[:, 2].max() - P[list(co), 2].min()))
masks = {"lip": np.zeros(n), "nail": np.zeros(n)}
for p in me.polygons:
    k = part[p.material_index]
    for m_, w_ in (("lip", "lips"), ("nail", "nails")):
        if w_ in k: masks[m_][list(p.vertices)] = 1

def add(path, kind, mat="MAKESKIN"):
    return HS.add_mhclo_asset(path, body, asset_type=kind, subdiv_levels=1, material_type=mat)
eyes = add(asset("eyes", "high-poly", "high-poly.mhclo"), "Eyes", "PROCEDURAL_EYES"); eyes.name = "Eyes"
g = next(x for x in eyes.data.materials[0].node_tree.nodes if x.type == "GROUP")
for k, v in dict(IrisMajorColor=(.050, .020, .009, 1), IrisMinorColor=(.018, .007, .004, 1), IrisSection4Color=(.010, .006, .005, 1), EyeWhiteColor=(.74, .70, .66, 1), PupilSize=.30).items():
    g.inputs[k].default_value = v
for nm, a in (("Teeth", ("teeth", "teeth_base")), ("Tongue", ("tongue", "tongue01")), ("Eyebrows", ("eyebrows", C["brow_mesh"])), ("Eyelashes", ("eyelashes", "eyelashes01"))):
    add(asset(*a, a[1] + ".mhclo"), nm).name = nm
E_ = coords(eyes.data); ez = E_[:, 2].mean(); ex = np.abs(E_[:, 0]).mean(); ey = E_[:, 1].min()
L = P[masks["lip"] > 0]; lz0, lz1, lx = L[:, 2].min(), L[:, 2].max(), np.abs(L[:, 0]).max(); lc = (lz0 + lz1) / 2
print("NOTE eye", ez, ex, ey, "lip", lz0, lz1, lx)
ax = np.abs(P[:, 0]); front = smooth(ey + .075, ey + .045, P[:, 1])
stache = smooth(lx + .004, lx - .012, ax) * smooth(lz1 - .002, lz1 + .003, P[:, 2]) * smooth(lz1 + .016, lz1 + .010, P[:, 2])
chin = smooth(.030, .010, ax) * smooth(lz0 - .006, lz0 - .014, P[:, 2]) * smooth(lz0 - .055, lz0 - .035, P[:, 2])
jaw = smooth(lc + .012, lc - .030, P[:, 2]) * smooth(lz0 - .085, lz0 - .060, P[:, 2]) * .35
beard = np.clip(np.maximum(np.maximum(stache, chin * .85), jaw), 0, 1) * front * (1 - masks["lip"])
flush = np.exp(-((ax - .042) ** 2 + (P[:, 2] - (ez - .036)) ** 2) / .017 ** 2) + .8 * np.exp(-(ax ** 2 + (P[:, 2] - (ez - .036)) ** 2) / .013 ** 2)
for k, v in (("lip", masks["lip"]), ("nail", masks["nail"]), ("beard", beard), ("flush", flush * front)): attr(me, k, v)
attr(me, "rest_co", P, "FLOAT_VECTOR"); attr(me, "scalp", np.zeros(n))

T = C["tone"]; g = Mat("Skin_" + cid); img = bpy.data.images.load(asset("skins", "young_asian_male", "young_lightskinned_male_diffuse3.png"))
c = g.n("ShaderNodeHueSaturation", 0, {"Saturation": T["sat"], "Value": T["val"], "Color": g.n("ShaderNodeTexImage", 0, image=img)})
c = g.mix(c, T["tint"], 1.0, "MULTIPLY"); big, mid, fine = g.noise(11), g.noise(60), g.noise(420, 3)
c = g.mix(c, (1.10, .84, .78), g.m("MULTIPLY", g.attr("flush"), .0), "MULTIPLY")
c = g.mix(c, g.n("ShaderNodeHueSaturation", 0, {"Hue": .512, "Saturation": .80, "Value": .98, "Color": c}), g.attr("flush"))      # bớt đỏ mũi, má
c = g.mix(c, g.mix((.84, .79, .76), (1.12, 1.11, 1.09), mid), .9, "MULTIPLY")
c = g.mix(c, (.60, .46, .38), g.m("MULTIPLY", g.ramp(g.noise(170, 2, .5), .70, .76), .35), "MULTIPLY")          # tàn nhang, nốt nhỏ
c = g.mix(c, (.95, .80, .76), g.m("MULTIPLY", g.attr("lip"), .8), "MULTIPLY")
c = g.mix(c, g.n("ShaderNodeHueSaturation", 0, {"Saturation": .85, "Value": .84, "Color": c}), g.attr("lip"))
st = g.ramp(g.n("ShaderNodeTexNoise", 0, {"Vector": g.scaled((1, 1, .45)), "Scale": 1500.0, "Detail": 1.0}), .45, .60)     # chân râu
c = g.mix(c, (.16, .12, .105), g.m("MULTIPLY", g.attr("beard"), g.m("MULTIPLY", g.add(st, .75), C["beard"])), "MULTIPLY")
c = g.mix(c, (.045, .038, .036), g.m("MULTIPLY", g.attr("scalp"), .72))
r = g.m("SUBTRACT", g.ramp(mid, .3, .7, .46, .56), g.m("MULTIPLY", g.attr("lip"), .10))
v = g.n("ShaderNodeTexVoronoi", 0, {"Vector": g.p, "Scale": 1150.0}); h = g.add(g.m("MULTIPLY", g.ramp(v, 0, .55), .00005), g.m("MULTIPLY", g.noise(620), .00010), g.m("MULTIPLY", mid, .00035))
mt = g.out(c, r, h, Specular_IOR_Level=.38, Subsurface_Weight=.22, Subsurface_Radius=(1.0, .38, .22), Subsurface_Scale=.007)
for i in range(len(me.materials)): me.materials[i] = mt
if not any(m.type == "SUBSURF" for m in body.modifiers): body.modifiers.new("Subdivision", "SUBSURF")
sm = next(m for m in body.modifiers if m.type == "SUBSURF"); sm.levels, sm.render_levels = 1, 2
body.cycles.shadow_terminator_geometry_offset = .2
body["eye"] = (float(ex), float(ey), float(ez))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, cid + "_a.blend"))
if "duyet" in args():
    H = P[:, 2].max(); hd = (0, 0, H - .13); cycles(40); world((.5, .51, .52), .55)
    area("Key", (-1.3, -2.2, H + .5), hd, 1.2, 42); area("Fill", (1.8, -2, H), hd, 1.6, 16); area("Rim", (1, 1.8, H + .5), hd, .8, 25); area("Low", (0, -4, 1), (0, 0, .8), 2, 60)
    shoot(camera("F", (0, -1.25, H - .13), hd, 90), os.path.join(RENDERS, f"a_{cid}_1.png"), 480, 560)
    shoot(camera("Q", (.80, -.96, H - .11), hd, 90), os.path.join(RENDERS, f"a_{cid}_2.png"), 480, 560)
    shoot(camera("B", (0, -5.2, .95), (0, 0, H / 2), 80), os.path.join(RENDERS, f"a_{cid}_3.png"), 480, 560)
