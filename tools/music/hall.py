"""Synthetic impulse responses: a dark hall (and a rock chamber for the knock). No recorded IR is used."""
import numpy as np
from scipy.signal import butter, sosfilt
def ir(sr, seed, rt, pre=.028, rise=.05, er=14, er_span=.09, er_gain=1.0, length=6.0):
    """rt: list of (low Hz, high Hz, RT60 s, gain). Decorrelated stereo noise per band, plus sparse early reflections."""
    g = np.random.default_rng(seed); n = int(sr * length); t = np.arange(n) / sr; out = np.zeros((n, 2))
    for lo, hi, r, a in rt:
        sos = butter(2, [lo, hi], "band", fs=sr, output="sos"); x = sosfilt(sos, g.standard_normal((n, 2)), axis=0)
        mid = x.mean(1, keepdims=True); x = x + mid * (.9 if hi < 260 else .25)          # lows more mono, like a real room
        out += a * x * (10 ** (-3 * t / r))[:, None]
    out *= (1 - np.exp(-t / rise))[:, None]
    out = np.roll(out, int(pre * sr), 0); out[: int(pre * sr)] = 0; out *= np.minimum(1, (length - t) / .5)[:, None]
    e = np.zeros((n, 2)); w = np.hanning(int(sr * .0012) | 1); w /= w.sum()
    for i in range(er):
        d = .012 + er_span * ((i + g.random()) / er) ** 1.2; amp = er_gain * .55 * np.exp(-d * 18) * g.choice([-1, 1]); p = g.uniform(-.9, .9)
        k = int(d * sr); e[k:k + len(w), 0] += w * amp * np.sqrt((1 - p) / 2); e[k:k + len(w), 1] += w * amp * np.sqrt((1 + p) / 2)
    out /= np.sqrt((out ** 2).sum(0).mean()); return out + e
def concert(sr, seed=1909):
    return ir(sr, seed, [(45, 160, 3.0, .85), (160, 500, 3.4, .9), (500, 1600, 3.0, .72), (1600, 4200, 2.1, .46), (4200, 9000, 1.2, .22)])
