"""Composite critical score, part 2 "the ground has shifted": does help start more often right after a big change, and does it add to stakes?

    uv run python scripts/analysis/help_starts_shift.py | tee data/analysis/help_starts_shift.txt

ChessFraud, open players, same moments as help_starts.py: helped games, his previous move was his own, position can be judged. "Start" = this move is
helped. Compared inside the same game, after move number, clock and winning chance (straight-line regression). Registered in docs/patterns.md first.

1. Two questions, tested together with stakes in the model (Holm for the two):
     big fall / big rise    winning chance changed by 15 points or more since his previous turn (15 comes from the first look, not tuned here)
   Confirmed, by the project's rule: passes in at least three of the four turns (three groups each) AND the same direction in all four left-out groups.
2. Composite of the two parts so far, equal weights against learned weights. Part 1 = stakes, part 2 = size of the change, either way (at most 30 points); both as
   logarithm in standard steps. Learned on three groups, tried on the fourth. Measure: of two moments of the same game, one where help started and one
   where it did not, how often has the first the higher score (50% = luck)?
Reading, fixed before the run (2026-12-27): part 2 adds something if composite minus stakes alone has its whole 95% range above zero. If learned weights are
not better than equal ones, equal weights are used, because ChessFraud's volunteers were ordered to cheat.
p: starts shuffled inside each game 5,000 times. Ranges: whole players drawn again 4,000 times.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl

from fishy.eval.patterns import holm

BIG, rng = 15, np.random.default_rng(0)
m = pl.read_parquet("data/tables/chessfraud_moves.parquet").sort("game", "player", "ply")
stakes = pl.read_parquet("data/analysis/correction/chessfraud_stakes.parquet").select("game", "player", "ply", pl.col("stakes_allie").alias("s"))
m = m.with_columns(free=~pl.col("helped").shift(1).over("game", "player")).join(stakes, on=["game", "player", "ply"], how="left", maintain_order="left")
d = m.filter(pl.col("free"), pl.col("helped_game"), pl.col("helped").any().over("game", "player"), pl.col("s").is_not_null(), pl.col("shift").is_not_null())
y0, who, shift = d["helped"].to_numpy().astype(float), d["player"].cast(pl.String).to_numpy(), d["shift"].to_numpy()
g = np.unique(d.select(k=pl.concat_str("game", "player", separator="|"))["k"].to_numpy(), return_inverse=True)[1]
size = np.bincount(g)
group = {str(q): i for i, h in enumerate(json.loads(Path("configs/chessfraud_rotation.json").read_text())["groups"]) for q in h}
grp, players = np.array([group[q] for q in who]), [np.flatnonzero(who == p) for p in np.unique(who)]
print(f"{len(d)} moments, {len(size)} games, {len(players)} players; help starts in {y0.mean():.0%}; big falls {(shift <= -BIG).sum()}, big rises {(shift >= BIG).sum()}")


def inside(x):
    return x - (np.bincount(g, x) / size)[g]


def step(x):
    return (x - x.mean()) / x.std()


one, two = step(np.log1p(d["s"].to_numpy())), step(np.log1p(np.minimum(np.abs(shift), 30)))
C = np.c_[one, d["ply"], d["ply"].to_numpy() ** 2, d["clock_before"], d["before"], np.abs(d["before"].to_numpy() - 50)].astype(float)
C = np.apply_along_axis(inside, 0, C)
C /= C.std(0)
X = np.apply_along_axis(inside, 0, np.c_[shift <= -BIG, shift >= BIG].astype(float))
y = inside(y0)


def slopes(i, target=None):
    """Extra chance that help starts after a big fall / rise, everything else equal; for many shuffled targets at once if given."""
    z = np.c_[X[i], C[i]]
    return np.linalg.lstsq(z, y[i] if target is None else target[i], rcond=None)[0][:2]


order = np.argsort(g, kind="stable")
fake = np.empty((len(g), 5000))
for k in range(5000):
    fake[order, k] = y[np.lexsort((rng.random(len(g)), g))]


def test(i):
    real, luck = slopes(i), slopes(i, fake)
    return real, holm((1 + (np.abs(luck) >= np.abs(real)[:, None]).sum(1)) / 5001)


everyone = np.arange(len(g))
real, p = test(everyone)
boot = np.array([slopes(np.concatenate([players[j] for j in rng.integers(0, len(players), len(players))])) for _ in range(4000)])
turns = [test(np.flatnonzero(grp != h))[1] for h in range(4)]
left = np.array([slopes(np.flatnonzero(grp == h)) for h in range(4)])
print("\n| Help starts more often after | Extra chance | p corrected | Turns passed | Left-out groups, same direction | Verdict |\n|---|---:|---:|---:|---:|---|")
for i, name in enumerate((f"a fall of {BIG} points or more", f"a rise of {BIG} points or more")):
    passed, same = sum(t[i] < 0.05 for t in turns), (np.sign(left[:, i]) == np.sign(real[i])).sum()
    lo, hi = np.percentile(100 * boot[:, i], [2.5, 97.5])
    print(f"| {name} | {100 * real[i]:+.1f} points ({lo:+.1f} to {hi:+.1f}) | {p[i]:.3f} | {passed} of 4 | {same} of 4 | {'confirmed' if passed >= 3 and same == 4 else 'not confirmed'} |")
print("left-out groups, fall / rise: " + "; ".join(f"{100 * a:+.0f} / {100 * b:+.0f}" for a, b in left))

print("\n## Composite: of two moments of the same game, is the one where help started scored higher?")
learned = np.empty(len(g))
for h in range(4):
    i = grp != h
    w = np.linalg.lstsq(np.c_[inside(one), inside(two)][i], y[i], rcond=None)[0]
    learned[~i] = np.c_[one, two][~i] @ w
    print(f"weights learned without group {h + 1}: stakes {w[0]:+.3f}, shift {w[1]:+.3f}")
scores = {"stakes alone": one, "shift alone": two, "equal weights": one + two, "learned weights": learned}
wins = {}
for name, s in scores.items():
    won = np.zeros((len(players), 2))
    for j, rows in enumerate(players):
        for k in np.unique(g[rows]):
            r = rows[g[rows] == k]
            a, b = s[r][y0[r] == 1], s[r][y0[r] == 0]
            won[j] += [(a[:, None] > b).sum() + (a[:, None] == b).sum() / 2, len(a) * len(b)]
    wins[name] = won
draw = rng.integers(0, len(players), (4000, len(players)))


def rate(won, i=None):
    t = won.sum(0) if i is None else won[i].sum(1)
    return 100 * t[..., 0] / t[..., 1]


base = wins["stakes alone"]
print("\n| Score | Right (50% = luck) | Against stakes alone |\n|---|---:|---:|")
for name, won in wins.items():
    a, b = rate(won, draw), rate(won, draw) - rate(base, draw)
    print(f"| {name} | {rate(won):.1f}% ({np.percentile(a, 2.5):.1f} to {np.percentile(a, 97.5):.1f}) | {rate(won) - rate(base):+.1f} ({np.percentile(b, 2.5):+.1f} to {np.percentile(b, 97.5):+.1f}) |")
b = rate(wins["learned weights"], draw) - rate(wins["equal weights"], draw)
print(f"\nlearned minus equal weights: {rate(wins['learned weights']) - rate(wins['equal weights']):+.1f} ({np.percentile(b, 2.5):+.1f} to {np.percentile(b, 97.5):+.1f})")
