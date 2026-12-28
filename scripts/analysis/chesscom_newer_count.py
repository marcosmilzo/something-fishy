"""Newer games of the trusted ordinary Chess.com players: are they sound, and what are the players rated now?

    uv run python scripts/analysis/chesscom_newer_count.py | tee data/analysis/chesscom_ordinary/newer_count.txt

Checks every game again (rated blitz with 40 clock times, the player takes part, no game twice within a player, date in the months asked for).
The rating of a player is the median in these games of 2026; the group they were picked from used ratings of 2020 to 2023. Prints counts, no names.
"""

import gzip
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

SRC, MONTHS = Path("data/raw/chesscom_ordinary"), {2, 4, 6, 8, 10}


def main() -> None:
    ratings, sizes, bad, controls, opponents = [], [], Counter(), Counter(), 0
    urls = Counter()
    for f in sorted(SRC.glob("*.json.gz")):
        name, games = f.name.removesuffix(".json.gz"), json.loads(gzip.decompress(f.read_bytes()))
        own = []
        for g in games:
            sides = {g[s]["username"].lower(): g[s]["rating"] for s in ("white", "black")}
            when = datetime.fromtimestamp(g["end_time"], UTC)
            bad["player not in game"] += name not in sides
            bad["too few clocks"] += g["pgn"].count("%clk") < 40
            bad["other date"] += when.year != 2026 or (when.month not in MONTHS and when.day > 1)
            own.append(sides.get(name, 0))
            controls[g["time_control"]] += 1
            urls[g["url"]] += 1
        bad["same game twice for one player"] += len(games) - len({g["url"] for g in games})
        ratings.append(median(own))
        sizes.append(len(games))
    opponents = sum(n > 1 for n in urls.values())
    print(f"players {len(ratings)}, games {sum(sizes)}, per player {min(sizes)} to {max(sizes)}; games shared by two of the players: {opponents}")
    print(f"faults: {dict(bad)}\ntime controls: {controls.most_common(6)}")
    print("\n| Rating now | Players |\n|---|---:|")
    for lo, hi in ((0, 400), (400, 800), (800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 4000)):
        print(f"| {lo}-{hi - 1} | {sum(lo <= r < hi for r in ratings)} |")
    print(f"median {median(ratings):.0f}, lowest {min(ratings):.0f}, highest {max(ratings):.0f}")


if __name__ == "__main__":
    main()
