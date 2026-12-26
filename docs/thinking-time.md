# Thinking time as a sign of help (2026-12-26)

**Question:** does the time spent on each move give away engine help, and does it add something to our best detector?
**In short:** help makes thinking time more even and less tied to how hard the move is. Both signs are confirmed on unseen players. But they are weak in a single game and add nothing to *credit above expected* so far.

`scripts/analysis/think_time.py`, output `data/analysis/think_time.txt`. Clock check: `clock_data_look.py`.

## How it works
1. 549 honest, trusted Lichess blitz players (3+0, 5+0) teach a model how long a move normally takes, from the clock, the rating and how hard Maia-3 finds the position.
   On 563 other honest players it explains 35% of the differences.
2. Each ChessFraud move is compared with that expected time. Lichess stores whole seconds, so ChessFraud's clocks are cut to whole seconds too.
3. Eight variables per game, fixed before seeing any result, go through the rotation rule ([patterns.md](patterns.md)): 32 open players, 653 player-games.

## The pattern
Time used, compared with an honest Lichess player in the same kind of position (1.00 = as expected):

| How obvious the move is (Maia-3's first choice) | Honest games | Helped moves |
|---|---:|---:|
| Obvious (80% or more) | 0.88 | 1.09 |
| In between | 0.97 | 1.04 |
| Open choice (below 40%) | 1.05 | 0.94 |

| Variable | In helped games | Result |
|---|---|---|
| How uneven his extra time is | lower | **confirmed** (4 of 4, 4 of 4) |
| Slows down when a move is hard | less | **confirmed** (4 of 4, 4 of 4) |
| Moves within 1 second | fewer | not confirmed (3, 3) |
| Extra time on obvious moves | more | not confirmed (2, 3) |
| Slower on average; extra time when much is at stake; runs of slow moves; more time with better moves | | not confirmed |

## As a detector, one game at a time (172 helped, 223 honest games that both scores can judge)
| | AUC | Caught, 5% of honest games flagged |
|---|---:|---:|
| Time score alone | 63% (55-69) | 10% (2-25) |
| Credit above expected | 81% (76-86) | 50% (38-62) |
| Both | 81% (77-86) | 49% (37-63) |

Gain from time: +0.1 points of AUC (-2.4 to +2.5). For light help (up to 25% of the moves) time alone is near guessing: 54% (44-65).

## What this does not say
- It is one game at a time. Evenness is measured from few moves, so it may count for more over ten games: **to test when we combine games of one player**.
- The hints came from a plugin inside the page. Someone using a phone or a second screen probably loses more time.
- The volunteers were told to avoid suspicion, but nothing about timing.
- Kept in the register as confirmed patterns; **not added to the detector** until they improve it on unseen players.
