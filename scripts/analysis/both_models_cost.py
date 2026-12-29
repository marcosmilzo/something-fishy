"""If a player is pointed at only when Allie AND Maia-3 are both above their 1% line, how much made-up help do we miss? docs/player-score.md

    uv run python scripts/analysis/both_models_cost.py | tee data/analysis/honest_set/both_models.txt

Why: the two models largely point at different honest players, so asking for both lowers false alarms (line_overlap.py). The price was not measured
(owner's decision still open, 2026-12-29).
Players and lines: the 279 honest Lichess players of honest_line.py, the same 10 games each, help in the last 5, each player's own 1% line made without him.
Help: the same ten cases. The difference to honest_line.py: here BOTH detectors judge the SAME helped games (there each model's helper chose with the other
model). So the helper is run twice, once choosing with Allie and once with Maia-3, and the two runs are averaged. A detector judged against its own helper
sees it more easily, so each single model is once on the easy and once on the hard side.
Reading, fixed before the run (2026-12-29): no pass mark, it informs the owner's decision. Shown: players noticed by Allie alone, Maia-3 alone, both, at least
one; and what "both" keeps of the better single model. Honest players above the lines are counted next to it.
Limits: made-up help from our own engine; trusted is not proven honest; few honest alarms, so the false alarm side is rough.
"""

import numpy as np
import player_score_few_moves as few
import polars as pl
from honest_line import IN
from honest_set_test import CASES, DRAWS, SCORES, larger_set, rounds_complete

from fishy.models.player_score import account_score

MODELS, NAMES = ("allie", "maia3"), {"allie": "Allie", "maia3": "Maia-3"}


def main():
    players, complete = rounds_complete()
    assert complete > 4
    d, main_score = larger_set(players, (3, 4)), SCORES[0]
    lines = {}
    for m in MODELS:
        t = pl.read_parquet(IN / f"line_players_{m}.parquet")
        assert t["player"].to_list() == players
        lines[m] = t[f"real line, {main_score}"].to_numpy()

    sets = {}
    for chooser in MODELS:
        for detector in MODELS:
            few.MODEL, few.OTHER = detector, chooser  # table: the detector's evidence; moments and moves: the chooser's chances
            sets[chooser, detector] = few.Set(d)
    s = sets["allie", "allie"]
    index = [np.flatnonzero(s.who == p) for p in players]
    last = np.concatenate([np.arange(len(i)) >= len(i) // 2 for i in index])
    own = {m: sets[m, m].scores(sets[m, m].table[:, 0])[main_score] for m in MODELS}

    def above(scores, m):
        return np.array([account_score(scores[:, None, i])[0] > lines[m][k] for k, i in enumerate(index)])

    honest = {m: above(own[m], m) for m in MODELS}
    for m in MODELS:  # must be the known counts of honest_line.py
        known = pl.read_parquet(IN / f"line_players_{m}.parquet")
        assert honest[m].sum() == (known[main_score] > known[f"real line, {main_score}"]).sum()

    seen = {}
    for n, c in enumerate(CASES):
        for chooser in MODELS:
            for draw in range(DRAWS):
                flag = {}
                for m in MODELS:
                    few.rng = np.random.default_rng((n, MODELS.index(chooser), draw))  # the same help for both detectors
                    x = sets[chooser, m].scores(sets[chooser, m].helped(*c))[main_score]
                    flag[m] = above(np.where(last, x, own[m]), m)
                a, b = flag["allie"], flag["maia3"]
                for key, f in (("allie", a), ("maia3", b), ("both", a & b), ("either", a | b)):
                    seen[c, key] = seen.get((c, key), 0) + 100 * f / (DRAWS * len(MODELS))

    a, b = honest["allie"], honest["maia3"]
    print(f"# Both models must agree: {len(players)} honest Lichess players, {s.n} games, help in the last half\n")
    print(f"Honest players above the line: Allie {a.sum()}, Maia-3 {b.sum()}, both {(a & b).sum()}, at least one {(a | b).sum()}\n")
    print("Helped players noticed (%), 1% line, main score\n| Help | Allie | Maia-3 | both | at least one |\n|---|---:|---:|---:|---:|")
    for c in CASES:
        name = f"{c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'}"
        print(f"| {name} | " + " | ".join(f"{seen[c, k].mean():.0f}" for k in (*MODELS, "both", "either")) + " |")
    mean = {k: np.mean([seen[c, k] for c in CASES], 0) for k in (*MODELS, "both", "either")}
    print("| **average of the ten** | " + " | ".join(f"{v.mean():.1f}" for v in mean.values()) + " |")
    draws = np.random.default_rng(1).integers(0, len(players), (4000, len(players)))
    better = max(MODELS, key=lambda m: mean[m].mean())
    ratio = mean["both"][draws].mean(1) / mean[better][draws].mean(1)
    lo, hi = np.percentile(ratio, [2.5, 97.5])
    print(f"\n**Reading:** 'both' keeps {mean['both'].mean() / mean[better].mean():.0%} ({lo:.0%} to {hi:.0%}) of what {NAMES[better]} alone notices, average of the ten cases")


if __name__ == "__main__":
    main()
