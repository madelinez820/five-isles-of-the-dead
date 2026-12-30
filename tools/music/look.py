"""Pictures and band levels of the ambience files. usage: look.py DIR OUT.png"""
import sys, numpy as np, soundfile as sf, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from scipy.signal import stft
D = sys.argv[1]; names = "sea wind knock step1 step2 step5 stone1 stone3".split(); fig, ax = plt.subplots(4, 4, figsize=(22, 17)); ax = ax.T.reshape(-1)
for k, n in enumerate(names):
    x, sr = sf.read(f"{D}/{n}.wav"); m = x.mean(1); N = 4096 if len(m) > 5 * sr else 1024; f, t, Z = stft(m, sr, nperseg=N, noverlap=N * 3 // 4); a = ax[2 * k]; d = 20 * np.log10(abs(Z) + 1e-8); a.pcolormesh(t, f, d, vmin=d.max() - 75, vmax=d.max(), cmap="magma", shading="auto"); a.set_yscale("log"); a.set_ylim(40, 12000); a.set_title(n); ax[2 * k + 1].plot(np.arange(len(m)) / sr, m, lw=.5)
    P = abs(np.fft.rfft(m)) ** 2; q = np.fft.rfftfreq(len(m), 1 / sr); print(n, "bands", [round(float(10 * np.log10(P[(q >= a) & (q < b)].sum() / P.sum())), 1) for a, b in ((30, 120), (120, 300), (300, 800), (800, 2000), (2000, 5000), (5000, 12000))], "crest %.0f dB" % (20 * np.log10(abs(m).max() / m.std())))
    if n in ("sea", "wind"): w = np.concatenate([m[-sr:], m[:sr]]); q = abs(np.diff(w, 2)); print("   seam", q[sr - 3:sr + 3].max(), "nearby max", q.max())
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=55)
