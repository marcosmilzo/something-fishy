"""Do the 1% lines hold for real honest players, also from 2400 up, and does the player score still notice help? The larger honest set.

    uv run python scripts/analysis/honest_set_test.py allie [--rounds R] | tee data/analysis/honest_set/test_allie_R.txt        # or maia3

Needs honest_set_run.py. Uses the rounds that are complete for every player (5 games per player and round), or the first R.
Scores as in player_score_few_moves.py: with order (main), without order, only the 3 most critical moves of each game. A game's 1% and 0.1% lines come from
accounts put together from single games of OTHER honest players: the players are split in two halves at random; the line for one half is made from the
other half and the older one-game players, each game drawn from the 200 nearest in rating (200 instead of 80, because now several games come from one
player). Then the halves change places. So nobody helps to make his own line.
Groups: below 2400 and from 2400 up, by the average rating of a player's own games.
Help is inserted in the last half of a player's games, chosen with the other human model, as in player_score_few_moves.py.

Reading, fixed before any result of this set (2026-12-27). For each group, Allie decides and Maia-3 must agree, else "not settled":
  1. THE LINE HOLDS for a score if the share of real honest players above the 1% line is not clearly above 1%: the lower end of its 95% range is at most 1%.
     It is SHOWN to hold only if the upper end is also at most 5%. Clearly above 1% -> the line must be made from real players, not from mixed accounts.
  2. ORDER, from 2400 up: loses if, over the four careful cases (1 or 2 moves, both ways to choose the moment), it costs at least 5 points and the whole range is
     below zero. Then the owner is asked to drop it from 2400 up. Help in runs is always shown next to it.
  3. THE SECOND SCORE (only critical moves) is worth proposing from 2400 up if its line holds (1.) and it notices the careful cheater with one move per game
     at the most critical moment for at least 20 points more players than the main score, whole range above zero.
Results after few rounds are interim: the same reading is repeated with more games, and the last one counts.
Ranges: shares of players flagged: exact (Clopper-Pearson); the rest: players drawn again 4,000 times.
Limits: made-up help; from 2400 up the players' older games (November 2025) were used to test, not to fit, the correction; active players only.
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import load
from player_score_few_moves import CASES, KEYS, MAIN, MODEL, SCORES, Set
from scipy.stats import beta

from fishy.models.player_score import account_score

IN, NEAREST, MADE_UP, DRAWS = Path("data/analysis/honest_set"), 200, 100, 5
COLUMNS = [*KEYS, "date", "time", "elo", "clock", "played", "moves", "values", "allie", "maia3"]
rng = np.random.default_rng(0)


def rounds_complete():
    names = [{f.stem.split("_", 1)[1] for f in (IN / w).glob("r0_*.parquet")} for w in ("engine", "allie", "maia3")]
    players = sorted(set.intersection(*names))
    r = 0
    while all((IN / w / f"r{r}_{n}.parquet").exists() for w in ("engine", "allie", "maia3") for n in players):
        r += 1
    return players, r


def larger_set(players, rounds):
    """``rounds``: how many from the first on, or which ones."""
    parts = []
    for n in players:
        for r in range(rounds) if isinstance(rounds, int) else rounds:
            d = pl.read_parquet(IN / "engine" / f"r{r}_{n}.parquet")
            size = len(d)
            for m in ("allie", "maia3"):
                d = d.join(pl.read_parquet(IN / m / f"r{r}_{n}.parquet", columns=[*KEYS, m]), on=KEYS, how="inner", maintain_order="left")
            assert len(d) == size, (n, r)
            parts.append(d.filter(pl.col("values").list.first().abs() <= 600).select(COLUMNS))
    return pl.concat(parts).sort("player", "date", "time", "game", "ply")


def exact(k, n):
    return (0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)) * 100, (1.0 if k == n else beta.ppf(0.975, k + 1, n - k)) * 100


def older_players():
    old = pl.concat([load(part, name) for part in ("fit", "test") for name in ("blitz", "strong")]).rename({"clock_before": "clock"}).with_columns(date=pl.lit(""), time=pl.lit(""))
    return Set(old.select(COLUMNS).sort("player", "game", "ply"))


def mixed_lines(old, new, index, rating, half):
    """{(score, half, from 2400 up): 1% and 0.1% lines} from accounts mixed out of single games of other honest players."""
    elo, side = np.r_[old.elo, new.elo], np.r_[np.full(old.n, 2), np.repeat(half, [len(i) for i in index])]
    old_scores, own = old.scores(old.table[:, 0]), new.scores(new.table[:, 0])
    lines, top = {}, rating >= 2400  # a line for every player would be noisy; one per half and group
    for s in SCORES:
        pool = np.concatenate([old_scores[s], own[s]], 1)
        for h in (0, 1):
            use = np.flatnonzero(side != h)
            for g in (False, True):
                made = []
                for p in np.flatnonzero((half == h) & (top == g)):
                    target = new.elo[index[p]]
                    close = use[np.argsort(np.abs(elo[use][None] - target[:, None]) + rng.random((len(target), len(use))) / 10, 1)[:, :NEAREST]]
                    made.append(account_score(pool[:, close[np.arange(len(target)), rng.integers(0, NEAREST, (MADE_UP, len(target)))]]))
                lines[s, h, g] = np.quantile(np.concatenate(made), [0.99, 0.999])
    return lines


def main():
    players, complete = rounds_complete()
    rounds = int(sys.argv[sys.argv.index("--rounds") + 1]) if "--rounds" in sys.argv else complete
    assert 0 < rounds <= complete, f"only {complete} rounds are complete"
    old = older_players()
    new = Set(larger_set(players, rounds))
    index = [np.flatnonzero(new.who == p) for p in players]
    rating = np.array([new.elo[i].mean() for i in index])
    half = rng.permutation(len(players)) % 2
    own = new.scores(new.table[:, 0])
    last_half = np.concatenate([np.arange(len(i)) >= len(i) // 2 for i in index])

    top, lines = rating >= 2400, mixed_lines(old, new, index, rating, half)

    def each(scores, s):
        return np.array([account_score(scores[s][:, None, i])[0] for i in index])

    def above(value, s, level=0):
        return value > np.array([lines[s, h, g][level] for h, g in zip(half, top, strict=True)])

    honest = {s: each(own, s) for s in SCORES}
    seen = {}
    for c in CASES:
        for _ in range(DRAWS):
            x = new.scores(new.helped(*c))
            for s in SCORES:
                v = each({s: np.where(last_half, x[s], own[s])}, s)
                for level in (0, 1):
                    seen[c, s, level] = seen.get((c, s, level), 0) + 100 * above(v, s, level) / DRAWS

    pl.DataFrame({"player": players, "rating": rating, "half": half} | {s: honest[s] for s in SCORES}).write_parquet(IN / f"players_{MODEL}_{rounds}.parquet")
    print(f"# Larger honest set, detector {MODEL}, {rounds} round(s): {len(players)} players, {new.n} games with open positions, help in the last half of each player's games")
    for g, title in ((False, "Below 2400"), (True, "From 2400 up")):
        who = np.flatnonzero(top == g)
        if len(who) < 10:
            print(f"\n## {title}: only {len(who)} players, skipped")
            continue
        n, draw = len(who), who[rng.integers(0, len(who), (4000, len(who)))]

        def said(v, sign="", draw=draw, who=who):
            lo, hi = np.percentile(v[draw].mean(1), [2.5, 97.5])
            return f"{v[who].mean():{sign}.0f} ({lo:{sign}.0f} to {hi:{sign}.0f})"

        print(f"\n## {title}: {n} players, median rating {np.median(rating[who]):.0f}, highest {rating[who].max():.0f}\n\n### Honest players above the line\n| Line | " + " | ".join(SCORES) + " |\n|---|---:|---:|---:|")
        holds = {}
        for level, name in ((0, "1%"), (1, "0.1%")):
            cells = []
            for s in SCORES:
                k = int(above(honest[s], s, level)[who].sum())
                lo, hi = exact(k, n)
                cells.append(f"{k} = {100 * k / n:.1f}% ({lo:.1f} to {hi:.1f})")
                if level == 0:
                    holds[s] = "does NOT hold" if lo > 1 else "holds, shown" if hi <= 5 else "holds so far, not shown"
            print(f"| {name} | " + " | ".join(cells) + " |")
        print("\n### Helped players noticed (%), 1% line\n| Help | " + " | ".join(SCORES) + " | order: gain or cost |\n|---|---:|---:|---:|---:|")
        for c in CASES:
            name = f"{c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'}"
            print(f"| {name} | " + " | ".join(said(seen[c, s, 0]) for s in SCORES) + f" | {said(seen[c, SCORES[0], 0] - seen[c, SCORES[1], 0], '+')} |")
        print("\nThe same at the 0.1% line: " + "; ".join(f"{c[0]} {c[1] or 'runs'} {c[2] if c[1] else ''}: " + " / ".join(f"{seen[c, s, 1][who].mean():.0f}" for s in SCORES) for c in CASES))
        order = np.mean([seen[c, SCORES[0], 0] - seen[c, SCORES[1], 0] for c in MAIN], 0)
        one = ("careful", 1, "critical")
        gain = seen[one, SCORES[2], 0] - seen[one, SCORES[0], 0]
        hi = np.percentile(order[draw].mean(1), 97.5)
        lo = np.percentile(gain[draw].mean(1), 2.5)
        print("\n**Reading**\n1. The 1% line: " + "; ".join(f"{s}: {holds[s]}" for s in SCORES))
        print(f"2. Order, four careful cases: {said(order, '+')} points: {'LOSES' if order[who].mean() <= -5 and hi < 0 else 'does not lose'}")
        print(f"3. Second score against the main one, one careful critical move: {said(gain, '+')} points: {'worth proposing' if holds[SCORES[2]] != 'does NOT hold' and gain[who].mean() >= 20 and lo > 0 else 'not worth proposing'}")


if __name__ == "__main__":
    main()
