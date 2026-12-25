"""Are the ratings in the detector test sets believable, and which of Niemann's games lack one?

    uv run python scripts/analysis/detector_sets_check.py
"""

import polars as pl

D = "data/analysis/detectors"
for name in ("online", "masters", "niemann"):
    g = pl.read_parquet(f"{D}/{name}.parquet").group_by("game").agg(pl.col("elo", "opp_elo", "event", "date", "player").first(), moves=pl.len())
    print(f"\n{name}: {len(g)} games, rating missing in {g['elo'].null_count()}, range {g['elo'].min()}-{g['elo'].max()}")
    print(g.filter(pl.col("elo") > 2850).sort("elo").select("player", "elo", "opp_elo", "event", "date").head(12))
    if name == "niemann":
        print(g.group_by("event").agg(pl.col("elo").null_count().alias("no_rating"), pl.len(), pl.col("elo").median(), pl.col("date").min()).filter(pl.col("no_rating") > 0).sort("date"))
print(pl.read_csv("data/analysis/niemann/events.csv").head(2))
