"""Is Allie 2.2 a better human model than Maia-3 for us? ChessFraud, open players. Written before the results.

    uv run python scripts/analysis/allie_compare.py | tee data/analysis/allie/compare.txt

1. People: games without help. How often is the likeliest move played, and log loss (lower is better)?
2. Cheating: does a helped game look less human? Per game, the average surprise of his moves minus the surprise the model expects.
   Also move by move inside helped games: helped moves against his own.
3. Thinking time (Allie only): how well does it foresee how long people think, against the usual time at this clock?
"Average": the mean of the two models' chances. Same positions for all (from half-move 17, no forced moves). Ranges: 95%, whole players drawn
again 2,000 times. Allie sees the clocks and Maia-3 does not. Neither saw these games in training: they were not played on Lichess.
"""

import json

import numpy as np
import polars as pl
from sklearn.metrics import roc_auc_score

D, rng = "data/analysis/detectors", np.random.default_rng(0)
d = pl.concat([pl.read_parquet(f"{D}/chessfraud.parquet"), pl.read_parquet(f"{D}/human/chessfraud_maia3.parquet")], how="horizontal")
n = len(d)
d = d.join(pl.read_parquet("data/analysis/allie/chessfraud.parquet").rename({"played": "check"}), on=["game", "player", "ply"], how="inner", maintain_order="left")
assert len(d) == n and (d["played"] == d["check"]).all()
MODELS = ("maia3", "allie", "average")
rows = []
for played, a, b in d.select("played", "maia3", "allie").iter_rows():
    a, b = json.loads(a), json.loads(b)
    assert a.keys() == b.keys()
    r = {}
    for name, p in zip(MODELS, (a, b, {m: (a[m] + b[m]) / 2 for m in a}), strict=True):
        q = np.maximum(np.array(list(p.values())), 1e-6)
        r |= {f"{name}_top": max(p, key=p.get) == played, f"{name}_loss": -np.log(max(p[played], 1e-6)), f"{name}_expected": float(-(q * np.log(q)).sum())}
    rows.append(r)
d = pl.concat([d, pl.DataFrame(rows)], how="horizontal")
players = d["player"].unique().sort().to_list()
draws = [rng.choice(players, len(players)) for _ in range(2000)]


def ranges(x, f):
    """95% range of f (row numbers -> numbers) when whole players are drawn again."""
    at = {p: np.flatnonzero(x["player"].to_numpy() == p) for p in players}
    out = np.array([f(np.concatenate([at[p] for p in s])) for s in draws])
    return np.nanpercentile(out, [2.5, 97.5], axis=0)


honest = d.filter(~pl.col("assisted_game"))
print(f"1. People: {len(honest)} moves in {honest['game'].n_unique()} games without help, {honest['player'].n_unique()} players\n")
print("| Model | Exact move | Log loss | Log loss minus Maia-3's (95%) |\n|---|---:|---:|---|")
for m in MODELS:
    gap = (honest[f"{m}_loss"] - honest["maia3_loss"]).to_numpy()
    lo, hi = ranges(honest, lambda i, gap=gap: gap[i].mean())
    print(f"| {m} | {honest[f'{m}_top'].mean():.1%} | {honest[f'{m}_loss'].mean():.3f} | {gap.mean():+.3f} ({lo:+.3f} to {hi:+.3f}) |")

surprise = [(pl.col(f"{m}_loss") - pl.col(f"{m}_expected")).alias(m) for m in MODELS]
games = d.with_columns(surprise).group_by("game", "player", maintain_order=True).agg(pl.col("assisted_game").first(), pl.len(), pl.col(MODELS).mean()).filter(pl.col("len") >= 10)
inside = d.filter(pl.col("assisted_game")).with_columns(surprise)


def table(x, y, label):
    print(f"\n{label}: {int(y.sum())} against {int((~y).sum())}\n\n| Model | AUC | Minus Maia-3's (95%) |\n|---|---:|---|")
    v = x.select(MODELS).to_numpy()

    def gaps(i):
        a = [roc_auc_score(y[i], v[i, k]) if 0 < y[i].sum() < len(i) else np.nan for k in range(3)]
        return [a[k] - a[0] for k in range(3)]

    (lo, hi), whole = ranges(x, gaps), gaps(np.arange(len(y)))
    for k, m in enumerate(MODELS):
        print(f"| {m} | {roc_auc_score(y, v[:, k]):.1%} | {100 * whole[k]:+.1f} points ({100 * lo[k]:+.1f} to {100 * hi[k]:+.1f}) |")


table(games, games["assisted_game"].to_numpy(), "2a. Helped games against honest games (10 moves or more)")
table(inside, inside["helped"].to_numpy(), "2b. Inside helped games: helped moves against his own")

t = honest.filter(pl.col("think") > 0).with_columns(band=((pl.col("clock_after") + pl.col("think")) / 30).cast(pl.Int32), y=pl.col("think").log1p())
centres = np.r_[np.arange(16), 16 * np.exp(np.arange(47) / 7.06)]  # seconds of Allie's 63 time steps
t = t.with_columns(usual=pl.col("y").mean().over("band"), foreseen=pl.Series([float(np.asarray(b) @ np.log1p(centres)) for b in t["think_bins"].to_list()]))
err = {k: (t["y"] - t[k]).abs().to_numpy() for k in ("usual", "foreseen")}
lo, hi = ranges(t, lambda i: err["foreseen"][i].mean() - err["usual"][i].mean())
rank = [t.select(pl.corr("y", k, method="spearman")).item() for k in ("foreseen", "usual")]
print(f"\n3. Thinking time, {len(t)} moves without help (logarithm of seconds)\n   order agreement: Allie {rank[0]:.2f}, usual time at this clock {rank[1]:.2f}")
print(f"   average error: Allie {err['foreseen'].mean():.3f}, usual time {err['usual'].mean():.3f}, difference {err['foreseen'].mean() - err['usual'].mean():+.3f} ({lo:+.3f} to {hi:+.3f})")
