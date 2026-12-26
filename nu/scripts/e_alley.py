"""Giai đoạn (e): hẻm đêm, đèn đường vàng, 3 camera -> blend/e_alley_night.blend
Thêm "roar" để nhân vật gầm:  ... e_alley.py -- roar close 1920
Render một phần / phóng to:  ... e_alley.py -- wide close  |  -- 1920  (chiều ngang)
"""
import bpy, bmesh, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from pose_tools import *

# ---------- CHỈNH Ở ĐÂY ----------
LAMP_COLOR = (1.0, 0.50, 0.14); MOON_COLOR = (0.36, 0.55, 1.0)
LAMP_BACK, LAMP_FRONT, MOON = 900, 300, 0.10      # đèn đường sau lưng, đèn tường phía trước, trăng
FOG = 0.015                                       # 0 = không sương
EXPOSURE = 0.25
EYE_LIGHT = 1.6                                   # đèn mắt nhỏ gần camera cận
SAMPLES, WIDTH = 96, 960
# ---------------------------------
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WIDTH = next((int(a) for a in args if a.isdigit()), WIDTH); roar = "roar" in args; props = dict(a.split("=") for a in args if "=" in a)      # ví dụ Look_Side=0.8 Snarl=0.5
only = [a for a in args if not a.isdigit() and a != "roar" and "=" not in a]
random.seed(5)
bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, "f_character.blend"))
sc = bpy.context.scene; O = bpy.data.objects
for o in [o for o in O if o.type in ("CAMERA", "LIGHT")]:
    O.remove(o)
rig = O["Zombie_Rig"]; pose(rig, ROAR if roar else WALK); rig["Roar"] = 1.0 if roar else 0.0
for k_, v_ in props.items():
    rig[k_] = float(v_)
rig.update_tag(); rig.show_in_front = False
col = bpy.data.collections.new("Alley"); sc.collection.children.link(col)


# ---------- vật liệu ----------
class M:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear()
        s.p = s.n("ShaderNodeNewGeometry"); x = s.t.nodes.new("ShaderNodeSeparateXYZ"); s.t.links.new(s.p, x.inputs[0]); s.x, s.y, s.z = x.outputs

    def put(s, k, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, k)
        else:
            k.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and k.type == "RGBA" else v

    def n(s, kind, out=0, ins=None, **pr):
        x = s.t.nodes.new(kind)
        for k, v in pr.items():
            setattr(x, k, v)
        for k, v in (ins or {}).items():
            s.put(x.inputs[k], v)
        return x.outputs[out]

    def mix(s, a, b, f):
        x = s.t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b)
        return x.outputs[2]

    def m(s, op, a, b=0.0):
        return s.n("ShaderNodeMath", 0, {0: a, 1: b}, operation=op)

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        return s.n("ShaderNodeMapRange", 0, {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP")

    def noise(s, sc_, det=5.0, r=.6, st=(1, 1, 1)):
        return s.n("ShaderNodeTexNoise", 0, {"Vector": s.n("ShaderNodeVectorMath", 0, {0: s.p, 1: st}, operation="MULTIPLY"), "Scale": sc_, "Detail": det, "Roughness": r})

    def done(s, c, r, h=0.0, **ex):
        b = s.t.nodes.new("ShaderNodeBsdfPrincipled"); nb = s.n("ShaderNodeBump", 0, {"Strength": 1.0, "Distance": 1.0, "Height": h})
        for k, v in {"Base Color": c, "Roughness": r, "Normal": nb, **ex}.items():
            s.put(b.inputs[k], v)
        s.t.links.new(b.outputs[0], s.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        return s.mat


def plaster(name, paint):
    g = M(name); n1, n2, n3 = g.noise(1.3, 7, .65), g.noise(7, 7, .7), g.noise(60, 4)
    peel = g.ramp(g.m("ADD", n1, g.m("MULTIPLY", n2, .45)), .74, .765)
    c = g.mix(paint, tuple(v * .55 for v in paint), g.ramp(n2, .35, .7))
    c = g.mix(c, (.17, .16, .145), peel)
    drip = g.m("MULTIPLY", g.ramp(g.noise(5, 6, .7, (1, 1, .09)), .50, .72), g.ramp(g.z, .8, 3.2, .25, 1)); c = g.mix(c, (.022, .021, .018), g.m("MULTIPLY", drip, .85))
    damp = g.ramp(g.m("SUBTRACT", g.z, g.m("MULTIPLY", n1, 1.7)), .10, -.55); c = g.mix(c, (.020, .024, .016), g.m("MULTIPLY", damp, .85))
    h = g.m("ADD", g.m("MULTIPLY", peel, -.004), g.m("ADD", g.m("MULTIPLY", n2, .006), g.m("MULTIPLY", n3, .0012)))
    return g.done(c, g.ramp(damp, 0, 1, .85, .45), h)


def ground():
    g = M("Wet_Concrete"); n1, n2, n3 = g.noise(.85, 5, .55), g.noise(9, 7, .7), g.noise(90, 4)
    pud = g.ramp(g.m("ADD", n1, g.m("MULTIPLY", g.ramp(g.m("ABSOLUTE", g.m("ADD", g.x, .15)), .9, 0), .07)), .53, .585)
    c = g.mix((.085, .080, .072), (.040, .038, .035), g.ramp(n2, .35, .68)); c = g.mix(c, (.012, .012, .011), g.m("MULTIPLY", pud, .85))
    ck = g.n("ShaderNodeTexVoronoi", 0, {"Vector": g.p, "Scale": 1.1}, feature="DISTANCE_TO_EDGE"); crack = g.ramp(g.m("ADD", ck, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .06)), .012, 0)
    c = g.mix(c, (.010, .010, .009), g.m("MULTIPLY", crack, .8)); dry = g.m("SUBTRACT", 1.0, pud)
    h = g.m("MULTIPLY", dry, g.m("ADD", g.m("MULTIPLY", n2, .012), g.m("ADD", g.m("MULTIPLY", n3, .0022), g.m("MULTIPLY", crack, -.006))))
    return g.done(c, g.n("ShaderNodeMix", 0, {0: pud, 2: g.ramp(n2, .3, .7, .30, .58), 3: .035}), h)


def metal(name, c, rust=.55, rough=.5):
    g = M(name); n = g.noise(6, 7, .7, (1, 1, .4)); f = g.ramp(n, rust, rust + .12)
    return g.done(g.mix(c, (.075, .028, .012), f), g.n("ShaderNodeMix", 0, {0: f, 2: rough, 3: .85}), g.m("MULTIPLY", n, .002), Metallic=g.n("ShaderNodeMix", 0, {0: f, 2: .5, 3: .05}))


def flat(name, c, r=.5, **ex):
    return M(name).done(c, r, 0.0, **ex)


def glow(name, c, s):
    g = M(name); g.t.links.new(g.n("ShaderNodeEmission", 0, {"Color": c, "Strength": s}), g.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return g.mat


PAINT = [plaster("Wall_Ochre", (.36, .25, .095)), plaster("Wall_Teal", (.10, .22, .20)), plaster("Wall_Grey", (.24, .235, .22)), plaster("Wall_Pink", (.32, .17, .13))]
STEEL, GREEN, DARK, RUST = metal("Shutter", (.17, .18, .18), .56), metal("Gate_Green", (.030, .075, .060), .55), flat("Black", (.006, .006, .007), .5), metal("Rust_Sheet", (.13, .12, .11), .46, .6)
CABLE, PVC, GLASS = flat("Cable", (.008, .008, .009), .45), flat("PVC", (.24, .245, .25), .4), flat("Window", (.008, .010, .013), .08)
ACM, RED, BAG = metal("AC", (.36, .36, .33), .64, .5), flat("Stool_Red", (.30, .018, .014), .35), flat("Trash_Bag", (.010, .010, .012), .22)


# ---------- hình khối ----------
def mesh(name, vs, fs, mat, smooth_=False):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(mat); me.update()
    if smooth_:
        me.shade_smooth()
    o = O.new(name, me); col.objects.link(o)
    return o


def box(name, lo, hi, mat, bev=.0):
    (a, b, c), (d, e, f) = lo, hi
    o = mesh(name, [(a, b, c), (d, b, c), (d, e, c), (a, e, c), (a, b, f), (d, b, f), (d, e, f), (a, e, f)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    if bev:
        m = o.modifiers.new("b", "BEVEL"); m.width = bev; m.segments = 2
    return o


def tube(name, pts, r, mat, poly=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.materials.append(mat)
    s = cu.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    o = O.new(name, cu); col.objects.link(o)
    return o


def corrug(name, x, y0, y1, z0, z1, mat, side, amp=.012, pitch=.075, horiz=True, out=0.0):
    """tấm gợn sóng: cửa cuốn (horiz) hoặc mái tôn (nghiêng ra ngoài 'out')"""
    n = int(((z1 - z0) if horiz else (y1 - y0)) / pitch * 6); vs, fs = [], []
    for i in range(n + 1):
        t = i / n; w = amp * math.sin(t * n / 6 * 2 * math.pi)
        vs += [(x + side * w, y0, z0 + (z1 - z0) * t), (x + side * w, y1, z0 + (z1 - z0) * t)] if horiz else [(x, y0 + (y1 - y0) * t, z1 + w), (x + side * out, y0 + (y1 - y0) * t, z0 + w)]
        if i:
            fs.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    return mesh(name, vs, fs, mat, True)


mesh("Ground", [(-4, -9, 0), (4, -9, 0), (4, 22, 0), (-4, 22, 0)], [(0, 1, 2, 3)], ground())
for side, X in ((1, -1.55), (-1, 1.50)):               # side = hướng ra lòng hẻm
    y = -8.0; k = 0 if side > 0 else 2
    while y < 18:
        L = random.uniform(3.0, 4.2); xf = X - side * random.uniform(0, .16); H = random.uniform(4.6, 7.2); y1 = y + L
        a, b = sorted((xf, xf - side * 3)); box("House", (a, y, -.1), (b, y1 - .02, H), PAINT[k % 4], .012)
        a, b = sorted((xf + side * .03, xf)); box("Plinth", (a, y + .01, 0), (b, y1 - .03, .42), PAINT[2], .006)
        dy = y + random.uniform(.35, .6); kind = k % 3
        if kind == 0:                                   # cửa cuốn
            corrug("Shutter", xf + side * .035, dy, dy + 2.2, .03, 2.45, STEEL, side); a, b = sorted((xf + side * .20, xf))
            box("ShutterBox", (a, dy - .08, 2.45), (b, dy + 2.28, 2.75), STEEL, .01)
        elif kind == 1:                                 # cổng sắt + cửa tối
            a, b = sorted((xf + side * .032, xf)); box("Door", (a, dy, .02), (b, dy + 1.5, 2.3), DARK)
            for i in range(14):
                tube("Bar", [(xf + side * .07, dy + .04 + i * .109, .04), (xf + side * .07, dy + .04 + i * .109, 2.3)], .008, GREEN)
            for z in (.08, .8, 1.5, 2.26):
                tube("Rail", [(xf + side * .07, dy, z), (xf + side * .07, dy + 1.5, z)], .014, GREEN)
        else:                                           # cửa sổ song sắt
            a, b = sorted((xf + side * .034, xf)); box("Win", (a, dy + .3, 1.15), (b, dy + 1.5, 2.25), GLASS)
            for i in range(9):
                tube("WinBar", [(xf + side * .06, dy + .34 + i * .14, 1.12), (xf + side * .06, dy + .34 + i * .14, 2.28)], .007, GREEN)
            a, b = sorted((xf + side * .10, xf)); box("Sill", (a, dy + .22, 1.05), (b, dy + 1.58, 1.12), PAINT[2], .006)
        a, b = sorted((xf + side * .036, xf)); box("Win2", (a, dy + .4, 3.35), (b, dy + 1.6, 4.4), GLASS)
        if k % 2 == 0:
            corrug("Awning", xf, y + .15, y1 - .25, 2.72, 3.05, RUST, side, .014, .09, False, .72)
        else:
            a, b = sorted((xf + side * .38, xf + side * .08)); yy = y1 - 1.25; box("AC", (a, yy, 2.75), (b, yy + .82, 3.33), ACM, .02)
            bx = xf + side * .385; tube("Fan", [(bx, yy + .32 + .22 * math.cos(t * .4), 3.04 + .22 * math.sin(t * .4)) for t in range(17)], .010, DARK)
        for j in range(random.randint(1, 2)):
            yy = y1 - .12 - j * .11; tube("Pipe", [(xf + side * .06, yy, 0), (xf + side * .06, yy, H - .4)], random.choice((.03, .045)), PVC)
        y = y1; k += 1
mesh("EndWall", [(-4, 18, 0), (4, 18, 0), (4, 18, 7), (-4, 18, 7)], [(0, 1, 2, 3)], PAINT[2])

# dây điện
for i in range(26):
    x0 = random.uniform(-1.35, -.55) if i < 17 else random.uniform(.8, 1.3); z0 = random.uniform(3.75, 4.75); dx = random.uniform(-.25, .25); sag = random.uniform(.12, .5)
    for a in (-7.5, .2, 5.6, 11):
        b = {-7.5: .2, .2: 5.6, 5.6: 11, 11: 17.5}[a]; tube("Wire", [(x0 + dx * math.sin((a + (b - a) * t / 14) * .4), a + (b - a) * t / 14, z0 - sag * 4 * (t / 14) * (1 - t / 14)) for t in range(15)], random.choice((.004, .006, .010)), CABLE)
for i in range(7):                                      # dây vắt ngang hẻm
    ya, yb = random.uniform(-3, 9), random.uniform(-3, 9); tube("Cross", [(-1.5 + 3 * t / 12, ya + (yb - ya) * t / 12 * .4, 4.3 + random.random() * .02 - .35 * 4 * (t / 12) * (1 - t / 12)) for t in range(13)], .006, CABLE)
box("Pole", (-1.36, 5.45, 0), (-1.12, 5.69, 7.5), PAINT[2], .02); box("Meters", (-1.42, 5.40, 1.9), (-1.06, 5.44, 2.5), ACM, .01)
for i in range(4):
    tube("Loop", [(-1.2 + .23 * math.cos(t * .42) * (1 + i * .05), 5.38 - i * .015, 4.1 + .30 * math.sin(t * .42) * (1 + i * .06)) for t in range(16)], .007, CABLE)


# đèn
def lamp(name, base, head, watts, look, angle, bulb):
    tube(name + "_Arm", [base, ((base[0] + head[0]) / 2, (base[1] + head[1]) / 2, head[2] + .16), (head[0], head[1], head[2] + .06)], .022, RUST)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=24, radius1=.17, radius2=.05, depth=.12, cap_ends=False); me = bpy.data.meshes.new("Shade"); bm.to_mesh(me); bm.free(); me.materials.append(DARK); s = O.new(name + "_Shade", me); s.location = Vector(head) + Vector((0, 0, .04)); col.objects.link(s)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.055); me = bpy.data.meshes.new("Bulb"); bm.to_mesh(me); bm.free(); me.materials.append(glow(name + "_Glow", LAMP_COLOR, bulb)); s = O.new(name + "_Bulb", me); s.location = Vector(head) - Vector((0, 0, .01)); s.visible_shadow = False; col.objects.link(s)
    d = bpy.data.lights.new(name, "SPOT"); d.energy = watts; d.color = LAMP_COLOR; d.spot_size = math.radians(angle); d.spot_blend = .6; d.shadow_soft_size = .07
    o = O.new(name, d); o.location = Vector(head) - Vector((0, 0, .07)); o.rotation_euler = (Vector(look) - o.location).to_track_quat("-Z", "Y").to_euler(); col.objects.link(o)


lamp("Street_Lamp", (-1.2, 5.45, 4.55), (-.45, 3.2, 4.45), LAMP_BACK, (-.10, .9, 0), 125, 90)
lamp("Wall_Lamp", (1.45, -1.75, 2.95), (1.02, -1.85, 2.85), LAMP_FRONT, (.0, -.15, 1.1), 120, 45)
lamp("Far_Lamp", (1.45, 13.0, 3.9), (.75, 13.0, 3.8), 700, (.2, 12.5, 0), 130, 70)
d = bpy.data.lights.new("Moon", "SUN"); d.energy = MOON; d.color = MOON_COLOR; d.angle = math.radians(1.5); o = O.new("Moon", d); o.rotation_euler = (math.radians(38), math.radians(-16), math.radians(200)); col.objects.link(o)
area("Moon_Front", (-1.3, -4.6, 4.6), (0, 0, .8), 1.6, 150, MOON_COLOR)      # trăng lọt vào từ đầu hẻm
area("Moon_Side", (-1.25, 1.6, 3.6), (0, 0, 1.3), .7, 60, MOON_COLOR)        # viền xanh bên phải nhân vật
hb = next(n for n in bpy.data.materials["Hair_Blond"].node_tree.nodes if n.type == "BSDF_HAIR_PRINCIPLED")
hb.inputs["Roughness"].default_value = .62; hb.inputs["Radial Roughness"].default_value = .7; hb.inputs["IOR"].default_value = 1.33   # tóc bết, bớt chói
w = sc.world; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.010, .018, .042, 1); bg.inputs[1].default_value = .35

# đồ vật
def stool(x, y, r=0.0, tip=False):
    vs, fs = [], []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        b = len(vs)
        for z, s in ((0, .145), (.26, .115)):
            vs += [(sx * s, sy * s, z), (sx * (s - .045), sy * s, z), (sx * (s - .045), sy * (s - .012), z), (sx * s, sy * (s - .045), z)]
        fs += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
    b = len(vs); vs += [(-.13, -.13, .25), (.13, -.13, .25), (.13, .13, .25), (-.13, .13, .25), (-.125, -.125, .28), (.125, -.125, .28), (.125, .125, .28), (-.125, .125, .28)]
    fs += [(b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i) for i in range(4)] + [(b + 4, b + 5, b + 6, b + 7)]
    o = mesh("Stool", vs, fs, RED); o.location = (x, y, .14 if tip else 0); o.rotation_euler = (math.radians(90) if tip else 0, 0, r)


stool(-1.12, 1.3, .3); stool(-.92, -.55, 1.1, True); stool(-1.15, 1.32, .5); O["Stool.002"].location.z = .07
for x, y, s in ((1.16, 1.5, .27), (1.22, 1.95, .23), (.98, 1.85, .19), (-1.2, 3.4, .25)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=s); me = bpy.data.meshes.new("Bag"); bm.to_mesh(me); bm.free(); me.materials.append(BAG); me.shade_smooth()
    o = O.new("Bag", me); o.location = (x, y, s * .72); o.scale = (1, 1, .85); o.rotation_euler.z = random.random() * 6; col.objects.link(o)
    for sz, st in ((.16, .13), (.045, .045)):
        t = bpy.data.textures.new("bag", "CLOUDS"); t.noise_scale = sz; m = o.modifiers.new("d", "DISPLACE"); m.texture = t; m.strength = st * s / .25; m.mid_level = .5

# sương
if FOG:
    fog = box("Fog", (-3.9, -8.9, -.05), (3.9, 17.9, 6.9), DARK); fm = bpy.data.materials.new("Fog"); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = FOG; v.inputs["Anisotropy"].default_value = .45; v.inputs["Color"].default_value = (.85, .9, 1, 1)
    nt.links.new(v.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"]); fog.data.materials.clear(); fog.data.materials.append(fm); fog.display_type = "WIRE"

# ---------- camera ----------
head = rig.matrix_world @ rig.pose.bones[PRE + "Head"].head; face = head + Vector((0, -.09, .07)); print("NOTE face", face)
area("Eye_Light", (.22, -1.75, 1.50), face + Vector((0, 0, .03)), .22, EYE_LIGHT, (.80, .88, 1.0))


def cam(name, loc, look, lens, f):
    c = camera(name, loc, look, lens); c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(loc) - face).length; c.data.dof.aperture_fstop = f; c.data.clip_end = 100
    return c


SHOTS = [("e_wide.png", cam("Cam_Wide", (.35, -5.4, .62), (-.02, 0, 1.05), 34, 4.0)), ("e_medium.png", cam("Cam_Medium", (-.55, -2.7, 1.15), (.0, -.1, 1.20), 45, 2.8)),
         ("e_close.png", cam("Cam_Close", (.42, -1.42, face.z - .04), (.02, face.y, face.z - .03), 70, 2.8))]
setup_cycles(SAMPLES); sc.view_settings.exposure = EXPOSURE; sc.view_settings.look = "AgX - Medium High Contrast"
c = sc.cycles; c.max_bounces = 6; c.volume_bounces = 0; c.sample_clamp_indirect = 3; c.adaptive_threshold = .03
for i, (_, k) in enumerate(SHOTS):                     # mỗi camera gắn một marker: khung 1, 2, 3
    mk = sc.timeline_markers.new(k.name, frame=i + 1); mk.camera = k
sc.frame_set(1); sc.camera = SHOTS[0][1]; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
bpy.ops.file.pack_all()
if not roar and not props:                                           # bản lưu giữ mặt bình thường, kéo thanh Roar trên rig để gầm
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, "e_alley_night.blend"))
for i, (f, k) in enumerate(SHOTS):
    if not only or f[2:-4] in only:
        sc.frame_set(i + 1)                            # marker chọn đúng camera
        render(k, f.replace("e_", "g_alley_") if props else f.replace("e_", "f_alley_roar_") if roar else f, WIDTH, WIDTH * 9 // 16)
