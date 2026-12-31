"""Is the voice in the finished test still in step with the camera's own sound, and so with the lips?

    uv run python scripts/analysis/documentary_sync_check.py data/film/camera/final.wav data/film/camera/camera.wav 1.0
"""
import sys
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, correlate, sosfiltfilt

warnings.simplefilter("ignore")
r, x = wavfile.read(sys.argv[1])
_, y = wavfile.read(sys.argv[2])
sos = butter(4, [200, 6000], btype="band", fs=r, output="sos")
x, y = (sosfiltfilt(sos, z.astype(float)) for z in (x, y[round(float(sys.argv[3]) * r) :]))
c = np.abs(correlate(x, y, method="fft"))
print(f"voice late by {(int(np.argmax(c)) - len(y) + 1) / r * 1000:.1f} ms (one picture lasts 33 ms)")
