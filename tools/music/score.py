"""Rachmaninoff, Isle of the Dead op. 29, bars 1-48, transcribed from the full score.
Pitches are WRITTEN pitches, as printed (key-signature accidentals spelled out); TRANS gives the transposition.
Token: note[+note]:eighths   ~ = tied from the note before   r = rest   '%' = repeat previous bar   '-' = empty bar"""
import re
N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s):
    m = re.fullmatch(r"([A-G])([#b]?)(\d)", s)
    return N[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)
# bass-clef horn parts use the old notation (sound a fourth UP); treble ones sound a fifth down
TRANS = dict(cbU=-12, cbL=-12, cbUp=-12, cbLp=-12, cfag=-12, clb=-2, cl=-2, ci=-7, hnB=5, hnT=-7, hnSt=-7, hnSb=5, tpt=-2)
PARTS = {}
def P(name, start, text):
    d = PARTS.setdefault(name, {}); prev = None
    for i, bar in enumerate(text.split("|")):
        bar = bar.strip()
        if bar == "%": bar = prev
        prev = bar
        if bar == "-": continue
        toks, tot = [], 0
        for t in bar.split():
            p, dur = t.rsplit(":", 1) if ":" in t else (t, "1"); dur = float(dur); tie = p.startswith("~"); p = p.lstrip("~")
            ps = [] if p == "r" else [midi(x) + TRANS.get(name.split(".")[0], 0) for x in p.split("+")]
            toks.append((tot, dur, ps, tie)); tot += dur
        assert tot == 5, (name, start + i, bar, tot)
        assert start + i not in d, (name, start + i)
        d[start + i] = toks
# ---- strings
P("vn1", 37, "D4 F4 E4 A4 D5 | F4 A4 E4 A4 D5 | F4 A4 G4 A4 F5 | F4 A4 E4 A4 D5 | Eb4 F#4 Bb4 D4 G4 | % | D4 F4 C#4 E4 A4 | C4 D#4 G4 Bb3 A3 | G#3 r:4")
P("vn2", 17, "A3 C4 B3 E4 A4 | C4 E4 B3 E4 A4 | C4 E4 D4 E4 C5 | C4 E4 B3 E4 A4 | Bb3 C#4 F4 A3 C4 | % | A3 C4 G#3 B3 E4 | G3 Bb3 Eb4 G3 C#4 | D4:2 r:3")
P("vn2", 31, "r:2 G3 A3 D4 | % | A3 D4 F4 Bb3 D4 | % | C4 F4 A4 D4 F4 | % | D4 F4 D4 A3 A4 | % | % | %")
P("vn2", 45, "G#3 B3 A3 C4 E4 | B3 D4 G#4 C4 E4 | D4 G#4 E4 G#4 C5 | D4 G#4 E4 G4 C5")
P("va", 11, "r:2 D3 E3 A3 | % | E3 A3 C4 F3 A3 | % | G3 C4 E4 A3 C4 | % | A3 C4 A3 E3 E4 | % | % | % | C#3+G3:3 C3+F3:2 | %")
P("va", 25, "D3 F3 E3 A3 D4 | % | % | % | F3 A3 E3 A3 D4 | % | % | % | A3:2 F3 D3 D4 | % | % | % | F3 D3 G3 D3 D4 | A3 D3 G3 D3 D4 | A3 D3 Bb3 D3 D4 | A3 D3 G3 D3 D4 | F#3+C4:3 G3+Bb3:2 | %")
P("va", 45, "r:2 C3+E3+A3:3 | D3+F3+B3:3 E3+G3+C4:2 | F3+B3+D4:2 G3+C4+E4:3 | %")
P("vc", 1, "r:2 E2:3 | ~E2:2 ~E2:3 | ~E2:2 ~E2:3 | ~E2:2 E2+A2:3 | A2 C3 B2 E3 A3 | % | % | % | C3 E3 B2 E3 A3 | % | % | % | E3 C3 A2 F2 C2 | % | G3 E3 C3 A2 E2 | % | C3 A2 D3 A2 E2 | E3 A2 D3 A2 E2 | E3 A2 F3 A2 E2 | E3 A2 D3 A2 E2 | r:3 C3 F2 | r:2 F2 C3 F2 | r:3 B2 E2 | r:3 Bb2+Eb3 Eb2+Bb2")
P("vc", 25, "A2+D3 D2+A2 A2+D3:2 D3+A3 | % | % | % | A2+D3 D2+A2 D3 A2 D2 | A2:2 D3 A2 D2 | % | % | A2 F2 D2 F3 D3 | % | C3 A2 F2 A3 F3 | % | D3 A2 A3 D3 A2 | D2 A2 A3 D3 A2 | D2 A2 Bb3 D3 A2 | D2 A2 A3 D3 A2 | r:3 G3 Bb2 | r:2 Bb2 G3 Bb2 | r:3 E3 A2 | r:3 Eb3 A2 | B2 D3 C3 E3 E2 | D3 F3 E2 E3 G3 | F3 D3 E3 C3 E2 | %")
P("vcp", 1, "r:2 E2:3 | % | % | r:2 E2+A2:3")
P("cbU.1", 1, "A2:2 ~A2:3 | A2:2 ~A2:3 | % | % | % | % | % | % | A2:2 E3:3 | % | % | % | A2:3 C3:2 | % | A2:3 E3:2 | %")
P("cbU.2", 5, "E3:2 ~E3:3 | % | % | % | E3:2 A3:3 | % | % | % | E3:3 A3:2 | % | E3:3 C4:2 | %")
P("cbU.1", 21, "A2:3 ~A2:2 | ~A2:3 ~A2:2 | A2:2 ~A2:3 | ~A2:3 ~A2:2 | A3:2 ~A3:3 | ~A3:2 ~A3:3 | ~A3:2 ~A3:3 | ~A3:2 D3:3 | A2:2 D3:3 | % | % | % | A2:3 D3:2 | % | A2:3 F3:2 | %")
P("cbU.2", 25, "D4:2 ~D4:3 | ~D4:2 ~D4:3 | ~D4:2 ~D4:3 | ~D4:2 A3:3 | D3:2 A3:3 | % | % | % | F3:3 F3:2 | % | A3:3 A3:2 | %")
P("cbL.1", 25, "A2:2 ~A2:3 | ~A2:2 ~A2:3 | ~A2:2 ~A2:3 | ~A2:2 D3:2 r")
P("cbL.2", 25, "D3:2 ~D3:3 | ~D3:2 ~D3:3 | ~D3:2 ~D3:3 | ~D3:2 A3:2 r")
P("cbU.1", 41, "A2:3 ~A2:2 | ~A2:3 ~A2:2 | A2:2 ~A2:3 | ~A2:3 ~A2:2 | A2:2 E3:3 | A2:3 E3:2 | A2:2 E3 A2 E3 | %")
P("cbL.1", 45, "E3:2 A2:3 | E3:3 A2:2 | E3:2 A2 E3 A2 | %")
P("cbLp", 1, "A2:2 r:3 | % | % | % | A2+E3:2 r:3 | % | % | % | A2+E3:2 E3+A3:3 | % | % | % | A2+E3:3 C3+A3:2 | % | A2+E3:3 E3+A3:2 | % | A2+E3 E3+A3 r A2+E3 E3+A3 | % | % | %")
P("cbUp", 17, "r:2 E3+A3:3 | % | % | %")
P("cbLp", 29, "A2+D3:2 D3+A3:3 | % | % | % | A2+F3:3 D3+F3:2 | % | A2+A3:3 F3+A3:2 | % | A2+D3 D3+A3 r A2+D3 D3+A3 | % | % | %")
P("cbUp", 37, "r:2 D3+A3 A3+D4 r | % | % | %")
# ---- harp, timpani
P("harp", 1, "A1:2 E2:3 | A1:2 E2:2 A2 | % | A1 E2 A2 E2 A1")
P("harp.l", 5, "A2 E2 A1:2 E2 | % | % | % | % | % | % | % | A2 E2 A1 C2 F2 | % | A2 E2 A1 ~A1 E2 | % | A2:2 A1+E2:3 | % | % | % | A1:3 r:2 | % | - | - | A2 D2 A1:2 D2 | % | % | % | % | % | % | % | A2 D2 A1 D2 F2 | % | A2 F2 A1 ~A1 F2 | % | A2:2 A1+D2:3 | % | % | % | A1:3 ~A1:2 | % | - | - | A1+E2:2 r:3 | A1+E2:3 r:2 | A1+E2:2 ~A1+E2:3 | %")
P("harp.r", 5, "r C3 B2 E3 A3 | % | % | % | C3 E3 B2 E3 A3 | % | C3 E3 B2+D3 E3 A3 | % | C3+E3 A3 C4 C3+F3 A3 | % | E3+G3 C4 E4 E3+A3 C4 | % | C3+A3 C4 D3+B3:3 | E3+C4 E4 D3+B3:3 | E3+C4 E4 F3+D4:3 | E3+C4 E4 D3+B3:3")
P("harp.r", 25, "D3 F3 E3 A3 D4 | % | % | % | D3+F3 A3 E3 A3 D4 | % | D3+F3 A3 E3+G3 A3 D4 | % | F3+A3 D4 F4 F3+Bb3 D4 | % | A3+C4 F4 A4 A3+D4 F4 | % | F3+D4 F4 G3+E4:3 | A3+F4 A4 G3+E4:3 | A3+F4 A4 Bb3+G4:3 | A3+F4 A4 G3+E4:3")
P("harp.r", 45, "r:2 A2+E3:3 | r:3 A2+E3:2")
P("timp", 1, "A2:2 E2:3 | % | % | A2:2 E2+A2:3")       # grace notes are added by GRACE
P("timp", 5, "A2:2 r:3 | % | % | % | A2:2 E2+A2:3 | % | % | % | A2:3 r:2 | % | A2:3 E2+A2:2 | % | A2 r:4 | % | % | % | r:3 A2 A2 | %")
P("timp", 29, "A2:2 A2+D3:3 | % | A2:2 A2+D3:2 r | % | A2:3 r:2 | % | % | % | - | - | - | - | r:3 D3 D3 | %")
P("timpr", 17, "r:2 E2:3 | % | % | %")
P("timpr", 37, "A2:2 A2:3 | % | % | %")
P("timpr", 47, "A2:2 ~A2:3 | ~A2:2 ~A2:3")
GRACE = {**{b: 0 for b in list(range(5, 17)) + list(range(29, 37))}, 21: 3, 22: 3, 41: 3, 42: 3}
# ---- woodwind
P("clb", 5, "B2:2 C#3:3 | % | % | % | D3:2 C#3:3 | % | B2:2 C#3:3 | % | D3 r:4 | - | - | - | D3:2 E3:3 | F#3:2 E3:3 | F#3:2 G3:3 | F#3:2 E3:3 | D#3:3 D3:2 | % | D3:2 C#3:3 | C3:3 ~C3:2 | B2:2 r:3 | - | - | r B2 A2 B2 E2")
P("clb", 33, "B2:3 C3:2 | % | D3:3 E3:2 | % | G3:2 A3:3 | B3:2 A3:3 | B3:2 C4:3 | B3:2 A3:3 | G#3 r:4 | - | B3:2 A#3:3 | A3:3 G#3:2 | G3:2 r:3")
P("cl.1", 17, "B3:2 C#4:3 | D4:2 C#4:3 | D4:2 E4:3 | D4:2 C#4:3 | C4 r:4 | - | B3:2 A#3:3 | A3:3 ~A3 G#3 | G3:2 r:3")
P("cl.2", 21, "A3:3 G3:2 | %")
P("cl.2", 27, "r B3 A3 B3 E3")
P("cl.1", 33, "B3:3 C4:2 | % | D4:3 E4:2 | % | ~E4:2 r:3")
P("cl.1", 41, "D4:3 C4:2 | % | E4:2 D#4:3 | D4:3 ~D4:2 | C#4:2 r:3")
P("cl.2", 41, "G#3:3 A3:2 | % | G3:2 F#3:3 | F3:3 ~F3:2 | E3:2 r:3")
P("ci", 21, "F4:3 E4:2 | %")
P("ci", 37, "A4:2 B4:3 | C5:2 B4:3 | C5:2 D5:3 | C5:2 B4:3 | Bb4:3 A4:2 | % | - | - | D#4:2 E4:3 | F#4:3 G4:2 | F#4:2 G4:3 | %")
P("ob", 38, "F5:2 ~F5:3 | ~F5:2 E5:2 F5 | F5:2 D5:3 | ~D5 r:4")
P("fag.1", 13, "E3:3 F3:2 | % | G3:3 A3:2 | %")
P("fag.2", 9, "A2:2 ~A2:3 | ~A2:2 B2:3 | C3:2 D3:3 | % | E3 r:4")
P("fag.1", 17, "A3:2 B3:3 | C4:2 B3:3 | C4:2 D4:3 | C4:2 B3:3 | Bb3 r:4 | - | - | - | D3:2 E3:3 | % | % | % | F3:2 E3:3 | % | F3:2 G3:3 | % | A3 r:4 | - | - | - | D4:2 E4:3 | F4:2 E4:3 | F4:2 G4:3 | F4:2 E4:3 | Eb4 r:4")
P("fag.2", 17, "C3:2 D3:3 | E3:2 D3:3 | E3:2 F3:3 | E3:2 D3:3 | C#3 r:4 | - | E3:2 D#3:3 | D3:3 C#3:2 | D3:2 r:3 | - | - | - | - | - | D3:2 E3:3 | % | F3 r:4 | - | - | - | F3:2 G3:3 | A3:2 G3:3 | A3:2 Bb3:3 | A3:2 G3:3 | F#3 r:4")
P("fag.1", 45, "D3:2 E3:3 | F3:3 G3:2 | D4:2 E4:3 | %")
P("fag.2", 45, "B2:2 C3:3 | D3:3 E3:2 | F3:2 G3:3 | %")
P("cfag", 5, "A2:2 ~A2:3" + " | ~A2:2 ~A2:3" * 11 + " | ~A2 r:4")
P("cfag", 29, "A2:2 ~A2:3" + " | ~A2:2 ~A2:3" * 3 + " | ~A2:3 ~A2:2" * 4 + " | ~A2 r:4")
P("cfag", 45, "A2:2 ~A2:3 | ~A2:3 ~A2:2 | ~A2:2 r:3")
# ---- brass
P("hnB.1", 5, "B1:2 ~B1:3" + " | ~B1:2 ~B1:3" * 7 + " | B1:3 C2:2 | % | D2:3 E2:2 | % | B1:2 ~B1:3" + " | ~B1:2 ~B1:3" * 3)
P("hnB.2", 5, "E2:2 ~E2:3" + " | ~E2:2 ~E2:3" * 7 + " | E2:3 ~E2:2 | ~E2:3 ~E2:2 | G2:3 ~G2:2 | ~G2:3 ~G2:2 | E2:2 ~E2:3" + " | ~E2:2 ~E2:3" * 3)
P("hnB.3", 13, "G2:3 ~G2:2 | ~G2:3 ~G2:2 | B2:3 ~B2:2 | ~B2:3 ~B2:2 | B2:2 ~B2:3" + " | ~B2:2 ~B2:3" * 3)
P("hnB.4", 17, "E3:2 ~E3:3" + " | ~E3:2 ~E3:3" * 3)
P("hnSt", 21, "C4:3 ~C4:2 | ~C4:3 ~C4:2 | B3:2 r:3")
P("hnT.1", 25, "r:2 E5:3 | ~E5:2 D5:2 E5 | E5:2 A4:3 | ~A4:2 E4:3 | A3:2 ~A3:3 | ~A3:2 ~A3:3")
P("hnB.1", 29, "A1:2 ~A1:3 | ~A1:2 ~A1:3 | E2:2 ~E2:3 | ~E2:2 ~E2:3 | E2:3 F2:2 | % | G2:3 A2:2 | % | E2:2 ~E2:3" + " | ~E2:2 ~E2:3" * 3)
P("hnB.2", 29, "E2:2 ~E2:3 | ~E2:2 ~E2:3 | A2:2 ~A2:3 | ~A2:2 ~A2:3")
P("hnB.2", 37, "A2:2 ~A2:3" + " | ~A2:2 ~A2:3" * 3)
P("hnT.2", 33, "A3:3 ~A3:2 | ~A3:3 ~A3:2 | C4:3 ~C4:2 | ~C4:3 ~C4:2 | E4:2 ~E4:3" + " | ~E4:2 ~E4:3" * 3)
P("hnT.3", 33, "C4:3 ~C4:2 | ~C4:3 ~C4:2 | E4:3 ~E4:2 | ~E4:3 ~E4:2 | A4:2 ~A4:3" + " | ~A4:2 ~A4:3" * 3)
P("hnSt", 41, "F4:3 ~F4:2 | ~F4:3 ~F4:2 | E4 r:4")
P("hnSb.1", 47, "C2:2 D#2:3 | F#2:2 G2:3")
P("hnSb.2", 47, "F#2:2 G2:3 | A2:2 B2:3")
P("hnSb.3", 47, "A1:2 B1:3 | C2:2 D2:2 D#2")
P("tpt", 47, "Bb4:2 ~Bb4:3 | ~Bb4:2 A4:2 Bb4")
P("tbn", 47, "G#3:2 ~G#3:3 | ~G#3:2 G3:2 G#3")
P("tuba", 17, "A1:2 ~A1:3" + " | ~A1:2 ~A1:3" * 3)
P("tuba", 37, "A1:2 ~A1:3" + " | ~A1:2 ~A1:3" * 3)
P("tuba", 47, "A1:2 ~A1:3 | ~A1:2 ~A1:3")
ORDER = list(range(1, 49)) + [9, 10, 11, 12, 5, 6, 7, 8, 1, 2, 3, 4]      # after bar 48 (dominant) back to A minor, thinning to the bare figure
if __name__ == "__main__":
    nm = "C C# D Eb E F F# G G# A Bb B".split()
    for b in range(1, 49):
        s = [set() for _ in range(5)]
        for n, d in PARTS.items():
            for t, l, ps, _ in d.get(b, []):
                for e in range(int(t), int(t + l)): s[e] |= {p % 12 for p in ps}
        print(b, " | ".join(" ".join(nm[x] for x in sorted(q)) for q in s))
    print(sum(len(t) for d in PARTS.values() for t in d.values()), "tokens")
