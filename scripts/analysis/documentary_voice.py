"""Makes the iPhone voice ready for the film: the right stretch, no rumble, an even loudness. Nothing is added or removed from the speech. Run after documentary_sync.py.

    uv run python scripts/analysis/documentary_voice.py 1.0 11.0 voice_clean.wav          # camera seconds from, to; writes data/film/camera/voice_ready.m4a
"""

import json
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, sosfiltfilt

warnings.simplefilter("ignore")
OUT, TARGET, TOP = Path("data/film/camera"), -20.0, 10 ** (-1.5 / 20)      # speech at -20 dB, never above -1.5 dB

r, x = wavfile.read(OUT / (sys.argv[3] if len(sys.argv) > 3 else "voice.wav"))
offset = json.loads((OUT / "sync.json").read_text())["offset"]
a, b = (round((float(s) + offset) * r) for s in sys.argv[1:3])
x = sosfiltfilt(butter(2, 70, btype="high", fs=r, output="sos"), x.astype(float) / 32768)[a:b]
n = r // 20
rms = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
speech = 20 * np.log10(np.sqrt((rms[rms > rms.max() / 10] ** 2).mean()))
x *= 10 ** ((TARGET - speech) / 20)
need = np.minimum(1, TOP / np.maximum(1e-9, maximum_filter1d(np.abs(x), r // 100)))      # turns down only the peaks, softly
x *= np.minimum(need, uniform_filter1d(need, r // 100))
x[: r // 50] *= np.linspace(0, 1, r // 50)
x[-(r // 10) :] *= np.linspace(1, 0, r // 10)
wavfile.write(OUT / "voice_ready.wav", r, (x * 32767).astype(np.int16))
subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000", str(OUT / "voice_ready.wav"), str(OUT / "voice_ready.m4a")], check=True)
print(f"speech was {speech:.1f} dB, now {TARGET:.0f} dB; loudest peak {20 * np.log10(np.abs(x).max()):.1f} dB; peaks turned down in {100 * (need < 1).mean():.1f}% of the time; {len(x) / r:.2f} s")
