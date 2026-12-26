"""First version of the critical moment score: does it notice the moment after a blunder and a strong reply?

    uv run python scripts/analysis/critical_score_look.py

Score of a position = winning chance (points, 0-100) that a typical player of this rating would lose here on average:
sum over moves of (chance that he plays it, Maia-3) x (what it costs, Stockfish 300,000 nodes). It never looks at the move played.
Moves outside the engine's best five count as the fifth, so the score is a little too low where many moves are bad.
Data: Niemann's 616 classical games, positions already analysed. "Shock" = his winning chance now minus at his previous turn.
"""

import json
from itertools import pairwise

import numpy as np
import polars as pl

D = "data/analysis/detectors"


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


d = pl.read_parquet(f"{D}/human/positions.parquet")
d = d.with_columns(pl.read_parquet(f"{D}/human/maia3.parquet")["maia3"]).join(pl.read_parquet(f"{D}/niemann_values_300000.parquet"), on=["fen", "played"], maintain_order="left")
score, find, spread = (np.zeros(len(d)) for _ in range(3))
for i, (moves, values, chances) in enumerate(zip(d["moves"], d["values"], d["maia3"], strict=True)):
    chance, w = json.loads(chances), wp(values)
    p, cost = np.array([chance.get(m, 0.0) for m in moves]) / sum(chance.values()), np.maximum(0, w[0] - w)
    score[i], find[i], spread[i] = p @ cost + max(0, 1 - p.sum()) * cost[-1], p[cost <= 2].sum(), cost[-1]
d = d.with_columns(chance=pl.Series(wp(d["values"].list.first())), score=pl.Series(score), find=pl.Series(find), spread=pl.Series(spread)).sort("game", "ply")
d = d.with_columns(shock=(pl.col("chance") - pl.col("chance").shift(1).over("game")), gap=(pl.col("ply") - pl.col("ply").shift(1).over("game"))).with_columns(shock=pl.when(pl.col("gap") == 2).then("shock"))
print(f"{len(d)} positions, score: median {d['score'].median():.1f}, average {d['score'].mean():.1f}, top 10% above {d['score'].quantile(0.9):.1f}, highest {d['score'].max():.1f}")
top = d["score"].quantile(0.9)


def table(name, col, cuts):
    print(f"\n{name}: average score | share in the top 10% | chance that Maia-3 finds a good move (within 2 points) | n")
    for lo, hi in pairwise(cuts):
        s = d.filter((pl.col(col) >= lo) & (pl.col(col) < hi))
        print(f"  {lo:>4} to {hi:<4} {s['score'].mean():5.1f} | {(s['score'] > top).mean():4.0%} | {s['find'].mean():4.0%} | {len(s)}")


table("Winning chance now", "chance", (0, 5, 10, 20, 35, 45, 55, 65, 80, 90, 101))
table("Shock since his previous turn", "shock", (-100, -20, -10, -5, -2, 2, 5, 10, 20, 100))
print("\nSame, only positions with a winning chance of 15 to 45 now, so that being worse is not the explanation:")
d_all, d = d, d.filter(pl.col("chance").is_between(15, 45))
table("Shock", "shock", (-100, -20, -10, -5, -2, 2, 5, 100))
d = d_all
print("\nExamples: worse after a shock of 10 or more, still 15 to 40% winning chance")
e = d.filter((pl.col("shock") <= -10) & pl.col("chance").is_between(15, 40) & (pl.col("ply") > 30))
for label, x in (("one hard defence", e.sort("score", descending=True).head(4)), ("nothing helps more than anything else", e.filter(pl.col("spread") < 3).sort("score").head(4))):
    print(label)
    for r in x.iter_rows(named=True):
        print(f"  {r['fen']} | rating {r['elo']} | now {r['chance']:.0f}%, shock {r['shock']:+.0f}, score {r['score']:.1f}, good move found {r['find']:.0%} | best {r['moves'][:3]} {r['values'][:3]} | played {r['played']}")
d.select("game", "ply", "score", "find", "chance", "shock").write_parquet(f"{D}/niemann_critical_v1.parquet")
