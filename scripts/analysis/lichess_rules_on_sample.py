"""Two checks on a random sample of public games (blitz and rapid, October 2025).

1. Which games already carry an engine evaluation? Lichess analyses some automatically because they look unusual
   (lila, modules/mod AssessApi.onGameReady), so pre-analysed games may not be a random sample.
2. How often do Lichess's per-game rules fire, using only what a public PGN contains (no blurs, no hold alerts)?

    uv run python scripts/analysis/lichess_rules_on_sample.py data/raw/sample_2025-10_6000.pgn
"""

import sys
from collections import Counter

import chess
import chess.pgn

from fishy.baselines.lichess_rules import (
    MIN_PLIES,
    Assessment,
    assess_player,
    move_time_coef_variation,
    move_times,
    no_fast_moves,
)


def flat(times) -> bool:
    cv = move_time_coef_variation(times) if times and no_fast_moves(times) else None
    return cv is not None and cv < 0.47


def interval(k: int, n: int) -> str:
    if not n:
        return "n=0"
    p, z = k / n, 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * ((p * (1 - p) + z * z / 4 / n) / n) ** 0.5 / (1 + z * z / n)
    return f"{p:6.1%} ({mid - half:.1%} to {mid + half:.1%}, n={n})"


analysed, total, verdicts, flags, sides = Counter(), Counter(), Counter(), Counter(), 0
with open(sys.argv[1]) as fh:
    while (g := chess.pgn.read_game(fh)) is not None:
        h, nodes = g.headers, list(g.mainline())
        has_eval = nodes[0].eval() is not None
        w, b = int(h["WhiteElo"]), int(h["BlackElo"])
        gap = {"1-0": b - w, "0-1": w - b}.get(h["Result"], 0)
        groups = ["all games"]
        if MIN_PLIES <= len(nodes) <= 95:
            unusual = [n for n, x in (("upset (winner 250+ lower)", gap >= 250),
                                      ("very even move times", any(flat(move_times(g, c)) for c in chess.COLORS))) if x]
            groups += ["36 to 95 plies", *(unusual or ["36 to 95 plies, neither"])]
        for name in groups:
            total[name] += 1
            analysed[name] += has_eval
        if has_eval and len(nodes) >= MIN_PLIES:
            for c in chess.COLORS:
                a = assess_player(g, c)
                sides += 1
                verdicts[a.assessment] += 1
                flags.update(k for k, v in vars(a.flags).items() if v)

print("Share of games that already have an engine evaluation")
for name in total:
    print(f"  {name:<28} {interval(analysed[name], total[name])}")
print(f"\nLichess's verdict per player and game, in analysed games ({sides} player-games)")
for a in Assessment:
    print(f"  {a.name:<20} {interval(verdicts[a], sides)}")
print("\nHow often each flag is on")
for k, v in flags.most_common():
    print(f"  {k:<34} {v / sides:6.1%}")
