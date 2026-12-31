"""Which cleaned voice has less noise in the pauses and the speech still whole? Run after documentary_isolate.swift and documentary_denoise.py.

    uv run python scripts/analysis/documentary_clean_check.py 17.4 28.4      # voice seconds in which the camera films
"""
import sys
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, welch

warnings.simplefilter("ignore")
a, b = map(float, sys.argv[1:3])
D = "data/film/camera/"
r, x = wavfile.read(D + "voice.wav")
cut = slice(int((a + 0.6) * r), int(b * r))                  # after the clap
x = x[cut].astype(float) / 32768
n = r // 50
def level(z): return 20 * np.log10(np.sqrt((z[: len(z) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-7)
L = level(x)
talk, rest = L > L.max() - 20, L < np.percentile(L, 40)
def part(z, k): return z[: len(z) // n * n].reshape(-1, n)[k].ravel()
print(f"speech {talk.sum() / 50:.1f} s, pauses {rest.sum() / 50:.1f} s")
for name in ("voice", "voice_gentle", "voice_isolated", "voice_clean"):
    try: y = wavfile.read(D + name + ".wav")[1][cut].astype(float) / 32768
    except FileNotFoundError: continue
    M = level(y)
    c = correlate(y, x, method="fft")
    lag = (int(np.argmax(np.abs(c))) - len(x) + 1) / r * 1000
    f, p = welch(part(x, talk), r, nperseg=1024)
    _, q = welch(part(y, talk), r, nperseg=1024)
    d = {k: round(10 * np.log10(q[(f >= lo) & (f < hi)].sum() / p[(f >= lo) & (f < hi)].sum()), 1) for k, lo, hi in (("100-300", 100, 300), ("300-1k", 300, 1000), ("1k-4k", 1000, 4000), ("4k-10k", 4000, 10000))}
    print(f"{name:15s} pauses {np.median(M[rest]):6.1f} dB, loudest pause {M[rest].max():6.1f}, speech {np.median(M[talk]):6.1f}, late {lag:.2f} ms, speech changed by {d}")
