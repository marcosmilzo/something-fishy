"""How much background noise is in a voice recording, and of what kind? Compares two or more files.

    uv run python scripts/analysis/documentary_voice_noise.py data/film/voice_0a/raw24.wav data/film/voice_0a/raw70.wav

Speech: the loud 50 ms pieces. Pauses: the quietest fifth of the file, digital silence left out. The gap between them is what one hears: a larger gap = cleaner.
Then the noise in the pauses by pitch, measured from the speech of the same file, so that files of different loudness can be compared.
"""
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

warnings.simplefilter("ignore")
BANDS = {"hum 50-150": (50, 150), "low 150-500": (150, 500), "middle 500-2000": (500, 2000), "hiss 2-6 kHz": (2000, 6000), "hiss 6-14 kHz": (6000, 14000)}
db = lambda p: 10 * np.log10(p + 1e-14)
print(f"{'file':34}{'speech':>8}{'pauses':>8}{'gap':>6}   noise under the speech, by pitch: " + ", ".join(BANDS))
for f in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", f, f"{d}/x.wav"], check=True)
        r, x = wavfile.read(f"{d}/x.wav")
    p = x[: len(x) // 2400 * 2400].reshape(-1, 2400) / 32768
    e = (p**2).mean(1)
    loud, real = p[e > e.max() / 100], e > 1e-10
    quiet = p[real & (e <= np.quantile(e[real], 0.2))]
    s, n = (loud**2).mean(), np.median((quiet**2).mean(1))
    w, q = welch(quiet - quiet.mean(1, keepdims=True), r, nperseg=2400)
    q = np.median(q, 0) * (w[1] - w[0])
    print(f"{f.split('/')[-1]:34}{db(s):8.1f}{db(n):8.1f}{db(s) - db(n):6.1f}   " + "  ".join(f"{db(q[(w >= a) & (w < b)].sum()) - db(s):6.1f}" for a, b in BANDS.values()))
