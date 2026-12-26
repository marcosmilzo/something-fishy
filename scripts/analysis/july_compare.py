"""Our questions on the authors' July 2026 test: where is Allie better than Maia-3, and where does knowing the clock matter?

    uv run python scripts/analysis/july_compare.py | tee data/analysis/july/compare.txt

Uses the answers the authors published (no computing here) and, when there, ours for Maia-3 "ponder" (ponder_predict.py). Log loss: lower is better.
Differences are against Maia-3 23M, our main model, on the same positions; ranges: 95%, whole games drawn again 1,000 times.
The four rating bands have 20,000 positions each, so "all" is not the Lichess average: strong players weigh more.
"""

from pathlib import Path

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
d = pl.read_parquet("data/analysis/july/positions.parquet").with_row_index("row")
NAMES = {"maia3_23m": "Maia-3 23M", "maia3_79m": "Maia-3 79M", "allie_2_2": "Allie 2.2"}


def table(x, title, models):
    print(f"\n{title}: {len(x)} positions\n\n| Model | Exact move | Log loss | Difference from Maia-3 23M (95%) |\n|---|---:|---:|---|")
    _, g = np.unique(x["game"].to_numpy(), return_inverse=True)
    size, weights = np.bincount(g), rng.multinomial(g.max() + 1, np.ones(g.max() + 1) / (g.max() + 1), 1000)
    for m in models:
        gap = (x[f"{m}_loss"] - x["maia3_23m_loss"]).to_numpy()
        lo, hi = np.percentile(weights @ np.bincount(g, gap) / (weights @ size), [2.5, 97.5])
        print(f"| {NAMES.get(m, m)} | {x[f'{m}_top'].mean():.1%} | {x[f'{m}_loss'].mean():.3f} | {gap.mean():+.3f} ({lo:+.3f} to {hi:+.3f}) |")


table(d, "All", NAMES)
for lo, hi in ((0, 1400), (1400, 2000), (2000, 2400), (2400, 4000)):
    table(d.filter(pl.col("elo").is_between(lo, hi, closed="left")), f"Rating {lo} to {hi}", NAMES)
c = d.filter(pl.col("clock") >= 0, pl.col("ply") >= 16)
for lo, hi in ((0, 10), (10, 30), (30, 60), (60, 10000)):
    table(c.filter(pl.col("clock").is_between(lo, hi, closed="left")), f"From half-move 17, {lo} to {hi} seconds left", NAMES)
P = Path("data/analysis/july/ponder.parquet")
if P.exists():
    x = d.join(pl.read_parquet(P).drop("played"), on="row", how="inner")
    NAMES["ponder"] = "Maia-3 ponder 23M"
    table(x, "With Maia-3 ponder, same positions", NAMES)
    table(x.filter(pl.col("clock") < 30, pl.col("ply") >= 16), "With Maia-3 ponder, under 30 seconds left", NAMES)
    table(x.filter(pl.col("clock") >= 30), "With Maia-3 ponder, 30 seconds or more left", NAMES)
