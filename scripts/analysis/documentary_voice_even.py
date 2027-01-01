"""The chosen voice of every chapter, with the tone evened out a little, so that the chapters sound like one session. The pitch is never touched.

    uv run python scripts/analysis/documentary_voice_even.py          # writes docs/post/documentary_voice/*.m4a (only on this Mac)

Question: how far is each chapter's tone from the usual one, before and after? Target: the middle value of all chapters in each pitch range. Each chapter moves
at most 3 dB, and only 80% of the way. Afterwards every chapter is equally loud (speech at -20 dB, as documentary_voice.py does it).
Chapter 4 gets a longer silence before "Here is the truth", so that the rest of the game can run on the screen.
Chapter 2 loses "on purpose" after "worse at chess": it stands between two silences. Chapter 5 loses the bank robber, chapter 11 the word "None", and chapter 12
waits 5 seconds after the recipe, so that the formula can be read.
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
GAP = {"4": (53.0, 4.0), "2": (33.5, -1.1), "5": (23.7, -3.0), "11": (37.2, -1.6), "12": (58.4, 5.0)}                                # chapter: second of the recording, seconds of silence put in there; less than 0: taken out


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
            if k in GAP:
                i, n = round(GAP[k][0] * R), round(GAP[k][1] * R)
                assert np.abs(y[i - 480 : i + 480]).max() < 0.003, "the cut is not in a silence"
                assert np.abs(y[i - min(n, 0) - 480 : i - min(n, 0) + 480]).max() < 0.003, "the end of the cut is not in a silence"
                y = np.concatenate([y[:i], np.zeros(max(n, 0)), y[i - min(n, 0) :]])
            wavfile.write(f"{d}/y.wav", R, (y * 32767).astype(np.int16))
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", f"{d}/y.wav", str(OUT / f"{k}.m4a")], check=True)
            after, pitch, _ = measure(str(OUT / f"{k}.m4a"))
            print(f"{k:8} {show(tone[k] - usual)}   ->{show(after - usual)}   {pitch:.0f} Hz, {len(y) / R:.1f} s")
