"""Render score.py with the CC0 VSCO 2 CE samples into a seamless stereo loop.  usage: render.py OUT.wav"""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.fft import rfft, irfft
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(__file__))
from score import PARTS, ORDER, GRACE; from hall import concert
HERE = os.path.dirname(os.path.abspath(__file__)); VS = os.path.join(HERE, "../src/vsco"); SR = 44100
rng = np.random.default_rng(29); dB = lambda x: 10 ** (x / 20)
# ------------------------------------------------------------------ samples
META = {}
for r in json.load(open(os.path.join(VS, "../samples.json"))):
    r["true"] = r["midi"] if abs(r.get("off", 0) - (0 if r["set"] == "harp" else 12)) < .6 else None
    META.setdefault(r["set"], []).append(r)
NN = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def nominal(name): return NN[name[0]] + ("#" in name) + 12 * (int(name[-1]) + 1)
for s in META:
    for r in META[s]:
        if r["true"] is None and r["name"]: r["true"] = nominal(r["name"]) + (0 if s == "harp" else 12)
META["vatr"] = [dict(set="vatr", path="Strings/Viola Section/trem/" + f, true=nominal(f.split("_")[2]) + 12, on=.02, att=.15, end=5.0) for f in sorted(os.listdir(VS + "/Strings/Viola Section/trem")) if "_v1" in f]
T = "Percussion/Timpani/"
META["timp"] = [dict(set="timp", path=T + f"Timpani{d}_Hit_v3_rr{k}_Sum.wav", true=p, on=0, att=.01, end=4) for d, p in ((1, 41.5), (2, 46.8), (3, 49.5)) for k in (1, 2)]
META["timpr"] = [dict(set="timpr", path=T + f"Rolls/Timpani{d}_Roll_v5_rr1_Sum.wav", true=p, on=.3, att=.8, end=12) for d, p in ((1, 42.4), (2, 47.55))]
CACHE = {}
def load(r):
    if r["path"] not in CACHE:
        x, sr = sf.read(os.path.join(VS, r["path"])); assert sr in (44100, 48000), sr
        x = x if x.ndim > 1 else np.stack([x, x], 1)
        if sr != SR: x = resample_poly(x, 147, 160, axis=0)
        CACHE[r["path"]] = x - x.mean(0)
    return CACHE[r["path"]]
def pick(s, m, vary=True):
    c = sorted(META[s], key=lambda r: abs(r["true"] - m) + rng.random() * .3)
    if vary and len(c) > 1 and abs(c[1]["true"] - m) < 2.7 and rng.random() < .4: return c[1]
    return c[0]
def grab(r, m, start, dur, cents=0):
    """dur seconds of the sample, starting at `start` s, repitched to m (cubic interpolation)"""
    x = load(r); k = 2 ** ((m + cents / 100 - r["true"]) / 12); n = int(dur * SR); p = start * SR + np.arange(n) * k; n = int((p < len(x) - 3).sum()); p = p[:n]
    if n < 8: return np.zeros((8, 2))
    i = np.maximum(p.astype(int), 1); f = (p - i)[:, None]; a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
# ------------------------------------------------------------------ time and dynamics, one entry per played bar
NB = len(ORDER)
LEV = dict(zip(range(1, 49), [-4, -4, -3.8, -3.6, -3, -2.8, -2.6, -2.4, -2, -2, -1.6, -1.6, -1.2, -1, 0, .2, 0, 1.6, 2.4, .4, -.6, -1.2, -2, -3.8, -5, -4.8, -4.6, -4.4, -1.8, -1.6, -.8, -.6, 0, .2, 1.6, 1.8, 1.4, 3, 4.6, 2.4, .6, 0, -1, -2.4, -1.6, 0, 2.4, 2.8]))
LV = [LEV[b] for b in ORDER[:48]] + [-.8, -1.6, -2.2, -2.8, -3.4, -3.8, -4.2, -4.2, -4.2, -4.2, -4.1, -4]
EIGHTH = np.full(NB, 60 / 56 / 2)
for i, f in {19: 1.015, 23: 1.05, 24: 1.02, 35: 1.02, 38: .985, 39: 1.02, 43: 1.05, 44: 1.02, 46: .98, 47: 1.05, 48: 1.03}.items(): EIGHTH[i] *= f
EIGHTH *= 1 + .008 * np.sin(np.arange(NB) * 2 * np.pi / 7.5)
START = np.concatenate([[0], np.cumsum(EIGHTH * 5)]); N = 7000 * 1024; START *= N / SR / START[-1]
def when(i, e):                               # played-bar index, eighth inside it -> seconds (group of three breathes a little)
    i, e = i + int(e // 5), e % 5; a = START[i % NB] + START[-1] * (i // NB); b = START[i % NB + 1] + START[-1] * (i // NB)
    return a + (b - a) * (e / 5 + .004 * np.sin(np.pi * e / 5))
HAIR = {13, 14, 15, 16, 33, 34, 35, 36, 45, 46}
KT, KV = [], []
for i, b in enumerate(ORDER):
    nxt = LV[(i + 1) % NB]
    pts = [(0, LV[i] - .8), (2.7, LV[i] + 1.3), (4.9, LV[i] - .7)] if b in HAIR else [(0, LV[i]), (2.5, LV[i] + .75), (4.6, .4 * nxt + .6 * LV[i])]
    for e, v in pts: KT.append(when(i, e)); KV.append(v)
KT = np.array([KT[-1] - START[-1]] + KT + [KT[0] + START[-1]]); KV = np.array([KV[-1]] + KV + [KV[0]])
def dyn(t): return np.interp(np.mod(t, START[-1]), KT, KV)
# ------------------------------------------------------------------ mixing buses (circular)
BUS = {}
def add(bus, t, x, pan, width=.5):
    m, s = x.mean(1), (x[:, 0] - x[:, 1]) * .5 * width; th = (pan + 1) * np.pi / 4; L, R = np.cos(th) * 1.414, np.sin(th) * 1.414
    y = np.stack([m * L + s, m * R - s], 1); b = BUS.setdefault(bus, np.zeros((N, 2))); k = int(t * SR); d = int(abs(pan) * .0004 * SR)
    for c in (0, 1):
        o = k + (d if (pan > 0) == (c == 0) else 0); i = (o + np.arange(len(y))) % N; np.add.at(b[:, c], i, y[:, c])
def ramp(n): return np.sin(np.linspace(0, np.pi / 2, max(n, 2))) ** 2
def sustain(s, m, t0, t1, lev, bus, pan, att, rel, first, dynk=1.0, cents=0, soft=False):
    """one held note; anything longer than a bow is re-bowed with long overlaps at varied places"""
    t = t0
    while t < t1 - 1e-6:
        r = pick(s, m, vary=not first or t > t0); k = 2 ** ((m - r["true"]) / 12); body = r["on"] + min(r["att"], 1.6) * (.8 if soft else 1.0) + .05
        if first and t == t0 and not soft: st = r["on"]                                  # a real start: keep the sample's own attack
        else: st = body + rng.random() * max(0, min(1.2, r["end"] - body - 3.5))
        room = max(1.5, (r["end"] - .4 - st) / k); long = t1 - t > min(room, 6.5); stop = t + rng.uniform(.6, .8) * min(room, 6.5) if long else t1
        over = .8 if long else rel; x = grab(r, m, st, stop - t + over, cents); n = len(x)
        if n < 400: break
        a = int((att if t == t0 else .8) * SR); a = min(a, n // 2); q = min(int(over * SR), n - a)
        env = np.ones(n); env[:a] = ramp(a); env[n - q:] *= ramp(q)[::-1]
        core = x[int(.1 * n):int(.9 * n)] if n > 2000 else x; g = dB(lev) / (np.sqrt((core ** 2).mean()) + 1e-9)
        tt = t + np.arange(n) / SR; add(bus, t % START[-1], x * (env * g * dB(dyn(tt) * dynk))[:, None], pan); t = stop
def pluck(s, m, t0, lev, bus, pan, ring, dynk=1.0, lat=0):
    c = sorted(META[s], key=lambda r: abs(r["true"] - m) + rng.random() * .5); r = c[0]
    x = grab(r, m, max(0, r["on"] - .004), ring, rng.normal(0, 2)); n = len(x); a = int(.002 * SR); q = int(min(.6 * ring, 1.2) * SR); q = min(q, n - a - 1)
    env = np.ones(n); env[:a] = ramp(a); env[n - q:] *= ramp(q)[::-1]; h = x[: int(.35 * SR)]
    g = dB(lev + dyn(t0) * dynk) / (np.sqrt((h ** 2).mean()) + 1e-9); add(bus, t0 % START[-1], x * (env * g)[:, None], pan)
# ------------------------------------------------------------------ parts: sample set, bus, level, pan, kind
INST = {  # kind: s = section strings legato, w = wind/brass, p = plucked
 "vn1": ("vn", "str", -22.0, -.62, "s"), "vn2": ("vn", "str", -22.0, -.32, "s"), "va": ("va", "str", -22.0, .14, "s"), "vc": ("vc", "str", -20.0, .42, "s"),
 "vcp": ("vcp", "plk", -24.0, .45, "p"), "cbU": ("cb", "bas", -24.5, .62, "b"), "cbL": ("cb", "bas", -24.5, .56, "b"), "cbUp": ("cbp", "plk", -24.0, .60, "p"), "cbLp": ("cbp", "plk", -23.0, .64, "p"),
 "harp": ("harp", "harp", -23.5, -.50, "p"), "clb": ("cl", "ww", -27.0, .12, "w"), "cl": ("cl", "ww", -29.0, .02, "w"), "ci": ("ob", "ww", -29.0, -.14, "w"), "ob": ("ob", "ww", -24.0, -.08, "w"),
 "fag": ("fag", "ww", -28.0, .20, "w"), "cfag": ("fag", "ww", -30.0, .27, "w"), "hnB": ("hn", "br", -30.0, -.36, "w"), "hnT": ("hn", "br", -30.0, -.38, "w"), "hnSt": ("hnm", "br", -29.0, -.38, "w"), "hnSb": ("hnm", "br", -31.0, -.36, "w"),
 "tpt": ("tpt", "br", -27.0, .24, "w"), "tbn": ("tbn", "br", -27.0, .34, "w"), "tuba": ("tuba", "br", -30.0, .44, "w")}
def voices(d):
    """bars -> per chord slot, a list of [start(i,e), end, midi, first-of-slur, length]"""
    out = {}
    for i, b in enumerate(ORDER):
        pos = -1
        for t, l, ps, tie in d.get(b, []):
            pos += 1
            for v, m in enumerate(ps):
                L = out.setdefault(v, []); a, z = 5 * i + t, 5 * i + t + l
                if tie and L and L[-1][1] == a and L[-1][2] == m: L[-1][1] = z; continue
                L.append([a, z, m, not (L and L[-1][1] == a), pos])
    return out
def E(e): return when(int(e // 5), e % 5)
LOG = []
for name, d in PARTS.items():
    base = name.split(".")[0]
    if base in ("timp", "timpr"): continue
    s, bus, lev, pan, kind = INST[base]; solo = name == "hnT.1"
    for v, notes in voices(d).items():
        for a, z, m, first, pos in notes:
            bar = ORDER[int(a // 5)]; e0, l = a % 5, z - a; t0, t1 = E(a), E(z); LOG.append((name, bar, float(t0), float(t1), m))
            accent = (.8 if e0 == 0 else 0) + (1.0 if (l >= 1 and e0 in (2, 3)) else 0) + rng.normal(0, .35); L = lev + accent
            if kind == "p":
                ring = min(3.2, max(.9, (t1 - t0) * 2.4)) if base == "harp" else .9
                hush = (-1.0 if bar >= 13 else 0) if base == "harp" else (-4.0 if base[:2] == "cb" and (17 <= bar <= 20 or bar >= 37) else 0)
                pluck(s, m, t0 + rng.normal(0, .007) + v * (.018 if base == "harp" else .006), L + hush - 1.5 * v, bus, pan + (.1 if name.endswith(".r") else 0), ring, dynk=1.0 if base == "harp" else .55)
            elif kind == "s":
                trem = name == "va" and bar in (47, 48); loud = dyn(t0) > 1.3; newbow = first or e0 == 0 or (bar in HAIR and e0 == 3)
                for desk in (0, 1):
                    ss = "vatr" if trem else s + "L" if loud and desk else s     # the fuller bow stroke only at the swells
                    #                           # two takes per section, slightly apart in time, tuning and place
                    j = rng.normal(0, .009) + desk * .012; at = (.17 if newbow else .11) + rng.uniform(0, .05); lead = at * .45
                    sustain(ss, m, t0 + j - lead, t1 + j - .05, L - 3 - .6 * v - (2 if trem else 0), bus, pan + (.13 if desk else -.08), at, .17 if l < 2 else .24, False, cents=rng.normal(0, 4) + (3 if desk else -3), soft=True)
            elif kind == "b":
                sustain(s, m, t0 - .06 + rng.normal(0, .012), t1 - .04, L, bus, pan + rng.uniform(-.06, .06), .26, .32, False, cents=rng.normal(0, 3), soft=True)
            else:
                if solo: L, k = -21.5 + accent * .5, .35
                elif base == "ob": k = .5
                elif base in ("hnB", "hnT", "tuba", "cfag"): L, k = L - 2.5 - (1.5 if base == "tuba" else 0), .7
                else: k = 1.0
                at = .075 if first else .09; sustain(s, m, t0 + rng.normal(0, .010) - .02, t1 - .02 + (0 if l < 2 else .02), L, bus, pan, at, .14 if not solo else .16, first, dynk=k, cents=rng.normal(0, 2.5))
for part, d in (("timp", PARTS["timp"]), ("timpr", PARTS["timpr"])):
    for i, b in enumerate(ORDER):
        if part == "timp" and b in GRACE:
            g = GRACE[b]; m = 50 if b in (41, 42) else 45
            for q in (0, 1): pluck("timp", m, when(i, g) - .19 + q * .095 + rng.normal(0, .006), -31.5 + q, "perc", .08, 1.2)
        for t, l, ps, tie in d.get(b, []):
            for m in ps:
                LOG.append((part, b, float(when(i, t)), float(when(i, t + l)), m))
                if part == "timp": pluck("timp", m, when(i, t) + rng.normal(0, .006), -25.5 - (1.5 if m == 40 else 0), "perc", .08, 2.4)
                else: sustain("timpr", m, when(i, t) - .03, when(i, t + l) - .05, -31.5, "perc", .08, .18, .3, False, soft=True)
print("rendered", {k: round(20 * np.log10(np.sqrt((v ** 2).mean())), 1) for k, v in BUS.items()}, "length", N / SR)
# ------------------------------------------------------------------ colour, hall, master: all circular (FFT over the whole loop)
F = np.fft.rfftfreq(N, 1 / SR)
def curve(pts): f, g = zip(*pts); return dB(np.interp(np.log10(F + 1), np.log10(f), g))
EQ = {"str": curve([(1, -60), (30, -30), (60, 0), (700, 0), (1600, .5), (3200, -1.5), (6000, -6), (12000, -15), (22050, -45)]),     # con sordino
      "bas": curve([(1, -60), (28, -18), (42, 0), (120, 1), (500, -1), (2000, -8), (6000, -20), (22050, -50)]),
      "plk": curve([(1, -60), (30, -12), (50, 0), (900, 0), (3000, -6), (9000, -18), (22050, -45)]),
      "harp": curve([(1, -60), (35, -12), (55, 0), (300, 0), (1000, 1.5), (3500, 2), (7000, -3), (22050, -40)]),
      "ww": curve([(1, -60), (40, -20), (60, 0), (1200, .5), (3500, -1.5), (8000, -10), (22050, -45)]),
      "br": curve([(1, -60), (35, -18), (55, 0), (700, 0), (2500, -2.5), (7000, -12), (22050, -45)]),
      "perc": curve([(1, -60), (35, -18), (60, 0), (600, 0), (2500, -7), (8000, -18), (22050, -45)])}
WET = dict(str=.52, bas=.38, plk=.42, harp=.52, ww=.85, br=1.0, perc=.85)      # farther back on the stage = wetter
IR = concert(SR); H = rfft(np.concatenate([IR, np.zeros((N - len(IR), 2))]), axis=0); mix = np.zeros((N, 2)); STEMS = {}
for k, b in BUS.items():
    X = rfft(b, axis=0) * EQ[k][:, None]; mono = X.mean(1, keepdims=True); send = .7 * X + .3 * mono
    y = irfft(X * (1 - .35 * WET[k]) + send * H * WET[k], n=N, axis=0); mix += y; STEMS[k] = y
import pyloudnorm as pyln
meter = pyln.Meter(SR); lufs = meter.integrated_loudness(np.concatenate([mix, mix[: 5 * SR]])); g = dB(-20 - lufs); mix *= g
pk = abs(mix).max(); print("peak %.2f dBFS before the soft knee, gain %.1f dB" % (20 * np.log10(pk), 20 * np.log10(g)))
c = .80; o = abs(mix) > c; mix[o] = np.sign(mix[o]) * (c + (1 - c) * .85 * np.tanh((abs(mix[o]) - c) / ((1 - c) * .85))); print("samples in knee", int(o.sum()))
sf.write(sys.argv[1], mix, SR, subtype="PCM_24"); json.dump(dict(log=LOG, start=START.tolist(), order=ORDER), open(os.path.splitext(sys.argv[1])[0] + ".json", "w"))
if len(sys.argv) > 2:
    for k, y in STEMS.items(): sf.write(os.path.join(sys.argv[2], f"bus_{k}.wav"), y * g, SR, subtype="PCM_16")
