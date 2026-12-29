"""With the count that replaced the line, where do the honest RAPID players fall among the 279 honest blitz players the command counts against?

    uv run python scripts/analysis/rapid_count.py | tee data/analysis/rapid_score/count.txt

Added after rapid_score.py, when the owner replaced the line with a count (2026-12-29). No pass mark; it informs whether the command may take rapid games.
Scores are those rapid_score.py saved (rapid corrections); a player's score is the mean of the two models, counted against the honest list for his number of games.
"""

import polars as pl

from fishy.models import verdict as v

a, b = (pl.read_parquet(f"data/analysis/rapid_score/players_{m}.parquet") for m in v.MODELS)
assert a["player"].to_list() == b["player"].to_list()
games = pl.read_json("data/analysis/rapid_score/games.json", infer_schema_length=None)
n = dict(games.group_by("player").len().rows())
higher = [v.scored_higher((x + y) / 2, "main", n[p])[0] for p, x, y in zip(a["player"], a["with order"], b["with order"], strict=True)]
total = len(higher)
print(f"{total} honest rapid players, counted against {len(v.honest('main', 10))} honest blitz players")
for name, k in (("none scored higher", 0), ("at most 3", 3), ("at most 28", 28)):
    got = sum(h <= k for h in higher)
    print(f"{name}: {got} = {100 * got / total:.1f}%")
