"""When does the voice speak and when is it silent, second by second? Run after documentary_sync.py.

    uv run python scripts/analysis/documentary_envelope.py data/film/camera/voice.wav
"""
import sys
import warnings

import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")
r, x = wavfile.read(sys.argv[1])
x = x.astype(float) / 32768
n = r // 4
for s in range(0, len(x) // n, 4):
    print(f"{s / 4:5.1f} s ", " ".join(f"{20 * np.log10(max(1e-6, np.sqrt((x[k * n : k * n + n] ** 2).mean()))):6.0f}" for k in range(s, min(s + 4, len(x) // n))))
f = np.fft.rfftfreq(8192, 1 / r)
for name, a, b in (("rumble 20-80 Hz", 20, 80), ("body 80-300", 80, 300), ("voice 300-3000", 300, 3000), ("clear 3000-8000", 3000, 8000), ("air 8000-16000", 8000, 16000)):
    w = [np.abs(np.fft.rfft(x[i : i + 8192] * np.hanning(8192))) ** 2 for i in range(0, len(x) - 8192, 8192)]
    print(name, f"{10 * np.log10(np.mean(w, 0)[(f >= a) & (f < b)].sum() + 1e-12):.0f} dB")
