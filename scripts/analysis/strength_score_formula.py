"""The exact formula of our Strength Score, with one event worked out move by move.

    uv run python scripts/analysis/strength_score_formula.py

Partial credit with the 300,000-node values, as tested in strength_score_hard_moves.py. The straight line is fitted on all 74 events,
so the errors printed here are a little smaller than on unseen events (those are in docs/strength-score.md).
"""

import numpy as np
import polars as pl

D, K = "data/analysis/detectors", 4


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


d = pl.read_parquet(f"{D}/human/positions.parquet").join(pl.read_parquet(f"{D}/niemann_values_300000.parquet"), on=["fen", "played"], maintain_order="left")
best = wp(d["values"].list.first().to_numpy())
loss = np.maximum(0, best - wp(d["played_cp"].to_numpy()))
d = d.with_columns(best=pl.Series(best), loss=pl.Series(loss), credit=pl.Series(np.exp(-loss / K)))
t = pl.read_csv("data/analysis/niemann/events.csv").join(d.group_by("event").agg(pl.col("credit").mean(), pl.len().alias("moves"), pl.col("game").n_unique().alias("our_games")), on="event")
x, y = t["credit"].to_numpy(), t["event_strength"].to_numpy()
b, a = np.polyfit(x, y, 1)
t = t.with_columns(ours=pl.Series(a + b * x)).with_columns(error=pl.col("ours") - pl.col("event_strength"))
print(f"{len(d)} moves, {len(t)} events; earliest ply {d['ply'].min()}, fewest legal moves {d['n_legal'].min()}")
print(f"Score = {a:.1f} + {b:.1f} x average credit   (average credit per event {x.min():.3f} to {x.max():.3f})")
print(f"Error on these events: typical {np.sqrt((t['error'] ** 2).mean()):.1f}, within 5 points in {(t['error'].abs() <= 5).mean():.0%}, largest {t['error'].abs().max():.1f}")
for lose in (0, 1, 2, 5, 10, 20):
    print(f"  loses {lose:>2} points of winning chance: credit {np.exp(-lose / K):.2f}")
print("Chances:", {cp: round(float(wp(cp)), 1) for cp in (0, 50, 100, 200, 300)})
pick = t.sort((pl.col("error").abs() - t["error"].abs().median()).abs())["event"][0]  # an event with a typical error
print("\nExample event:", t.filter(pl.col("event") == pick).select("event", "our_games", "moves", "credit", "ours", "event_strength").row(0, named=True))
with pl.Config(tbl_rows=12, fmt_str_lengths=12, tbl_cols=9):
    print(d.filter(pl.col("event") == pick).head(12).select("ply", "played", pl.col("moves").list.first().alias("engine"), pl.col("values").list.first().alias("best_cp"), "played_cp", "loss", "credit"))
