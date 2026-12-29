"""Peer review, second part: leakage, models on the honest comparison group, newer games, engine repeatability. No locked player.

    uv run python scripts/analysis/review_audit.py | tee data/analysis/review/audit.txt

A. LEAKAGE: are any of the 279 honest players, or of the players of a false alarm test, among those who fitted a correction layer used on them?
B. MODELS ON THE COMPARISON GROUP: real / expected for the engine's first choice (1.00 = right) by rating and by month. Allie was trained on Lichess up to
   August 2026 without July 2026: if it fits months it knows better, honest players' scores on newer games would be higher than the comparison list's.
C. SCORE BY MONTH: the same honest players' single-game scores, month by month.
D. ENGINE: the positions the trial run searched again, against the saved values.
E. COUNT BY MOVES: how the honest score changes with the number of judged moves, and what a count over equal numbers of moves would change.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl
from honest_set_test import IN, larger_set, rounds_complete
from scipy.stats import spearmanr

from fishy.models import verdict as v
from fishy.models.correction import Options
from fishy.models.human_evidence import move_evidence
from fishy.models.player_score import game_scores

D = Path("data/analysis/detectors")


def names(d: pl.DataFrame) -> set[str]:
    return {p.lower() for p in d["player"].cast(pl.String).unique().to_list()}


def main():
    players, _ = rounds_complete()
    honest = {p.lower() for p in players}
    one = pl.concat([pl.read_parquet(D / f"{n}.parquet").select("player", "elo", "part") for n in ("blitz", "strong")])
    fit = names(one.filter(pl.col("part") == "fit"))
    print(f"## A. Leakage\nhonest list: {len(honest)} players; of them in the fitting part of the blitz corrections: {len(honest & fit)}")
    titled_fit = {g["player"].lower() for g in json.loads(Path("data/analysis/titled_tuesday/games.json").read_text()) if g["part"] == "tune"}
    used = {g["player"].lower() for g in json.loads(Path("data/analysis/titled_tuesday_score/games.json").read_text())}
    print(f"titled score test: {len(used)} players; in the part that chose the rating shift of the model check: {len(used & titled_fit)}")

    d = larger_set(players, 5)
    month = d["date"].str.slice(0, 7).to_numpy()
    game = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    first = np.r_[True, game[1:] != game[:-1]]
    who = d.group_by("player", "game", maintain_order=True).len()["player"].to_numpy()
    rating = d["elo"].to_numpy()
    print("\n## B. Real / expected for the engine's first choice on the comparison group")
    per = {}
    for m in v.MODELS:
        o = Options.read(d[m].to_list(), d["moves"].to_list(), d["values"].to_list(), rating, d["clock"].to_numpy(), d["played"].to_list())
        chance = v.chances(o, m, "lichess")
        real, expected = o.first[o.played], o.add(chance * o.first)
        print(f"\n{m}: all {real.sum() / expected.sum():.3f}; by rating " + ", ".join(f"{lo}: {real[g].sum() / expected[g].sum():.3f}" for lo, hi in v.LICHESS_GROUPS for g in [(rating >= lo) & (rating < hi)]))
        print(f"{m}: by month " + ", ".join(f"{x}: {real[month == x].sum() / expected[month == x].sum():.3f}" for x in sorted(set(month))))
        per[m] = game_scores(move_evidence(o, chance), game, int(game[-1]) + 1)
    print("\n## C. Single-game score by month (mean of the two models), average over games")
    single = np.mean([[v.account_score(per[m][:, :, None]) for m in v.MODELS]], 1)[0]
    game_month = month[first]
    for x in sorted(set(game_month)):
        print(f"{x}: {single[game_month == x].mean():+.3f} ({(game_month == x).sum()} games)")

    print("\n## D. Engine repeatability")
    trial = next(Path("data/analysis/judge").glob("lichess_*"))
    name = trial.name.removeprefix("lichess_")
    files = [f for f in (IN / "engine").glob("*.parquet") if f.stem.split("_", 1)[1].lower() == name]
    both = pl.read_parquet(trial / "engine.parquet").join(pl.concat([pl.read_parquet(f) for f in files]), on=["game", "ply"], how="inner")
    same_best = np.mean([a[0] == b[0] for a, b in zip(both["moves"], both["moves_right"], strict=True)])
    gap = np.array([abs(a[0] - b[0]) for a, b in zip(both["values"], both["values_right"], strict=True)])
    print(f"{len(both)} positions searched twice: same first choice {100 * same_best:.1f}%, value differs by {np.median(gap):.0f} centipawns (median), {np.quantile(gap, 0.95):.0f} (95th percentile)")

    print("\n## E. Count by number of moves (10 newest games)")
    mine = [np.flatnonzero(who == p) for p in players]
    size = np.bincount(game)

    def score(i):
        return float(np.mean([v.total(per[m][:, i]) for m in v.MODELS]))

    s, n = np.array([score(i[-10:]) for i in mine]), np.array([size[i[-10:]].sum() for i in mine])
    print(f"judged moves in 10 games: fewest {n.min()}, 10th percentile {np.quantile(n, 0.1):.0f}, median {np.median(n):.0f}, 90th {np.quantile(n, 0.9):.0f}, most {n.max()}; rank link with score {spearmanr(n, s).statistic:+.2f}")
    low, high = n <= np.quantile(n, 0.25), n >= np.quantile(n, 0.75)
    top = np.sort(s)[-28]
    print(f"in the top 10%: quarter with fewest moves {100 * (s[low] >= top).mean():.0f}%, quarter with most {100 * (s[high] >= top).mean():.0f}%")

    def by_moves(target):
        out = []
        for i in mine:
            have = np.cumsum(size[i][::-1])
            k = int(np.argmin(np.abs(have - target))) + 1
            out.append(score(i[-k:]))
        return np.array(out)

    for target in (np.quantile(n, 0.1), np.median(n), np.quantile(n, 0.9)):
        x = by_moves(target)
        print(f"honest players over about {target:.0f} moves: median score {np.median(x):+.2f}, top 10% from {np.sort(x)[-28]:+.2f}")


if __name__ == "__main__":
    main()
