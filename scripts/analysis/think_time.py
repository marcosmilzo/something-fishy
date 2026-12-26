"""Does thinking time give away engine help? ChessFraud, the 32 open players.

    uv run python scripts/analysis/think_time.py | tee data/analysis/think_time.txt

1. Honest Lichess blitz players (3+0 and 5+0, trusted, computers removed) teach a model how long a move normally takes, from the clock, the rating
   and how hard Maia-3 finds the position. Half of the players fit it, the other half check it. Engine values are not used.
2. Per ChessFraud game, eight variables, fixed before looking at any result (VARS below), go through the rotation rule of docs/patterns.md.
3. One time score: logistic regression on the eight, learned on three groups of players, used on the fourth. Alone, and added to credit above expected.
Lichess stores whole seconds, so ChessFraud's clocks are cut to whole seconds too. Moves from ply 16 on with a Maia-3 prediction, 10 or more per game.
Ranges: 95%, drawing whole players again 2,000 times (models not refitted). Limit: another site, volunteers, hints from a built-in plugin.
"""

import json

import chess
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fishy.eval.patterns import rotate

rng, D = np.random.default_rng(0), "data/analysis/detectors"
VARS = {"level": "slower than expected on average", "spread": "how uneven his extra time is", "follows": "slows down when a move is hard (slope)",
        "instant": "share of moves within 1 second", "easy": "extra time on obvious moves (Maia-3 80% or more)", "hard": "extra time when much is at stake, minus the rest",
        "memory": "slow or fast moves come in runs", "quality": "more time goes with better moves (correlation)"}


def seconds(d, inc=0.0):
    return np.clip(np.floor(d["clock_before"].to_numpy()) - np.floor(d["clock_after"].to_numpy()) + inc, 0, None)


def position(d, base):
    rows = []
    for fen, p in d.select("fen", "maia3").iter_rows():
        q = json.loads(p)
        v = np.array(sorted(q.values(), reverse=True))
        b, best = chess.Board(fen), chess.Move.from_uci(max(q, key=q.get))
        rows.append((v[0], v[1] if len(v) > 1 else 0, -(v[v > 0] * np.log(v[v > 0])).sum(), len(v), b.is_check(), b.is_capture(best), chess.popcount(b.occupied)))
    return np.c_[np.array(rows, float), d["clock_before"].to_numpy(), d["ply"].to_numpy(), d["elo"].to_numpy(), base]


def auc(v, h):
    return ((v[:, None] > h).mean() + (v[:, None] >= h).mean()) / 2


b = pl.concat([pl.read_parquet(f"{D}/blitz.parquet"), pl.read_parquet(f"{D}/human/blitz_maia3.parquet")], how="horizontal")
b = b.filter(pl.col("event").is_in(["180+0", "300+0"]), pl.col("clock_before") >= pl.col("clock_after"))
x, y, fit = position(b, b["event"].str.head(3).cast(pl.Float64).to_numpy()), np.log(seconds(b) + 0.5), (b["part"] == "fit").to_numpy()
model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, min_samples_leaf=60, random_state=0).fit(x[fit], y[fit])
e = model.predict(x[~fit])
print(f"Expected time: fitted on {b.filter(fit)['player'].n_unique()} honest Lichess players, checked on {b.filter(~fit)['player'].n_unique()} others: explains {1 - ((y[~fit] - e) ** 2).sum() / ((y[~fit] - y[~fit].mean()) ** 2).sum():.0%} of the differences (log seconds), average error {(y[~fit] - e).mean():+.3f}")

m = pl.read_parquet("data/tables/chessfraud_moves.parquet").filter(pl.col("ply") >= 16, pl.col("maia3").is_not_null(), pl.col("clock_before") >= pl.col("clock_after")).sort("game", "player", "ply")
xm = position(m, np.full(len(m), 300.0))
t = seconds(m)
want = model.predict(xm)
m = m.with_columns(t=pl.Series(t), y=pl.Series(np.log(t + 0.5)), want=pl.Series(want), top=pl.Series(xm[:, 0])).with_columns(r=pl.col("y") - pl.col("want"))


def variables(g):
    r, w, yy = g["r"].to_numpy(), g["want"].to_numpy(), g["y"].to_numpy()
    easy, hard = g["top"].to_numpy() >= 0.8, (g["stakes"].fill_null(0) >= 5).to_numpy()
    lost = g["lost"].to_numpy().astype(float)
    ok = np.isfinite(lost)

    def cor(a, c):
        return np.corrcoef(a, c)[0, 1] if len(a) >= 8 and np.std(a) > 0 and np.std(c) > 0 else np.nan

    return [r.mean(), r.std(), np.polyfit(w, yy, 1)[0] if np.std(w) > 0 else np.nan, (g["t"] <= 1).mean(), r[easy].mean() if easy.sum() >= 3 else np.nan,
            r[hard].mean() - r[~hard].mean() if hard.sum() >= 3 and (~hard).sum() >= 3 else np.nan, cor(r[:-1], r[1:]), -cor(r[ok], lost[ok])]


rows = []
for (game, player), g in m.group_by(["game", "player"], maintain_order=True):
    share = g["helped"].mean()
    if len(g) >= 10 and g["helped_game"][0] == (share > 0):  # odd labels are left out
        rows.append([game, player, share > 0, share, len(g), *variables(g)])
d = pl.DataFrame(rows, schema=["game", "player", "bad", "share", "n", *VARS], orient="row").with_columns(pl.col(list(VARS)).fill_nan(None))
print(f"\nChessFraud: {len(d)} player-games, {(~d['bad']).sum()} honest, {d['bad'].sum()} helped; missing values filled with the honest median:", {c: d[c].null_count() for c in VARS if d[c].null_count()})
d = d.with_columns([pl.col(c).fill_null(d.filter(~pl.col("bad"))[c].median()) for c in VARS])
own = m.join(d.select("game", "player", "bad"), on=["game", "player"])
print("\nTime compared with an honest Lichess player in the same kind of position (1.00 = as expected), by how obvious the move is:")
for name, k in (("obvious (Maia-3 80%+)", pl.col("top") >= 0.8), ("in between", (pl.col("top") < 0.8) & (pl.col("top") >= 0.4)), ("open choice (below 40%)", pl.col("top") < 0.4)):
    z = own.filter(k)
    cells = [z.filter(~pl.col("bad")), z.filter(pl.col("bad") & ~pl.col("helped")), z.filter(pl.col("bad") & pl.col("helped"))]
    print(f"  {name:25} " + "  ".join(f"{lab} {np.exp(c['r'].mean()):.2f} ({len(c)})" for lab, c in zip(("honest games", "helped games: own moves", "helped moves"), cells)))

where = {str(p): i for i, g in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in g}  # noqa: SIM115
group = np.array([where[p] for p in d["player"]])
bad, who, X = d["bad"].to_numpy(), d["player"].to_numpy(), d.select(list(VARS)).to_numpy()
res = rotate(X, bad, who, group)
print("\n| Variable | Helped games higher or lower | Found (of 4) | Same way in unseen group (of 4) | Size there (SD) | |\n|---|---|---:|---:|---:|---|")
for i, (c, text) in enumerate(VARS.items()):
    up = d.filter(pl.col("bad"))[c].mean() > d.filter(~pl.col("bad"))[c].mean()
    print(f"| {text} | {'higher' if up else 'lower'} | {res['found'][i]} | {res['agree'][i]} | {res['unseen'][i]:+.2f} | {'**confirmed**' if res['confirmed'][i] else 'not confirmed'} |")


def turns(z, label, grp):
    out = np.empty(len(z))
    for g in np.unique(grp):
        clf = make_pipeline(StandardScaler(), LogisticRegression(alpha=10, class_weight="balanced")).fit(z[grp != g], label[grp != g])
        out[grp == g] = clf.decision_function(z[grp == g])
    return out


credit = pl.read_parquet(f"{D}/real_scores.parquet").with_columns(pl.col("player").cast(pl.String)).select("game", "player", "match", "credit_vs")
j = d.with_columns(time=pl.Series(turns(X, bad, group)), grp=pl.Series(group)).join(credit, on=["game", "player"], how="inner", maintain_order="left").drop_nulls("credit_vs")
g2, b2, C = j["grp"].to_numpy(), j["bad"].to_numpy(), j["credit_vs"].to_numpy()[:, None]
j = j.with_columns(credit_only=pl.Series(turns(C, b2, g2)), both=pl.Series(turns(np.c_[C, j.select(list(VARS)).to_numpy()], b2, g2)))
NAMES = {"time": "Time score alone", "credit_only": "Credit above expected", "both": "Credit + time"}
people = [p for p in j.partition_by("player")]
again = [pl.concat([people[i] for i in rng.integers(0, len(people), len(people))]) for _ in range(2000)]


def measure(q, c, lo, hi):
    h, v = q.filter(~pl.col("bad"))[c].to_numpy(), q.filter(pl.col("bad") & (pl.col("share") > lo) & (pl.col("share") <= hi))[c].to_numpy()
    return (auc(v, h), (v > np.quantile(h, 0.95)).mean()) if len(h) and len(v) else (np.nan, np.nan)


alone = turns(X, bad, group)
print(f"\nTime score alone on all {len(d)} games: AUC {auc(alone[bad], alone[~bad]):.0%}")
for label, lo, hi in (("all helped games", 0, 1), ("help on up to 25% of moves", 0, 0.25), ("25-75%", 0.25, 0.75), ("more than 75%", 0.75, 1)):
    print(f"\n### {label} ({j.filter(pl.col('bad') & (pl.col('share') > lo) & (pl.col('share') <= hi)).height} games, {(~j['bad']).sum()} honest)\n| | AUC | caught, 5% of honest games flagged |\n|---|---:|---:|")
    boot = {c: np.array([measure(q, c, lo, hi) for q in again]) for c in NAMES}
    for c, name in NAMES.items():
        p, q = measure(j, c, lo, hi), np.nanpercentile(boot[c], [2.5, 97.5], axis=0)
        print(f"| {name} | " + " | ".join(f"{p[k]:.0%} ({q[0, k]:.0%}-{q[1, k]:.0%})" for k in (0, 1)) + " |")
    p, q = np.subtract(measure(j, "both", lo, hi), measure(j, "credit_only", lo, hi)) * 100, np.nanpercentile(boot["both"] - boot["credit_only"], [2.5, 97.5], axis=0) * 100
    print(f"Gain from time: AUC {p[0]:+.1f} points ({q[0, 0]:+.1f} to {q[1, 0]:+.1f}); caught {p[1]:+.0f} ({q[0, 1]:+.0f} to {q[1, 1]:+.0f})")
j.write_parquet("data/analysis/think_time_games.parquet")
