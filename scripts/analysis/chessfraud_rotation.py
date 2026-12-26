"""Divide ChessFraud's 32 open players into four fixed groups: patterns are found on three and checked on the fourth, in turn. Run once.

    uv run python scripts/analysis/chessfraud_rotation.py

Like chessfraud_split.py: one player for each group from every four neighbours in rating, at random, without looking at help.
Writes configs/chessfraud_rotation.json; refuses to overwrite it. The 17 locked players are not in it.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl

OUT, GROUPS, SEED = Path("configs/chessfraud_rotation.json"), 4, 20261227
if OUT.exists():
    raise SystemExit(f"{OUT} exists: the groups are fixed")
split = json.loads(Path("configs/chessfraud_split.json").read_text())
df = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"]))
players = df.group_by("player_id").agg(pl.col("player_elo").mean(), pl.col("game_id").n_unique().alias("games")).sort("player_elo", "player_id")
rng, groups = np.random.default_rng(SEED), [[] for _ in range(GROUPS)]
for start in range(0, len(players), GROUPS):
    for g, p in zip(rng.permutation(GROUPS), players["player_id"][start : start + GROUPS], strict=False):
        groups[g].append(int(p))
placed = [p for g in groups for p in g]
assert sorted(placed) == sorted(split["open"]) and not set(placed) & set(split["locked"])
OUT.write_text(json.dumps({"seed": SEED, "groups": [sorted(g) for g in groups]}, indent=1))
for i, g in enumerate(groups):
    s = players.filter(pl.col("player_id").is_in(g))
    print(f"group {i + 1}: {len(s)} players, {s['games'].sum()} player-games, rating {s['player_elo'].min():.0f} to {s['player_elo'].max():.0f}, average {s['player_elo'].mean():.0f}")
