"""Sea, wind, steps and the knock. Water = Minnaert bubbles (small ringing cavities whose pitch rises as they close) + granular wash.
usage: ambience.py OUTDIR      Loops are built circularly, so they have no seam."""
import os, sys
import numpy as np, soundfile as sf
from scipy.fft import rfft, irfft
from scipy.signal import resample_poly, fftconvolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from hall import ir
SR = 44100; OUT = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); dB = lambda x: 10 ** (x / 20)
def noise(g, n, f0, f1, tilt=0, soft=.35):
    """circular noise between f0 and f1 Hz with soft (log-gaussian) edges; tilt in dB/octave"""
    f = np.fft.rfftfreq(n, 1 / SR) + 1e-6; lf = np.log2(f); a = np.exp(-np.maximum(0, np.log2(f0) - lf) ** 2 / (2 * soft ** 2)) * np.exp(-np.maximum(0, lf - np.log2(f1)) ** 2 / (2 * soft ** 2)) * dB(tilt * (lf - np.log2(f0)))
    x = irfft(a * np.exp(2j * np.pi * g.random(len(f))), n=n); return x / x.std()
def slow(g, n, period, lo=0., hi=1.):
    """smooth circular random curve, one wave per `period` seconds or so"""
    k = np.arange(n // 2 + 1); c = n / SR / period; z = np.zeros(len(k), complex); m = (k > 0) & (k < 4 * c); z[m] = np.exp(-(k[m] / c) ** 2 / 2) * (g.standard_normal(m.sum()) + 1j * g.standard_normal(m.sum()))
    x = irfft(z, n=n); x = (x - x.min()) / (x.max() - x.min()); return lo + (hi - lo) * x
def bubble(g, f, amp, rise=None):
    d = max((.13 * f + .0072 * f ** 1.5) / 4, 26); n = int(min(6 / d, .5) * SR); t = np.arange(n) / SR; xi = g.uniform(.02, .12) if rise is None else rise      # damping after Minnaert / van den Doel, gentler
    a = np.minimum(1, t / (1.2 / f + .0012)); ph = 2 * np.pi * f * (t + .5 * xi * d * t ** 2); return amp * a * np.exp(-d * t) * np.sin(ph) * np.minimum(1, (n - np.arange(n)) / 60)
def put(buf, x, t, pan, loop):
    th = (pan + 1) * np.pi / 4; i = int(t * SR) + np.arange(len(x)); keep = slice(None)
    if loop: i %= len(buf)
    else: keep = i < len(buf); i = i[keep]; x = x[keep]
    buf[i, 0] += x * np.cos(th); buf[i, 1] += x * np.sin(th)
def circ(x, h): n = len(x); h = np.pad(h, ((0, max(0, n - len(h))), (0, 0)))[:n]; return irfft(rfft(x, axis=0) * rfft(h, axis=0), n=n, axis=0)
def grains(g, n, dens, f0, f1):
    """noise broken into droplets: sparse, uneven, never a steady hiss"""
    e = np.zeros(n); k = g.integers(0, n, int(dens * n / SR)); np.add.at(e, k, g.exponential(1, len(k)) ** 1.6); w = np.exp(-np.arange(int(.012 * SR)) / (.0028 * SR)); w[:20] *= np.linspace(0, 1, 20)
    e = irfft(rfft(e) * rfft(np.pad(w, (0, n - len(w)))), n=n); return e / (e.std() + 1e-9) * noise(g, n, f0, f1, -4)
cove = ir(SR, 7, [(60, 200, .9, .5), (200, 900, 1.1, 1), (900, 3500, .8, .7), (3500, 9000, .45, .4)], pre=.006, rise=.012, er=10, er_span=.05, length=1.8)
def finish(name, x, lufs=None, peak=None):
    import pyloudnorm as pyln
    if lufs is not None: x = x * dB(lufs - pyln.Meter(SR).integrated_loudness(np.concatenate([x, x[:SR * 2]])))
    if peak is not None: x = x * dB(peak) / abs(x).max()
    assert abs(x).max() < .9, name; sf.write(f"{OUT}/{name}.wav", x, SR, subtype="PCM_24"); print(name, "%.2f s peak %.1f dB" % (len(x) / SR, 20 * np.log10(abs(x).max())))
# ---------------------------------------------------------------- sea: small laps against rock, long gaps, almost still
def sea():
    g = np.random.default_rng(1880); n = 1464 * 1024; T = n / SR; b = np.zeros((n, 2)); t = 0.8; laps = []
    while t < T - 1.2: laps.append((t, g.uniform(.4, .85), g.uniform(-.65, .65))); laps.append((t + g.uniform(.7, 1.5), g.uniform(.12, .3), g.uniform(-.9, .9))); t += g.uniform(1.6, 3.6)
    for t0, a, pan in laps:
        L = g.uniform(2.3, 3.6); m = int(L * SR); u = np.arange(m) / m; env = (np.sin(np.pi * np.minimum(1, u / .44) / 2) ** 2.4) * np.exp(-np.maximum(0, u - .34) * 4.2) * np.minimum(1, (1 - u) / .15)
        low = noise(g, m, 110, 420, -3) * env * .055; wash = grains(g, m, 900, 420, 1500) * env ** 1.4 * .030; fizz = grains(g, m, 420, 1500, 4200) * np.roll(env, int(.10 * m)) ** 2 * .008
        for y, w in ((low, .5), (wash, .8), (fizz, 1.)): put(b, y * a, t0, np.clip(pan * w, -1, 1), True)
        for _ in range(int(g.uniform(45, 80) * a)):                                                            # water closing in the cracks, mostly just after the crest
            tt = t0 + L * np.clip(g.normal(.46, .17), .1, 1.15); f = np.exp(g.normal(np.log(620), .50)); put(b, bubble(g, np.clip(f, 210, 2600), a * .026 * (500 / f) ** .5 * g.exponential(.8)), tt, np.clip(pan + g.normal(0, .25), -1, 1), True)
        for _ in range(g.integers(1, 4)): put(b, bubble(g, g.uniform(150, 290), a * .055 * g.uniform(.4, 1), .10), t0 + L * g.uniform(.3, .7), np.clip(pan + g.normal(0, .1), -1, 1), True)     # hollow 'glup' under the ledge
    for _ in range(420): put(b, bubble(g, np.exp(g.normal(np.log(800), .45)), .0055 * g.exponential(1)), g.uniform(0, T), g.uniform(-.9, .9), True)
    for c in (0, 1): b[:, c] += noise(g, n, 60, 260, -5) * .0085 * slow(g, n, 7, .4, 1) + noise(g, n, 300, 1400, -5) * .0060 * slow(g, n, 3.5, .25, 1)
    finish("sea", b * .8 + circ(b, cove) * .30, lufs=-31)
# ---------------------------------------------------------------- wind: air first, then the needles answer it
def wind():
    g = np.random.default_rng(1883); n = 1636 * 1024; T = n / SR; gust = .62 * slow(g, n, 11) + .38 * slow(g, n, 4.5); gust = .22 + .78 * (gust - gust.min()) / (gust.max() - gust.min()); b = np.zeros((n, 2))
    for f0, f1, amp, pw, lag, tilt in ((45, 130, .50, .8, 0, -3), (110, 300, .42, 1.1, .1, -4), (260, 620, .24, 1.6, .25, -4), (600, 1500, .105, 2.2, .4, -4), (1400, 3400, .042, 2.8, .55, -5), (3200, 6500, .010, 3.2, .6, -6)):
        com = noise(g, n, f0, f1, tilt)
        for c in (0, 1):
            e = np.roll(gust, int((lag + (.35 if c else 0)) * SR)); fl = slow(g, n, .55 if f0 > 500 else 1.6, .72, 1.0); k = .75 if f0 < 130 else .35
            b[:, c] += amp * (.10 + .90 * e) ** pw * fl * (k * com + (1 - k ** 2) ** .5 * noise(g, n, f0, f1, tilt))
    for f, a in ((212, .030), (287, .018)):                                    # a very faint hollow note where air crosses the rock mouth; it bends with the gust
        w = 2 * np.pi * np.cumsum(f * (1 + .07 * (gust - gust.mean()))) / SR; w += (np.round(w[-1] / 2 / np.pi) * 2 * np.pi - w[-1]) * np.linspace(0, 1, n); am = slow(g, n, .4, .3, 1) * gust ** 3
        for c in (0, 1): b[:, c] += a * am * np.sin(w + c * .9)
    f = np.fft.rfftfreq(n, 1 / SR); X = rfft(b, axis=0) * (1 / (1 + (28 / np.maximum(f, 1e-3)) ** 4))[:, None]; finish("wind", irfft(X, n=n, axis=0), lufs=-31)
# ---------------------------------------------------------------- footsteps
def tail(b, x, wet): return b + np.stack([fftconvolve(b[:, c], x[:, c])[: len(b)] for c in (0, 1)], 1) * wet
def fade(b, s=.25): k = int(s * SR); b[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2; b[:32] *= np.linspace(0, 1, 32)[:, None]; return b
def thud(g, f, d, a): n = int(.35 * SR); t = np.arange(n) / SR; return a * np.minimum(1, t / .006) * np.exp(-t / d) * (np.sin(2 * np.pi * f * (t + .010 * np.exp(-t / .02))) + .35 * noise(g, n, 70, 240, -3))
def wet(i):
    g = np.random.default_rng(100 + i); b = np.zeros((int(1.55 * SR), 2)); side = -.14 if i % 2 else .14; t0 = .02; v = g.uniform(.8, 1.1)
    put(b, thud(g, g.uniform(78, 104), g.uniform(.035, .05), .16 * v), t0, side * .5, False)
    for dt, L, a in ((.006, .26, 1.), (g.uniform(.10, .15), .34, g.uniform(.55, .8))):       # heel, then the sole presses the water out
        m = int(L * SR); t = np.arange(m) / SR; e = np.minimum(1, t / g.uniform(.014, .026)) * np.exp(-t / (L * .24)) * np.minimum(1, (L - t) / .05)
        put(b, noise(g, m, 200, 800, -4) * e * .045 * a * v, t0 + dt, side, False); put(b, grains(g, m, 2200, 700, 3000) * e ** 1.2 * .030 * a * v, t0 + dt, side * 1.5, False)
    for _ in range(g.integers(20, 32)): f = np.exp(g.normal(np.log(700), .5)); put(b, bubble(g, np.clip(f, 260, 2800), .040 * (500 / f) ** .5 * g.exponential(.7)), t0 + .03 + g.gamma(2, .065), np.clip(side + g.normal(0, .25), -1, 1), False)
    lift = t0 + g.uniform(.46, .58); m = int(.30 * SR); u = np.arange(m) / m; put(b, grains(g, m, 1100, 500, 2300) * np.sin(np.pi * u) ** 2 * .009, lift, side, False)       # foot comes out, a few drops fall
    for _ in range(g.integers(5, 10)): put(b, bubble(g, g.uniform(700, 2300), .011 * g.exponential(1)), lift + .10 + g.exponential(.14), np.clip(side + g.normal(0, .3), -1, 1), False)
    finish(f"step{i}", fade(tail(b, cove, .22)), peak=-9 + g.uniform(-1.2, 0))
def stone(i):
    g = np.random.default_rng(200 + i); b = np.zeros((int(1.5 * SR), 2)); side = -.12 if i % 2 else .12; gap = g.uniform(.085, .13)
    for t0, a, br in ((.02, 1., 1.), (.02 + gap, g.uniform(.42, .6), .7)):
        put(b, thud(g, g.uniform(92, 125), .024, .15 * a), t0, side * .5, False); n = int(.09 * SR); t = np.arange(n) / SR
        put(b, sum(w * np.sin(2 * np.pi * f * g.uniform(.94, 1.06) * t + g.uniform(0, 6)) * np.exp(-t / d) for f, w, d in ((410, .5, .011), (930, .4, .007), (1720, .22, .0045), (2900, .10, .003))) * np.minimum(1, t / .0012) * .11 * a * br, t0, side, False)
        put(b, noise(g, n, 500, 3200, -4) * np.minimum(1, t / .002) * np.exp(-t / .012) * .045 * a, t0, side, False)
    m = int(.24 * SR); u = np.arange(m) / m; put(b, grains(g, m, 700, 1300, 5200) * np.sin(np.pi * u ** .7) ** 2 * .0075, .05, side * 1.6, False)        # grit under the sole
    hallway = ir(SR, 11, [(70, 250, 1.3, .8), (250, 1000, 1.4, 1), (1000, 4000, .95, .55), (4000, 9000, .4, .2)], pre=.004, rise=.008, er=12, er_span=.045, length=2.0)
    finish(f"stone{i}", fade(tail(b, hallway, .28), .35), peak=-9 + g.uniform(-1.2, 0))
# ---------------------------------------------------------------- knock
def knock():
    g = np.random.default_rng(1909); T = 9.0; n = int(T * SR); b = np.zeros((n, 2))
    x, sr = sf.read(HERE + "/../src/knock/knock.wav"); x = x if x.ndim == 1 else x.mean(1); assert sr == 48000
    x = resample_poly(x, 147, 160); p = int(1.752 * SR); p = p - 2000 + int(np.argmax(abs(x[p - 2000:p + 6000]))); k = x[p - 260: p + int(.30 * SR)]; slow_ = np.interp(np.arange(0, len(k) - 1, .52), np.arange(len(k)), k)       # the real knuckle on wood, an octave lower: a bigger, thicker door
    slow_[:120] *= np.linspace(0, 1, 120); slow_[-4000:] *= np.linspace(1, 0, 4000); put(b, slow_ / abs(slow_).max() * .85, .04, -.03, False)
    d, sr = sf.read(HERE + "/../src/vsco/VSCO 1 Percussion/drums/bass/bdrum_muted_mf_1.wav"); d = d.mean(1) if d.ndim > 1 else d; d = resample_poly(d, 147, 160) if sr == 48000 else d; o = int(np.argmax(abs(d) > .05 * abs(d).max())); d = d[max(0, o - 60): o + int(.7 * SR)]
    d = np.interp(np.arange(0, len(d) - 1, .74), np.arange(len(d)), d); d *= np.exp(-np.arange(len(d)) / (.16 * SR)); put(b, d / abs(d).max() * .26, .040, .02, False)
    t = np.arange(int(.9 * SR)) / SR; modes = ((58, .45, .17), (91, .55, .14), (137, .65, .12), (188, .60, .10), (263, .48, .075), (351, .34, .055), (468, .22, .04), (640, .12, .028)); put(b, sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / q) for f, a, q in modes) * np.minimum(1, t / .003) * .16, .041, 0, False)
    h = ir(SR, 1886, [(42, 130, 4.2, .55), (130, 420, 5.2, 1.0), (420, 1300, 4.1, .85), (1300, 4000, 2.3, .42), (4000, 8000, .8, .07)], pre=.018, rise=.02, er=9, er_span=.13, er_gain=1.3, length=8.6)
    src = b[: int(1.2 * SR)].copy()
    for dt, a in ((.34, .55), (.71, .32), (1.12, .17)):                         # the far wall of the chamber answers three times
        e = src.copy(); X = rfft(e, axis=0); f = np.fft.rfftfreq(len(e), 1 / SR); e = irfft(X / (1 + (f / 1100) ** 2)[:, None], n=len(e), axis=0); s = int(dt * SR); b[s: s + len(e)] += e[:, ::-1] * a * .6
    y = b * .75 + np.stack([fftconvolve(b[:, c] * .7 + b[:, 1 - c] * .3, h[:, c])[:n] for c in (0, 1)], 1) * .38
    X = rfft(y, axis=0); f = np.fft.rfftfreq(n, 1 / SR); y = irfft(X * (1 / (1 + (30 / np.maximum(f, 1e-3)) ** 4))[:, None], n=n, axis=0); finish("knock", fade(y, 1.5), peak=-3)
if __name__ == "__main__":
    sea(); wind(); [wet(i) for i in range(1, 7)]; [stone(i) for i in range(1, 5)]; knock()
