"""Does the deep search still give the same answers after a change to its script? Compares a small trial with the finished search.

    uv run python scripts/analysis/deep_values_same.py

First make the trial: deep_values_pass.py niemann --nodes 300000 --workers 2 --limit 60 --save-every 25
Every position in the trial must have the same moves and values as in niemann_values_300000.parquet.
"""

from pathlib import Path

import polars as pl

D = Path("data/analysis/detectors")
trial, full = (pl.read_parquet(D / f"niemann_values_300000{x}.parquet") for x in ("_trial", ""))
both = trial.join(full, on=["fen", "played"], suffix="_full")
other = both.filter((pl.col("moves") != pl.col("moves_full")) | (pl.col("values") != pl.col("values_full")) | (pl.col("played_cp") != pl.col("played_cp_full")))
print(f"{len(trial)} trial positions, {trial.unique(['fen', 'played']).height} different, {len(both)} also in the finished search, {len(other)} with another answer")
