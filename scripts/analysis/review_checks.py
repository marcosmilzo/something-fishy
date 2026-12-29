"""Peer review before the final test: is the count fair, and do the parts of the score earn their place? Only data used before; no locked player.

    uv run python scripts/analysis/review_checks.py | tee data/analysis/review/checks.txt

A. FAIRNESS OF THE COUNT, 279 honest Lichess players, newest 10 and 25 games: score by rating, link with the number of moves, and whether the same honest
   players score high again (odd against even games).
B. OVERFITTING: the score with simpler parts and with other settings. Each version scores the honest players and the 200 marked accounts (10 games each) and
   is judged by AUC (marked against honest) and by the share of marked accounts above all but 3 honest players. A part that changes little does not earn
   its place; a setting that changes much would be a danger. A mark is a noisy label.
C. CHESS.COM: how often honest Chess.com players land in the honest Lichess players' top 10% (should be about 10%).
Added for the review; it sets no pass mark and changes nothing by itself.
"""

from pathlib import Path

import numpy as np
import polars as pl
import titled_tuesday_score as score
from honest_set_test import larger_set, rounds_complete
from scipy.stats import spearmanr

from fishy.eval import help_series
from fishy.models import human_evidence as he
from fishy.models import verdict as v
from fishy.models.correction import Options
from fishy.models.player_score import account_score, game_scores

BASE = {"SHARING": he.SHARING, "MODEL_WRONG": he.MODEL_WRONG, "OWN_CHOICE": he.OWN_CHOICE, "SHARES": help_series.SHARES, "STAYS": help_series.STAYS}


class Data:
    def __init__(self, d: pl.DataFrame):
        d = d.sort("player", "date", "time", "game", "ply")
        self.game = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
        g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first(), pl.len())
        self.who, self.elo, self.moves = g["player"].to_numpy(), g["elo"].to_numpy(), g["len"].to_numpy()
        self.players = list(dict.fromkeys(self.who))
        self.mine = [np.flatnonzero(self.who == p) for p in self.players]
        self.o, self.chance = {}, {}
        for m in v.MODELS:
            self.o[m] = Options.read(d[m].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
            self.chance[m] = v.chances(self.o[m], m, "lichess")

    def per_game(self, order=True):
        return {m: game_scores(he.move_evidence(self.o[m], self.chance[m]), self.game, len(self.who), order) for m in v.MODELS}

    def people(self, per, games=10, how="account", models=v.MODELS, pick=None):
        out = []
        for i in self.mine:
            i = i[-games:] if pick is None else i[pick]
            out.append(np.mean([v.total(per[m][:, i]) if how == "account" else float(account_score(per[m][:, i].sum(1, keepdims=True)[:, None, :])[0]) / len(i) for m in models]))
        return np.array(out)


def auc(a, b):
    return float(((a[:, None] > b) + 0.5 * (a[:, None] == b)).mean())


def main():
    players, _ = rounds_complete()
    honest = Data(larger_set(players, 5))
    marked = Data(score.load_all(Path("data/analysis/marked_score")))
    base_h, base_m = honest.per_game(), marked.per_game()

    print("## A. Is the count fair? 279 honest Lichess players")
    rating = np.array([honest.elo[i].mean() for i in honest.mine])
    for n in (10, 25):
        s = honest.people(base_h, n)
        moves = np.array([honest.moves[i[-n:]].sum() for i in honest.mine])
        top = np.sort(s)[-28]
        print(f"\nNewest {n} games. Link with rating {spearmanr(rating, s).statistic:+.2f}, with number of moves {spearmanr(moves, s).statistic:+.2f}")
        print("| Rating | Players | Median score | In the top 10% of all |\n|---|---:|---:|---:|")
        for lo, hi in v.LICHESS_GROUPS:
            g = (rating >= lo) & (rating < hi)
            print(f"| {lo} to {min(hi, 3200) - 1} | {g.sum()} | {np.median(s[g]):+.2f} | {(s[g] >= top).sum()} = {100 * (s[g] >= top).mean():.0f}% |")
    odd, even = honest.people(base_h, pick=slice(0, None, 2)), honest.people(base_h, pick=slice(1, None, 2))
    both = ((odd >= np.quantile(odd, 0.9)) & (even >= np.quantile(even, 0.9))).sum()
    print(f"\nSame player, odd against even games: rank link {spearmanr(odd, even).statistic:+.2f}; in the top 10% both times: {both} players (chance alone: {len(odd) * 0.01:.0f})")

    print("\n## B. Do the parts earn their place? (10 games)\n| Version | AUC, marked against honest (%) | Marked above all but 3 honest (%) | Same ranking of honest players as ours |\n|---|---:|---:|---:|")
    ours = honest.people(base_h)

    def row(name, h, m):
        print(f"| {name} | {100 * auc(m, h):.1f} | {100 * (m > np.sort(h)[-4]).mean():.1f} | {spearmanr(ours, h).statistic:.2f} |")

    row("**ours**", ours, marked.people(base_m))
    for m in v.MODELS:
        row(f"only {m}", honest.people(base_h, models=(m,)), marked.people(base_m, models=(m,)))
    row("moves not read in order", honest.people(honest.per_game(False)), marked.people(marked.per_game(False)))
    row("games simply averaged, no 'help started at some game'", honest.people(base_h, how="mean"), marked.people(base_m, how="mean"))
    changes = {"engine choices: only near-equal moves (0.5)": {"SHARING": (0.5,)}, "engine choices: loose (5)": {"SHARING": (5.0,)},
               "floors five times smaller": {"MODEL_WRONG": 0.002, "OWN_CHOICE": 0.004}, "floors five times larger": {"MODEL_WRONG": 0.05, "OWN_CHOICE": 0.10},
               "help on few moves only": {"SHARES": (0.1,)}, "help on most moves only": {"SHARES": (0.9,)}, "short runs only": {"STAYS": (0.5,)}, "long runs only": {"STAYS": (0.97,)}}
    for name, change in changes.items():
        for k, x in change.items():
            setattr(he if hasattr(he, k) else help_series, k, x)
        row(name, honest.people(honest.per_game()), marked.people(marked.per_game()))
        for k, x in BASE.items():
            setattr(he if hasattr(he, k) else help_series, k, x)

    print("\n## C. Honest Chess.com players against the honest Lichess list (top 10% should hold about 10%)\n| Players | Number | In the top 10% |\n|---|---:|---:|")
    top = np.sort(v.honest("main", 10))[-28]
    for name, folder in (("titled, Titled Tuesday", "titled_tuesday_score"), ("ordinary 1200 to 2399", "chesscom_ordinary_middle"), ("ordinary, tested groups", "chesscom_ordinary_score")):
        a, b = (pl.read_parquet(f"data/analysis/{folder}/players_{m}.parquet") for m in v.MODELS)
        assert a["player"].to_list() == b["player"].to_list()
        for g in sorted(a["group"].unique().to_list()):
            x = ((a["with order"] + b["with order"]) / 2).filter(a["group"] == g).to_numpy()
            print(f"| {name}, group {g} | {len(x)} | {(x >= top).sum()} = {100 * (x >= top).mean():.0f}% |")


if __name__ == "__main__":
    main()
