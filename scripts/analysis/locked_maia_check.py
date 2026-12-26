"""Do Maia-3 and Maia-2 give the same answers locked in (no internet, no personal files) as before?

    uv run python scripts/analysis/locked_maia_check.py sample
    sh scripts/locked_run.sh data/analysis/locked .venv/bin/python scripts/analysis/maia3_predict.py data/analysis/locked/sample.parquet data/analysis/locked/maia3.parquet
    sh scripts/locked_run.sh data/analysis/locked maia2 scripts/analysis/maia2_predict.py data/analysis/locked/sample.parquet data/analysis/locked/maia2.parquet rapid
    uv run python scripts/analysis/locked_maia_check.py compare
"""

import json
import sys
from pathlib import Path

import polars as pl

OLD, NEW = Path("data/analysis/human_models"), Path("data/analysis/locked")
rows = pl.read_parquet(OLD / "positions.parquet").with_row_index("row").sample(500, seed=1).sort("row")
if sys.argv[1] == "sample":
    NEW.mkdir(parents=True, exist_ok=True)
    rows.drop("row").write_parquet(NEW / "sample.parquet")
    print(len(rows), "positions")
else:
    for name in ("maia3", "maia2"):
        old = pl.read_parquet(OLD / f"{name}.parquet")[rows["row"].to_list()]
        new = pl.read_parquet(NEW / f"{name}.parquet")
        gap = max(abs(v - json.loads(b)[k]) for a, b in zip(old[name], new[name], strict=True) for k, v in json.loads(a).items())
        print(f"{name}: {len(new)} positions, largest difference between locked in and before {gap:.4f}")
        assert gap < 0.005
