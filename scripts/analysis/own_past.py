"""Does comparing a player with his own past catch more help than comparing him only with others of his rating? Owner's idea.

    uv run python scripts/analysis/own_past.py | tee data/analysis/own_past.txt

ChessFraud, open players. Score per game: credit above expected (real_scores.parquet from detectors_real.py), which already compares with others
of the same rating. A block of 1, 3 or 5 games is judged in two ways:
  others     how far the block is above what an honest player gives by chance
  own past   the same, after his other games have shown what is usual for him. With few or short past games the past counts little: how much it
             counts follows from how much honest players differ from each other and from game to game, estimated on the other three groups of players.
What the past contains decides whether the idea works, so there are three cases: only honest games; all his other games, help included; and for
the helped blocks only helped games (someone who always cheated). Honest blocks have honest or mixed pasts. A past has 4 games or more.
Helped blocks: every game had some help. "Past" means his other games: all were played in two tournaments, so not a real long history.
Ranges: 95%, drawing whole players again 2,000 times. 40 random blocks per player and kind.
"""

import json

import numpy as np
import polars as pl
from scipy.optimize import minimize

rng, D = np.random.default_rng(0), "data/analysis/detectors"
n = pl.read_parquet(f"{D}/chessfraud.parquet").group_by("game", "player").len("n")
s = pl.read_parquet(f"{D}/real_scores.parquet").join(n, on=["game", "player"], how="left", maintain_order="left").with_columns(
    pl.col("player").cast(pl.String), mean=pl.col("credit_vs") / pl.col("n").sqrt()).filter(pl.col("n") >= 5).drop_nulls("mean").sort("player", "game")
where = {str(p): i for i, g in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in g}  # noqa: SIM115
people = {p: (g.filter(~pl.col("assisted_game")).select("mean", "n").to_numpy(), g.filter(pl.col("assisted_game")).select("mean", "n").to_numpy()) for (p,), g in s.group_by(["player"], maintain_order=True)}


def fit(groups):
    """Average, spread between players, between games and between moves, from honest games (maximum likelihood)."""
    data = [people[p][0] for p in people if where[p] in groups and len(people[p][0])]

    def loss(q):
        mu, tp, tg, sm = q[0], *np.exp(q[1:])
        out = 0
        for x in data:
            v = tp**2 + np.diag(tg**2 + sm**2 / x[:, 1])
            r = x[:, 0] - mu
            out += np.linalg.slogdet(v)[1] + r @ np.linalg.solve(v, r)
        return out

    b = minimize(loss, [0, np.log(0.03), np.log(0.03), np.log(0.3)], method="Nelder-Mead", options={"maxiter": 4000}).x
    return b[0], *np.exp(b[1:])


params = {g: fit([h for h in range(4) if h != g]) for g in range(4)}
print("Honest players differ from each other by (SD of credit per move):", [round(p[1], 3) for p in params.values()], "; from game to game:", [round(p[2], 3) for p in params.values()], "; per move:", [round(p[3], 2) for p in params.values()])


def judge(block, past, q):
    mu, tp, tg, sm = q
    vb, vp = tg**2 + sm**2 / block[:, 1], tg**2 + sm**2 / past[:, 1]
    x, noise = np.average(block[:, 0], weights=1 / vb), 1 / (1 / vb).sum()
    others = (x - mu) / np.sqrt(noise + tp**2)
    known = 1 / tp**2 + (1 / vp).sum()
    usual = (mu / tp**2 + (past[:, 0] / vp).sum()) / known
    return others, (x - usual) / np.sqrt(noise + 1 / known)


def blocks(k):
    out = {}
    for p, (good, bad) in people.items():
        q, r = params[where[p]], {}
        for _ in range(40):
            if len(good) >= k + 4:
                i = rng.permutation(len(good))
                r.setdefault("honest, clean", []).append(judge(good[i[:k]], good[i[k:]], q))
                r.setdefault("honest, mixed", []).append(judge(good[i[:k]], np.r_[good[i[k:]], bad], q))
            if len(bad) >= k:
                i = rng.permutation(len(bad))
                if len(good) >= 4:
                    r.setdefault("helped, clean", []).append(judge(bad[i[:k]], good, q))
                if len(good) + len(bad) - k >= 4:
                    r.setdefault("helped, mixed", []).append(judge(bad[i[:k]], np.r_[good, bad[i[k:]]], q))
                if len(bad) >= k + 4:
                    r.setdefault("helped, always", []).append(judge(bad[i[:k]], bad[i[k:]], q))
        out[p] = {c: np.array(v) for c, v in r.items()}
    return out


def measure(b, names, helped, honest, col):
    v = [b[p][helped][:, col] for p in names if helped in b[p]]
    h = [b[p][honest][:, col] for p in names if honest in b[p]]
    if not v or not h:
        return np.nan, np.nan
    v, h = np.concatenate(v), np.sort(np.concatenate(h))
    return (np.searchsorted(h, v, "left") + np.searchsorted(h, v, "right")).mean() / 2 / len(h), (v > np.quantile(h, 0.95)).mean()


names = np.array(list(people))
draws = [rng.choice(names, len(names)) for _ in range(2000)]
for k in (1, 3, 5):
    b = blocks(k)
    print(f"\n### {k} game(s) judged\n| His past contains | Players, helped / honest | AUC others | AUC own past | Gain | Caught others (5% of honest blocks flagged) | Caught own past | Gain |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for text, v, h in (("only honest games", "helped, clean", "honest, clean"), ("honest and helped games", "helped, mixed", "honest, mixed"), ("only helped games (always cheated)", "helped, always", "honest, clean")):
        a, c = np.array(measure(b, names, v, h, 0)), np.array(measure(b, names, v, h, 1))
        boot = np.array([(*(x := np.array(measure(b, d, v, h, 0))), *(y := np.array(measure(b, d, v, h, 1))), *(y - x)) for d in draws])
        lo, hi = np.nanpercentile(boot, [2.5, 97.5], axis=0) * 100

        def cell(x, i, sign=""):
            return f"{x * 100:{sign}.0f} ({lo[i]:{sign}.0f} to {hi[i]:{sign}.0f})"  # noqa: B023

        count = f"{sum(v in x for x in b.values())} / {sum(h in x for x in b.values())}"
        print(f"| {text} | {count} | {cell(a[0], 0)} | {cell(c[0], 2)} | {cell(c[0] - a[0], 4, '+')} | {cell(a[1], 1)} | {cell(c[1], 3)} | {cell(c[1] - a[1], 5, '+')} |")
