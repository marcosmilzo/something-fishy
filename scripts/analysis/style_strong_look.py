"""Which strong players have enough dated games on this Mac for a longer look at playing style? Counts only.

    uv run python scripts/analysis/style_strong_look.py

Over-the-board games already unpacked from Lumbra's Gigabase (data/raw/manual/peers_OTB_*, gigabase_OTB_*: Niemann, the 12 players of the report and
everybody they met, 2015 to 2022). A game that is in two files counts once. Players are told apart by their FIDE number.
"""

import re
from collections import defaultdict
from pathlib import Path

import numpy as np

TAG = re.compile(r'^\[(\w+) "([^"]*)"', re.MULTILINE)


def games():
    seen = set()
    for f in sorted(Path("data/raw/manual").glob("*_OTB_20*.pgn")):
        for g in re.split(r"\n(?=\[Event )", f.read_text(errors="replace")):
            t = dict(TAG.findall(g))
            text = " ".join(g.split("]\n")[-1].split())
            key = (t.get("WhiteFideId"), t.get("BlackFideId"), text)
            if key in seen or t.get("White") is None or "FEN" in t or "??" in t.get("Date", "??") or int(t.get("PlyCount", 0)) < 50:
                continue
            seen.add(key)
            yield t, text


if __name__ == "__main__":
    have, name, speed = defaultdict(list), {}, defaultdict(int)
    for t, _ in games():
        kind = "fast" if re.search("blitz|rapid|bullet|armageddon|speed", t["Event"], re.IGNORECASE) else "other"
        speed[kind] += 1
        for c in ("White", "Black"):
            if t.get(f"{c}FideId"):
                have[t[f"{c}FideId"]].append((t["Date"], int(t.get(f"{c}Elo") or 0), kind))
                name[t[f"{c}FideId"]] = t[c]
    print(dict(speed))
    for least in (40, 60, 80, 100, 150, 200):
        print(f"players with at least {least} games: {sum(len(v) >= least for v in have.values())}")
    print("\n| Player | Games | of them fast | From | To | Rating first half | Last half |")
    for k, v in sorted(have.items(), key=lambda q: -len(q[1]))[:45]:
        v.sort()
        h = len(v) // 2
        e = [np.mean([x[1] for x in part if x[1]] or [0]) for part in (v[:h], v[h:])]
        print(f"| {name[k]} | {len(v)} | {sum(x[2] == 'fast' for x in v)} | {v[0][0][:7]} | {v[-1][0][:7]} | {e[0]:.0f} | {e[1]:.0f} |")
