"""Can the clips be as loud as the owner's voice all the time, without jumps?

    uv run python scripts/analysis/documentary_clips_level.py          # data/film/whole/clips_level.wav, used by "whole_maker join"

Follows the loudness of the clips (0.4 s pieces, as the ear hears it, documentary_loudness.py) and turns the sound up and down slowly, like a hand on a volume knob:
85% of the way to 1 dB under the voice, at most 14 dB down and 6 dB up. Near silence nothing is turned up. Before something loud the knob is already down. Pitch and speed stay.
"""
import subprocess
import tempfile
import warnings
from pathlib import Path

import numpy as np
from documentary_loudness import R, ear, level
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

warnings.simplefilter("ignore")
VOICE, STEP = -19.1, 0.02                                      # usual loudness of the finished voices; seconds

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{R}", "-c", "2", "documentary/video/clips_ready.mp4", d + "/x.wav"], check=True)
        x = wavfile.read(d + "/x.wav")[1].astype(np.float64) / 32768
    c = np.r_[0, np.cumsum((ear(x) ** 2).sum(1))]
    mid = np.arange(0, len(x), int(STEP * R))
    a, b = np.maximum(mid - int(0.2 * R), 0), np.minimum(mid + int(0.2 * R), len(x))
    now = level((c[b] - c[a]) / (b - a))
    turn = np.clip(0.85 * (VOICE - 1 - now), -14, 6)
    turn[(now < -42) & (turn > 0)] = 0
    turn = gaussian_filter1d(minimum_filter1d(turn, int(0.3 / STEP)), 0.12 / STEP)
    y = x * 10 ** (np.interp(np.arange(len(x)), mid, turn) / 20)[:, None]
    print(f"turned by {turn.min():.0f} to {turn.max():+.0f} dB, highest sample {20 * np.log10(np.abs(y).max()):.1f} dB")
    wavfile.write(Path("data/film/whole/clips_level.wav"), R, y.astype(np.float32))
