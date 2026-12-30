"""Listen with numbers. usage: check.py isle.wav OUT.png   (needs isle.json beside it, and bus_*.wav for the note check)"""
import sys, os, json, glob
import numpy as np, soundfile as sf, pyloudnorm as pyln
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import stft
x, sr = sf.read(sys.argv[1]); m = x.mean(1); J = json.load(open(sys.argv[1][:-4] + ".json")); S = J["start"]; O = J["order"]
print("LUFS %.2f  peak %.2f dB  corr L/R %.2f" % (pyln.Meter(sr).integrated_loudness(x), 20 * np.log10(abs(x).max()), np.corrcoef(x.T)[0, 1]))
# seam: the biggest sample-to-sample second difference at the join against the rest of the file
w = np.concatenate([x[-sr:], x[:sr]]); d = abs(np.diff(w, 2, axis=0)).max(1); print("seam jump %.6f, usual max nearby %.6f, 99.9%% %.6f" % (d[sr - 4:sr + 4].max(), d.max(), np.quantile(d, .999)))
d = abs(np.diff(m, 2)); med = np.array([np.median(d[max(0, i - 2000):i + 2000]) for i in np.argsort(d)[-5:]]); i = np.argsort(d)[-5:]; print("largest jumps at s", np.round(i / sr, 2), "ratio to local median", np.round(d[i] / med, 1))
P = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / sr); tot = P.sum()
print("bands dB:", {f"{a}-{b}": round(10 * np.log10(P[(f >= a) & (f < b)].sum() / tot), 1) for a, b in ((20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))})
print("bar loudness:", " ".join("%d:%.0f" % (b, 20 * np.log10(np.sqrt((m[int(S[k] * sr):int(S[k + 1] * sr)] ** 2).mean()))) for k, b in enumerate(O)))
# notes: is every written pitch there, and is there energy at pitches nobody plays?
nf = 16384; f, t, Z = stft(m, sr, nperseg=nf, noverlap=nf - 2048, nfft=nf * 2); A = np.abs(Z)
def at(p, T0, T1):
    k = (t >= T0) & (t <= T1); h = 440 * 2 ** ((p - 69) / 12); b = (f > h * 2 ** (-.35 / 12)) & (f < h * 2 ** (.35 / 12)); return A[b][:, k].max() if b.any() and k.any() else 0
miss = []; tot = 0
for n, b, a, z, p in J["log"]:
    if z - a < .4 or n.startswith("timp") or p < 57: continue
    v = at(p, a + .12, min(z, a + 1.2)); nb = max(np.median([at(p + q, a + .12, min(z, a + 1.2)) for q in (-.6, .6)]), 1e-9); tot += 1
    if v < 1.15 * nb: miss.append((n, b, p))
print("notes checked", tot, "not clearly present:", len(miss)); from collections import Counter; print(Counter(n for n, _, _ in miss).most_common(12))
stray = Counter()
for k, b in enumerate(O):
    act = {p for n, _, a, z, p in J["log"] if a < S[k + 1] + .05 and z > S[k] - 1.2}; H = {round(p + 12 * np.log2(h)) for p in act for h in range(1, 9)}
    ref = max(at(p, S[k] + .2, S[k + 1]) for p in act)
    for p in range(57, 84):
        if p not in H and at(p, S[k] + .2, S[k + 1]) > .10 * ref: stray[(b, p)] += 1
print("stray pitches (bar, midi):", dict(stray))
fig, ax = plt.subplots(3, 1, figsize=(18, 13)); D = 20 * np.log10(A + 1e-7); ax[0].pcolormesh(t, f, D, vmin=-110, vmax=-35, cmap="magma", shading="auto"); ax[0].set_yscale("log"); ax[0].set_ylim(35, 12000)
for k, b in enumerate(O): ax[0].text(S[k], 13000, str(b), fontsize=7)
e = np.sqrt(np.convolve(m ** 2, np.ones(2205) / 2205, "same"))[::441]; ax[1].plot(np.arange(len(e)) * 441 / sr, 20 * np.log10(e + 1e-6)); ax[1].set_ylim(-60, -5); ax[1].grid()
k0 = int(12 * sr); q = m[k0:k0 + 12 * sr]; f2, t2, Z2 = stft(q, sr, nperseg=4096, noverlap=3840); ax[2].pcolormesh(t2 + 12, f2, 20 * np.log10(abs(Z2) + 1e-7), vmin=-105, vmax=-35, cmap="magma", shading="auto"); ax[2].set_ylim(30, 2500); plt.tight_layout(); plt.savefig(sys.argv[2], dpi=70)
