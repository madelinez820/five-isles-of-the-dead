"""Looping Vorbis: the codec leaves a small error at the two hard ends of a file. Try qualities and tiny pre-corrections of the
end samples, keep the one whose decoded join is smoothest. usage: loop_ogg.py IN.wav OUT.ogg QMIN QMAX"""
import sys, subprocess, os, numpy as np, soundfile as sf
src, out, q0, q1 = sys.argv[1:]; x, sr = sf.read(src); K = 256; tmp = out + ".try.ogg"; best = None
target = abs(np.diff(np.concatenate([x[-64:], x[:64]]), 2, axis=0)).max()
for q in np.arange(float(q0), float(q1) + .01, .5):
    y = x.copy()
    for it in range(4):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(sr), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", str(q), tmp], input=y.astype("<f8").tobytes(), check=True)
        d = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-f", "f32le", "-ac", "2", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).astype(float); assert len(d) == len(x)
        j = abs(np.diff(np.concatenate([d[-64:], d[:64]]), 2, axis=0)).max()
        if best is None or j < best[0]: best = (j, q, it, os.path.getsize(tmp)); os.replace(tmp, out)
        w = np.linspace(1, 0, K)[:, None]; y[:K] += .8 * (x[:K] - d[:K]) * w; y[-K:] += .8 * (x[-K:] - d[-K:]) * w[::-1]
if os.path.exists(tmp): os.remove(tmp)
print(os.path.basename(out), "join %.5f (master %.5f) at q%.1f pass %d, %d KB, %.0f kbps" % (best[0], target, best[1], best[2], best[3] >> 10, best[3] * 8 / (len(x) / sr) / 1000))
