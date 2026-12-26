"""Does the plan continue? First only: how many usable cases does ChessFraud have, and how many are needed? Counts only, no result is looked at.

    uv run python scripts/analysis/plan_continues_cases.py

A case: a good move (at most 2 points of winning chance lost) that few people of this level play (Allie), then the opponent answers roughly as
expected (winning chance moves by at most 5 points), then his next own decision. Open players only.
"""

import json

import polars as pl

m = pl.read_parquet("data/tables/chessfraud_moves.parquet").with_columns(pl.col("player").cast(pl.String))
a = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", "ply", "allie")
m = m.join(a, on=["game", "player", "ply"], how="inner").sort("game", "player", "ply").with_columns(chance=pl.Series([json.loads(x).get(p, 0.0) for x, p in m.join(a, on=["game", "player", "ply"], how="inner").sort("game", "player", "ply").select("allie", "played").iter_rows()]))
m = m.with_columns([pl.col(c).shift(-1).over("game", "player").alias(f"next_{c}") for c in ("ply", "helped", "gift", "lost")])
m = m.filter(pl.col("lost") <= 2, pl.col("next_ply") == pl.col("ply") + 2, pl.col("next_gift").abs() <= 5, pl.col("next_lost").is_not_null(), pl.col("n_legal") > 1)
print("| Move played by fewer than | helped, then on his own | helped, then helped | own move in an honest game | players in the first column |\n|---|---:|---:|---:|---:|")
for limit in (0.05, 0.1, 0.2, 0.3):
    d = m.filter(pl.col("chance") < limit)
    stop = d.filter(pl.col("helped"), ~pl.col("next_helped"))
    print(f"| {limit:.0%} | {len(stop)} | {d.filter('helped', 'next_helped').height} | {d.filter(~pl.col('helped_game')).height} | {stop['player'].n_unique()} |")
