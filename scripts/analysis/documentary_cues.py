"""Which moment of which picture belongs to which spoken word? Writes documentary_cues.json, which documentary_film.py puts into the page.

    uv run python scripts/analysis/documentary_cues.py          # needs the chosen recordings (documentary_voice_even.py), only on this Mac

Each cue: (second of the recording where the word begins, moment of the picture[, name of the next picture]). The seconds are those of documentary_words.swift;
it starts a word right after the one before, so a cue moves to the end of the last silence inside its word. From a cue the picture runs at its own speed
up to the moment of the next cue and waits there; if the voice is faster, the picture hurries. The last cue of a picture runs to the picture's end.
Words heard: data/film/voice_words. Times after a cut or an added silence (documentary_voice_even.CUTS) move with it.
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from documentary_voice_even import CHOSEN, CUTS, SILENT, SRC, moved
from scipy.io import wavfile

HERE = Path(__file__).parent
CUES = {
    "0b": ("Two moves", [(0, 0), (0.42, 1.1), (1.02, 2.2), (2.7, 3.1), (6.78, 6.2), (7.92, 7.1), (8.94, 8.2), (10.5, 9.1), (12.18, 10.5), (14.94, 12.5), (16.14, 14.5), (17.4, 16.5)]),
    "1": ("The obvious idea", [(0, 0), (3.96, 1.25), (6.0, 2.3), (9.9, 4.3), (11.64, 5.1), (15.48, 7), (16.86, 9.4), (23.22, 10.9), (28.02, 12.1), (30.12, 12.4)]),
    "2": ("What a person would play", [(0, 0), (9.36, 0.95), (13.38, 1.9), (17.16, 3.45), (19.62, 6.4), (20.82, 7.7), (22.38, 8.7), (24.72, 9.7),
          (27.6, 0, "The two papers"),
          (34.38, 0, "Allie"), (37.56, 3.7), (39.9, 4.15), (42.66, 8.2), (46.32, 11.2), (47.76, 13.2), (49.74, 14.8), (51.0, 15.6), (52.92, 17.1),
          (58.62, 0, "Maia-3"), (60.42, 1.2), (65.4, 12.9), (67.14, 14.6), (68.1, 16), (72.3, 17), (74.6, 26),
          (76.68, 0, "Why we needed them"), (79.68, 1.5), (81.0, 3.1), (84.42, 4.7), (86.58, 6.1), (87.78, 7.9), (90.42, 8.9), (92.7, 9.9), (94.8, 10.9), (98.64, 12.9)]),
    "3": ("The volunteers", [(0, 0), (5.52, 1.55), (14.28, 4.35), (19.2, 7.15), (25.32, 10.1), (31.08, 11.3), (33.84, 12.3)]),
    "4": ("A move, a game, a player", [(0, 0.6), (0.96, 2.4), (3.18, 6.5), (7.68, 8.5), (10.98, 12.1), (14.58, 14.5), (16.08, 17.5), (19.32, 19.3),
          (27.18, 0, "One real game"), (31.02, 3.05), (32.64, 4.2), (35.64, 4.9), (38.7, 5.6), (41.34, 7.25), (43.02, 10.1), (44.34, 10.85), (45.24, 11.45), (46.56, 11.7),
          (47.58, 13.1), (48.72, 14.05), (49.98, 15.1), (50.76, 15.85), (51.96, 16.55), (52.74, "after"), (54.54, "after+1.5")]),
    "5": ("Four traps", [(0, -2), (3.7, -0.3), (3.96, 0), (4.74, 0.7), (6.42, 2.5), (9.36, 4.5),
          (10.68, 7), (14.28, 7.6), (17.22, 8.15), (20.64, 9), (29.34, 9.95), (30.96, 10.35),
          (33.42, 14), (40.74, 15.15), (42.0, 16.95), (44.28, 17.35),
          (45.18, 21), (46.74, 21.7), (48.66, 23.5), (50.82, 25.5), (54.42, 28), (57.24, 28.35), (59.52, 32.5)]),
    "6": ("One laptop", [(0, 0), (2.52, 1), (5.04, 4.6), (5.76, 4.6), (8.64, 6.5), (12.0, 8.4), (14.0, 12), (14.88, 13.1), (17.34, 14.3), (19.44, 15.5)]),
    "7": ("The shoal", [(0, 0), (5.58, 4.9), (8.58, 8.4), (10.8, 9.6), (15.6, 11.3), (18.3, 0, "A tiny error"), (25.26, 2.5), (27.72, 8), (31.68, 0, "No verdict"), (34.5, 1.3)]),
    "8": ("The ones that get away", [(0, 0), (4.56, 1.85), (8.28, 2.35), (10.44, 3.75), (12.18, 4.25), (13.74, 5.65), (17.88, 6.15), (19.92, 0, "4%")]),
    "10": ("Seventeen doors", [(0, 0), (6.6, 4.15), (11.58, 8.1), (18.48, 0, "Written down before"), (22.56, 0.9), (26.34, 2), (31.98, 3), (36.3, 4), (39.78, 5),
           (43.38, 0, "What came out"), (46.32, 1.85), (51.36, 5), (56.46, 5.35), (60.24, 10), (63.06, 10.35), (65.64, 11.85), (67.38, 15), (73.8, 17.95)]),
    "11": ("The help we did not see", [(0, 0), (6.66, 0.95), (10.2, 6.3), (13.02, 7.35), (18.36, 9.35), (24.06, 0, "The honest game that looked like help"), (26.1, 0.55), (27.42, 2.6), (27.96, 4.5),
           (29.58, 6.7), (38.82, 7.35), (42.06, 9.35), (48.06, 0, "Honest games, at the very top"), (51.06, 0.95), (54.3, 4.7), (57.78, 7.3),
           (65.46, 0, "The last lines"), (69.18, 2.15), (72.3, 4.35), (75.06, 6.55)]),
    "12": ("Still here?", [(0, 0), (1.62, 1.3), (8.58, 0, "The report"), (11.1, 1.15), (14.04, 3.35), (17.22, 6.15), (21.0, 8.15), (21.9, 10.35), (27.3, 12.35), (37.92, 14.95),
           (41.28, 0, "A secret recipe"), (44.94, 1.5), (49.62, 2.5), (52.2, 3.75), (54.96, 4.55), (56.58, 6.5),
           (58.02, 0, "Does it hold?"), (61.14, 3.75), (63.0, 5.9), (67.26, 8.95), (67.98, 10.95), (71.82, 12.5),
           (74.34, 0, "One number among many"), (78.24, 2.4), (80.34, 7.3), (81.96, 7.95), (84.36, 9.7), (87.72, 11.3), (92.7, 12.95), (93.6, 14.95),
           (98.16, 0, "The professor"), (104.16, 1.1), (107.22, 2.7), (111.54, 5.5), (113.52, 8.5), (119.34, 10.9), (122.28, 11.55), (128.28, 13.15), (131.16, 15.1)]),
    "13": ("What did not make it", [(0, 0), (3.96, 1.3), (5.94, 0, "What we tested, and why"), (7.86, 0.65), (14.22, 4.15), (21.42, 5.55), (26.4, 8), (28.14, 8.65), (31.92, 12.15), (37.92, 13.55),
           (51.96, 16), (54.18, 16.65), (57.96, 20.15), (64.08, 20.58), (68.76, 24), (70.92, 24.65), (75.72, 28.15), (81.0, 29.55), (84.78, 32), (87.42, 32.65), (95.4, 36.15), (100.38, 37.55),
           (103.26, 40), (106.2, 40.65), (111.9, 44.15), (118.8, 48), (121.74, 48.65), (124.38, 52.15), (127.98, 53.55),
           (129.42, 0, "The critical moment"), (136.26, 1.35), (149.88, 5.95), (153.36, 7.15), (159.24, 11.35), (160.68, 12.5),
           (174.54, 0, "One move can be enough"), (180.18, 1.35), (186.3, 6.35), (192.54, 7.35), (200.58, 10.75), (203.64, 12.55),
           (208.08, 0, "What is still open"), (210.12, 0.75), (215.4, 2.75), (223.56, 4.75), (225.9, 6.75)]),
    "credits": ("Credits", [(0, 0)]),
}

PARTS = {"What we tested, and why": 8, "Four traps": 7, "What came out": 5}      # pictures made of parts of equal length: the end of a part stays until the next one is named


def quiet(f):                                                              # the silences of a recording, 0.08 s and longer
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", str(f), f"{d}/x.wav"], check=True)
        x = wavfile.read(f"{d}/x.wav")[1] / 32768
    low = np.r_[False, 10 * np.log10((x[: len(x) // 480 * 480].reshape(-1, 480) ** 2).mean(1) + 1e-12) < -50, False]
    a, b = np.flatnonzero(low[1:] & ~low[:-1]), np.flatnonzero(~low[1:] & low[:-1])
    return [(i / 100, j / 100) for i, j in zip(a, b, strict=True) if j - i >= 8], len(x) / 48000


def pictures():                                                            # name: length, from the film's own list
    t = (HERE / "documentary_film.template.html").read_text()
    return {n: e for n, e in re.findall(r'\["([^"]+)", P\.\w+, ([\w.+ ]+),', t)}


if __name__ == "__main__":
    pulse = json.loads(Path("data/analysis/documentary_data.json").read_text())["pulse"]["evidence"]
    t = 1.0
    for i in range(len(pulse) - 1):
        t += 4.2 if i in (5, 10, 13) else 0.12 if i > 13 else 0.42
    after = t + 0.6                                                        # the same sum as BEATS in documentary_frames.scenes.js
    ends = {n: after + 2.4 if "after" in e else float(e) for n, e in pictures().items()}
    moment = lambda x: after + float(x[5:] or 0) if isinstance(x, str) else x
    film = {}
    for k, (name, cues) in CUES.items():
        words = [tuple(float(v) for v in l.split()[:2]) for l in Path(f"data/film/voice_words/{CHOSEN[k]}.m4a.txt").read_text().splitlines()]
        silent, length = quiet(SRC / f"{CHOSEN[k]}.m4a")
        length = SILENT.get(k, moved(k, length))
        gone = [(cut, cut - more) for cut, more in CUTS.get(k, []) if more < 0]
        points, picture, fast = [], name, []
        for v, x, *new in cues:
            word = next((w for w in words if abs(w[0] - v) < 0.011), None)
            if word and v:
                v = max([b for a, b in silent if b > word[0] and b < word[1]] or [v])
            assert not any(a < v < b for a, b in gone), (k, v, "this word is cut out")
            points.append([moved(k, v), moment(x), *new])
        at = []
        for i, p in enumerate(points):
            at.append([round(p[0], 2), round(p[1], 2), *p[2:]])
            picture = p[2] if len(p) > 2 else picture
            last = i + 1 == len(points)
            to = length if last else points[i + 1][0]
            target = ends[picture] if last or len(points[i + 1]) > 2 else points[i + 1][1]
            assert to > p[0] and target >= p[1], (k, p)
            part = PARTS.get(picture, 1e9)
            jump = not last and len(points[i + 1]) == 2 and target > 0 and target // part > p[1] // part
            target -= 0.06 if jump else 0
            need = target - p[1]
            if need > 0.01:
                at.append([round(min(p[0] + need, to - 0.03), 2), round(target, 2)])
            if jump:
                at.append([round(to - 0.01, 2), round(target, 2)])
            if need / (to - p[0]) > 2:
                fast.append(f"{p[0]:.1f} {picture} {need / (to - p[0]):.1f}x")
        film[name] = {"file": f"documentary_voice/{k}.m4a", "at": at}
        print(f"{k:8}{length:6.1f} s, {len(cues)} cues. Faster than twice: {', '.join(fast) or 'none'}")
    (HERE / "documentary_cues.json").write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in film.items()) + "\n}\n")
