"""The camera's noise out of the voice, without swallowing words: the natural sound (gentle filter) while there is speech, macOS's voice isolation between the words.
Run after documentary_denoise.py and documentary_isolate.swift.

    uv run python scripts/analysis/documentary_clean.py          # writes data/film/camera/voice_clean.wav

The isolation alone cut the end of a word by 23 dB (second 21.1 of the first test); the gentle filter alone left the camera's noise before the first words.
"""
import warnings

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d

warnings.simplefilter("ignore")
D = "data/film/camera/"
r, x = wavfile.read(D + "voice.wav")
x, g, i = (wavfile.read(D + k + ".wav")[1].astype(float)[: len(x)] / 32768 for k in ("voice", "voice_gentle", "voice_isolated"))
n = r // 100
level = lambda z: 20 * np.log10(np.sqrt(uniform_filter1d(z**2, 3 * n)[n // 2 :: n]) + 1e-7)
lx, li = level(x), level(i)
top = np.percentile(li, 99)                                         # how loud clear speech is
talk = (lx > top - 8) & (li > top - 32)                             # loud, and the isolation agrees that it is a voice and not a knock
talk = np.convolve(talk, np.ones(26), "full")[8 : 8 + len(talk)] > 0      # opens 0.08 s before the voice, closes 0.17 s after it
s = np.interp(np.arange(len(x)), np.arange(len(talk)) * n + n // 2, uniform_filter1d(talk.astype(float), 5))
y = s * g + (1 - s) * (0.93 * i + 0.07 * x)                         # a trace of the room stays, so the pauses do not sound dead
wavfile.write(D + "voice_clean.wav", r, (np.clip(y, -1, 1) * 32767).astype(np.int16))
edge = np.flatnonzero(np.diff(np.r_[0, talk.astype(int), 0]))
print(f"clear speech {top:.0f} dB; speech at:", ", ".join(f"{a / 100:.2f}-{b / 100:.2f}" for a, b in edge.reshape(-1, 2)))
