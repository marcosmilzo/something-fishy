"""Do the corrected human models make the critical-moment test and the "fails enough?" check better? ChessFraud, the 32 open players (blitz).

    uv run python scripts/analysis/critical_corrected.py | tee data/analysis/correction/critical.txt        # needs correction_blitz.py choose
    uv run python scripts/analysis/help_starts.py --stakes allie_corrected                                 # then the test of help starts, per version

Writes data/analysis/correction/chessfraud_stakes.parquet: stakes of every judged position from Allie and Maia-3, as they are and corrected
with the layers fitted on honest Lichess blitz players. The layers never saw ChessFraud.

Reading, fixed before the run (2026-12-27):
1. Honest games: points lost at hard moments (stakes of 5 or more) / expected. Right if 1.00 is inside the range. ChessFraud's volunteers are other
   people, on another day, so a miss can also mean that their ratings are not comparable.
2. Score of a game = (expected - lost) at its hard moments, added up, divided by the root of their number. AUC between helped and honest games, on the
   games that have a hard moment in all four versions. Another version is better than Maia-3 as it is (used until now) only if the range of the
   difference is above zero.
Losses: a move outside the engine's five counts as the fifth. Ranges: 95%, whole players drawn again 2,000 times.
"""

from pathlib import Path

import numpy as np
import polars as pl

from fishy.models.correction import Correction, Options

KEYS, HARD, OUT = ["game", "player", "ply"], 5.0, Path("data/analysis/correction")
rng = np.random.default_rng(0)
allie = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select(*KEYS, "allie")
d = pl.read_parquet("data/tables/chessfraud_moves.parquet").filter(pl.col("skipped").is_null()).join(allie, on=KEYS, how="left", maintain_order="left").sort(KEYS)
gone = d.filter(pl.col("allie").is_null() | pl.col("maia3").is_null() | pl.col("clock_before").is_null()).height
d = d.drop_nulls(["allie", "maia3", "clock_before"])
print(f"{len(d)} judged positions of {d['player'].n_unique()} players, {gone} left out for a missing model answer or clock")
names = {}
for model in ("maia3", "allie"):
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock_before"].to_numpy(), d["played"].to_list())
    names[model], names[f"{model}_corrected"] = o.stakes(), o.stakes(Correction.load(Path(f"models/correction/blitz_{model}.json")).chances(o))
d = d.with_columns(real=pl.Series(o.cost[o.played]), **{f"stakes_{k}": pl.Series(v) for k, v in names.items()})
assert np.abs(d["stakes_maia3"] - d["stakes"]).max() < 1e-6, "not the same stakes as in the table"
d.select(*KEYS, "real", *[f"stakes_{k}" for k in names]).write_parquet(OUT / "chessfraud_stakes.parquet")

share = pl.col("helped").cast(pl.Float64).mean().over("game", "player")
d = d.filter(pl.col("helped_game") | (share == 0))
people = d["player"].unique().sort().to_list()
draws = rng.multinomial(len(people), np.ones(len(people)) / len(people), 2000).astype(float)
print("\n1. Points lost at hard moments / expected\n| Stakes from | Honest games | Own moves in helped games | Helped moves |\n|---|---:|---:|---:|")
scores = None
for k in names:
    h = d.filter(pl.col(f"stakes_{k}") >= HARD)
    row = []
    for s in (h.filter(~pl.col("helped_game")), h.filter(pl.col("helped_game") & ~pl.col("helped")), h.filter("helped")):
        who = np.array([people.index(p) for p in s["player"]])
        r, w = np.bincount(who, s["real"], len(people)), np.bincount(who, s[f"stakes_{k}"], len(people))
        b = (draws @ r) / (draws @ w)
        row.append(f"{r.sum() / w.sum():.2f} ({np.percentile(b, 2.5):.2f} to {np.percentile(b, 97.5):.2f}), {len(s)}")
    print(f"| {k} | " + " | ".join(row) + " |")
    g = h.group_by("game", "player").agg(pl.col("helped_game").first(), ((pl.col(f"stakes_{k}") - pl.col("real")).sum() / pl.len().sqrt()).alias(k))
    scores = g if scores is None else scores.join(g.drop("helped_game"), on=["game", "player"])
scores = scores.sort("game", "player")
y, who = scores["helped_game"].to_numpy(), np.array([people.index(p) for p in scores["player"]])
wins = {}
for k in names:  # helped game above honest game, added up per pair of players, so that drawing players again is quick
    s = scores[k].to_numpy()
    a, b = s[y], s[~y]
    pair = (a[:, None] > b) + 0.5 * (a[:, None] == b)
    m = np.zeros((len(people), len(people)))
    np.add.at(m, (who[y][:, None], who[~y][None]), pair)
    wins[k] = m
bad, good = np.bincount(who[y], minlength=len(people)), np.bincount(who[~y], minlength=len(people))
auc = {k: ((draws @ m) * draws).sum(1) / ((draws @ bad) * (draws @ good)) for k, m in wins.items()}
print(f"\n2. AUC between {y.sum()} helped and {(~y).sum()} honest games\n| Stakes from | AUC | Against Maia-3 as it is (points) |\n|---|---:|---:|")
for k, m in wins.items():
    v = 100 * (auc[k] - auc["maia3"])
    x = m.sum() / (bad.sum() * good.sum())
    print(f"| {k} | {x:.1%} ({np.percentile(auc[k], 2.5):.0%} to {np.percentile(auc[k], 97.5):.0%}) | {100 * (x - wins['maia3'].sum() / (bad.sum() * good.sum())):+.1f} ({np.percentile(v, 2.5):+.1f} to {np.percentile(v, 97.5):+.1f}) |")
