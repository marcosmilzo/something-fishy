"""Does the "fails enough?" check add something to our best detector so far, on the same games?

    uv run python scripts/analysis/detectors_real.py --scores-only        # first, and fails_enough.py
    uv run python scripts/analysis/fails_vs_credit.py | tee data/analysis/fails_vs_credit.txt

ChessFraud, open players; only games that both can score. Together = plain sum of the two, each divided by its spread in honest games:
nothing is tuned. Then the fixed rotation rule of docs/patterns.md. Ranges: 95%, drawing whole players again 2,000 times.
"""

import json

import numpy as np
import polars as pl

from fishy.eval.patterns import rotate

rng = np.random.default_rng(0)
NAMES = {"match": "best-move rate", "credit_vs": "credit above expected", "fails": "fails enough?", "both": "credit + fails"}
a = pl.read_parquet("data/analysis/detectors/real_scores.parquet").with_columns(pl.col("player").cast(pl.String))
b = pl.read_parquet("data/analysis/fails_enough_games.parquet").select("game", "player", pl.col("score").alias("fails"), pl.col("n").alias("hard"))
d = a.join(b, on=["game", "player"], maintain_order="left")
good = ~pl.col("assisted_game")
z = {c: (pl.col(c) - d.filter(good)[c].mean()) / d.filter(good)[c].std() for c in ("credit_vs", "fails")}
d = d.with_columns(both=z["credit_vs"] + z["fails"])
print(f"{len(d)} of {len(a)} games have a score from both; {d.filter(good).height} honest, {d.filter(~good).height} helped. Correlation in honest games {np.corrcoef(d.filter(good)['credit_vs'], d.filter(good)['fails'])[0, 1]:.2f}")
parts = [p for p in d.partition_by("player")]
again = [pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))]) for _ in range(2000)]


def measure(x, c, lo, hi):
    h, v = x.filter(good)[c].to_numpy(), x.filter(~good & (pl.col("share") > lo) & (pl.col("share") <= hi))[c].to_numpy()
    if not len(h) or not len(v):
        return np.nan, np.nan
    return ((v[:, None] > h).mean() + (v[:, None] >= h).mean()) / 2, (v > np.quantile(h, 0.95)).mean()


for label, lo, hi in (("all helped games", 0, 1), ("help on up to 25% of moves", 0, 0.25), ("25-75%", 0.25, 0.75), ("more than 75%", 0.75, 1)):
    n = d.filter(~good & (pl.col("share") > lo) & (pl.col("share") <= hi)).height
    print(f"\n### {label} ({n} games)\n| | AUC | caught, 5% of honest games flagged |\n|---|---:|---:|")
    boot = {c: np.array([measure(x, c, lo, hi) for x in again]) for c in NAMES}
    for c, name in NAMES.items():
        q = np.nanpercentile(boot[c], [2.5, 97.5], axis=0)
        p = measure(d, c, lo, hi)
        print(f"| {name} | " + " | ".join(f"{p[k]:.0%} ({q[0, k]:.0%}-{q[1, k]:.0%})" for k in (0, 1)) + " |")
    gain = boot["both"] - boot["credit_vs"]
    p = np.subtract(measure(d, "both", lo, hi), measure(d, "credit_vs", lo, hi)) * 100
    q = np.nanpercentile(gain, [2.5, 97.5], axis=0) * 100
    print(f"Gain of the sum over credit alone: AUC {p[0]:+.1f} points ({q[0, 0]:+.1f} to {q[1, 0]:+.1f}); caught {p[1]:+.0f} ({q[0, 1]:+.0f} to {q[1, 1]:+.0f})")

where = {str(p): i for i, g in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in g}  # noqa: SIM115
r = rotate(d.select("credit_vs", "fails").to_numpy(), d["assisted_game"].to_numpy(), d["player"].to_numpy(), np.array([where[p] for p in d["player"]]))
print("\nRotation rule (find on three groups of players, check on the fourth):")
for i, c in enumerate(("credit_vs", "fails")):
    print(f"  {NAMES[c]}: found in {r['found'][i]} of 4 turns, same direction in {r['agree'][i]} of 4 unseen groups, size there {r['unseen'][i]:.2f}: {'confirmed' if r['confirmed'][i] else 'not confirmed'}")
