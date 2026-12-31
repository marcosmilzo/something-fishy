"""Takes the camera's noise out of the voice: learns it from the pauses while the camera films, and turns down only what is not louder than it.

    uv run python scripts/analysis/documentary_denoise.py 22.6-24.6          # quiet seconds while filming; writes data/film/camera/voice_gentle.wav
"""
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter
from scipy.signal import istft, stft

warnings.simplefilter("ignore")
OUT, FLOOR = Path("data/film/camera"), 10 ** (-18 / 20)      # turned down by at most 18 dB: complete silence between words sounds unnatural
r, x = wavfile.read(OUT / "voice.wav")
x = x.astype(float) / 32768
_, t, Z = stft(x, r, nperseg=2048, noverlap=1536)
a, b = (float(s) for s in sys.argv[1].split("-"))
P, noise = np.abs(Z) ** 2, np.percentile(np.abs(Z[:, (t >= a) & (t <= b)]) ** 2, 80, axis=1)[:, None]
gain = np.clip(1 - 3 * noise / np.maximum(uniform_filter(P, (3, 5)), 1e-20), FLOOR**2, 1) ** 0.5
_, y = istft(Z * uniform_filter(gain, (3, 3)), r, nperseg=2048, noverlap=1536)
wavfile.write(OUT / "voice_gentle.wav", r, (np.clip(y[: len(x)], -1, 1) * 32767).astype(np.int16))
