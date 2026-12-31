"""One chapter of voice without a camera: clean it, cut the silence at both ends, same loudness as the filmed opening.

    uv run python scripts/analysis/documentary_chapter_voice.py "documentary/voice/New Recording 23.m4a" 36.4-37.3 documentary/voice/0a_ready.m4a

The second value is a silent stretch of the recording (documentary_envelope.py shows them): the room's noise is learned from it.
A fourth value sets the start by hand, for first words said too softly to be noticed (documentary_words.swift finds them): New Recording 22 starts at 2.1.
START-END sets the end too, for last words said softly or a click after them.
A fifth value makes one soft sentence louder: FROM-TO:DECIBELS. New Recording 22 needed 2.1-4.7:9.
The voice of 0a in the film is New Recording 73 with 40.6-41.4 and 0.68-40.6, nothing made louder (before: 24 with 41.9-42.8 and 1.15).
Chapter 0b is New Recording 30 with 8.6-9.6 and 0.7-25.9 (a click at 26.2 is cut off), saved as documentary/voice/0b_ready.m4a.
Chapter 1 is New Recording 36 with 25.1-25.9 and 0.8-36.15, saved as documentary/voice/1_ready.m4a.
Chapter 2 is New Recording 51 with 1.5-3.5 and 5.3-103.7, saved as data/film/voice_0a/2_from_51.m4a; its Allie part is New Recording 53 with 5.0-5.6 and 0.55-20.95 (31.2-52.9),
and its last part New Recording 54 with 11.5-12.2 and 0.8-24.95 (71.2-end), both put in by documentary_voice_insert.py.
The sentence "It never learned what a cheater looks like" is again from 51: 90.8-93.4 replaced by 2_from_51.m4a@93.45-96.6.
Said again later: Allie is New Recording 58 with 12.85-13.45 and 0.93-18.25 (31.2-52.9 of 2_from_51), then why_54 (68.12-end), then the ending, New Recording 60 with 0.05-0.9 and 0.93-6.05 (86.2-end);
the red line of chapter 3 is New Recording 57 with 1.05-1.9 and 1.93-5.7 (31.85-end of 3_from_50). The sentence from 51 above is no longer used.
cut=FROM-TO takes a piece of a long pause out (seconds of the recording, like all the others).
Chapter 3 is New Recording 50 with 33.0-37.0, 0.55-42.7 and cut=32.5-37.9, saved as documentary/voice/3_ready.m4a.
Runs the same steps as for the opening (documentary_denoise, _isolate, _clean, _voice) in data/film/camera, without lining up a camera. Nothing leaves this Mac.
Prints the pieces of speech and the silences, to compare with the lines of the script.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

D, S = Path("data/film/camera"), "scripts/analysis/documentary_"
cut = next(([float(v) for v in a[4:].split("-")] for a in sys.argv if a.startswith("cut=")), None)
sys.argv = [a for a in sys.argv if not a.startswith("cut=")]
src, quiet, out = sys.argv[1:4]
start, end = ([float(v) for v in sys.argv[4].split("-")] + [None])[:2] if len(sys.argv) > 4 else (None, None)
lift = [float(v) for v in re.split(r"[-:]", sys.argv[5])] if len(sys.argv) > 5 else None
run = lambda *c: subprocess.run(c, check=True, capture_output=True, text=True).stdout
run("afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", src, str(D / "voice.wav"))
if lift:                                                                   # one soft sentence louder, before the cleaning; the change happens in the silences around it
    r, x = wavfile.read(D / "voice.wav")
    t = np.arange(len(x)) / r
    x = x * 10 ** (np.interp(t, [lift[0] - 0.1, lift[0], lift[1], lift[1] + 0.1], [0, lift[2], lift[2], 0]) / 20)
    wavfile.write(D / "voice.wav", r, np.clip(x, -32767, 32767).astype(np.int16))
(D / "sync.json").write_text(json.dumps({"offset": 0}))                     # no camera: its seconds are the voice's own
jobs = [subprocess.Popen(c, stdout=subprocess.DEVNULL) for c in
        ([sys.executable, S + "denoise.py", quiet], ["data/film/isolate", str(D / "voice.wav"), str(D / "voice_isolated.wav"), "100"])]
assert all(j.wait() == 0 for j in jobs)
said = run(sys.executable, S + "clean.py")
parts = [(float(a), float(b)) for a, b in re.findall(r"([\d.]+)-([\d.]+)(?=,|\n)", said.split("speech at:")[1])]
a, b = max(0, parts[0][0] - 0.1) if start is None else start, end or parts[-1][1] + 0.35
print("\n".join(f"{p:6.2f} to {q:6.2f}   then {(parts[i + 1][0] - q if i + 1 < len(parts) else 0):.2f} s of silence" for i, (p, q) in enumerate(parts)))
if cut:                                                                    # a long pause made shorter, after the cleaning
    r, x = wavfile.read(D / "voice_clean.wav")
    i, j, n = round(cut[0] * r), round(cut[1] * r), r // 50                # 20 ms from one silence into the other
    k = np.linspace(0, 1, n).reshape(-1, *[1] * (x.ndim - 1))
    wavfile.write(D / "voice_clean.wav", r, np.concatenate([x[:i], (x[i : i + n] * (1 - k) + x[j : j + n] * k).astype(x.dtype), x[j + n :]]))
    b -= cut[1] - cut[0]
print(run(sys.executable, S + "voice.py", f"{a:.2f}", f"{b:.2f}", "voice_clean.wav"), end="")
shutil.copy(D / "voice_ready.m4a", out)
print(f"kept {a:.2f} to {b:.2f}, saved {out}")
