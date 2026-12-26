"""Does Regan's Intrinsic Performance Rating (IPR) jump when a player gets engine help? Owner's idea for checking noisy labels.

    uv run python scripts/analysis/ipr_jump.py | tee data/analysis/ipr_jump.txt

ChessFraud, open players: for each player the IPR of his honest games together and of his helped games together (100 or more useful moves each).
How big a jump is normal? The same player's honest games are split at random into two halves of about the same size, 6 times: that is luck alone.
Then a "block" of 3, 5 or 10 games is compared with other honest games: how often does a helped block jump more than 95% of the honest blocks?
Regan's model is fitted on honest Lichess rapid players. Blocks of one player overlap, so the shares are rough; ranges draw players again.
"""

import sys

import numpy as np
import polars as pl
from detectors_real import add_deep
from detectors_test import D, load

from fishy.baselines.regan import ReganModel, counted, prepare

sys.argv = sys.argv[:1]
rng = np.random.default_rng(0)
model = ReganModel.fit(add_deep(load("online"), "online"))
m = counted(add_deep(pl.read_parquet(f"{D}/chessfraud.parquet"), "chessfraud")).sort("game", "player", "ply")
m = m.with_columns(pl.col("player").cast(pl.String), share=pl.col("helped").cast(pl.Float64).mean().over("game", "player"))
m = m.filter(pl.col("assisted_game") == (pl.col("share") > 0))
data, key = prepare(m), (m["game"] + "|" + m["player"]).to_numpy()
rows = {k: np.flatnonzero(key == k) for k in np.unique(key)}
info = m.group_by("game", "player").agg(pl.col("assisted_game").first(), pl.col("elo").first(), pl.len()).sort("player", "game")


def ipr(games):
    return model.ipr(data.take(np.concatenate([rows[g] for g in games])))


def size(games):
    return sum(len(rows[g]) for g in games)


people = {}
for (p,), g in info.group_by(["player"], maintain_order=True):
    names = (g["game"] + "|" + g["player"]).to_numpy()
    bad = g["assisted_game"].to_numpy()
    people[p] = (g["elo"].mean(), names[~bad], names[bad])
real, luck = [], []
for p, (elo, good, bad) in people.items():
    if size(good) >= 100 and size(bad) >= 100:
        a, b = ipr(good), ipr(bad)
        real.append((p, elo, size(good), size(bad), a, b, b - a))
    if size(good) >= 200:
        for _ in range(6):
            q = rng.permutation(good)
            luck.append(ipr(q[: len(q) // 2]) - ipr(q[len(q) // 2 :]))
jump, luck = np.array([r[-1] for r in real]), np.array(luck)
boot = [np.median(rng.choice(jump, len(jump))) for _ in range(4000)]
print(f"{len(real)} players with 100+ useful moves of both kinds")
print(f"Jump of IPR in helped games: median {np.median(jump):+.0f} points ({np.percentile(boot, 2.5):+.0f} to {np.percentile(boot, 97.5):+.0f}), up in {(jump > 0).sum()} of {len(jump)}")
print(f"Honest halves of the same player, luck alone: 95% of differences within {np.percentile(np.abs(luck), 95):.0f} points; {(jump > np.percentile(np.abs(luck), 95)).sum()} of {len(jump)} helped jumps are larger")
print("\nBlocks of games against the player's other honest games:\n| Games in the block | Honest blocks: 95% below | Helped blocks: median jump | Helped blocks above that line (95%) |\n|---:|---:|---:|---:|")
for n in (3, 5, 10):
    h, v = {}, {}
    for p, (_, good, bad) in people.items():
        if len(good) < n + 4:
            continue
        for _ in range(8):
            q = rng.permutation(good)
            base = ipr(q[n:])
            h.setdefault(p, []).append(ipr(q[:n]) - base)
            if len(bad) >= n:
                v.setdefault(p, []).append(ipr(rng.permutation(bad)[:n]) - base)
    line = np.percentile(np.concatenate(list(h.values())), 95)
    hit = np.array([np.mean(np.array(x) > line) for x in v.values()])
    b = [rng.choice(hit, len(hit)).mean() for _ in range(4000)]
    print(f"| {n} | {line:+.0f} | {np.median(np.concatenate(list(v.values()))):+.0f} ({len(v)} players) | {hit.mean():.0%} ({np.percentile(b, 2.5):.0%} to {np.percentile(b, 97.5):.0%}) |")
