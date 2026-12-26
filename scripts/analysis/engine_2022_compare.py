"""Second attempt at Chess.com's method: does a Stockfish from 2022 come closer to their numbers than today's?

    caffeinate -i uv run python scripts/analysis/deep_values_pass.py niemann --nodes 300000 --workers 6 --engine data/external/stockfish15/stockfish --label sf15
    uv run python scripts/analysis/engine_2022_compare.py

Same 74 events, moves, search size and rules as before (t1_match.py, strength_score_formula.py: all moves from move 9, first choice only,
partial credit with rate 4). --second niemann_values_300000 compares today's engine with itself: the gain must be exactly 0.
Only the engine changes, so nothing is tuned here. Two published numbers per event to compare with: their
best-move rate (T1) and their event score, each event predicted by a line fitted on the others. Ranges: 95%, drawing events again 4,000 times.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--second", default="niemann_values_300000_sf15", help="search file to compare with today's engine")
second = ap.parse_args().second
rng, D = np.random.default_rng(0), "data/analysis/detectors"


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


base = pl.read_parquet(f"{D}/human/positions.parquet").select("event", "fen", "played")
passes = {"Stockfish today": "niemann_values_300000", "Stockfish 15 (2022)": second}
if not Path(f"{D}/{second}.parquet").exists():
    sys.exit(f"{second}.parquet is not there yet: run the search first")
sets = {k: base.join(pl.read_parquet(f"{D}/{f}.parquet"), on=["fen", "played"], how="left", maintain_order="left") for k, f in passes.items()}
if missing := sets["Stockfish 15 (2022)"]["values"].null_count():
    sys.exit(f"{missing} of {len(base)} positions still without Stockfish 15 values: run the search first")
t = pl.read_csv("data/analysis/niemann/events.csv").join(base.select("event").unique(), on="event").sort("event")
event, n = base["event"].replace_strict({e: i for i, e in enumerate(t["event"])}).to_numpy(), len(t)
draws = rng.integers(0, n, (4000, n))
t1, score = t["t1"].to_numpy(), t["event_strength"].to_numpy()


def per_event(x):
    return np.bincount(event, x, n) / np.bincount(event, minlength=n)


def held_out(y, *cols):
    x, out = np.column_stack([np.ones(n), *cols]), np.zeros(n)
    for i in range(n):
        k = np.arange(n) != i
        out[i] = x[i] @ np.linalg.lstsq(x[k], y[k], rcond=None)[0]
    return out


def span(v):
    return f"({np.percentile(v, 2.5):+.2f} to {np.percentile(v, 97.5):+.2f})"


rate, credit = {}, {}
for k, d in sets.items():
    rate[k] = per_event((d["moves"].list.first() == d["played"]).to_numpy().astype(float)) * 100
    credit[k] = per_event(np.exp(-np.maximum(0, wp(d["values"].list.first()) - wp(d["played_cp"])) / 4))
a, b = passes
same = (sets[a]["moves"].list.first() == sets[b]["moves"].list.first()).mean()
print(f"{n} events, {len(base)} moves. The two engines name the same best move in {same:.0%}\n\n1. Best-move rate against theirs (average {t1.mean():.1f}%)")
rate["average of both"], credit["average of both"] = (rate[a] + rate[b]) / 2, (credit[a] + credit[b]) / 2
cor = {k: np.array([np.corrcoef(r[i], t1[i])[0, 1] for i in draws]) for k, r in rate.items()}
for k, r in rate.items():
    print(f"  {k:<22} level {r.mean():.1f}%  correlation {np.corrcoef(r, t1)[0, 1]:.2f} {span(cor[k])}  typical difference {np.sqrt(((r - t1) ** 2).mean()):.1f}")
print(f"  gain of Stockfish 15 {np.corrcoef(rate[b], t1)[0, 1] - np.corrcoef(rate[a], t1)[0, 1]:+.2f} {span(cor[b] - cor[a])}")

print("\n2. Their event score: share explained on unseen events")
total = ((score - score.mean()) ** 2).sum()
var = ((score[draws] - score[draws].mean(1, keepdims=True)) ** 2).sum(1)
err = {k: score - held_out(score, c) for k, c in credit.items()}
for k, e in err.items():
    print(f"  {k:<22} {1 - (e ** 2).sum() / total:.0%} {span(1 - (e[draws] ** 2).sum(1) / var)}  typical miss {np.sqrt((e ** 2).mean()):.1f} points")
print(f"  gain of Stockfish 15 {((err[a] ** 2).sum() - (err[b] ** 2).sum()) / total:+.2f} {span(((err[a][draws] ** 2).sum(1) - (err[b][draws] ** 2).sum(1)) / var)}")
