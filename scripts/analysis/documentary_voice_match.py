"""Do two recordings of the same voice sound alike? The first file is the reference, the others are compared with it.

    uv run python scripts/analysis/documentary_voice_match.py data/film/voice_0a/try73.m4a data/film/voice_0a/try20.m4a

Only the loud 50 ms pieces (speech) count. Tone: loudness of each pitch range after making all files equally loud; the difference to the reference, in dB
(under 2 is hard to hear, over 3 is easy). Pitch: median of the voice's own pitch, by autocorrelation, 70-300 Hz. Lively: how far it moves up and down, in semitones (middle 80%).
"""
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

warnings.simplefilter("ignore")
BANDS = {"80-200": (80, 200), "200-500": (200, 500), "500-1k": (500, 1000), "1-2k": (1000, 2000), "2-4k": (2000, 4000), "4-8k": (4000, 8000), "8-14k": (8000, 14000)}


def measure(f):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", f, f"{d}/x.wav"], check=True)
        r, x = wavfile.read(f"{d}/x.wav")
    p = x[: len(x) // 2400 * 2400].reshape(-1, 2400) / 32768
    e = (p**2).mean(1)
    p = p[e > np.quantile(e, 0.95) / 100]
    w, q = welch(p, r, nperseg=2400)
    q = q.mean(0) / q.mean(0).sum()
    f0 = []
    for y in p:
        y = y - y.mean()
        c = np.fft.irfft(np.abs(np.fft.rfft(y, 8192)) ** 2)[:2400]
        lo, hi = r // 300, r // 70
        k = lo + np.argmax(c[lo:hi])
        if c[k] > 0.5 * c[0]:
            f0.append(r / k)
    a, m, b = np.quantile(f0, [0.1, 0.5, 0.9])
    return np.array([10 * np.log10(q[(w >= lo) & (w < hi)].sum()) for lo, hi in BANDS.values()]), m, 12 * np.log2(b / a)


if __name__ == "__main__":
    ref = None
    print(f"{'file':26}{'pitch':>7}{'lively':>8}   tone against the first: " + " ".join(f"{b:>7}" for b in BANDS))
    for f in sys.argv[1:]:
        t, m, s = measure(f)
        ref = t if ref is None else ref
        print(f"{f.split('/')[-1]:26}{m:5.0f}Hz{s:8.1f}   {'':24}" + " ".join(f"{v:7.1f}" for v in t - ref))
