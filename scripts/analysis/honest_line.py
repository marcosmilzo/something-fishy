"""Does a 1% line made from real honest players hold where the line from mixed accounts did not? docs/player-score.md

    uv run python scripts/analysis/honest_line.py allie | tee data/analysis/honest_set/line_allie.txt        # or maia3

Why: with 15 games per player 7 of 205 honest players below 2400 were above Maia-3's 1% line (3.4%, 1.4 to 6.9). That line came from accounts mixed from
many people's games, and such accounts have no habits. The rule set beforehand then asks for a line from real players (owner's yes, 2026-12-28).
New line (src/fishy/eval/real_line.py): every honest player counts once with his own games; the top 15% are smoothed. ONE line for all ratings, because the
score is in units of evidence and must not depend on a rating system. Players are put in 10 groups at random; the line for one group comes from the other nine.
Games: rounds 4 and 5 of the larger honest set, 10 games per player that no test has used. The players are the same as before; their new games are not.

Reading, fixed before these games were tested (2026-12-28). Main score (with order), below 2400 and from 2400 up apart, Allie and Maia-3 must both agree:
  1. The new line HOLDS in a group if the lower end of the 95% range (Clopper-Pearson) of honest players above it is at most 1%; SHOWN if the upper end is
     also at most 5%.
  2. It replaces the mixed line if it holds in both groups with both models. If it fails in one group, one line for all ratings is wrong and the owner hears it.
  3. The price is shown, not judged: helped players noticed with the new line against the mixed line, same games, same help.
Side question: are habits the reason? Rank correlation between a player's score in the 15 old games and in the 10 new ones; 0 = no habits.
The other two scores and the 0.1% line are side results. 0.1% lies beyond what 279 players can show: it rests on the smoothed curve alone.
``--all`` (added 2026-12-28 after the result above, a side check, it decides nothing): both lines on all 25 games per player, old and new together, because the
mixed line failed with 15 games and held on these 10. Output line_all_allie.txt, line_all_maia3.txt.
Limits: trusted is not proven honest, so an undetected cheater would raise the line; made-up help; a line belongs to accounts with this number of games.
"""

import sys

import numpy as np
import polars as pl
from honest_set_test import CASES, DRAWS, IN, MODEL, SCORES, Set, exact, larger_set, mixed_lines, older_players, rounds_complete
from scipy.stats import spearmanr

from fishy.eval.real_line import lines_for_others
from fishy.models.player_score import account_score

ALL = "--all" in sys.argv
NEW_ROUNDS, FOLDS = (0, 1, 2, 3, 4) if ALL else (3, 4), 10
rng = np.random.default_rng(1)


def main():
    players, complete = rounds_complete()
    assert complete > max(NEW_ROUNDS), f"only {complete} rounds are complete"
    new = Set(larger_set(players, NEW_ROUNDS))
    index = [np.flatnonzero(new.who == p) for p in players]
    size = np.array([len(i) for i in index])  # a game that was decided before half-move 17 has nothing to judge
    print(f"games with open positions per player: median {np.median(size):.0f}, fewest {size.min()}, fewer than 5 for {(size < 5).sum()} players")
    assert size.min() >= 2
    rating, half, fold = np.array([new.elo[i].mean() for i in index]), rng.permutation(len(players)) % 2, rng.permutation(len(players)) % FOLDS
    top, own = rating >= 2400, new.scores(new.table[:, 0])
    last_half = np.concatenate([np.arange(len(i)) >= len(i) // 2 for i in index])

    def each(scores):
        return np.array([account_score(scores[:, None, i])[0] for i in index])

    honest, mixed = {s: each(own[s]) for s in SCORES}, mixed_lines(older_players(), new, index, rating, half)
    lines = {("real", s): lines_for_others(honest[s], fold) for s in SCORES}
    lines |= {("mixed", s): np.array([mixed[s, h, g] for h, g in zip(half, top, strict=True)]) for s in SCORES}
    pl.DataFrame({"player": players, "rating": rating} | {s: honest[s] for s in SCORES} | {f"{k} line, {s}": lines[k, s][:, 0] for k, s in lines}).write_parquet(IN / f"line_players_{'all_' if ALL else ''}{MODEL}.parquet")

    seen = {}
    for c in CASES:
        for _ in range(DRAWS):
            x = new.scores(new.helped(*c))
            v = {s: each(np.where(last_half, x[s], own[s])) for s in SCORES}
            for k, s in lines:
                seen[c, k, s] = seen.get((c, k, s), 0) + 100 * (v[s] > lines[k, s][:, 0]) / DRAWS

    print(f"# A line from real honest players, detector {MODEL}: {len(players)} players, {new.n} {'old and new' if ALL else 'new'} games with open positions, help in the last half of them")
    print("\nThe 1% line itself (average over the players): " + "; ".join(f"{s}: real {lines['real', s][:, 0].mean():.2f}, mixed {lines['mixed', s][:, 0].mean():.2f}" for s in SCORES))
    before = pl.read_parquet(IN / f"players_{MODEL}_3.parquet")
    assert before["player"].to_list() == players
    if not ALL:
        print("Habits, rank correlation of old and new games: " + "; ".join(f"{s} {spearmanr(before[s], honest[s]).statistic:+.2f}" for s in SCORES))
    for g, title in ((False, "Below 2400"), (True, "From 2400 up")):
        who = np.flatnonzero(top == g)
        draw = who[rng.integers(0, len(who), (4000, len(who)))]
        print(f"\n## {title}: {len(who)} players\n\n### Honest players above the line\n| Line | " + " | ".join(SCORES) + " |\n|---|---:|---:|---:|")
        for level, name in ((0, "1%"), (1, "0.1%")):
            for kind in ("real", "mixed"):
                cells = []
                for s in SCORES:
                    k = int((honest[s] > lines[kind, s][:, level])[who].sum())
                    lo, hi = exact(k, len(who))
                    cells.append(f"{k} = {100 * k / len(who):.1f}% ({lo:.1f} to {hi:.1f})")
                    if level == 0 and kind == "real" and s == SCORES[0]:
                        verdict = "does NOT hold" if lo > 1 else "holds, shown" if hi <= 5 else "holds so far, not shown"
                print(f"| {name}, {kind} players | " + " | ".join(cells) + " |")
        print("\n### Helped players noticed (%), 1% line\n| Help | with order, real line | with order, mixed line | change | only critical moves, real line |\n|---|---:|---:|---:|---:|")
        for c in CASES:
            a, b, d = seen[c, "real", SCORES[0]], seen[c, "mixed", SCORES[0]], seen[c, "real", SCORES[2]]
            lo, hi = np.percentile((a - b)[draw].mean(1), [2.5, 97.5])
            print(f"| {c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'} | {a[who].mean():.0f} | {b[who].mean():.0f} | {(a - b)[who].mean():+.0f} ({lo:+.0f} to {hi:+.0f}) | {d[who].mean():.0f} |")
        print(f"\n**Reading:** the line from real players, main score: {verdict}")


if __name__ == "__main__":
    main()
