"""Gapless looping AAC: encode three laps, keep the frames of the middle lap plus one priming frame, hide that one with an edit list.
usage: loop_m4a.py IN.wav OUT.m4a BITRATE   (length must be a multiple of 1024 samples)"""
import sys, subprocess, os, tempfile, soundfile as sf, numpy as np
src, out, br = sys.argv[1:]; x, sr = sf.read(src); L = len(x); assert L % 1024 == 0; n = L // 1024
with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(src))) as d:
    sf.write(d + "/3.wav", np.concatenate([x, x, x]), sr, subtype="PCM_24"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d + "/3.wav", "-c:a", "aac", "-b:a", br, d + "/3.aac"], check=True)
    b = open(d + "/3.aac", "rb").read(); fr = []; p = 0
    while p < len(b): assert b[p] == 0xFF and b[p + 1] >> 4 == 15; q = (b[p + 3] & 3) << 11 | b[p + 4] << 3 | b[p + 5] >> 5; fr.append(b[p:p + q]); p += q
    open(d + "/cut.aac", "wb").write(b"".join(fr[n: 2 * n + 1]))              # frame i decodes to samples (i-1)*1024...; frame n only primes the overlap
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-itsoffset", repr(-1024 / sr), "-i", d + "/cut.aac", "-c", "copy", "-avoid_negative_ts", "disabled", "-movflags", "+faststart", out], check=True)
