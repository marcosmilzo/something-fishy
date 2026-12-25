"""Does a Strength Score improve when hard moves earn more than obvious ones? Tested on events it has not seen.

    uv run python scripts/analysis/deep_values_pass.py niemann --nodes 300000; uv run python scripts/analysis/human_difficulty.py
    uv run --script scripts/analysis/maia2_predict.py data/analysis/detectors/human/positions.parquet data/analysis/detectors/human/maia2.parquet rapid
    uv run python scripts/analysis/maia3_predict.py data/analysis/detectors/human/positions.parquet data/analysis/detectors/human/maia3.parquet
    uv run python scripts/analysis/strength_score_hard_moves.py

Credit of a move: exp(-loss / 4), loss in win-probability points, as chosen in strength_score_versions.py (not tuned again here).
A human model gives the chance of every move for a player of his rating, so also the credit such a player would earn on average.
  D. extra credit      credit earned minus credit expected; an obvious recapture earns about 0
  E. weighted credit   average credit, where a position counts more when the expected credit is low
Models side by side: Maia-1, Maia-2, Maia-3, Otter, and Regan's formula fitted to masters. Moves outside the engine's best five get the fifth's credit.
All values come from the 300,000-node search, also for the versions without a human model, so that the comparison is fair.
"""

import json
import sys

import numpy as np
import polars as pl

from fishy.baselines.regan import ReganModel, prepare, probabilities

rng = np.random.default_rng(0)
D, K, HUMAN = "data/analysis/detectors", 4, ("maia1", "maia2", "maia3", "otter")


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


d = pl.read_parquet(f"{D}/human/positions.parquet")
for m in HUMAN:
    d = d.with_columns(pl.read_parquet(f"{D}/human/{m}.parquet")[m])
deep = pl.read_parquet(f"{D}/niemann_values_300000.parquet")
shallow = pl.read_parquet(f"{D}/niemann.parquet").select("game", "ply", old_top=pl.col("values").list.first(), old_cp="played_cp", old_rank="rank")
full = len(d)
d = d.join(deep, on=["fen", "played"], how="inner", maintain_order="left").join(shallow, on=["game", "ply"], maintain_order="left")
if len(d) < full:
    if "--partial" not in sys.argv:
        sys.exit(f"deep values for {len(d)} of {full} decisions only; --partial tries the script on those")
    print(f"TRIAL on {len(d)} of {full} decisions")

masters = pl.read_parquet(f"{D}/masters.parquet").filter(pl.col("elo") < 2900)
regan = ReganModel.fit(masters, width=100)
r = d.with_columns(rank=pl.when(pl.col("moves").list.first() == pl.col("played")).then(1).otherwise(0))
p_regan = probabilities(prepare(r).loss, *regan.skill(r["elo"].to_numpy().astype(float)))

rows = {k: np.zeros(len(d)) for k in ("hit", "credit", "loss", "old_credit", *(f"exp_{m}" for m in (*HUMAN, "regan")))}
for i, x in enumerate(d.iter_rows(named=True)):
    v = np.maximum.accumulate(np.maximum(0, wp(x["values"][0]) - wp(x["values"])))  # losses, best first
    c, loss = np.exp(-v / K), max(0.0, float(wp(x["values"][0]) - wp(x["played_cp"])))
    rows["hit"][i], rows["loss"][i], rows["credit"][i] = x["moves"][0] == x["played"], loss, np.exp(-loss / K)
    rows["old_credit"][i] = 1 if x["old_rank"] == 1 else np.exp(-max(0.0, float(wp(x["old_top"]) - wp(x["old_cp"]))) / K)
    for m in HUMAN:
        chance = json.loads(x[m])
        p = np.array([chance.get(u, 0.0) for u in x["moves"]]) / sum(chance.values())
        rows[f"exp_{m}"][i] = p @ c + max(0.0, 1 - p.sum()) * c[-1]
    p = p_regan[i, : len(c)]
    rows["exp_regan"][i] = p @ c + max(0.0, 1 - p.sum()) * c[-1]
d = d.with_columns(**{k: pl.Series(v) for k, v in rows.items()})
MODELS = (*HUMAN, "regan")
d = d.with_columns(**{f"extra_{m}": pl.col("credit") - pl.col(f"exp_{m}") for m in MODELS})
print(f"{len(d)} decisions; best move played {d['hit'].mean():.1%}; average credit {d['credit'].mean():.3f}; expected by "
      + ", ".join(f"{m} {d[f'exp_{m}'].mean():.3f}" for m in MODELS))

ev = pl.read_csv("data/analysis/niemann/events.csv").with_columns(
    year=pl.concat_str("date", "event", separator=" ", ignore_nulls=True).str.extract(r"(20\d\d)\.\d\d\.\d\d").cast(pl.Int64))
w = {m: 1 - pl.col(f"exp_{m}") + 0.02 for m in MODELS}
t = ev.join(d.group_by("event").agg(pl.len().alias("n"), pl.col("hit", "credit", "loss", "old_credit", *(f"extra_{m}" for m in MODELS)).mean(),
                                   **{f"weighted_{m}": (w[m] * pl.col("credit")).sum() / w[m].sum() for m in MODELS}), on="event").sort("event")
assert t["year"].null_count() == 0
year = t["year"].to_numpy()


def held_out(cols, y, groups):
    x, out = np.column_stack([np.ones(len(t)), *[t[c].to_numpy() for c in cols]]), np.full(len(t), np.nan)
    for g in np.unique(groups):
        new = groups == g
        out[new] = x[new] @ np.linalg.lstsq(x[~new], y[~new], rcond=None)[0]
    assert not np.isnan(out).any()
    return out


versions = {"rating alone": ["elo"], "A. best move only": ["hit"], "C. average loss": ["loss"], "B. partial credit, old quick search": ["old_credit"], "B. partial credit": ["credit"],
            "B + rating": ["credit", "elo"]}
for m in MODELS:
    versions |= {f"D. extra credit, {m}": [f"extra_{m}"], f"D + rating, {m}": [f"extra_{m}", "elo"], f"E. weighted credit, {m}": [f"weighted_{m}"]}
versions |= {"Chess.com's own T1": ["t1"], "Chess.com's own T1 + B": ["t1", "credit"]}
one = np.arange(len(t))
for target, label, base in (("event_strength", "Strength Score of the event", ("B. partial credit", "B + rating")), ("overperformance", "Score minus his usual score", ("B. partial credit",))):
    y = t[target].to_numpy()
    i = rng.integers(0, len(y), (4000, len(y)))
    var, total = ((y[i] - y[i].mean(1, keepdims=True)) ** 2).sum(1), ((y - y.mean()) ** 2).sum()
    err = {k: y - held_out(c, y, one) for k, c in versions.items()}
    print(f"\n{label}, {len(y)} events: share explained on unseen events\n\n| Version | One event left out (95%) | One year left out | " + " | ".join(f"Better than {b}? (95%)" for b in base) + " |\n|---|---|---:|" + "---|" * len(base))
    for k, c in versions.items():
        lo, hi = np.percentile(1 - (err[k][i] ** 2).sum(1) / var, [2.5, 97.5])
        cells = []
        for b in base:
            a, z = np.percentile(((err[b][i] ** 2).sum(1) - (err[k][i] ** 2).sum(1)) / var, [2.5, 97.5])
            cells.append("-" if b == k else f"{((err[b] ** 2).sum() - (err[k] ** 2).sum()) / total:+.0%} ({a:+.0%} to {z:+.0%})")
        print(f"| {k} | {1 - (err[k] ** 2).sum() / total:.0%} ({lo:.0%} to {hi:.0%}) | {1 - ((y - held_out(c, y, year)) ** 2).sum() / total:.0%} | " + " | ".join(cells) + " |")
