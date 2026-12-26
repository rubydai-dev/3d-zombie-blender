"""(a) Tách xe khỏi ảnh phố, vá nền; trộn âm thanh. Blender -b --python a_anh_am.py"""
import bpy, os, sys, subprocess, wave, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.join(R, "am_thanh"); I = os.path.join(R, "anh")
im = bpy.data.images.load(os.path.join(I, "pho.png")); W, H = im.size; P = np.zeros(W * H * 4, np.float32); im.pixels.foreach_get(P); P = P.reshape(H, W, 4)[::-1, :, :3].copy()
def poly(pts, s, ox, oy): return np.array(pts, float) / s + (ox, oy)
C = dict(   # đa giác theo điểm ảnh, độ lệch ngang để lấy mẫu vá
    xe_may_phai=(poly([(118,500),(118,470),(150,400),(125,340),(150,320),(180,320),(250,270),(260,200),(290,166),(330,188),(520,262),(557,300),(550,350),(640,265),(630,208),(680,205),(690,150),(642,85),(650,72),(700,108),(765,150),(792,230),(785,340),(792,385),(830,450),(860,515),(842,600),(790,672),(700,702),(600,682),(545,622),(525,560),(470,560),(440,592),(290,522),(250,582),(180,588),(125,547)], 5, 830, 470), -150),
    o_to=(poly([(45,170),(55,145),(135,60),(262,60),(270,85),(320,47),(612,47),(652,70),(725,182),(790,78),(892,63),(897,175),(922,178),(927,345),(817,352),(812,412),(690,414),(400,408),(380,458),(315,458),(300,367),(265,402),(215,397),(212,337),(120,327),(85,250),(46,227)], 4, 710, 415), -215),
    xe_may_nga=(poly([(66,500),(90,462),(190,418),(250,340),(248,280),(270,278),(300,262),(408,264),(408,308),(340,308),(300,360),(330,410),(410,420),(430,380),(520,358),(660,360),(738,402),(778,460),(768,507),(700,533),(600,523),(420,552),(330,542),(300,582),(200,600),(98,572)], 5, 405, 430), 160),
    xe_tay_ga=(poly([(722,250),(738,180),(763,150),(757,30),(800,13),(870,48),(900,88),(1022,78),(1018,160),(1002,237),(940,250),(910,216),(800,227),(760,268)], 5, 405, 430), -72),
    cot_dien=(np.array([(444,507),(466,507),(473,0),(455,0)], float), 26))
def mask(p):
    y, x = np.mgrid[0:H, 0:W] + .5; m = np.zeros((H, W), bool); q = np.roll(p, -1, 0)
    for (x0, y0), (x1, y1) in zip(p, q):
        if y0 != y1: m ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return m.astype(np.float32)
def blur(m, n):
    for _ in range(n): m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return m
def save(name, rgb, a=None):
    o = bpy.data.images.new(name, W, H, alpha=True); o.alpha_mode = "STRAIGHT"; b = np.ones((H, W, 4), np.float32); b[..., :3] = rgb; b[..., 3] = 1 if a is None else a; o.pixels.foreach_set(b[::-1].ravel()); o.filepath_raw = os.path.join(I, name + ".png"); o.file_format = "PNG"; o.save()
bg = P.copy()
for n in ("cot_dien", "xe_tay_ga", "o_to", "xe_may_nga", "xe_may_phai"):
    p, dx = C[n]; m = mask(p); save("the_" + n, P, blur(m, 1)); g = np.clip(blur(m, 6) * 3, 0, 1)[..., None]; src = np.roll(bg, -dx, 1)
    if n == 'o_to': src[:, 868:] = np.roll(bg, -78, 1)[:, 868:]
    bg = bg * (1 - g) + src * g
save("pho_nen", bg)
# ---------- âm thanh ----------
SR = 44100; N = 11 * SR; mix = np.zeros(N, np.float32)
def load(n):
    w = os.path.join(R, "out", n + ".wav"); subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", os.path.join(A, n + ".mp3"), w], check=True)
    with wave.open(w) as f: return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
env = {}
for n, t0 in (("1_vinh", 0), ("2_hoang", 4.1), ("3_minh", 7.2)):
    x = load(n); r = np.sqrt(np.convolve(x ** 2, np.ones(1200) / 1200, "same")); print("NOTE", n, "bat dau nghe thay %.2f" % (np.argmax(r > .08 * r.max()) / SR), "het %.2f" % ((len(r) - np.argmax(r[::-1] > .08 * r.max())) / SR), "%.2f" % (len(x) / SR)); x = x * .62 / np.abs(x).max(); i = int(t0 * SR); x = x[:N - i]; mix[i:i + len(x)] += x
    env[n] = np.array([r[min(int(k / 24 * SR), len(r) - 1)] for k in range(int(len(r) / SR * 24) + 1)]) / r.max()
for n, rms in (("sfx_buoc_chan", .030), ("sfx_ba_lo", .013), ("sfx_gio", .011)):
    x = load(n)[:N]; print("NOTE", n, "rms", np.sqrt((x ** 2).mean())); x = np.clip(x * rms / np.sqrt((x ** 2).mean()), -.3, .3); mix[:len(x)] += x
f = np.minimum(1, np.minimum(np.arange(N) / (.15 * SR), (N - np.arange(N)) / (.6 * SR))); mix = np.clip(mix * f, -.97, .97); print("NOTE dinh am", np.abs(mix).max())
with wave.open(os.path.join(R, "out", "tieng.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
np.savez(os.path.join(R, "out", "bien_do.npz"), **env)
