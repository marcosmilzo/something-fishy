"""Is this new recording good? The whole usual check in one command: words against the script, noise, levels, likeness to the best take so far, a cleaned copy and a file to listen to.

    uv run python scripts/analysis/documentary_take.py 40 0a data/film/voice_0a/try37.m4a

40 = New Recording 40; 0a = its chapter in docs/post/documentary_script.md (a part of a chapter: "2:Allie"; several parts said in one go: "2:The papers+Allie"); then the cleaned takes to compare with, the best one first.
What was found by hand before is found here: the quietest 0.7 s between two sentences (the room's noise is learned from it), and where the speech starts and ends; a click before
the first word or after the last is left out. Wrong? Give them: quiet=13.5-14.2 and keep=0.3-37.3 (seconds of the recording).
The steps are those of documentary_chapter_voice, _voice_noise, _voice_match, _voice_join and documentary_words; what can run at the same time does.
Saves data/film/voice_0a/CHAPTER_NUMBER_TIME.m4a (the recorder uses numbers again, so the time is in the name), a copy of the recording in data/film/takes,
and data/film/compare/CHAPTER, BEST then NUMBER.m4a. Run one at a time: the cleaning uses one folder. Differences in words are places to listen to: the recognition makes mistakes too.
"""
import difflib
import re
import shutil
import subprocess
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import wavfile

warnings.simplefilter("ignore")
A, V = "scripts/analysis/documentary_", Path("data/film/voice_0a")
t0 = time.time()
given = {k: v for k, v in (a.split("=") for a in sys.argv[1:] if re.match(r"(quiet|keep)=", a))}
number, chapter, *others = [a for a in sys.argv[1:] if not re.match(r"(quiet|keep)=", a)]
source = Path(f"documentary/voice/New Recording {number}.m4a")
stamp = time.strftime("%d%b-%H%M", time.localtime(source.stat().st_mtime))
label = chapter.replace(":", " ").split("+")[0] + (" to " + chapter.split("+")[-1] if "+" in chapter else "")
name = f"{label}_{number}_{stamp}"
raw, clean = V / f"{name}_raw.wav", V / f"{name}.m4a"

NUMBERS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}


def run(*c):
    p = subprocess.run([str(x) for x in c], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"{c[:3]} failed:\n{p.stdout}{p.stderr}")
    return p.stdout


def words(f):
    return [(float(a), float(b), w) for a, b, w in re.findall(r"^ *([\d.]+) +([\d.]+) +(\S+)", run("data/film/words", f), re.M)]


def script(chapter):
    """The words to read aloud (lines with a bar) of a chapter, or of one bold part of it."""
    head, _, part = chapter.partition(":")
    text = Path("docs/post/documentary_script.md").read_text()
    text = re.search(rf"^## {re.escape(head)}\. .*?(?=^## |\Z)", text, re.M | re.S).group()
    if part:
        text = "\n".join(re.search(rf"^\*\*{re.escape(p)}\*\*.*?(?=^\*\*|\Z)", text, re.M | re.S).group() for p in part.split("+"))
    return re.sub(r"\*?\((?:click|pause)\)\*?", "", " ".join(line[1:] for line in text.split("\n") if line.startswith(">")))


def plain(text):
    found = re.findall(r"[a-z0-9.']*[a-z0-9]", text.lower().replace("’", "'").replace("favourite", "favorite").replace(" percent", "%"))
    return [NUMBERS.get(w, w) for w in found]                               # the recognition writes some numbers as digits


run("afconvert", "-f", "WAVE", "-d", "LEI16@48000", "-c", "1", source, raw)
Path("data/film/takes").mkdir(exist_ok=True)
shutil.copy2(source, f"data/film/takes/{name}.m4a")
heard = words(raw)

r, x = wavfile.read(raw)
n = r // 20                                                                 # 50 ms pieces
e = 10 * np.log10((x[: len(x) // n * n].reshape(-1, n) / 32768.0) ** 2 @ np.ones(n) / n + 1e-14)
loud = np.flatnonzero(e > np.quantile(e, 0.95) - 25)
runs = [(g[0] / 20, (g[-1] + 1) / 20) for g in np.split(loud, np.flatnonzero(np.diff(loud) > 6) + 1)]
first = next(a for a, b in runs if b > heard[0][0])
last = [b for a, b in runs if a < heard[-1][1]][-1]
keep = given.get("keep") or f"{max(0, first - 0.25):.2f}-{min(len(x) / r, last + 0.35):.2f}"
inside = [i for i in range(int(first * 20), int(last * 20) - 14) if e[i : i + 14].min() > -95]      # digital silence teaches nothing
at = min(inside, key=lambda i: e[i : i + 14].max()) / 20
quiet = given.get("quiet") or f"{at:.2f}-{at + 0.7:.2f}"

made = run(sys.executable, A + "chapter_voice.py", source, quiet, clean, keep)
listen = f"data/film/compare/{label}, {Path(others[0]).stem} then {number}.m4a" if others else None
with ThreadPoolExecutor() as pool:
    said = pool.submit(words, clean)
    noise = pool.submit(run, sys.executable, A + "voice_noise.py", raw, *others, clean)
    match = pool.submit(run, sys.executable, A + "voice_match.py", *others, clean)
    joined = pool.submit(run, sys.executable, A + "voice_join.py", listen, others[0], 1.5, clean) if others else None

print(f"quiet={quiet} keep={keep} of {len(x) / r:.1f} s (loudest moment of the quiet piece {max(e[int(float(quiet.split('-')[0]) * 20):][:14]):.0f} dB)")
print("\n".join(made.strip().split("\n")[-2:]))
print("\nNoise\n" + noise.result() + "\nLikeness\n" + match.result())
want = plain(script(chapter))
for title, got in (("as recorded", heard), ("cleaned", said.result())):
    tokens = [(a, t) for a, _, w in got for t in plain(w)]
    have = [t for _, t in tokens]
    print(f"Words, {title}: {len(have)} heard, {len(want)} in the script")
    for op, i, j, k, m in difflib.SequenceMatcher(None, want, have, autojunk=False).get_opcodes():
        if op != "equal":
            print(f"  {tokens[min(k, len(tokens) - 1)][0]:6.2f} s  script: {' '.join(want[max(0, i - 2) : i])} [{' '.join(want[i:j])}] {' '.join(want[j : j + 2])}   heard: [{' '.join(have[k:m])}]")
if joined:
    print("\nTo listen to\n" + joined.result(), end="")
print(f"\n{time.time() - t0:.0f} s")
