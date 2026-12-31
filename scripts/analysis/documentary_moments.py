"""Is a short moment of the recording voice or noise? For each stretch: level, how much of it is one voice-like pitch, and where its energy sits, in the phone and in the camera.

    uv run python scripts/analysis/documentary_moments.py 18.2-19.4 19.5-20.2 20.3-20.55 20.6-20.8 20.95-21.1 21.1-21.3 22.0-22.25 22.6-24.6
"""
import json
import sys
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

warnings.simplefilter("ignore")
D = "data/film/camera/"
off = json.load(open(D + "sync.json"))["offset"]
S = {k: wavfile.read(D + k + ".wav")[1].astype(float) / 32768 for k in ("voice", "camera", "voice_isolated")}
R = 48000
for s in sys.argv[1:]:
    a, b = map(float, s.split("-"))
    for k, z in S.items():
        o = off if k == "camera" else 0
        x = z[int((a - o) * R) : int((b - o) * R)]
        w = x[: min(len(x), 9600)] - x.mean()
        c = np.correlate(w, w, "full")[len(w) - 1 :]
        lo, hi = R // 300, R // 70
        j = lo + int(np.argmax(c[lo:hi]))
        f, p = welch(x, R, nperseg=2048)
        e = [100 * p[(f >= u) & (f < v)].sum() / p.sum() for u, v in ((0, 100), (100, 300), (300, 1000), (1000, 4000), (4000, 24000))]
        print(f"{s:12s} {k:15s} {20 * np.log10(np.sqrt((x**2).mean()) + 1e-7):6.1f} dB  pitch {R / j:4.0f} Hz strength {c[j] / c[0]:.2f}  energy % under 100: {e[0]:.0f}, -300: {e[1]:.0f}, -1k: {e[2]:.0f}, -4k: {e[3]:.0f}, above: {e[4]:.0f}")
