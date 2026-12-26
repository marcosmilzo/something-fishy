"""Is the clock usable for a thinking-time test? ChessFraud (open players) next to honest Lichess blitz.

    uv run python scripts/analysis/clock_data_look.py

Checks the resolution, impossible values, the share of instant moves, and which human-model fields exist to say how hard a move was.
"""

import polars as pl

m = pl.read_parquet("data/tables/chessfraud_moves.parquet")
b = pl.read_parquet("data/analysis/detectors/blitz.parquet")
h = pl.read_parquet("data/analysis/detectors/human/blitz_maia3.parquet")
print("blitz columns", b.columns, len(b), "\nmaia3 columns", h.columns, len(h), h.head(1).to_dicts())
print("ChessFraud maia3 example:", m.drop_nulls("maia3")["maia3"][0][:200])
print("time controls:", b["event"].value_counts(sort=True).head(8).rows())
b = b.with_columns(base=pl.col("event").str.split("+").list.get(0).cast(pl.Float64), inc=pl.col("event").str.split("+").list.get(1).cast(pl.Float64))
b = b.with_columns(think=pl.col("clock_before") - pl.col("clock_after") + pl.col("inc"))
for name, d in (("ChessFraud, ply 16+", m.filter(pl.col("ply") >= 16)), ("Lichess, ply 16+", b), ("Lichess 300+0", b.filter(pl.col("event") == "300+0"))):
    t = d["think"]
    print(f"{name}: {len(d)} moves, missing {t.null_count()}, negative {(t < 0).sum()}, above 60 s {(t > 60).sum()}, whole seconds {(t.drop_nulls() % 1 == 0).mean():.0%}, "
          f"under 0.5 s {(t < 0.5).mean():.1%}, median {t.median():.1f}, quarter points {t.quantile(0.25):.1f}-{t.quantile(0.75):.1f}; clock below 30 s {(d['clock_before'] < 30).mean():.0%}")
g = m.group_by("game", "player").agg(pl.col("helped_game").first(), pl.col("helped").mean(), n=(pl.col("ply") >= 16).sum())
print("ChessFraud player-games:", len(g), "honest", (~g["helped_game"]).sum(), "honest-labelled with help", ((~g["helped_game"]) & (g["helped"] > 0)).sum(), "with 10+ moves", (g["n"] >= 10).sum())
print("skipped reasons:", m["skipped"].value_counts(sort=True).rows())
