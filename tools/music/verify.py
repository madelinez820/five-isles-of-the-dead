"""Decode the delivered files and compare with the masters: length, seam, peak, loudness. usage: verify.py WORK OUT"""
import sys, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln, os
W, O = sys.argv[1:]; sr = 44100
for n in sorted(os.listdir(O)):
    b, e = os.path.splitext(n)
    if e not in (".ogg", ".m4a"): continue
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{O}/{n}", "-f", "f32le", "-ac", "2", "-ar", "44100", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2); m = sf.read(f"{W}/{b}.wav")[0]; s = ""
    if b in ("isle", "sea", "wind"):
        y = x[: len(m)]; w = np.concatenate([y[-sr:], y[:sr]]); d = abs(np.diff(w, 2, axis=0)).max(1); q = sr // 20; edge = [20 * np.log10(np.sqrt((w[a:a + q] ** 2).mean()) + 1e-9) for a in (sr - 2 * q, sr - q, sr, sr + q)]
        s = "LUFS %.1f | seam %.5f (nearby max %.5f) | 50 ms levels round the join %s" % (pyln.Meter(sr).integrated_loudness(x.astype(float)), d[sr - 6:sr + 6].max(), d.max(), " ".join("%.1f" % v for v in edge))
    print("%-11s %8.3f s, %+d samples vs master, peak %.1f dB, %d KB %s" % (n, len(x) / sr, len(x) - len(m), 20 * np.log10(abs(x).max()), os.path.getsize(f"{O}/{n}") >> 10, s))
