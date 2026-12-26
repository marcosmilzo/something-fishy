"""Help on or off: does reading a game in order catch help better than adding up its moves? ChessFraud, the 32 open players. Written before the
results.

    uv run python scripts/analysis/help_on_off.py | tee data/analysis/help_on_off.txt      # needs think_time.py and allie_predict.py

1. Evidence of each move: how likely is what we see on a helped move, against a move from an honest game? Six variables, combined by logistic
   regression learned on three groups of players and used on the fourth: credit above expected (expected: honest Lichess players), engine's first
   choice or not, how surprising the move is for a human (Allie), time against Allie's expected time, the same times how long the move should take,
   and credit above expected times how much is at stake. Stakes alone are never evidence (docs/detector-design.md, rule 1): in the first run they
   were a variable of their own by mistake, corrected on 2026-12-26 after seeing that run (kept in data/analysis/help_on_off_stakes_alone.txt).
2. Per game, from the same evidence: the plain sum; "no order" (help on some moves, anywhere); "in order" (help comes in runs). The only difference
   between the last two is the order of the moves. Switching habits: a fixed grid, not learned from ChessFraud (fishy.eval.help_series).
Main questions, fixed in advance: does "in order" beat (a) "no order", (b) the plain sum, (c) credit above expected? Above all with light help.
Side question: inside helped games, does it point at the helped moves better than each move's own evidence?
Ranges: 95%, whole players drawn again 2,000 times (models not refitted). Writes data/analysis/help_on_off_moves.parquet and _games.parquet.
"""

import json

import numpy as np
import polars as pl
from detectors_real import D, add_deep, credit, features
from detectors_test import load
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fishy.eval.help_series import read_game

rng = np.random.default_rng(0)
SECONDS = np.r_[np.arange(16), 16 * np.exp(np.arange(47) / 7.06)]  # what Allie's 63 time steps stand for
lichess = add_deep(load("online"), "online")
expected = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0).fit(features(lichess), credit(lichess))
real = add_deep(pl.read_parquet(f"{D}/chessfraud.parquet"), "chessfraud")
real = real.with_columns(pl.col("player").cast(pl.String), above=pl.Series(credit(real) - expected.predict(features(real))), first=pl.col("rank").cast(pl.Float64)).select("game", "player", "ply", "above", "first")
allie = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", "ply", "allie", "think_bins")
m = pl.read_parquet("data/analysis/think_time_moves.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", "ply", "played", "helped", "helped_game", "y", "stakes")
m = m.join(real, on=["game", "player", "ply"], how="inner").join(allie, on=["game", "player", "ply"], how="inner").sort("game", "player", "ply")
P = np.maximum(np.array(m["think_bins"].to_list()), 1e-9)
want = P / P.sum(1, keepdims=True) @ np.log(SECONDS + 0.5)
surprise = []
for played, text in m.select("played", "allie").iter_rows():
    p = json.loads(text)
    q = np.maximum(np.array(list(p.values())), 1e-6)
    surprise.append(-np.log(max(p[played], 1e-6)) + (q * np.log(q)).sum())
m = m.drop("allie", "think_bins").with_columns(surprise=pl.Series(surprise), late=pl.col("y") - pl.Series(want), stakes=pl.col("stakes").fill_null(0)).with_columns(late_hard=pl.col("late") * pl.Series(want - want.mean()))
m = m.with_columns(above_stakes=pl.col("above") * (pl.col("stakes") - pl.col("stakes").mean()))
VARS = ["above", "first", "surprise", "late", "late_hard", "above_stakes"]

share = m.group_by("game", "player").agg(pl.col("helped").cast(pl.Float64).mean().alias("share"), pl.len().alias("n"))
m = m.join(share, on=["game", "player"], maintain_order="left").filter(pl.col("n") >= 10, pl.col("helped_game") == (pl.col("share") > 0))  # odd labels are left out
where = {str(p): i for i, g in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in g}  # noqa: SIM115
group, X, y = np.array([where[p] for p in m["player"]]), m.select(VARS).to_numpy(), m["helped"].to_numpy()
learn = y | ~m["helped_game"].to_numpy()  # helped moves against moves of honest games; own moves in helped games teach nothing here
evidence = np.empty(len(m))
for g in range(4):
    use = learn & (group != g)
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced")).fit(X[use], y[use])  # balanced: the output is log(with help / without)
    evidence[group == g] = model.decision_function(X[group == g])
m = m.with_columns(evidence=pl.Series(evidence))

rows, chance, plain = [], [], []
for (game, player), g in m.group_by(["game", "player"], maintain_order=True):
    e = g["evidence"].to_numpy()
    ordered, on = read_game(e)
    loose, on_loose = read_game(e, order=False)
    chance.append(on)
    plain.append(on_loose)
    rows.append([game, player, g["helped_game"][0], g["share"][0], len(e), e.sum(), loose, ordered])
m = m.with_columns(chance_on=pl.Series(np.concatenate(chance)), chance_no_order=pl.Series(np.concatenate(plain)))
d = pl.DataFrame(rows, schema=["game", "player", "bad", "share", "n", "sum", "no_order", "in_order"], orient="row")
old = pl.read_parquet(f"{D}/real_scores.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", credit="credit_vs")
d = d.join(old, on=["game", "player"], how="inner", maintain_order="left").drop_nulls("credit")
m.write_parquet("data/analysis/help_on_off_moves.parquet")
d.write_parquet("data/analysis/help_on_off_games.parquet")
NAMES = {"credit": "Credit above expected", "sum": "Plain sum of the evidence", "no_order": "Help somewhere, no order", "in_order": "Help in runs, in order"}
players = d.partition_by("player", maintain_order=True)


def auc(v, h):
    s = np.sort(h)
    return (np.searchsorted(s, v, "left") + np.searchsorted(s, v, "right")).mean() / 2 / len(s) * 100


for title, lo, hi in (("Any help", 0, 1), ("Help on up to 25% of moves", 0, 0.25), ("25 to 75%", 0.25, 0.75), ("More than 75%", 0.75, 1)):
    sets = [(p.filter(~pl.col("bad")).select(list(NAMES)).to_numpy(), p.filter(pl.col("bad") & (pl.col("share") > lo) & (pl.col("share") <= hi)).select(list(NAMES)).to_numpy()) for p in players]

    def measure(idx, sets=sets):
        h, v = (np.concatenate([sets[i][k] for i in idx]) for k in (0, 1))
        if not len(h) or not len(v):
            return np.full((len(NAMES), 2), np.nan)
        return np.array([(auc(v[:, k], h[:, k]), (v[:, k] > np.quantile(h[:, k], 0.95)).mean() * 100) for k in range(len(NAMES))])

    whole, boot = measure(range(len(sets))), np.array([measure(rng.integers(0, len(sets), len(sets))) for _ in range(2000)])
    q = np.nanpercentile(boot, [2.5, 97.5], axis=0)
    print(f"\n### {title} ({sum(len(s[1]) for s in sets)} helped, {sum(len(s[0]) for s in sets)} honest games)\n| | AUC | Caught, 5% of honest flagged |\n|---|---:|---:|")
    for k, name in enumerate(NAMES.values()):
        print(f"| {name} | " + " | ".join(f"{whole[k, c]:.0f}% ({q[0, k, c]:.0f}-{q[1, k, c]:.0f})" for c in (0, 1)) + " |")
    for k in (2, 1, 0):
        g, r = whole[3] - whole[k], np.nanpercentile(boot[:, 3] - boot[:, k], [2.5, 97.5], axis=0)
        print(f"In order against {list(NAMES.values())[k].lower()}: AUC {g[0]:+.1f} points ({r[0, 0]:+.1f} to {r[1, 0]:+.1f}); caught {g[1]:+.0f} ({r[0, 1]:+.0f} to {r[1, 1]:+.0f})")

inside = m.filter(pl.col("helped_game"), pl.col("share") < 1)
sets = [(p["helped"].to_numpy(), p.select("evidence", "chance_no_order", "chance_on").to_numpy()) for p in inside.partition_by("player", maintain_order=True)]


def moves(idx):
    h, v = np.concatenate([sets[i][0] for i in idx]), np.concatenate([sets[i][1] for i in idx])
    return np.array([auc(v[h, k], v[~h, k]) for k in range(3)])


whole, boot = moves(range(len(sets))), np.array([moves(rng.integers(0, len(sets), len(sets))) for _ in range(1000)])
print(f"\n### Which moves? Helped moves ({inside['helped'].sum()}) against his own ({(~inside['helped']).sum()}) in games with some help\n| | AUC |\n|---|---:|")
for k, name in enumerate(("Evidence of the move alone", "Chance of help, no order", "Chance of help, in order")):
    lo, hi = np.percentile(boot[:, k], [2.5, 97.5])
    print(f"| {name} | {whole[k]:.0f}% ({lo:.0f}-{hi:.0f}) |")
lo, hi = np.percentile(boot[:, 2] - boot[:, 0], [2.5, 97.5])
print(f"In order against the move alone: {whole[2] - whole[0]:+.1f} points ({lo:+.1f} to {hi:+.1f})")
