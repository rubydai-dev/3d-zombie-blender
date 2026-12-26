"""(c) Render khung hình: -- <thư mục> <rộng> <mẫu> <đầu> <cuối> [bước] [EEVEE]"""
import bpy, sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "nhom_song", "scripts"))
from lib import cycles
a = sys.argv[sys.argv.index("--") + 1:]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bpy.ops.wm.open_mainfile(filepath=os.path.join(R, "blend", "pho.blend")); s = bpy.context.scene
W, S, f0, f1 = map(int, a[1:5]); st = int(a[5]) if len(a) > 5 else 1; cycles(S); s.view_settings.view_transform = "Standard"
if "EEVEE" in a: s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = S
s.render.resolution_x, s.render.resolution_y = W, int(W * 9 / 16) // 2 * 2; s.render.image_settings.file_format = "PNG"; os.makedirs(os.path.join(R, a[0]), exist_ok=True)
for f in range(f0, f1 + 1, st):
    p = os.path.join(R, a[0], f"{f:04d}.png")
    if os.path.exists(p): continue
    t = time.time(); s.frame_set(f); s.render.filepath = p; bpy.ops.render.render(write_still=True); print(f"NOTE khung {f} {time.time()-t:.1f}s", flush=True)
