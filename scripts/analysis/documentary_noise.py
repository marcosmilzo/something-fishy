"""What noise does the camera add to the iPhone's recording while it films? Compares silent stretches before and during filming. Run after documentary_sync.py.

    uv run python scripts/analysis/documentary_noise.py data/film/camera/voice.wav 8-10.5 22.6-24.6      # quiet seconds: camera off, camera on
"""
import sys
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks, welch

warnings.simplefilter("ignore")
r, x = wavfile.read(sys.argv[1])
x = x.astype(float) / 32768
spectra = []
for span in sys.argv[2:4]:
    a, b = (int(float(s) * r) for s in span.split("-"))
    f, p = welch(x[a:b], r, nperseg=8192)
    spectra.append(10 * np.log10(p + 1e-20))
    fast = np.sqrt((x[a:b][: (b - a) // 480 * 480].reshape(-1, 480) ** 2).mean(1))
    print(f"{span} s: level {20 * np.log10(np.sqrt((x[a:b] ** 2).mean())):.1f} dB, loudest hundredth {20 * np.log10(fast.max()):.1f}, quietest {20 * np.log10(fast.min()):.1f}")
off, on = spectra
print("band Hz: off, on, difference (dB)")
for lo, hi in ((20, 80), (80, 150), (150, 300), (300, 600), (600, 1200), (1200, 2500), (2500, 5000), (5000, 10000), (10000, 20000)):
    k = (f >= lo) & (f < hi)
    u, v = (10 * np.log10((10 ** (s[k] / 10)).sum() * (f[1] - f[0])) for s in (off, on))
    print(f"  {lo:5d}-{hi:5d}: {u:6.1f} {v:6.1f} {v - u:+6.1f}")
base = np.array([np.median(on[max(0, i - 40) : i + 41]) for i in range(len(on))])
peaks, _ = find_peaks(on - base, height=8)
print("steady tones while filming (Hz, dB above their surroundings):", [(round(f[i]), round(on[i] - base[i])) for i in sorted(peaks, key=lambda i: base[i] - on[i])[:12]])
