"""Âm thanh cho hai zombie: s_nam.py + s_nu.py (nữ trễ .4 giây, nhỏ hơn). Dùng: <python có numpy> h_sound.py ra.wav"""
import os, subprocess, sys, tempfile, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TRE, NHO = .4, .62


def rd(n):
    p = os.path.join(T, n + ".wav"); subprocess.run([sys.executable, os.path.join(HERE, n + ".py"), p], check=True)
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2) / 32768, w.getframerate()


with tempfile.TemporaryDirectory() as T:
    a, sr = rd("s_nam"); b, _ = rd("s_nu")
k = int(TRE * sr); out = a.copy(); out[k:] += b[:-k] * NHO; out = np.tanh(out * 1.05); n = len(out); out *= np.minimum(1, (n - np.arange(n)) / (.5 * sr))[:, None]; out *= .89 / np.abs(out).max()
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype("<i2").tobytes()); w.close()
