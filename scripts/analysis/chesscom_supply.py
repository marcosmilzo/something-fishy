"""How many Titled Tuesday players and games are still unused, for fitting and testing a Chess.com correction on others?

    uv run python scripts/analysis/chesscom_supply.py

Counts only: per rating group (highest rating in the 69 events) the players with an open account, how many were in titled_tuesday_check.py, and how many games
they have that the check did not use. No moves are judged.
"""

import gzip
import json
from collections import defaultdict

import numpy as np
from titled_tuesday_check import ACCOUNTS, GROUPS, OUT, SRC

accounts, used = json.loads(ACCOUNTS.read_text()), json.loads((OUT / "games.json").read_text())
part, taken = {g["player"]: g["part"] for g in used}, {g["game"] for g in used}
free, top = defaultdict(int), defaultdict(int)
for f in SRC.glob("*.json.gz"):
    for r in json.loads(gzip.decompress(f.read_bytes()))["rounds"]:
        for g in r.get("games", []):
            if g.get("rules") == "chess" and g.get("rated") and g["time_control"] == "300" and g.get("pgn"):
                for side in ("white", "black"):
                    name = g[side]["username"].lower()
                    top[name] = max(top[name], g[side]["rating"])
                    free[name] += g["url"].rsplit("/", 1)[1] not in taken
for lo, hi, _, _, title in GROUPS:
    names = [n for n, r in top.items() if lo <= r < hi and not accounts[n]["status"].startswith(("closed", "not found"))]
    print(f"{title}: {len(names)} players", end="")
    for p in ("tune", "test", None):
        some = [free[n] for n in names if part.get(n) == p]
        print(f"; {p or 'not in the check'} {len(some)} players" + (f", unused games median {np.median(some):.0f}, at least 10 for {sum(x >= 10 for x in some)}" if some else ""), end="")
    print()
