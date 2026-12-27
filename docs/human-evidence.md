# Move evidence with human models (2026-12-27)

**Question:** how much likelier is each move with help than from an honest player of this rating, when the honest side comes from a human model?
**In short: our best score so far, and nothing in it is learned from cheaters.** On ChessFraud's open players it separates helped from honest games better than credit above expected, and it gains most on light help.

`src/fishy/models/human_evidence.py`, `scripts/analysis/human_evidence_test.py`, output `data/analysis/human_evidence.txt`. Reading fixed before the run.

## How it works
Evidence of a move = log(chance with help / honest chance).
- **Honest chance:** Allie as it is; next to it Maia-3 with its correction ([correction-layer.md](correction-layer.md)).
- **Chance with help:** the engine's five best moves share it, the cheaper a move the more. How fast that falls is not tuned but averaged over three settings.
- A hidden best move counts a lot, an obvious one almost nothing, a mistake speaks for honesty. Both chances have a floor, so no single move decides.
- The moves of a game are read in order (help in runs, [help-on-off.md](help-on-off.md)) or simply added up.

## Result, one game at a time
364 games of 30 players rated below 2400 (164 helped, 200 honest). AUC, 95% ranges.

| | Any help | Help on up to 25% of moves (39 games) |
|---|---:|---:|
| Credit above expected | 81% (76 to 86) | 58% (48 to 66) |
| Help on or off (learned from ChessFraud's cheaters) | 86% (82 to 90) | 66% (57 to 74) |
| **Allie, in order (main score)** | **90% (85 to 94)** | **73% (67 to 81)** |
| Allie, added up | 89% (84 to 93) | 70% (63 to 77) |
| Maia-3 corrected, in order | 89% (84 to 93) | 70% (63 to 78) |

- **Against credit above expected (main question): better in both,** +8.4 points (+3.3 to +13.6) and +15.2 (+7.6 to +27.5).
- **Against help on or off:** +3.7 (+0.2 to +7.1) and +7.1 (+0.1 to +16.9), just above zero.
- Maia-3 gives the same picture, so it does not hang on one model. Its correction does not add to detection (89% with and without).

## With a fixed line
The line flags 1% of 1,279 honest Lichess blitz games, none from ChessFraud. Allie, in order:

| | Flagged |
|---|---:|
| Honest ChessFraud games (200) | 0% (0 to 2) |
| Helped, any | 49% (38 to 61) |
| Help on up to 25% of moves | 10% (0 to 23) |
| 25 to 75% | 47% (35 to 60) |
| More than 75% | 72% (53 to 91) |

By rating it flags 1.5%, 1.9%, 0.3% and 0.5% of honest games (800, 1200, 1600, 2000 and up): a handful of games each, to check with the full honest set.

## Over several games
On the ten-month pilot, with realistic help: a quarter of the moves over 20 games is noticed for 84 to 97% of the players, a tenth over 50 games for 29 to 49%. Details and the mistake we caught: [between-games-plan.md](between-games-plan.md).

## Cautions
- **It also flags honest players who are much stronger than their account** (400 points: about half of the real strong accounts after 50 games). It measures "better than this rating", not help. The contrast between critical and ordinary moments separates the two better, but not well enough alone: [critical-moments.md](critical-moments.md). Judging him at the level he shows brings this down to 1% (Allie) and 6% (Maia-3), at a price: [critical-moments.md](critical-moments.md).
- **One game is still not enough for light help:** 9 of 10 lightly helped games pass.
- ChessFraud's helpers used a Stockfish, and so do we. A cheater with another engine (lc0) will look less suspicious; not tested.
- The volunteers were told to cheat. The same open players were used for many tests; the 17 locked players decide.
- The range for light help rests on 39 games.
- Blitz below 2400 only.
