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

## With Allie's expected time instead of ours (2026-12-26, `think_time_allie.py`)
Same games, moves, variables and rules; questions fixed before the results. Output: `data/analysis/think_time_allie.txt`.

Allie foresees honest players' time better: order agreement with the real time 0.73 against 0.57 for our own model (11,299 moves).

| One game at a time (172 helped, 223 honest) | AUC | Caught, 5% of honest games flagged |
|---|---:|---:|
| Time, our expected time | 63% (55-69) | 10% (2-25) |
| **Time, Allie's expected time** | **69% (64-74)** | 21% (10-29) |
| Credit above expected | 81% (76-86) | 50% (38-62) |
| Credit + Allie's time | 84% (80-87) | 55% (44-65) |

1. **Better than our own time score? Yes:** +6.7 points of AUC (+1.9 to +11.9).
2. **Does it add to credit above expected in one game? A lead, not proven:** +2.5 points (-0.0 to +4.9). For light help 58% becomes 62% (+3.5, -1.3 to +8.0).
3. **Does it add over several games? Not shown:** 3 games +1.9 points (-1.1 to +5.6), 5 games -0.6 (-2.8 to +1.8). Only 17 players have five helped games, so small gains cannot be seen.

- **What gives help away is the pattern over the game:** helped players slow down less when a move calls for thought (**confirmed**, 4 of 4 and 4 of 4, 0.52 standard deviations; 0.31 with our own model). The other eight variables are not confirmed, including "uneven" (confirmed with our model) and "unlikely for a human".
- **One move says nothing:** inside helped games, time does not tell helped moves from his own (49 to 51%, 50% is guessing).
- Caution: two versions of the time score have now been tried on the same 32 players, so the second had an extra chance. The locked players stay closed until the final test.
