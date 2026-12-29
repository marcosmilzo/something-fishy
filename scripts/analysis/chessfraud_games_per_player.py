"""How many games does each OPEN ChessFraud player have? Decides whether the 10-game rule can be met in the final test.

    uv run python scripts/analysis/chessfraud_games_per_player.py

Only the open players of configs/chessfraud_split.json are read; the locked ones are filtered out before anything is counted.
"""

import json
from pathlib import Path

import polars as pl

part = json.loads(Path("configs/chessfraud_split.json").read_text())["open"]
d = pl.read_parquet("data/external/chessfraud/full.parquet", columns=["player_id", "game_id", "player_elo"]).filter(pl.col("player_id").is_in(part))
g = d.group_by("player_id").agg(pl.col("game_id").n_unique().alias("games"), pl.col("player_elo").mean())
print(f"{len(g)} open players; games per player: fewest {g['games'].min()}, median {g['games'].median():.0f}, most {g['games'].max()}; with 10 or more: {(g['games'] >= 10).sum()}; rating {g['player_elo'].min():.0f} to {g['player_elo'].max():.0f}")
