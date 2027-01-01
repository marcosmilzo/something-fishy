"""How do the cleaned recordings sound one after the other? Joins them into one file to listen to, and prints when each one starts.

    uv run python scripts/analysis/documentary_voice_join.py OUT.m4a A.m4a 0.9 B.m4a 0.9 C.m4a

A number between two files = seconds of silence there (0.9 is the film's pause between two chapters). The files come from documentary_chapter_voice.py, all equally loud.
FILE@FROM-TO takes only those seconds of a file (FILE@81-end: the rest from there), to compare two endings.
"""
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

out, parts, at = sys.argv[1], [], 0
with tempfile.TemporaryDirectory() as d:
    for a in sys.argv[2:]:
        if a.replace(".", "", 1).isdigit():
            x = np.zeros(int(float(a) * 48000), np.int16)
        else:
            subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", a.partition("@")[0], f"{d}/x.wav"], check=True)
            x = wavfile.read(f"{d}/x.wav")[1].copy()
            if "@" in a:
                b, e = (float(v) for v in a.partition("@")[2].replace("end", "inf").split("-"))
                x = x[int(b * 48000) : int(min(e, len(x) / 48000) * 48000)]
            fade = np.linspace(0, 1, 960)                                  # 20 ms at both ends, against clicks
            x[:960] = x[:960] * fade
            x[-960:] = x[-960:] * fade[::-1]
            print(f"{int(at / 48000 // 60)}:{at / 48000 % 60:04.1f}  {a.split('/')[-1]}")
        parts.append(x)
        at += len(x)
    wavfile.write(f"{d}/all.wav", 48000, np.concatenate(parts))
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", f"{d}/all.wav", out], check=True)
print(f"{at / 48000:.1f} s, saved {out}")
