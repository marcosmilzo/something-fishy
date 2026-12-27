"""Composite critical score, part 3 "choosing how to suffer": does help start more often there, and does it add to stakes?

    sh scripts/analysis/suffer_full_run.sh                                   # first: the values
    uv run python scripts/analysis/help_starts_suffer.py | tee data/analysis/suffer/help_starts.txt
    ... --invented 5                                                         # checks the test itself: help planted by us, +5 points per standard step

ChessFraud, open players, moments of help_starts.py (helped games, his previous move was his own, position can be judged). Registered in docs/patterns.md first.
Part 3 = "choice": best practical value among the engine's good moves minus their average (suffer_sample.py, suffer_full.py), as logarithm in standard steps.
It speaks only where he is worse but not lost (winning chance 10 to 40, move 8 on, two good moves or more); elsewhere it is zero.

1. Does help start more often where the choice matters more? Compared inside the same game, after stakes, move number, clock, winning chance and whether he is
   worse at all (straight-line regression). One question, two-sided. p: starts shuffled inside each game 5,000 times.
   Confirmed, by the project's rule: with Allie p < 0.05 in at least three of the four turns (three groups each) AND higher in all four left-out groups,
   AND Maia-3 points the same way on all players.
2. Composite with equal weights, stakes + choice, against stakes alone: of two moments of the same game, one where help started and one where it did not, how
   often has the first the higher score (50% = luck)? Part 3 adds something if the whole 95% range of the gain is above zero, with Allie.
Not confirmed -> weight zero, as decided (docs/critical-moments.md): the composite then is stakes alone.
Ranges: whole players drawn again 4,000 times. Few moments (about 640 with 117 starts), so a small effect would be missed: the range says how large it could be.
Stakes come from Allie in both versions; only the opponent's replies change between the models.
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
from suffer_full import OUT, moments
from suffer_sample import likely

from fishy.models.correction import win

rng = np.random.default_rng(0)
planted = float(sys.argv[sys.argv.index("--invented") + 1]) / 100 if "--invented" in sys.argv else None
d, r = moments(), pl.read_parquet(OUT / "full_values.parquet")


def choice(model):
    """Per moment: how much it matters how he suffers. No choice, or not worse: 0."""
    worth = []
    for text, cp in r.select(model, "cp").iter_rows():
        p, v = likely(json.loads(text)), json.loads(cp)
        share = np.array(list(p.values()))
        worth.append(float(share @ win(np.array([float(v[m]) for m in p])) / share.sum()))
    g = r.with_columns(w=pl.Series(worth)).group_by("game", "player", "ply").agg(c=pl.col("w").max() - pl.col("w").mean())
    return d.join(g, on=["game", "player", "ply"], how="left", maintain_order="left")["c"].fill_null(0).to_numpy()


who, worse = d["player"].to_numpy(), d["worse"].to_numpy().astype(float)
g = np.unique(d.select(k=pl.concat_str("game", "player", separator="|"))["k"].to_numpy(), return_inverse=True)[1]
size = np.bincount(g)
group = {str(q): i for i, h in enumerate(json.loads(Path("configs/chessfraud_rotation.json").read_text())["groups"]) for q in h}
grp, players = np.array([group[q] for q in who]), [np.flatnonzero(who == p) for p in np.unique(who)]


def inside(x):
    return x - (np.bincount(g, x) / size)[g]


raw = {m: choice(m) for m in ("allie", "maia3")}
one = np.log1p(d["s"].to_numpy())
one = (one - one.mean()) / one.std()
on = worse == 1
part = {m: np.where(on, np.log1p(c) / np.log1p(c[on]).std(), 0) for m, c in raw.items()}
y0 = d["helped"].to_numpy().astype(float)
if planted is not None:
    y0 = (rng.random(len(g)) < np.clip(0.18 + planted * (part["allie"] - part["allie"][on].mean()) * on, 0, 1)).astype(float)
y = inside(y0)
C = np.c_[one, worse, d["ply"], d["ply"].to_numpy() ** 2, d["clock_before"], d["before"], np.abs(d["before"].to_numpy() - 50)].astype(float)
C = np.apply_along_axis(inside, 0, C)
C /= C.std(0)
order, fake = np.argsort(g, kind="stable"), np.empty((len(g), 5000))
for k in range(5000):
    fake[order, k] = y[np.lexsort((rng.random(len(g)), g))]
everyone = np.arange(len(g))


def slope(x, i, target=None):
    return np.linalg.lstsq(np.c_[x[i], C[i]], (y if target is None else target)[i], rcond=None)[0][0]


def rate(won, i=None):
    t = won.sum(0) if i is None else won[i].sum(1)
    return 100 * t[..., 0] / t[..., 1]


def pairs(s):
    won = np.zeros((len(players), 2))
    for j, rows in enumerate(players):
        for k in np.unique(g[rows]):
            q = rows[g[rows] == k]
            a, b = s[q][y0[q] == 1], s[q][y0[q] == 0]
            won[j] += [(a[:, None] > b).sum() + (a[:, None] == b).sum() / 2, len(a) * len(b)]
    return won


print(f"{len(d)} moments, {len(size)} games, {len(players)} players; worse but not lost in {on.sum()}, help starts in {y0[on].mean():.0%} of those and {y0[~on].mean():.0%} of the others"
      + ("  *** INVENTED HELP, only to check the test ***" if planted is not None else ""))
print("likeness of the two models' choice values: " + f"{np.corrcoef(raw['allie'][on], raw['maia3'][on])[0, 1]:.2f}; middle value {np.median(raw['allie'][on]):.1f} / {np.median(raw['maia3'][on]):.1f} points")
print("\n| Replies from | Extra chance that help starts, per standard step of choice | p | Turns passed | Left-out groups higher |\n|---|---:|---:|---:|---:|")
real, passed, higher = {}, {}, {}
for m, z in part.items():
    x = inside(z)
    real[m] = slope(x, everyone)
    p = [(1 + (np.abs(slope(x, i, fake)) >= abs(slope(x, i))).sum()) / 5001 for i in (everyone, *(np.flatnonzero(grp != h) for h in range(4)))]
    left = [slope(x, np.flatnonzero(grp == h)) for h in range(4)]
    boot = np.percentile([100 * slope(x, np.concatenate([players[j] for j in rng.integers(0, len(players), len(players))])) for _ in range(4000)], [2.5, 97.5])
    passed[m], higher[m] = sum(q < 0.05 for q in p[1:]), sum(q > 0 for q in left)
    print(f"| {m} | {100 * real[m]:+.1f} points ({boot[0]:+.1f} to {boot[1]:+.1f}) | {p[0]:.3f} | {passed[m]} of 4 | {higher[m]} of 4 ({', '.join(f'{100 * q:+.0f}' for q in left)}) |")

draw, base, gain = rng.integers(0, len(players), (4000, len(players))), pairs(one), {}
print("\n| Score | Right (50% = luck) | Against stakes alone |\n|---|---:|---:|")
print(f"| stakes alone | {rate(base):.1f}% | |")
for m, z in part.items():
    won = pairs(one + z)
    diff = np.percentile(rate(won, draw) - rate(base, draw), [2.5, 97.5])
    gain[m] = diff[0]
    print(f"| stakes + choice, equal weights ({m}) | {rate(won):.1f}% | {rate(won) - rate(base):+.1f} ({diff[0]:+.1f} to {diff[1]:+.1f}) |")
yes = passed["allie"] >= 3 and higher["allie"] == 4 and real["maia3"] > 0
print(f"\nReading: 1. {'confirmed' if yes else 'not confirmed'}. 2. adds to stakes: {'yes' if gain['allie'] > 0 else 'not shown'}.")
