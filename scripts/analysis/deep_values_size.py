"""How many positions would deep_values_pass.py search in each set, and how long would that take?

    uv run python scripts/analysis/deep_values_size.py        # time from the Niemann run: 22,214 positions, see its log
"""

import polars as pl

for name in ("online", "masters", "niemann"):
    d = pl.read_parquet(f"data/analysis/detectors/{name}.parquet")
    n = d.select("fen", "played").unique().height
    print(f"{name}: {d['game'].n_unique()} games, {d.height} decisions, {n} different positions, about {n * 0.21 / 3600:.1f} hours at 0.21 s each")
    print("   columns:", d.columns)
