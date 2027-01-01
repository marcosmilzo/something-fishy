"""Is every part of the joined film in its place: does the sound begin where its picture begins, and is every part about equally loud?

    uv run python scripts/analysis/documentary_whole_check.py data/film/whole/parts.txt       # the lines printed by "whole_maker join"

Looks for each part's own sound in the film (correlation) and prints how far it is from its place, in milliseconds, and the loudness of the speech (the louder half of the 50 ms pieces, in dB).
"""
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate

warnings.simplefilter("ignore")
R, FILM, VOICE, VIDEO = 16000, "documentary/video/something-fishy.mp4", "docs/post/documentary_voice/", "documentary/video/"


def read(path):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{R}", "-c", "1", str(path), d + "/x.wav"], check=True)
        return wavfile.read(d + "/x.wav")[1].astype(float) / 32768


def loud(x):
    n = R // 20
    p = (x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1)
    return 10 * np.log10(p[p > np.quantile(p, 0.95) / 100].mean() + 1e-12)


film = read(FILM)
title = float(Path("data/film/whole/title_voice_begins.txt").read_text())
parts = [(int(m) * 60 + float(s), name) for m, s, name in re.findall(r"^\s*(\d+):([\d.]+)\s+(\S+)\.mp4$", Path(sys.argv[1]).read_text(), re.M)]
print(f"film {len(film) / R:.1f} s, loudest sample {20 * np.log10(np.abs(film).max()):.1f} dB")
for k, (at, name) in enumerate(parts):
    own = read(VIDEO + name + ".mp4" if name.startswith(("closer", "room", "clips")) else VOICE + ("0a" if name == "title" else name.removeprefix("chapter_")) + ".m4a")
    begin = at + (title if name == "title" else 0)
    if np.abs(own).max() < 1e-4:
        print(f"{int(at) // 60:2d}:{at % 60:04.1f}  {name:32s} silent")
        continue
    piece = own[: R * 20]                                       # its first 20 seconds, looked for up to 1 s around its place
    a = max(0, int((begin - 1) * R))
    where = film[a : a + len(piece) + 2 * R]
    c = correlate(where, piece, mode="valid", method="fft")
    off = (int(np.argmax(c)) + a) / R - begin
    end = parts[k + 1][0] if k + 1 < len(parts) else len(film) / R
    print(f"{int(at) // 60:2d}:{at % 60:04.1f}  {name:32s} sound {off * 1000:+5.0f} ms from its place, speech {loud(film[int(begin * R) : int(end * R)]):.1f} dB")
