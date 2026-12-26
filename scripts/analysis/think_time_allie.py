"""Is thinking longer or shorter than Allie expects a sign of help? ChessFraud, the 32 open players. Written before the results.

    uv run python scripts/analysis/think_time_allie.py | tee data/analysis/think_time_allie.txt        # needs think_time.py and allie_predict.py

Same games, moves, eight variables and rules as think_time.py; only the expected time changes, from our own model to Allie's forecast. One variable
is new: "odd", how unlikely the time was for Allie, minus how unlikely times usually are in that position.
Main questions, fixed in advance:
  1. Is the time score alone better with Allie than with our own expected time?
  2. Does it add to credit above expected, in one game?
  3. Does it add when 3 or 5 games of a player are combined (average of the game scores)?
Side question: inside helped games, does time tell the helped moves from his own?
Scores are learned on three groups of players and used on the fourth. Ranges: 95%, whole players drawn again 2,000 times (models not refitted).
"""

import json

import numpy as np
import polars as pl
from time_score import VARS, turns, variables

from fishy.eval.patterns import rotate

rng, D = np.random.default_rng(0), "data/analysis/detectors"
SECONDS = np.r_[np.arange(16), 16 * np.exp(np.arange(47) / 7.06)]  # what Allie's 63 time steps stand for
m = pl.read_parquet("data/analysis/think_time_moves.parquet").with_columns(pl.col("player").cast(pl.String))
n = len(m)
a = pl.read_parquet("data/analysis/allie/chessfraud.parquet").select("game", pl.col("player").cast(pl.String), "ply", "think_bins", check="played")
m = m.join(a, on=["game", "player", "ply"], how="inner", maintain_order="left")
assert len(m) == n
assert (m["played"] == m["check"]).all()
P = np.maximum(np.array(m["think_bins"].to_list()), 1e-9)
P /= P.sum(1, keepdims=True)
step = np.abs(np.log(m["t"].to_numpy()[:, None] + 0.5) - np.log(SECONDS + 0.5)).argmin(1)
odd = -np.log(P[np.arange(n), step]) + (P * np.log(P)).sum(1)
m = m.with_columns(ours=pl.col("want"), odd=pl.Series(odd), want=pl.Series(P @ np.log(SECONDS + 0.5))).with_columns(r_ours=pl.col("r"), r=pl.col("y") - pl.col("want"))

honest = m.filter(~pl.col("helped_game"))
print(f"Expected time on {len(honest)} moves of honest games (log seconds):\n| | Order agreement | Average error | Average miss (+ = slower than expected) |\n|---|---:|---:|---:|")
for k, name in (("ours", "Our own model"), ("want", "Allie")):
    e = honest["y"] - honest[k]
    print(f"| {name} | {honest.select(pl.corr('y', k, method='spearman')).item():.2f} | {e.abs().mean():.3f} | {e.mean():+.3f} |")

NEW = VARS | {"odd": "how unlikely his times are for a human (Allie)"}
rows = []
for (game, player), g in m.group_by(["game", "player"], maintain_order=True):
    share = g["helped"].mean()
    if len(g) >= 10 and g["helped_game"][0] == (share > 0):  # as in think_time.py
        rows.append([game, player, share > 0, share, *variables(g), g["odd"].mean(), *variables(g.with_columns(want=pl.col("ours"), r=pl.col("r_ours")))])
OLD = [f"{c}_ours" for c in VARS]
d = pl.DataFrame(rows, schema=["game", "player", "bad", "share", *NEW, *OLD], orient="row").with_columns(pl.col([*NEW, *OLD]).fill_nan(None))
d = d.with_columns([pl.col(c).fill_null(d.filter(~pl.col("bad"))[c].median()) for c in [*NEW, *OLD]])
where = {str(p): i for i, g in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in g}  # noqa: SIM115
group, bad = np.array([where[p] for p in d["player"]]), d["bad"].to_numpy()
X, O = d.select(list(NEW)).to_numpy(), d.select(OLD).to_numpy()
res = rotate(X, bad, d["player"].to_numpy(), group)
print(f"\n{len(d)} player-games, {(~bad).sum()} honest, {bad.sum()} helped\n\n| Variable, against Allie's expected time | Helped games | Found (of 4) | Same way in unseen group (of 4) | Size there (SD) | |\n|---|---|---:|---:|---:|---|")
for i, (c, text) in enumerate(NEW.items()):
    up = d.filter(pl.col("bad"))[c].mean() > d.filter(~pl.col("bad"))[c].mean()
    print(f"| {text} | {'higher' if up else 'lower'} | {res['found'][i]} | {res['agree'][i]} | {res['unseen'][i]:+.2f} | {'**confirmed**' if res['confirmed'][i] else 'not confirmed'} |")

d = d.with_columns(grp=pl.Series(group), allie=pl.Series(turns(X, bad, group)), ours=pl.Series(turns(O, bad, group)))
credit = pl.read_parquet(f"{D}/real_scores.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", "credit_vs")
j = d.join(credit, on=["game", "player"], how="inner", maintain_order="left").drop_nulls("credit_vs")
g2, b2, C = j["grp"].to_numpy(), j["bad"].to_numpy(), j["credit_vs"].to_numpy()[:, None]
j = j.with_columns(credit=pl.Series(turns(C, b2, g2)), credit_ours=pl.Series(turns(np.c_[C, j.select(OLD).to_numpy()], b2, g2)), credit_allie=pl.Series(turns(np.c_[C, j.select(list(NEW)).to_numpy()], b2, g2)))
NAMES = {"ours": "Time, our own expected time", "allie": "Time, Allie's expected time", "credit": "Credit above expected", "credit_ours": "Credit + time (ours)", "credit_allie": "Credit + time (Allie)"}
PAIRS = (("allie", "ours", "Allie's time against ours"), ("credit_allie", "credit", "What Allie's time adds to credit"), ("credit_allie", "credit_ours", "Credit + time: Allie against ours"))


def report(title, people):
    """people: for each player, (honest scores, helped scores), one column per name."""
    keys = list(NAMES)

    def measure(idx):
        h, v = np.concatenate([people[i][0] for i in idx]), np.concatenate([people[i][1] for i in idx])
        if not len(h) or not len(v):
            return np.full((len(keys), 2), np.nan)
        out = []
        for k in range(len(keys)):
            s = np.sort(h[:, k])
            out.append(((np.searchsorted(s, v[:, k], "left") + np.searchsorted(s, v[:, k], "right")).mean() / 2 / len(s), (v[:, k] > np.quantile(s, 0.95)).mean()))
        return np.array(out) * 100

    whole = measure(range(len(people)))
    boot = np.array([measure(rng.integers(0, len(people), len(people))) for _ in range(2000)])
    print(f"\n### {title}\n| | AUC | Caught, 5% of honest flagged |\n|---|---:|---:|")
    q = np.nanpercentile(boot, [2.5, 97.5], axis=0)
    for i, name in enumerate(NAMES.values()):
        print(f"| {name} | " + " | ".join(f"{whole[i, c]:.0f}% ({q[0, i, c]:.0f}-{q[1, i, c]:.0f})" for c in (0, 1)) + " |")
    for x, y, text in PAIRS:
        i, k = keys.index(x), keys.index(y)
        g, r = whole[i] - whole[k], np.nanpercentile(boot[:, i] - boot[:, k], [2.5, 97.5], axis=0)
        print(f"{text}: AUC {g[0]:+.1f} points ({r[0, 0]:+.1f} to {r[1, 0]:+.1f}); caught {g[1]:+.0f} ({r[0, 1]:+.0f} to {r[1, 1]:+.0f})")


def split(q):
    z = q.select(list(NAMES)).to_numpy()
    b = q["bad"].to_numpy()
    return z[~b], z[b]


assert set(NAMES) <= set(j.columns)
players = j.partition_by("player", maintain_order=True)
print(f"\nOne game at a time: {b2.sum()} helped and {(~b2).sum()} honest games that every score can judge, {len(players)} players")
for title, lo, hi in (("One game, any help", 0, 1), ("One game, help on up to 25% of moves", 0, 0.25)):
    report(title, [split(p.filter(~pl.col("bad") | ((pl.col("share") > lo) & (pl.col("share") <= hi)))) for p in players])
for k in (3, 5):
    people, kinds = [], [0, 0]
    for p in players:
        sides = [np.array([s[rng.permutation(len(s))[:k]].mean(0) for _ in range(40)]) if len(s) >= k else np.empty((0, len(NAMES))) for s in split(p)]
        kinds = [c + (len(s) > 0) for c, s in zip(kinds, sides, strict=True)]
        people.append(tuple(sides))
    report(f"{k} games of a player combined ({kinds[1]} players with helped games, {kinds[0]} with honest ones)", people)

inside = m.join(d.filter(pl.col("bad")).select("game", "player"), on=["game", "player"], how="semi")
sets = [(p["helped"].to_numpy(), np.c_[p["r"].to_numpy(), -p["r"].abs().to_numpy(), p["odd"].to_numpy()]) for p in inside.partition_by("player", maintain_order=True)]


def moves(idx):
    h = np.concatenate([sets[i][0] for i in idx])
    v = np.concatenate([sets[i][1] for i in idx])
    out = []
    for k in range(3):
        s = np.sort(v[~h, k])
        out.append((np.searchsorted(s, v[h, k], "left") + np.searchsorted(s, v[h, k], "right")).mean() / 2 / len(s) * 100)
    return np.array(out)


whole, boot = moves(range(len(sets))), np.array([moves(rng.integers(0, len(sets), len(sets))) for _ in range(1000)])
print(f"\nInside helped games: {inside['helped'].sum()} helped moves against {(~inside['helped']).sum()} of his own (AUC, 50% = guessing)")
for k, name in enumerate(("slower than Allie expects", "closer to what Allie expects", "time unlikely for Allie")):
    lo, hi = np.percentile(boot[:, k], [2.5, 97.5])
    print(f"  {name}: {whole[k]:.0f}% ({lo:.0f}-{hi:.0f})")
j.write_parquet("data/analysis/think_time_allie_games.parquet")
