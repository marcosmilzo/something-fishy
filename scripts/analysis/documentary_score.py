"""Data for the documentary's two slides on the Strength Score: our rebuilt score against Chess.com's published one, tournament by tournament.

    uv run python scripts/analysis/documentary_score.py      # writes data/analysis/documentary_score.json, then run documentary_papers.py

First group: the 74 tournaments of the one player the formula was made with; each is predicted by a line fitted on the other 73.
Second group: 154 tournaments of 11 other players, with the formula frozen (as in peer_strength_test.py). No names are written.
The shares explained must come out as in docs/strength-score.md: 74% and 73%.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl

D, N, RATE = "data/analysis/detectors", "data/analysis/niemann", 4


def chance(cp) -> np.ndarray:
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def table(positions: str, values: str, scores: str) -> tuple[np.ndarray, np.ndarray]:
    d = pl.read_parquet(positions).select("fen", "played", "event", "elo").join(pl.read_parquet(values), on=["fen", "played"], how="left", maintain_order="left").drop_nulls("values")
    loss = np.maximum(0, chance(d["values"].list.first()) - chance(d["played_cp"]))
    t = d.with_columns(credit=pl.Series(np.exp(-loss / RATE))).group_by("event").agg(pl.col("credit").mean(), pl.col("elo").mean())
    t = t.join(pl.read_csv(scores).select("event", "event_strength"), on="event").drop_nulls().sort("event")
    return t["credit"].to_numpy(), t["event_strength"].to_numpy()


def explained(ours: np.ndarray, theirs: np.ndarray) -> float:
    return 1 - ((theirs - ours) ** 2).sum() / ((theirs - theirs.mean()) ** 2).sum()


x, y = table(f"{D}/human/positions.parquet", f"{D}/niemann_values_300000.parquet", f"{N}/events.csv")
u, v = table(f"{D}/peers.parquet", f"{D}/peers_values_300000.parquet", f"{N}/peer_events.csv")
b, a = np.polyfit(x, y, 1)
first = np.array([np.polyval(np.polyfit(np.delete(x, i), np.delete(y, i), 1), x[i]) for i in range(len(x))])
others = a + b * u
print(f"score = {a:.1f} + {b:.1f} x average credit; {len(x)} and {len(u)} tournaments; explained {explained(first, y):.0%} and {explained(others, v):.0%}; "
      f"scores {min(y.min(), v.min(), first.min(), others.min()):.0f} to {max(y.max(), v.max(), first.max(), others.max()):.0f}")
assert (len(x), len(u), round(a, 1), round(b, 1)) == (74, 154, -65.1, 179.7)
assert (round(100 * explained(first, y)), round(100 * explained(others, v))) == (74, 73)
Path("data/analysis/documentary_score.json").write_text(json.dumps({"first": np.round(np.c_[y, first], 1).tolist(), "others": np.round(np.c_[v, others], 1).tolist()}))
