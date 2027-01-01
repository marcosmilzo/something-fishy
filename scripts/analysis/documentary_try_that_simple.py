"""How does "That is the method. That is simple." (chapter 2) sound without the second "is"?

    uv run python scripts/analysis/documentary_try_that_simple.py       # documentary/voice/try_that_simple*.m4a

The cut begins at the t of "That" and ends late in the s, so that only the s of "simple" is left: with more of it the word recogniser still heard "That's simple". Seconds of the finished voice of chapter 2.
Three clips: as it is, without "is", and without "is" but with a short pause before "simple". The film is not changed.
"""
import subprocess
import tempfile
import warnings

import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")
R, FROM, CUT, BACK, TO, PAUSE = 48000, 94.5, 96.70, 96.95, 97.65, 0.10

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{R}", "-c", "1", "docs/post/documentary_voice/2.m4a", d + "/x.wav"], check=True)
        x = wavfile.read(d + "/x.wav")[1] / 32768 * 1.4
        part = lambda a, b: x[round(a * R) : round(b * R)].copy()
        head, tail = part(FROM, CUT), part(BACK, TO)
        head[-384:] *= np.linspace(1, 0, 384)                  # 8 ms out, 12 ms in
        tail[:576] *= np.linspace(0, 1, 576)
        silence = lambda s: np.zeros(round(s * R))
        made = {"1_as_it_is": part(FROM, TO), "2_without_is": np.r_[head, tail], "3_without_is_short_pause": np.r_[head, silence(PAUSE), tail]}
        longer = {f"{n}_pause_{p:.1f}": np.r_[head, silence(p), tail] for n, p in ((4, 0.2), (5, 0.3))}      # the owner: the third one, with slightly more pause
        made["all_three"] = np.concatenate([np.r_[v, silence(1)] for v in made.values()])
        made |= longer | {"longer_pauses": np.concatenate([np.r_[v, silence(1)] for v in longer.values()])}
        for name, v in made.items():
            wavfile.write(d + "/y.wav", R, (np.clip(v, -1, 1) * 32767).astype(np.int16))
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", d + "/y.wav", f"documentary/voice/try_that_simple_{name}.m4a"], check=True)
            print(f"{name}: {len(v) / R:.2f} s")
