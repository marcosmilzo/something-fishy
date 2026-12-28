"""What do we already have for the check of the human models on rapid games? Reads our own tables only; prints counts, no names.

    uv run python scripts/analysis/rapid_look.py
"""

from pathlib import Path

import polars as pl

D = Path("data/analysis/detectors")
for f in ("online.parquet", *(p.name for p in D.glob("online_values*"))):
    d = pl.read_parquet(D / f)
    print(f, d.shape, d.columns)
d = pl.read_parquet(D / "online.parquet")
print(d.head(2).to_dicts())
t = pl.read_parquet("data/tables/trusted_players.parquet")
print(t.columns)
r = t.filter(pl.col("set") == "rapid", "trusted")
m = d.join(r.select("player", "band"), on="player")
print("trusted rapid:", len(r), "players,", len(m), "positions")
print(m.group_by("band").agg(pl.col("player").n_unique().alias("players"), pl.col("game").n_unique().alias("games"), pl.len()).sort("band"))
