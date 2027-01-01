"""Did the blurring change only the boxes, in every picture of their clip and in no other, and is the sound the same?

    for n in ready blurred; do data/film/gray documentary/video/clips_$n.mp4 0 99 data/film/clips_$n.raw; done     # small gray pictures, 1.4 GB together
    uv run python scripts/analysis/documentary_clips_blur_check.py                                                 # deletes the two raw files afterwards
"""
import re
import subprocess
import tempfile
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")


def sound(name, d):
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "2", f"documentary/video/clips_{name}.mp4", f"{d}/{name}.wav"], check=True)
    return wavfile.read(f"{d}/{name}.wav")[1].astype(float)


if __name__ == "__main__":
    raw = [Path(f"data/film/clips_{n}.raw") for n in ("ready", "blurred")]
    a, b = (np.memmap(p, np.uint8, "r").reshape(-1, 540, 960) for p in raw)
    code = Path("scripts/analysis/documentary_clips_blur.swift").read_text()
    boxes = [[int(v) for v in m] for m in re.findall(r"^  \((\d+), (\d+), (\d+), (\d+), (\d+), (\d+)\),", code, re.M)]
    print(len(a), len(b), "pictures;", len(boxes), "boxes")
    outside, inside = [], [[] for _ in boxes]
    for n in range(len(a)):
        d = np.abs(a[n].astype(int) - b[n])
        keep = np.ones(d.shape, bool)
        for k, (f, t, x0, y0, x1, y1) in enumerate(boxes):
            if f <= n < t:
                s = np.s_[y0 // 2 : y1 // 2, x0 // 2 : x1 // 2]
                inside[k].append(d[s].mean())
                keep[y0 // 2 - (y0 > 0) * 2 : y1 // 2 + 2, x0 // 2 - 2 : x1 // 2 + 2] = False
        outside.append(d[keep].mean())
    print(f"outside the boxes, mean change per picture (of 255): at most {max(outside):.2f}")
    for box, v in zip(boxes, inside, strict=True):
        print(f"{box}: changed in {len(v)} pictures, at least {min(v):.1f}")
    with tempfile.TemporaryDirectory() as d:
        x, y = sound("ready", d), sound("blurred", d)
        m = min(len(x), len(y))
        print(f"sound: {len(x)} and {len(y)} samples, likeness {np.corrcoef(x[:m, 0], y[:m, 0])[0, 1]:.5f}")
    for p in raw:
        p.unlink()
