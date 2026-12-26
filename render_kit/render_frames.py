"""Render các khung hình của blend/h_demo.blend. Không cần MPFB hay asset ngoài (mọi ảnh đã gói trong file).
Blender -b h_demo.blend --python render_frames.py -- OUT=<thư mục> [W=1920] [S=64] [DEVICE=OPTIX|CUDA|METAL] [LIST=<file số khung>] [PART=0/2]
Khung đã có trong OUT thì bỏ qua, nên chạy lại là render tiếp.
"""
import bpy, os, sys, time
a = dict(x.split("=", 1) for x in sys.argv[sys.argv.index("--") + 1:])
OUT, W, S = os.path.abspath(a["OUT"]), int(a.get("W", 1920)), int(a.get("S", 64))
RANGES = [(1, 108), (201, 272), (401, 508)]          # khớp SHOTS trong scripts/h_nam.py và h_nu.py
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences


def use(kind):
    try:
        prefs.compute_device_type = kind
    except TypeError:                                # bản Blender này không có loại GPU đó
        return False
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == kind
    return any(d.use for d in prefs.devices)


kind = next((k for k in ([a["DEVICE"]] if "DEVICE" in a else ["OPTIX", "CUDA", "METAL"]) if use(k)), None)
if not kind:
    print("NOTE LOI: khong thay GPU dung duoc", flush=True); sys.exit(3)      # không lặng lẽ render bằng CPU
print("NOTE GPU", kind, [d.name for d in prefs.devices if d.use], flush=True)
r, c = sc.render, sc.cycles
r.engine = "CYCLES"; c.device = "GPU"; c.samples = S; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
r.use_persistent_data = True; r.image_settings.file_format = "PNG"; r.use_stamp = False
r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 9 // 16, 100
if "LIST" in a:
    frames = [int(x) for x in open(a["LIST"]).read().split()]
else:
    frames = [f for lo, hi in RANGES for f in range(lo, hi + 1)]
i, n = map(int, a.get("PART", "0/1").split("/")); frames = frames[i::n]
marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
os.makedirs(OUT, exist_ok=True)
for k, f in enumerate(frames):
    p = os.path.join(OUT, f"{f:04d}.png")
    if os.path.exists(p):
        continue
    t = time.time(); sc.frame_set(f); sc.camera = [m for m in marks if m.frame <= f][-1].camera
    tmp = os.path.join(OUT, f"part_{f:04d}.png"); r.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, p)               # chỉ khung hoàn chỉnh mới có tên cuối
    print(f"NOTE khung {f} ({k + 1}/{len(frames)}) {time.time() - t:.1f}s", flush=True)
print("NOTE XONG", flush=True)
