"""Split ChessFraud by player: 65% open for exploring, 35% locked until the final test. Run once.

    uv run python scripts/analysis/chessfraud_split.py

Players are sorted by average rating and drawn at random inside groups of similar rating, so both parts cover all levels.
Help is not looked at when drawing. Writes configs/chessfraud_split.json; refuses to overwrite it, because a new draw after
looking at the data would spoil the test.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl

OUT = Path("configs/chessfraud_split.json")
if OUT.exists():
    raise SystemExit(f"{OUT} exists: the split is fixed")
df = pl.read_parquet("data/external/chessfraud/full.parquet")
players = df.group_by("player_id").agg(pl.col("player_elo").mean(), pl.col("game_id").n_unique().alias("games")).sort("player_elo", "player_id")
rng, locked, n = np.random.default_rng(20261226), [], len(players)
want = round(0.35 * n)
for block in np.array_split(np.arange(n), want):  # one locked player from each block of neighbours in rating
    locked.append(int(players["player_id"][int(rng.choice(block))]))
OUT.write_text(json.dumps({"seed": 20261226, "locked": sorted(locked), "open": sorted(set(players["player_id"].to_list()) - set(locked))}, indent=1))
for name, part in (("open", players.filter(~pl.col("player_id").is_in(locked))), ("locked", players.filter(pl.col("player_id").is_in(locked)))):
    print(f"{name}: {len(part)} players, {part['games'].sum()} player-games, rating {part['player_elo'].min():.0f} to {part['player_elo'].max():.0f}, average {part['player_elo'].mean():.0f}")
