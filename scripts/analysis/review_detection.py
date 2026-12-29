"""Peer review: what does the FINISHED score (mean of the two models, counted against honest players) notice? Never measured in this form until now.

    uv run python scripts/analysis/review_detection.py | tee data/analysis/review/detection.txt

279 honest Lichess players, their newest 10 and 25 games; made-up help in the last half of them, the ten cases of all earlier tests. The helper chooses once
with Allie and once with Maia-3 (averaged), and both detectors judge the same games. A helped account is counted against the OTHER 278 honest players over
about as many judged moves, as the command does since the review.
Also the other way round: help only in the OLDER half (a player who has stopped), since the score assumes help lasts to the newest game.
"Noticed": at most 3 of them score higher (about the top 1%); also shown, at most 28 (the top 10%).
No pass mark: added for the review, on players used many times before. Limits: made-up help from our own engine; help runs to the latest game.
"""

import numpy as np
import player_score_few_moves as few
from honest_set_test import CASES, DRAWS, SCORES, larger_set, rounds_complete

from fishy.models import verdict as v
from fishy.models.player_score import account_score

MODELS = ("allie", "maia3")


def main():
    players, _ = rounds_complete()
    d, main_score = larger_set(players, 5), SCORES[0]
    sets = {}
    for chooser in MODELS:
        for detector in MODELS:
            few.MODEL, few.OTHER = detector, chooser
            sets[chooser, detector] = few.Set(d)
    s = sets["allie", "allie"]
    index = [np.flatnonzero(s.who == p) for p in players]
    own = {m: sets[m, m].scores(sets[m, m].table[:, 0])[main_score] for m in MODELS}

    size = np.bincount(sets["allie", "allie"].gid, weights=sets["allie", "allie"].open).astype(int)  # judged moves per game
    listed = {}

    def people(per, games):
        return np.array([np.mean([account_score(per[m][:, None, i[-games:]])[0] for m in MODELS]) for i in index])

    def others(games):
        """For each player: the other 278 honest players' scores over about as many moves as his (the finished count)."""
        if games not in listed:
            listed[games] = [np.delete(v.honest("main", size[i[-games:]].sum()), k) for k, i in enumerate(index)]
        return listed[games]

    def table(last, games, when):
        print(f"\n## {games} games, help in {when} half\n| Help | at most 3 honest higher (%) | at most 28 higher (%) |\n|---|---:|---:|")
        totals = []
        for n, c in enumerate(CASES):
            top, tenth = 0.0, 0.0
            for chooser in MODELS:
                for draw in range(DRAWS):
                    x = {}
                    for m in MODELS:
                        few.rng = np.random.default_rng((n, MODELS.index(chooser), draw))  # the same help for both detectors
                        helped = sets[chooser, m].scores(sets[chooser, m].helped(*c))[main_score]
                        x[m] = np.where(last, helped, own[m])
                    higher = np.array([(o > s).sum() for o, s in zip(others(games), people(x, games), strict=True)])
                    top += 100 * (higher <= 3).mean() / (DRAWS * 2)
                    tenth += 100 * (higher <= 28).mean() / (DRAWS * 2)
            totals.append((top, tenth))
            print(f"| {c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'} | {top:.0f} | {tenth:.0f} |")
        a, b = np.mean(totals, 0)
        print(f"| **average of the ten** | **{a:.0f}** | **{b:.0f}** |")

    for games in (10, 25):
        for when in ("the newest", "the OLDER"):
            helped_games = np.zeros(len(s.who), bool)
            for i in index:
                mine = i[-games:]
                half = len(mine) // 2
                helped_games[mine[-half:] if when == "the newest" else mine[:half]] = True
            table(helped_games, games, when)


if __name__ == "__main__":
    main()
