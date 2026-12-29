"""After the change to counting by moves (peer review): does an honest player's place still depend on the length of the games? No new computing.

    uv run python scripts/analysis/count_by_moves_check.py | tee data/analysis/review/count_by_moves.txt

279 honest Lichess players, newest 10 and 25 games, each counted against the OTHER 278 as the command does (configs/frozen/honest.json). Shown: the share in the
top 10% (at most 28 higher) by the quarter of judged moves and by rating, and the same for honest Chess.com players of earlier tests. About 10% is right.
For comparison also the replaced way (the others' score over the same number of GAMES), and how strongly a player's place goes with his number of
moves (rank link between the share of honest players above him and his moves; 0 is fair). No pass mark. The honest list is also the comparison group, so this shows fairness across groups, not a new false alarm rate.
"""

from pathlib import Path

import numpy as np
import polars as pl
import titled_tuesday_score as saved
from honest_set_test import larger_set, rounds_complete
from scipy.stats import spearmanr

from fishy.models import verdict as v
from fishy.models.correction import Options
from fishy.models.human_evidence import move_evidence
from fishy.models.player_score import game_scores


def main():
    players, _ = rounds_complete()
    d = larger_set(players, 5)
    game = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    who = d.group_by("player", "game", maintain_order=True).len()["player"].to_numpy()
    size = np.bincount(game)
    rating = d.group_by("player", maintain_order=True).agg(pl.col("elo").mean())["elo"].to_numpy()
    mine = [np.flatnonzero(who == p) for p in players]
    per = {}
    for m in v.MODELS:
        o = Options.read(d[m].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        per[m] = game_scores(move_evidence(o, v.chances(o, m, "lichess")), game, int(game[-1]) + 1)

    for games in (10, 25):
        moves = np.array([size[i[-games:]].sum() for i in mine])
        score = np.array([np.mean([v.total(per[m][:, i[-games:]]) for m in v.MODELS]) for i in mine])
        higher = np.array([(np.delete(v.honest("main", moves[k]), k) > score[k]).sum() for k in range(len(mine))])
        top = higher <= 28
        quarter = np.searchsorted(np.quantile(moves, [0.25, 0.5, 0.75]), moves)
        print(f"\n## Newest {games} games: in the top 10%, all {100 * top.mean():.0f}%")
        print("by judged moves, fewest quarter to most: " + ", ".join(f"{100 * top[quarter == q].mean():.0f}%" for q in range(4)))
        others = [np.delete(score, k) for k in range(len(mine))]
        before = np.array([(o > x).sum() for o, x in zip(others, score, strict=True)])
        print("same quarters, replaced way (same number of games): " + ", ".join(f"{100 * (before <= 28)[quarter == q].mean():.0f}%" for q in range(4)))
        print(f"place against moves (rank link): {spearmanr(moves, higher).statistic:+.2f} now, {spearmanr(moves, before).statistic:+.2f} before")
        print("by rating: " + ", ".join(f"{lo}: {100 * top[(rating >= lo) & (rating < hi)].mean():.0f}%" for lo, hi in v.LICHESS_GROUPS))

    print("\n## Honest Chess.com players, 10 games, in the top 10%")
    for name, folder in (("titled", "titled_tuesday_score"), ("ordinary 1200 to 2399", "chesscom_ordinary_middle"), ("ordinary 400 to 1199", "chesscom_ordinary_score")):
        a, b = (pl.read_parquet(f"data/analysis/{folder}/players_{m}.parquet") for m in v.MODELS)
        assert a["player"].to_list() == b["player"].to_list()
        open_moves = dict(saved.load_all(Path(f"data/analysis/{folder.replace('_middle', '_score')}")).group_by("player").len().iter_rows())
        value = ((a["with order"] + b["with order"]) / 2).to_numpy()
        top = np.array([v.scored_higher(x, "main", open_moves[p])[0] <= 28 for p, x in zip(a["player"], value, strict=True)])
        for g in sorted(a["group"].unique().to_list()):
            use = (a["group"] == g).to_numpy()
            print(f"{name}, group {g}: {top[use].sum()} of {use.sum()} = {100 * top[use].mean():.0f}%")


if __name__ == "__main__":
    main()
