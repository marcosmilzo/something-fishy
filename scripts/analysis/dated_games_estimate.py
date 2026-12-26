"""How big is a set of dated Lichess games per player, and how long would it take to analyse? Sizes and speeds measured here; nothing downloaded.

    uv run python scripts/analysis/dated_games_estimate.py
"""

from pathlib import Path

import polars as pl

for f in ("sample_2025-11_10000_blitz", "sample_2025-11_20000_rapid"):
    p = Path(f"data/raw/{f}.pgn")
    n = p.read_text().count("[Event ")
    print(f"{f}: {n} games, {p.stat().st_size / n / 1000:.2f} KB per game")
g = pl.read_parquet("data/tables/online_moves.parquet").group_by("game", "player").agg(pl.len().alias("moves"), pl.col("maia3").is_not_null().sum().alias("analysed"))
print("rapid, moves of one player in a game:", round(g["moves"].mean(), 1), "of which analysed", round(g["analysed"].mean(), 1))
g = pl.read_parquet("data/tables/chessfraud_moves.parquet").group_by("game", "player").agg(pl.len().alias("moves"), pl.col("maia3").is_not_null().sum().alias("analysed"))
print("5+0 (ChessFraud), moves of one player in a game:", round(g["moves"].mean(), 1), "of which analysed", round(g["analysed"].mean(), 1))
a = pl.read_parquet("data/external/lichess/accounts.parquet")
t = pl.read_parquet("data/tables/trusted_players.parquet")
print("accounts:", len(a), dict(a.schema), "\ntrusted:", len(t), dict(t.schema))
for c in [c for c in a.columns if "blitz" in c or "rapid" in c]:
    if a[c].dtype.is_numeric():
        print(c, {k: int((a[c].fill_null(0) >= k).sum()) for k in (200, 500, 1000, 2000)})
