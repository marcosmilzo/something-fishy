"""Where does the iPhone voice recording line up with the camera's video, and is the voice good enough?

    uv run python scripts/analysis/documentary_sync.py "documentary/voice/New Recording 20.m4a" documentary/video/DO01030011.MP4

Compares the two sound tracks (the clap and all the speech), once over everything and once per piece, so that drift between the two clocks shows.
Writes data/film/camera/sync.json and a picture of the two sounds. Uses only macOS's afconvert to read the files; nothing leaves this Mac.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, correlate, sosfiltfilt

OUT = Path("data/film/camera")
R = 48000


def read(path, name):
    wav = OUT / f"{name}.wav"
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", str(path), str(wav)], check=True)
    return wavfile.read(wav)[1].astype(np.float64) / 32768


def lag(voice, cam):
    """Seconds to add to camera time to get voice time, and how clear the match is (best peak against the best one elsewhere)."""
    c = correlate(voice, cam, mode="full", method="fft")
    k = int(np.argmax(np.abs(c)))
    rest = np.abs(c).copy()
    rest[max(0, k - R // 10) : k + R // 10] = 0
    return (k - len(cam) + 1) / R, float(np.abs(c[k]) / rest.max())


def db(x):
    return 20 * np.log10(max(1e-9, float(x)))


def levels(x, name):
    n = R // 20
    rms = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    quiet, loud = np.percentile(rms, 5), np.percentile(rms, 90)
    print(f"{name}: peak {db(np.abs(x).max()):.1f} dB, speech {db(loud):.1f} dB, room {db(quiet):.1f} dB, distance {db(loud) - db(quiet):.0f} dB, clipped samples {int((np.abs(x) > 0.999).sum())}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    voice, cam = read(sys.argv[1], "voice"), read(sys.argv[2], "camera")
    sos = butter(4, [200, 6000], btype="band", fs=R, output="sos")
    v, c = sosfiltfilt(sos, voice), sosfiltfilt(sos, cam)
    offset, clear = lag(v, c)
    print(f"voice {len(v) / R:.2f} s, camera {len(c) / R:.2f} s\nwhole track: camera second 0 = voice second {offset:.4f}, match {clear:.1f} times clearer than the next best")
    for a in range(0, len(c) - 3 * R + 1, 3 * R):
        o, q = lag(v, c[a : a + 3 * R])
        print(f"  camera {a / R:4.1f}-{a / R + 3:4.1f} s: {o - a / R:.4f} ({q:.1f})")
    for x, name in ((v, "voice"), (c, "camera")):
        e = np.abs(x)
        jump = [(i / 100, e[i * 480 : i * 480 + 480].max()) for i in range(len(e) // 480)]
        print(name, "loudest moments (s):", [f"{t:.2f} ({db(p):.0f} dB)" for t, p in sorted(jump, key=lambda y: -y[1])[:5]])
    levels(voice, "voice")
    levels(cam, "camera")
    (OUT / "sync.json").write_text(json.dumps({"offset": offset, "clear": clear, "camera": len(c) / R}))
