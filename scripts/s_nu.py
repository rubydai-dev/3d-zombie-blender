"""Tiếng của zombie nữ (tổng hợp bằng numpy, khớp h_nu.py). h_sound.py gọi file này."""
import sys, wave, numpy as np
SR = 48000; D = 13.0; N = int(SR * D); rng = np.random.default_rng(3); out = np.zeros((N, 2)); t = np.arange(N) / SR
def band(x, lo, hi, soft=.25):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-3
    return np.fft.irfft(F / np.sqrt(1 + (lo / f) ** (2 / soft)) / np.sqrt(1 + (f / hi) ** (2 / soft)), len(x))
def norm(x): return x / (np.abs(x).max() + 1e-9)
def add(x, at, g, pan=0.0):
    i = int(at * SR); n = min(len(x), N - i); a = (pan + 1) * np.pi / 4
    if n > 0: out[i:i + n, 0] += x[:n] * g * np.cos(a) * 1.41; out[i:i + n, 1] += x[:n] * g * np.sin(a) * 1.41
sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
def slow(n, hz): k = max(4, int(n / SR * hz) + 3); return np.interp(np.arange(n), np.linspace(0, n, k), rng.uniform(-1, 1, k))
# nền: gió hẻm, đèn đường ù, nước nhỏ giọt
for ch in (0, 1):
    out[:, ch] += norm(band(rng.normal(size=N), 90, 420)) * .085 * (1 + .5 * slow(N, .6)) + norm(band(rng.normal(size=N), 25, 80)) * .10
hum = sum(np.sin(2 * np.pi * 100 * k * t + k) / k ** 1.3 for k in (1, 2, 3, 4, 6, 8)); out += (hum * .011 * (1 + .35 * (slow(N, 14) > .75)))[:, None]
for at, p in ((.9, -.6), (2.55, .5), (4.0, -.3), (6.1, .6), (8.35, -.5), (9.6, .4)):
    n = int(.22 * SR); q = np.arange(n) / SR; add(np.sin(2 * np.pi * (900 * q + 1500 * q * q * 3)) * np.exp(-q * 32), at, .045, p)
out[:] = 0                                          # gió, đèn, nước đã có ở s_nam.py
# bước chân: trái đặt mạnh, phải kéo lê
def step(g, at, p=0):
    n = int(.25 * SR); q = np.arange(n) / SR
    add(norm(band(rng.normal(size=n) * np.exp(-q * 38), 120, 1500)) * .7 + np.sin(2 * np.pi * 68 * q) * np.exp(-q * 26) * .6, at, g, p); add(norm(band(rng.normal(size=n) * np.exp(-q * 60), 1500, 6000)), at + .045, g * .25, p)
def drag(g, at, L, p=0):
    n = int(L * SR); q = np.linspace(0, 1, n); add(norm(band(rng.normal(size=n), 700, 4200) * (1 + .7 * slow(n, 55))) * np.sin(np.pi * q ** .8) ** 1.3, at, g, p)
C = 1.5
for start, len_, t0, g in ((0, 4.5, .2, .20), (4.5, 3.0, 5.0, .32)):       # (giây trong phim, dài, t của dáng đi, độ to)
    for k in range(0, 8):
        L_ = (k + .36) * C - t0; R_ = (k - .5) * C - t0
        gg = g * (1 + .5 * L_ / len_ if start == 0 else 1)
        if 0 <= L_ < len_: step(gg, start + L_, .1)
        if 0 <= R_ < len_ - .2: drag(gg * .5, start + R_, .46 * C, -.1); step(gg * .45, start + R_ + .46 * C, -.1)
# giọng: xung thanh môn có rung thô qua các formant, đi qua méo tiếng
def voice(L, f0, form, env, rough=.5, breath=.3, drive=2.5):
    n = int(L * SR); q = np.arange(n) / n; pitch = np.interp(q, np.linspace(0, 1, len(f0)), f0) * (1 + .07 * slow(n, 24) + .05 * slow(n, 70))
    ph = np.cumsum(pitch) / SR; src = (1 - 2 * (ph % 1)) + rough * (1 - 2 * ((ph / 2) % 1)) + rough * .7 * (1 - 2 * ((ph * 1.017 + .3) % 1)); src *= 1 + rough * np.sin(2 * np.pi * np.cumsum(27 + 9 * slow(n, 9)) / SR)
    src = norm(src) + breath * rng.normal(size=n) * (.6 + .4 * slow(n, 30)); y = np.zeros(n)
    for f, bw, a in form: y += norm(band(src, f - bw, f + bw, .3)) * a
    return norm(np.tanh(drive * norm(y))) * np.interp(q, *zip(*env))
def growl(L, g, at, f=62, p=0): f *= 1.65; add(voice(L, (f, f * 1.15, f * .85), ((400, 130, 1), (980, 230, .5), (2550, 550, .20)), ((0, 0), (.25, 1), (.6, .8), (1, 0)), .8, .22, 1.8), at, g, p)
growl(1.3, .07, .9); growl(1.1, .10, 3.2, 70); growl(1.2, .17, 5.0, 66); growl(.8, .22, 6.6, 78)
S3 = 7.5; growl(1.0, .16, S3 + .5, 58); growl(.85, .34, S3 + 2.0, 82)
roar = ((760, 250, 1), (1420, 330, .85), (3000, 650, .50), (4400, 900, .26), (330, 110, .5)); env = ((0, 0), (.06, 1), (.55, .95), (.8, .55), (1, 0))
R0 = S3 + 2.72
add(voice(2.1, (230, 430, 385, 300, 170), roar, env, .8, .55, 3.6), R0, .52); add(voice(2.1, (110, 200, 175, 140, 82), roar, env, .9, .35, 3.0), R0, .30, -.3); add(voice(2.0, (340, 640, 540, 420, 250), roar, env, .6, .8, 3.0), R0 + .015, .17, .35)
n = int(1.2 * SR); q = np.arange(n) / SR; add(np.sin(2 * np.pi * (30 * q + 9 * (1 - np.exp(-q * 7)))) * np.exp(-q * 3.2), R0, .50)
n = int(.6 * SR); add(norm(band(rng.normal(size=n), 300, 2500)) * np.linspace(0, 1, n) ** 3, R0 - .6, .10)      # hít vào
# vang hẻm: hai bức tường gần
n = int(1.5 * SR); q = np.arange(n) / SR; M = N + n; wet = np.zeros_like(out)
for ch in (0, 1):
    ir = band(rng.normal(size=n), 180, 3800) * np.exp(-q * 5.2)
    for d, a in ((.011, 9), (.019, 7), (.031, 5), (.047, 4)): ir[int((d + ch * .003) * SR)] += a * ir.std()
    ir /= np.sqrt((ir ** 2).sum()); wet[:, ch] = np.fft.irfft(np.fft.rfft(out[:, ch], M) * np.fft.rfft(ir, M), M)[:N]
out = out + wet * .30; out *= np.minimum(1, np.minimum(t / .05, (D - t) / .5))[:, None]; out = np.tanh(out * 1.15); out *= .89 / np.abs(out).max()
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes()); w.close()
