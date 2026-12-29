"""Does the one command give the same scores as the earlier tests, and how many honest players score higher than these? No new computing.

    uv run python scripts/analysis/frozen_detector_check.py | tee data/analysis/judge/check.txt

Runs judge() of scripts/judge_player.py on the saved positions of three earlier tests (10 games per player) and compares each player's score with the saved one.
Lichess and titled Chess.com scores should be equal. Ordinary Chess.com players differ a little by design: the tests used the correction layer of the other
half of the players, the command averages both layers. Then: how many players no honest player, at most 3 (about 1%) or at most 28 (10%) scored higher than.
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
import titled_tuesday_score as score

sys.path.insert(0, str(Path(__file__).parent.parent))
from judge_player import judge

SETS = (("marked Lichess accounts", "data/analysis/marked_score", "lichess", None),
        ("honest titled players, Chess.com", "data/analysis/titled_tuesday_score", "titled", None),
        ("honest ordinary Chess.com players, 400 to 1199", "data/analysis/chesscom_ordinary_score", "ordinary", (0, 1)))

for title, folder, path, groups in SETS:
    folder = Path(folder)
    d = score.load_all(folder)
    if groups:
        level = {g["player"]: g["group"] for g in json.loads((folder / "games.json").read_text())}
        d = d.filter(pl.col("player").is_in([p for p, x in level.items() if x in groups]))
    saved = {m: pl.read_parquet(folder / f"players_{m}.parquet") for m in ("allie", "maia3")}
    answers, gap, players = [], {"allie": [], "maia3": []}, d["player"].unique(maintain_order=True).to_list()
    for p in players:
        r = judge(d.filter(pl.col("player") == p), path)
        answers.append(r["main higher"])
        for m in gap:
            row = saved[m].filter(pl.col("player") == p)
            if len(row):
                gap[m].append(abs(r["models"][m]["main"] - row["with order"][0]))
    n = len(players)
    print(f"{title}: {n} players. Largest / median difference from the saved score: " + "; ".join(f"{m} {max(x):.3f} / {np.median(x):.3f} ({len(x)} compared)" for m, x in gap.items() if x))
    a = np.array(answers)
    print("  honest players higher: " + ", ".join(f"{name}: {(a <= k).sum()} = {100 * (a <= k).mean():.1f}%" for name, k in (("none", 0), ("at most 3", 3), ("at most 28", 28))))
