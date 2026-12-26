"""Maia-3, Maia-3 "ponder" and Allie on Lichess, all run here. Written before any September result was seen.

    uv run python scripts/analysis/lichess_test_compare.py july          # are our answers the same as the published ones?
    uv run python scripts/analysis/lichess_test_compare.py september | tee data/analysis/lichess_test/compare.txt

Log loss: lower is better. Differences are against Maia-3 on the same positions; ranges: 95%, whole games drawn again 2,000 times.
"Average of the two": the chances of Maia-3 and Allie added and halved.
"""

import json
import math
import sys

import numpy as np
import polars as pl

name, rng = sys.argv[1], np.random.default_rng(0)
P = f"data/analysis/lichess_test/{name}"
d = pl.concat([pl.read_parquet(f"{P}.parquet"), pl.read_parquet(f"{P}_maia3.parquet")], how="horizontal").join(pl.read_parquet(f"{P}_allie.parquet"), on=["game", "ply"], how="left", maintain_order="left")
assert d["allie_loss"].null_count() == 0
maia, allie = ([json.loads(x) for x in d[k]] for k in ("maia3", "allie"))
both = [{m: (p[m] + q[m]) / 2 for m in p} for p, q in zip(maia, allie, strict=True)]
for k, chances in (("maia3", maia), ("allie", allie), ("both", both)):
    d = d.with_columns(pl.Series(f"{k}_loss", [-math.log(max(p[m], 1e-6)) for p, m in zip(chances, d["played"], strict=True)]), pl.Series(f"{k}_top", [max(p, key=p.get) == m for p, m in zip(chances, d["played"], strict=True)]))
if name == "july":
    for ours, theirs in (("maia3", "maia3_23m"), ("allie", "allie_2_2")):
        gap = (d[f"{ours}_loss"] - d[f"{theirs}_loss"]).abs()
        print(f"{ours}: {len(d)} positions, log loss ours {d[f'{ours}_loss'].mean():.4f}, published {d[f'{theirs}_loss'].mean():.4f}; same top move {(d[f'{ours}_top'] == d[f'{theirs}_top']).mean():.1%}; "
              f"difference per position: median {gap.median():.4f}, 99 in 100 under {gap.quantile(0.99):.4f}")
    raise SystemExit
q = pl.read_parquet(f"{P}_ponder.parquet")
assert q["played"].equals(d["played"])
d = d.with_columns(q["ponder_loss"], q["ponder_top"])
NAMES = {"maia3": "Maia-3 23M", "ponder": "Maia-3 ponder 23M", "allie": "Allie 2.2", "both": "Average of Maia-3 and Allie"}


def table(x, title):
    _, g = np.unique(x["game"].to_numpy(), return_inverse=True)
    n = g.max() + 1
    size, weights = np.bincount(g), rng.multinomial(n, np.ones(n) / n, 2000)
    print(f"\n{title}: {len(x)} positions, {n} games\n\n| Model | Exact move | Log loss | Difference from Maia-3 (95%) |\n|---|---:|---:|---|")
    for m, label in NAMES.items():
        gap = (x[f"{m}_loss"] - x["maia3_loss"]).to_numpy()
        lo, hi = np.percentile(weights @ np.bincount(g, gap) / (weights @ size), [2.5, 97.5])
        print(f"| {label} | {x[f'{m}_top'].mean():.1%} | {x[f'{m}_loss'].mean():.3f} | {gap.mean():+.3f} ({lo:+.3f} to {hi:+.3f}) |")


for speed in ("blitz", "rapid"):
    s = d.filter(pl.col("cell").str.starts_with(speed))
    table(s, f"{speed}, all bands")
    for c in s["cell"].unique().sort():
        table(s.filter(pl.col("cell") == c), c)
known = d.filter(pl.col("clock") >= 0, pl.col("ply") >= 16)
table(known.filter(pl.col("clock") < 30), "from half-move 17, under 30 seconds left")
table(known.filter(pl.col("clock") >= 30), "from half-move 17, 30 seconds or more left")
