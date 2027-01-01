"""Is a screen recording usable: is there sound, when does it start and stop, and where are the silences?

uv run python scripts/analysis/documentary_record_check.py documentary/video/clips.mov
Prints the loudness of every half second in dB (0 = the loudest possible, -90 = nothing), and the part that has sound.
"""
import subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")
with tempfile.TemporaryDirectory() as d:
    w = Path(d) / "x.wav"
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", sys.argv[1], str(w)], check=True)
    sr, x = wavfile.read(w)
x = x / 32768
n = sr // 2
db = np.array([20 * np.log10(np.sqrt(np.mean(x[i : i + n] ** 2)) + 1e-9) for i in range(0, len(x) - n + 1, n)]).clip(-90)
print(f"{len(x) / sr:.1f} s, loudest sample {20 * np.log10(np.abs(x).max() + 1e-9):.1f} dB, clipped samples {(np.abs(x) > 0.999).sum()}")
for i in range(0, len(db), 20):
    print(f"{i / 2:5.0f} s  " + " ".join(f"{v:4.0f}" for v in db[i : i + 20]))
on = np.flatnonzero(db > -60)
print(f"sound from {on[0] / 2:.1f} to {on[-1] / 2 + 0.5:.1f} s" if len(on) else "NO SOUND")
