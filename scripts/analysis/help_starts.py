"""Does help start more often at critical moments, and do stronger players choose those moments better? ChessFraud, open players.

    uv run python scripts/analysis/help_starts.py | tee data/analysis/help_starts.txt

Written down in docs/critical-moments.md ("Test") before any result. Only games with help. Moments that count: his previous move was his own, and
the position can be judged (not opening, not decided, not forced). "Start" = this move is helped. Compared inside the same game, so that a game
with much help cannot pass for a pattern, and after taking out move number, clock and winning chance (straight-line regression).
Four main questions, corrected together (Holm):
  stakes      starts more often where a typical player of his rating would lose more (one move decides; logarithm, because of a few huge values)
  up / down   starts more often after his winning chance rose / fell since his previous turn
  rating      the link with stakes is stronger for higher-rated players (owner's hypothesis)
``--stakes NAME`` repeats it with other stakes from critical_corrected.py (allie, allie_corrected, maia3_corrected); written to screen.
p: starts shuffled inside each game 5,000 times. Ranges: 95%, whole players drawn again 2,000 times. Then the direction in each of the four groups.
"""

import json
import sys

import numpy as np
import polars as pl

from fishy.eval.patterns import holm

rng = np.random.default_rng(0)
m = pl.read_parquet("data/tables/chessfraud_moves.parquet").sort("game", "player", "ply")
if "--stakes" in sys.argv:
    name = sys.argv[sys.argv.index("--stakes") + 1]
    other = pl.read_parquet("data/analysis/correction/chessfraud_stakes.parquet").select("game", "player", "ply", pl.col(f"stakes_{name}").alias("stakes"))
    m = m.drop("stakes").join(other, on=["game", "player", "ply"], how="left", maintain_order="left")
    print(f"stakes from: {name}")
own = pl.col("helped").shift(1).over("game", "player") == False
m = m.with_columns(free=own, share=pl.col("helped").cast(pl.Float64).mean().over("game", "player"))
d = m.filter(pl.col("free"), pl.col("helped_game"), pl.col("share") > 0, pl.col("stakes").is_not_null(), pl.col("shift").is_not_null())
d = d.with_columns(k=pl.concat_str("game", "player", separator="|"))
print(f"{len(d)} moments in {d['k'].n_unique()} games of {d['player'].n_unique()} players; help starts in {d['helped'].sum()} ({d['helped'].mean():.0%})")


def share(x):
    n = x.group_by("player", maintain_order=True).agg(pl.col("helped").sum(), pl.len()).to_numpy()[:, 1:].astype(float)
    if not len(n):
        return "-"
    b = [n[i].sum(0) for i in rng.integers(0, len(n), (2000, len(n)))]
    b = np.array([q[0] / q[1] for q in b])
    return f"{x['helped'].mean():.0%} ({np.percentile(b, 2.5):.0%} to {np.percentile(b, 97.5):.0%}), {len(x)} moments"


print("\nHow often help starts, by stakes (points of winning chance a typical player would lose):")
for lo, hi in ((0, 1), (1, 3), (3, 6), (6, 100)):
    x = d.filter(pl.col("stakes") >= lo, pl.col("stakes") < hi)
    mid = 1900
    print(f"  {lo}-{hi}: all {share(x)} | below {mid}: {share(x.filter(pl.col('elo') < mid))} | {mid} and up: {share(x.filter(pl.col('elo') >= mid))}")
print("By change of winning chance since his previous turn:")
for lo, hi in ((-100, -15), (-15, -5), (-5, 5), (5, 15), (15, 101)):
    print(f"  {lo} to {hi}: {share(d.filter(pl.col('shift') >= lo, pl.col('shift') < hi))}")

game = d["k"].to_numpy()
_, g = np.unique(game, return_inverse=True)
size = np.bincount(g)


def inside(x):
    return x - (np.bincount(g, x) / size)[g]


z = np.log1p(d["stakes"].to_numpy())
z = (z - z.mean()) / z.std()
elo = (d["elo"].to_numpy() - 1900) / 300
shift = d["shift"].to_numpy()
X = np.c_[z, np.clip(shift, 0, 30) / 10, np.clip(-shift, 0, 30) / 10, z * elo]
C = np.c_[d["ply"].to_numpy(), d["ply"].to_numpy() ** 2, d["clock_before"].to_numpy(), d["before"].to_numpy(), np.abs(d["before"].to_numpy() - 50)]
X, C = np.apply_along_axis(inside, 0, X.astype(float)), np.apply_along_axis(inside, 0, C.astype(float))
C /= C.std(0)
X -= C @ np.linalg.lstsq(C, X, rcond=None)[0]
y = inside(d["helped"].to_numpy().astype(float))
who = d["player"].to_numpy()
players = [np.flatnonzero(who == p) for p in np.unique(who)]


def slopes(i):
    return np.linalg.lstsq(X[i], y[i], rcond=None)[0]


real = slopes(slice(None))
order = np.argsort(g, kind="stable")
P = np.linalg.pinv(X)
fake = np.empty((5000, 4))
for i in range(5000):
    q = np.lexsort((rng.random(len(g)), g))
    f = np.empty(len(g))
    f[order] = y[q]
    fake[i] = P @ f
p = (1 + (np.abs(fake) >= np.abs(real)).sum(0)) / 5001
boot = np.array([slopes(np.concatenate([players[j] for j in rng.integers(0, len(players), len(players))])) for _ in range(2000)])
where = {str(q): i for i, h in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for q in h}  # noqa: SIM115
grp = np.array([where[q] for q in who])
per = np.array([slopes(grp == h) for h in range(4)])
print("\n| Question | Change in the chance that help starts | p alone | p corrected | Same direction in the four groups |\n|---|---:|---:|---:|---:|")
for i, name in enumerate(("Stakes, one standard step higher", "Winning chance rose by 10 more points", "Winning chance fell by 10 more points", "Link with stakes, 300 rating points higher")):
    print(f"| {name} | {100 * real[i]:+.1f} points ({100 * np.percentile(boot[:, i], 2.5):+.1f} to {100 * np.percentile(boot[:, i], 97.5):+.1f}) | {p[i]:.3f} | {holm(p)[i]:.3f} | {(np.sign(per[:, i]) == np.sign(real[i])).sum()} of 4 |")
