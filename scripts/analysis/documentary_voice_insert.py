"""One part of a chapter's voice said again: puts the new piece in place of the old one, at the same loudness.

    uv run python scripts/analysis/documentary_voice_insert.py data/film/voice_0a/2_from_51.m4a 31.2-52.9 data/film/voice_0a/allie_53.m4a documentary/voice/2_ready.m4a

Both files come from documentary_chapter_voice.py. FROM-TO are seconds of the first file and must lie in silences (71.2-end replaces the last part); PIECE@FROM-TO takes only those seconds of the piece; the joins fade over 20 ms.
Prints the loudness of speech in the old and the new part, and by how much everything after it moves.
"""
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")
base, span, piece, out = sys.argv[1:5]
a, b = (float(v) for v in span.replace("end", "inf").split("-"))


def read(path):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", path, f"{d}/x.wav"], check=True)
        return wavfile.read(f"{d}/x.wav")[1].astype(float)


def speech(x):                                                             # dB of the parts where somebody speaks
    rms = np.sqrt((x[: len(x) // 2400 * 2400].reshape(-1, 2400) ** 2).mean(1)) / 32768
    return 20 * np.log10(np.sqrt((rms[rms > rms.max() / 10] ** 2).mean()))


def join(x, y, n=960):
    k = np.linspace(0, 1, n)
    return np.concatenate([x[:-n], x[-n:] * (1 - k) + y[:n] * k, y[n:]])


piece, _, part = piece.partition("@")
x, new = read(base), read(piece)
if part:
    new = new[slice(*(round(float(v) * 48000) for v in part.split("-")))]
i, j = round(a * 48000), round(min(b, len(x) / 48000) * 48000)
rest = np.concatenate([x[:i], x[j:]])
print(f"speech: old part {speech(x[i:j]):.1f} dB, new part {speech(new):.1f} dB, the rest {speech(rest):.1f} dB")
new *= 10 ** ((speech(rest) - speech(new)) / 20)
y = join(x[:i], new)
y = join(y, x[j:]) if j < len(x) else y
with tempfile.TemporaryDirectory() as d:
    wavfile.write(f"{d}/y.wav", 48000, np.clip(y, -32767, 32767).astype(np.int16))
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000", f"{d}/y.wav", out], check=True)
print(f"new part starts at {a - 0.02:.2f}; everything after it moves by {(len(y) - len(x)) / 48000:+.2f} s; {len(y) / 48000:.2f} s, saved {out}")
assert Path(out).stat().st_size > 0
