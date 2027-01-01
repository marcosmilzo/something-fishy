"""Which voice recordings on this Mac are not used in the film? Lists them with sizes; deletes nothing.

uv run python scripts/analysis/documentary_unused_voice.py           # the summary
uv run python scripts/analysis/documentary_unused_voice.py --list    # every file, one per line
Used: the files of CHOSEN (documentary_voice_even.py), every recording named by number in them, New Recording 21 (the first opening),
the three pieces on camera and the files the pages in docs/post play. data/film/compare is gone since the clean-up of 1 January 2027.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, "scripts/analysis")
from documentary_voice_even import CHOSEN

AUDIO = {".m4a", ".wav"}
PIECES = {"New Recording 20 copy", "New Recording 21 copy", "New Recording 22 copy"}      # the three pieces on camera
EXTRA = {"21"}                                            # the opening's sound, take 4
# every number in a chosen file's name, without the chapter in front and the clock time at the end
numbers = {n for f in CHOSEN.values() for n in re.findall(r"\d+", re.sub(r"_\d\d[A-Z][a-z]{2}-\d{4}.*", "", f).split("_", 1)[1])} | EXTRA

def used(p):
    if p.parent.name == "voice":
        if p.stem in PIECES or p.stem.endswith("_ready"):                       # the last ones are played by the pages in docs/post
            return True
        m = re.fullmatch(r"New Recording (\d+)", p.stem)
        return bool(m and m[1] in numbers)
    return p.parent.name == "voice_0a" and p.stem in CHOSEN.values()

total = {}
for folder in ("documentary/voice", "data/film/voice_0a", "data/film/compare"):
    if not Path(folder).exists():
        continue
    files = sorted(p for p in Path(folder).iterdir() if p.suffix in AUDIO and not p.is_symlink())
    for keep in (True, False):
        some = [p for p in files if used(p) is keep]
        print(f"{folder:22} {'used    ' if keep else 'NOT used'} {len(some):4} files {sum(p.stat().st_size for p in some) / 1e6:7.1f} MB")
        if folder == "documentary/voice":
            print("     ", ", ".join(p.stem.replace("New Recording ", "") for p in sorted(some, key=lambda p: int((re.findall(r"\d+", p.stem) or [0])[-1]))))
        if "--list" in sys.argv and not keep:
            print(*some, sep="\n")
print("used numbers:", ", ".join(sorted(numbers, key=int)))
