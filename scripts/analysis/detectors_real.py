"""Do our detectors work on real cheating? First run on ChessFraud, open players only: the score every new piece has to beat.

    uv run python scripts/analysis/detectors_real.py | tee data/analysis/detectors/real_cheating.txt

Models of honest play are fitted on Lichess rapid players of November 2025 (nobody from ChessFraud), 300,000 nodes like the test set.
Limit: ChessFraud is blitz, the honest group rapid. So the line for "suspicious" is set in two ways:
  transferred   1% of unseen honest Lichess players flagged; we then see how many honest ChessFraud games it really flags
  own           1% or 5% of the honest ChessFraud games flagged (about 400 games, so 1% rests on 4 of them: rough)
--scores-only: only write the score of every game (real_scores.parquet) and stop.
Unit: one player in one game. AUC: chance that a helped game scores above an honest one (50% = useless).
Ranges: 95%, drawing whole players again 1,000 times (models not refitted). Games with help on some moves but labelled honest are left out.
"""

import sys

import numpy as np
import polars as pl
from detectors_test import D, load
from sklearn.ensemble import HistGradientBoostingRegressor

from fishy.baselines.move_evidence import MoveEvidence
from fishy.baselines.regan import ReganModel

rng = np.random.default_rng(0)
METHODS = {"match": "best-move rate", "match_vs": "best-move rate vs expected", "z": "Regan", "db": "move evidence", "credit": "Strength Score", "credit_vs": "credit above expected"}


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def add_deep(d: pl.DataFrame, name: str) -> pl.DataFrame:
    keep = d.drop([c for c in ("values", "played_cp", "best", "rank") if c in d.columns])
    deep = pl.read_parquet(f"{D}/{name}_values_300000.parquet").unique(["fen", "played"])
    out = keep.join(deep, on=["fen", "played"], how="left", maintain_order="left")
    if missing := out["values"].null_count():
        if "--trial" not in sys.argv:
            sys.exit(f"{name}: {missing} of {len(out)} positions still without engine values")
        out = out.filter(pl.col("values").is_not_null())
    return out.with_columns(rank=pl.when(pl.col("moves").list.first() == pl.col("played")).then(1).otherwise(0))


def features(d: pl.DataFrame) -> np.ndarray:
    v = wp([list(x) + [-1000] * (5 - len(x)) for x in d["values"]])
    return np.c_[d["elo"].to_numpy(), v[:, 0], np.maximum(0, v[:, :1] - v[:, 1:]), d["n_legal"].to_numpy()]


def credit(d: pl.DataFrame) -> np.ndarray:
    return np.exp(-np.maximum(0, wp(d["values"].list.first()) - wp(d["played_cp"])) / 4)


def score(d: pl.DataFrame, regan, evidence, tree) -> pl.DataFrame:
    """One row per game and player, one column per detector; games with too few useful moves have no score."""
    c = credit(d)
    basic = d.with_columns(c=pl.Series(c), e=pl.Series(tree.predict(features(d)))).group_by("game", "player", maintain_order=True).agg(
        pl.col("c").mean().alias("credit"), ((pl.col("c") - pl.col("e")).mean() * pl.len().sqrt()).alias("credit_vs"))
    a = regan.score(d, ["game", "player"], min_moves=10).select("game", "player", "z", pl.col("z_mm").alias("match_vs"), pl.col("mm").alias("match"))
    b = evidence.score(d, ["game", "player"]).select("game", "player", pl.col("db_calibrated").alias("db"))
    return basic.join(a, on=["game", "player"], maintain_order="left").join(b, on=["game", "player"], maintain_order="left")


def auc(bad, good):
    both = np.concatenate([bad, good])
    rank = np.searchsorted(np.sort(both), both, "left") / 2 + np.searchsorted(np.sort(both), both, "right") / 2 + 0.5
    return (rank[: len(bad)].sum() - len(bad) * (len(bad) + 1) / 2) / (len(bad) * len(good))


def main():
    honest = add_deep(load("online"), "online")
    who = rng.permutation(honest["player"].unique().sort().to_numpy())
    fit_players = pl.col("player").is_in(list(who[: int(0.6 * len(who))]))
    fit, unseen = honest.filter(fit_players), honest.filter(~fit_players)
    regan, evidence = ReganModel.fit(fit), MoveEvidence.fit(fit)
    tree = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0).fit(features(fit), credit(fit))
    lichess = score(unseen, regan, evidence, tree)
    line = {m: np.quantile(lichess[m], 0.99) for m in METHODS}

    real = add_deep(pl.read_parquet(f"{D}/chessfraud.parquet"), "chessfraud")
    label = real.group_by("game", "player", maintain_order=True).agg(pl.col("assisted_game").first(), pl.col("helped").cast(pl.Float64).mean().alias("share"), pl.col("elo").first())
    s = score(real, regan, evidence, tree).join(label, on=["game", "player"], maintain_order="left")
    odd = (~s["assisted_game"]) & (s["share"] > 0)
    s = s.filter(~odd)
    good, bad = s.filter(~pl.col("assisted_game")), s.filter(pl.col("assisted_game") & (pl.col("share") > 0))
    print(f"Honest group: {fit['player'].n_unique()} players to fit, {len(lichess)} unseen games to set the line")
    print(f"ChessFraud, open players: {len(label)} player-games, {len(s)} with enough useful moves; {len(good)} honest, {len(bad)} helped; {odd.sum()} odd ones left out; ratings {label['elo'].min()}-{label['elo'].max()}")

    s.write_parquet(f"{D}/real_scores.parquet")
    if "--scores-only" in sys.argv:
        return
    kinds = {"all helped games": (0, 1.01), "help on up to 25% of moves": (0, 0.2501), "25-75%": (0.2501, 0.75), "more than 75%": (0.75, 1.01)}
    groups = {k: v for k, v in s.partition_by("player", as_dict=True).items()}
    keys = list(groups)

    def measure(x):
        g, b = x.filter(~pl.col("assisted_game")), x.filter(pl.col("assisted_game") & (pl.col("share") > 0))
        out = {}
        for m in METHODS:
            h = g[m].to_numpy()
            cut1, cut5 = np.quantile(h, 0.99), np.quantile(h, 0.95)
            out[m, "false alarms"] = (h > line[m]).mean()
            for k, (lo, hi) in kinds.items():
                v = b.filter((pl.col("share") > lo) & (pl.col("share") <= hi))[m].to_numpy()
                if len(v):
                    out |= {(m, k, "auc"): auc(v, h), (m, k, "moved"): (v > line[m]).mean(), (m, k, "own 1%"): (v > cut1).mean(), (m, k, "own 5%"): (v > cut5).mean()}
        return out

    point = measure(s)
    draws = [measure(pl.concat([groups[keys[i]] for i in rng.integers(0, len(keys), len(keys))])) for _ in range(1000)]

    def cell(k, digits=0):
        v = [d[k] for d in draws if k in d]
        return f"{point[k]:.{digits}%} ({np.percentile(v, 2.5):.{digits}%}-{np.percentile(v, 97.5):.{digits}%})"

    print("\nHonest ChessFraud games flagged by the line that flags 1% of honest Lichess players:")
    for m, name in METHODS.items():
        print(f"  {name:<28} {cell((m, 'false alarms'), 1)}")
    for k, (lo, hi) in kinds.items():
        n = ((bad["share"] > lo) & (bad["share"] <= hi)).sum()
        print(f"\n### {k} ({n} games)\n| Detector | AUC | caught, 5% of honest games flagged | 1% (rough) | caught with the Lichess line |\n|---|---:|---:|---:|---:|")
        for m, name in METHODS.items():
            print(f"| {name} | {cell((m, k, 'auc'))} | {cell((m, k, 'own 5%'))} | {cell((m, k, 'own 1%'))} | {cell((m, k, 'moved'))} |")
    print("\nGain in AUC over the plain best-move rate, all helped games:")
    for m, name in list(METHODS.items())[1:]:
        k0, k1 = ("match", "all helped games", "auc"), (m, "all helped games", "auc")
        v = [d[k1] - d[k0] for d in draws]
        print(f"  {name:<28} {100 * (point[k1] - point[k0]):+.1f} points ({100 * np.percentile(v, 2.5):+.1f} to {100 * np.percentile(v, 97.5):+.1f})")


if __name__ == "__main__":
    main()
