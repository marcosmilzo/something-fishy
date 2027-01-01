"""The chosen voice of every chapter, with the tone evened out a little, so that the chapters sound like one session. The pitch is never touched.

    uv run python scripts/analysis/documentary_voice_even.py          # writes docs/post/documentary_voice/*.m4a (only on this Mac)

Question: how far is each chapter's tone from the usual one, before and after? Target: the middle value of all chapters in each pitch range. Each chapter moves
at most 3 dB, and only 80% of the way. Afterwards every chapter is equally loud (speech at -20 dB, as documentary_voice.py does it).
Chapter 4 gets a longer silence before "Here is the truth", so that the rest of the game can run on the screen; chapter 12 waits a second after the recipe.
Taken out, always between two silences: "on purpose" (2), the bank robber and "This is grading your own exam" (5), "Even the machine rounds up its hours" (6),
"That's worth something" (10), "None" (11), and in "What is still open" (13) everything but the names of the four points. One cut ends a word that runs into the
next one, with a short fade: "Critical moments, next to ..." becomes "Critical moments" (13). The same with "the machine room" (6) sounded bad: it stays whole.
"That is simple" (2) becomes "That simple": the "is" goes, and a tenth of a second of silence comes instead (documentary_try_that_simple.py).
The seven ideas that were tested are only in the long film of 1 January 2027 (data/film/long_version): (0.0, -130.1) in chapter 13 takes them out,
together with the two sentences that announce them.
The credits are silent: 10 seconds, only to be read.
Chapter 9, "The night before", is no longer in the film; it still counts for the usual tone.
"""
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from documentary_voice_match import BANDS, measure
from scipy.io import wavfile
from scipy.signal import fftconvolve, firwin2

SRC, OUT, R = Path("data/film/voice_0a"), Path("docs/post/documentary_voice"), 48000
CHOSEN = {"0a": "0a_43_01Jan-0916", "0b": "0b_45_01Jan-0919", "1": "1_56_01Jan-0934", "2": "2_67_with_79", "3": "3_82_01Jan-1001", "4": "4_101_with_103",
          "5": "5_108_with_115", "6": "6_120_01Jan-1031", "7": "7_131_01Jan-1043", "8": "8_136_01Jan-1048", "9": "9_137_01Jan-1051", "10": "10_140_144_145_146_147",
          "11": "11_150_with_155", "12": "12_162_163_164", "13": "13_165_with_167", "credits": "credits_166_01Jan-1133"}
CUTS = {"2": [(33.5, -1.1), (97.8, -0.23), (98.03, 0.1)], "4": [(53.0, 1.5)], "5": [(23.7, -3.0), (38.6, -2.35)], "6": [(25.75, -2.43)], "10": [(77.6, -1.9)], "11": [(37.2, -1.6)],
        "12": [(58.4, 1.0)], "13": [(0.0, -130.1), (211.8, -4.45), (218.25, -5.75)]}          # chapter: second of the recording, seconds of silence put in there; less than 0: taken out
INSIDE = {("13", 211.8): 960, ("2", 97.8): 384, ("2", 98.03): 384}             # cuts that touch a word: how many samples the fade out takes
SILENT = {"credits": 10.0}


def moved(k, v):                                                               # where a second of the recording is in the finished voice
    return v + sum(more for cut, more in CUTS.get(k, []) if v > cut)


def loudness(x):
    p = (x[: len(x) // 2400 * 2400].reshape(-1, 2400) ** 2).mean(1)
    return 10 * np.log10(p[p > np.quantile(p, 0.95) / 100].mean())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    tone = {k: measure(str(SRC / f"{f}.m4a"))[0] for k, f in CHOSEN.items()}
    usual = np.median(list(tone.values()), axis=0)
    mid = [np.sqrt(a * b) for a, b in BANDS.values()]
    show = lambda v: " ".join(f"{x:6.1f}" for x in v)
    print(f"{'':8} difference to the usual tone in dB, before and after: {' '.join(BANDS)}")
    with tempfile.TemporaryDirectory() as d:
        for k, f in CHOSEN.items():
            subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", str(SRC / f"{f}.m4a"), f"{d}/x.wav"], check=True)
            x = wavfile.read(f"{d}/x.wav")[1] / 32768
            change = np.clip(0.8 * (usual - tone[k]), -3, 3)
            hz = np.concatenate([[0], np.geomspace(20, R / 2, 200)])
            gain = 10 ** (np.interp(np.log(np.maximum(hz, 1)), np.log(mid), change) / 20)
            hz[-1] = R / 2
            y = fftconvolve(x, firwin2(4097, hz, gain, fs=R), mode="same")
            y *= 10 ** ((-20 - loudness(y)) / 20)
            assert np.abs(y).max() < 1, k
            for cut, more in reversed(CUTS.get(k, [])):                          # the last one first, so that the seconds stay those of the recording
                i, n = round(cut * R), round(more * R)
                j = i - min(n, 0)
                assert not cut or (k, cut) in INSIDE or np.abs(y[i - 480 : i + 480]).max() < 0.003, f"{k}: the cut at {cut} is not in a silence"
                assert k == "2" and cut == 97.8 or (k, cut) in INSIDE and more > 0 or np.abs(y[j - 480 : j + 480]).max() < 0.003, f"{k}: the end of the cut at {cut} is not in a silence"
                head = y[:i].copy()
                fade = INSIDE.get((k, cut), 960)
                if cut:                                                          # a cut at 0 takes the beginning away: nothing to fade
                    head[-fade:] *= np.linspace(1, 0, fade)
                tail = y[j:].copy()
                if more > 0:
                    tail[:576] *= np.linspace(0, 1, 576)
                y = np.concatenate([head, np.zeros(max(n, 0)), tail])
            if k in SILENT:
                y = np.zeros(round(SILENT[k] * R))
            wavfile.write(f"{d}/y.wav", R, (y * 32767).astype(np.int16))
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", f"{d}/y.wav", str(OUT / f"{k}.m4a")], check=True)
            if k in SILENT:
                print(f"{k:8} silent, {SILENT[k]:.0f} s")
                continue
            after, pitch, _ = measure(str(OUT / f"{k}.m4a"))
            print(f"{k:8} {show(tone[k] - usual)}   ->{show(after - usual)}   {pitch:.0f} Hz, {len(y) / R:.1f} s")
