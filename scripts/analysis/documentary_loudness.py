"""Are the clips louder than the owner's voice, to the ear?

    uv run python scripts/analysis/documentary_loudness.py data/film/whole/parts.txt      # the lines printed by "whole_maker join"

An average in dB hides shouts and music. So: loudness as broadcasters measure it (ITU-R BS.1770, K-weighting, which follows the ear; 0.4 s pieces, silence left out), in LUFS.
"usual" = the whole part, "loud" = the level passed a tenth of the time, "loudest" = the loudest 3 seconds.
For the clips also second by second, next to the usual level of the voice.
"""
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter

warnings.simplefilter("ignore")
R, FILM = 48000, "documentary/video/something-fishy.mp4"


def ear(x):                                                    # the two filters of BS.1770 at 48,000 a second
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=0)


def level(power):
    return -0.691 + 10 * np.log10(power + 1e-12)


def pieces(x, long, step):                                     # power of every piece, both channels added
    c = np.r_[0, np.cumsum((x**2).sum(1))]
    a = np.arange(0, max(1, len(x) - int(long * R) + 1), int(step * R))
    return (c[np.minimum(a + int(long * R), len(x))] - c[a]) / (long * R)


def usual(x):
    p = pieces(x, 0.4, 0.1)
    p = p[level(p) > -70]
    p = p[level(p) > level(p.mean()) - 10]
    return level(p.mean()), level(np.quantile(p, 0.9))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{R}", "-c", "2", FILM, d + "/x.wav"], check=True)
        film = wavfile.read(d + "/x.wav")[1].astype(np.float32) / 32768
    heard = ear(film)
    parts = [(int(m) * 60 + float(s), n) for m, s, n in re.findall(r"^\s*(\d+):([\d.]+)\s+(\S+)\.mp4$", Path(sys.argv[1]).read_text(), re.M)]
    ends = [a for a, _ in parts[1:]] + [len(film) / R]
    print(f"{'':32s} usual   loud  loudest 3 s  highest sample")
    voices = []
    for (a, n), b in zip(parts, ends, strict=True):
        x, h = film[int(a * R) : int(b * R)], heard[int(a * R) : int(b * R)]
        if np.abs(x).max() < 1e-4:
            continue
        u, loud = usual(h)
        if not n.startswith("clips"):
            voices.append(u)
        print(f"{n:32s} {u:5.1f}  {loud:5.1f}  {level(pieces(h, min(3, len(h) / R), 0.1).max()):5.1f}        {20 * np.log10(np.abs(x).max()):5.1f} dB")
    print(f"the voice, middle value {np.median(voices):.1f}")
    a, b = next((a, b) for (a, n), b in zip(parts, ends, strict=True) if n.startswith("clips"))
    h = heard[int(a * R) : int(b * R)]
    print("clips, every second against the voice:", " ".join(f"{level((h[i : i + R] ** 2).sum(1).mean()) - np.median(voices):+.0f}" for i in range(0, len(h) - R, R)))
