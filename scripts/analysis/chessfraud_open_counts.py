"""What do the OPEN ChessFraud players' games look like for the final test: helped and honest games per player, time controls, ratings?

    uv run python scripts/analysis/chessfraud_open_counts.py

Locked players are filtered out before anything is counted.
"""

import json
from pathlib import Path

import polars as pl

keep = json.loads(Path("configs/chessfraud_split.json").read_text())["open"]
d = pl.read_parquet("data/external/chessfraud/full.parquet")
print(d.columns)
d = d.filter(pl.col("player_id").is_in(keep))
cheat = "is_cheating_player_game"  # true for every move of a game in which the player had help
g = d.group_by("player_id", "game_id").agg(pl.col(cheat).sum().alias("helped"), pl.len().alias("rows"))
g = g.with_columns(any=pl.col("helped") > 0)
p = g.group_by("player_id").agg(pl.len().alias("games"), pl.col("any").sum().alias("helped_games"), (~pl.col("any")).sum().alias("honest_games"))
print(cheat, "| games:", len(g), "helped:", int(g["any"].sum()))
print(f"players: {len(p)}; with 10+ honest games {(p['honest_games'] >= 10).sum()}, with 10+ helped games {(p['helped_games'] >= 10).sum()}, with 10+ games {(p['games'] >= 10).sum()}")
for c in d.columns:
    if "time" in c.lower() or "control" in c.lower() or "speed" in c.lower() or "date" in c.lower():
        print(c, d[c].drop_nulls().unique().head(6).to_list())
