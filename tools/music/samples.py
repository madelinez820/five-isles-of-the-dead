"""Measure every sample used: true pitch, onset, sustain level. Writes src/samples.json"""
import os, re, json, sys
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.join(os.path.dirname(__file__), "../src/vsco")
SETS = {  # name: (folder, filename must match)
 "vn": ("Strings/Violin Section/susVib", "_v1"), "va": ("Strings/Viola Section/susvib", "_v1"), "vc": ("Strings/Cello Section/susvib", "_v1"),
 "vnL": ("Strings/Violin Section/susVib", "_v2"), "vaL": ("Strings/Viola Section/susvib", "_v2"), "vcL": ("Strings/Cello Section/susvib", "_v3"),
 "cb": ("Strings/Solo Contrabass/SusVib", "_v1"), "vcp": ("Strings/Cello Section/pizzT", "_v1"), "cbp": ("Strings/Solo Contrabass/Pizz", "_v1"),
 "harp": ("Strings/Harp", "."), "hn": ("Brass/F Horn/sus", "_v1"), "hnm": ("Brass/F Horn/mute", "_v1"), "tuba": ("Brass/Tuba/sus", "_v1"),
 "tbn": ("Brass/Tenor Trombone/sus", "_v1"), "tpt": ("Brass/Trumpet/sus", "_v1"), "fag": ("Woodwinds/Bassoon/sus", "_v1"),
 "cl": ("Woodwinds/Clarinet/susLong", "_v1"), "ob": ("Woodwinds/Oboe/Sus", "_v1"),
 "timp": ("Percussion/Timpani", "Hit_v1"), "timpr": ("Percussion/Timpani/Rolls", "_v3")}
def f0(x, sr, lo, hi):
    """autocorrelation peak on a whitened-ish spectrum, first strong peak wins"""
    n = 2 ** int(np.ceil(np.log2(len(x) * 2))); X = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)); f = np.fft.rfftfreq(n, 1 / sr)
    X[(f < 25) | (f > 4000)] = 0; ac = np.fft.irfft(X ** 1.2)[: int(sr / 25)]; a, b = int(sr / hi), int(sr / lo) + 1
    r = ac[a:b]; pk = [i for i in range(1, len(r) - 1) if r[i] > r[i - 1] and r[i] >= r[i + 1]]
    top = max(r[i] for i in pk); c = a + next(i for i in pk if r[i] > .88 * top)
    d = (ac[c - 1] - ac[c + 1]) / (2 * (ac[c - 1] - 2 * ac[c] + ac[c + 1])); return sr / (c + d)
def one(a):
    s, p = a; x, sr = sf.read(p); x = x if x.ndim > 1 else np.stack([x, x], 1); m = x.mean(1)
    e = np.sqrt(np.convolve(m ** 2, np.ones(441) / 441, "same")); pk = e.max(); on = int(np.argmax(e > pk * .03))
    att = int(np.argmax(e > pk * .5)) - on; end = len(e) - int(np.argmax(e[::-1] > pk * .12))
    plucked = s in ("vcp", "cbp", "harp", "timp")
    a0, a1 = (on + sr // 20, on + sr) if plucked else (on + sr // 2, min(end, on + 4 * sr))
    seg = m[a0:a1]; r = re.search(r"_([A-G]#?)(\d)", os.path.basename(p)); name = r[0][1:] if r else ""
    hz = f0(seg, sr, 40, 1300) if s not in ("timp", "timpr") else f0(seg, sr, 60, 260)
    return dict(set=s, path=os.path.relpath(p, ROOT), name=name, midi=round(69 + 12 * np.log2(hz / 440), 3), on=on / sr, att=round(att / sr, 3), end=round(end / sr, 2), rms=float(np.sqrt((seg ** 2).mean())), peak=float(abs(x).max()))
jobs = [(s, os.path.join(ROOT, d, f)) for s, (d, k) in SETS.items() for f in sorted(os.listdir(os.path.join(ROOT, d))) if f.endswith(".wav") and k in f]
if __name__ == "__main__":
    with ProcessPoolExecutor(14) as ex: res = list(ex.map(one, jobs))
    N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
    for r in res:
        if r["name"]:
            n = r["name"]; nom = N[n[0]] + ("#" in n) + 12 * (int(n[-1]) + 1); r["off"] = round(r["midi"] - nom, 2)
        print(r["set"], r["name"], r["midi"], r.get("off"), "on %.2f att %.2f end %.1f rms %.1f dB" % (r["on"], r["att"], r["end"], 20 * np.log10(r["rms"])))
    json.dump(res, open(os.path.join(ROOT, "../samples.json"), "w"))
