"""Every (instrument, pitch) the score uses, repitched dry and alone: does it measure at the right pitch? And how noisy is the sample?"""
import sys, os, types
import numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render.py")).read().split("# ------------------------------------------------------------------ parts")[0]
G = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "render.py"), "__name__": "x"}; exec(src, G)
from score import PARTS
SET = dict(vn1="vn", vn2="vn", va="va", vc="vc", vcp="vcp", cbU="cb", cbL="cb", cbUp="cbp", cbLp="cbp", harp="harp", clb="cl", cl="cl", ci="ob", ob="ob", fag="fag", cfag="fag", hnB="hn", hnT="hn", hnSt="hnm", hnSb="hnm", tpt="tpt", tbn="tbn", tuba="tuba", timp="timp", timpr="timpr")
use = sorted({(SET[n.split(".")[0]], p) for n, d in PARTS.items() for b in d.values() for t in b for p in t[2]} | {("vatr", p) for b in (47, 48) for t in PARTS["va"][b] for p in t[2]})
for s, m in use:
    c = sorted(G["META"][s], key=lambda r: abs(r["true"] - m)); c = [c[0]] + [r for r in c[1:2] if abs(r["true"] - m) < 2.7]
    for r in c:
        x = G["grab"](r, m, r["on"] + (.05 if s in ("vcp", "cbp", "harp", "timp") else .8), 1.5).mean(1); n = 2 ** 18; X = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)); f = np.fft.rfftfreq(n, 1 / 44100); h = 440 * 2 ** ((m - 69) / 12)
        def e(q): return X[(f > q * 2 ** (-.5 / 12)) & (f < q * 2 ** (.5 / 12))]
        # harmonic comb score over offsets of +-1 semitone, plus rivals an octave/fifth away
        sc = lambda o: sum(np.interp(h * 2 ** (o / 12) * k, f, X) for k in range(1, 7)); of = np.arange(-1, 1.01, .02); best = of[int(np.argmax([sc(o) for o in of]))]
        inh = 1 - sum((e(h * k) ** 2).sum() for k in range(1, 16)) / (X[(f > 40) & (f < h * 15.5)] ** 2).sum()
        if abs(best) > .12 or inh > .15: print(s, m, r["name"] if "name" in r else r["path"][-26:], "true %.2f" % r["true"], "offset %.2f st" % best, "non-harmonic energy %.0f%%" % (100 * inh))
print(len(use), "pairs tested")
