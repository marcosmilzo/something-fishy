# Help on or off: reading a game in order (2026-12-26)

**Question:** does reading a game in order, asking at each move whether help is on, catch more than adding up the moves?
**In short:** it is our best score so far on ChessFraud's open players, and the first to gain on light help. Most of the gain comes from allowing help on *some* moves; the order itself adds little to the game score, but it points better at the helped moves.

`src/fishy/eval/help_series.py` (tested against counting every possibility), `scripts/analysis/help_on_off.py`, output `data/analysis/help_on_off.txt`.

## How it works
1. **Evidence of each move:** how likely is what we see on a helped move, against a move from an honest game? From credit above expected, the engine's first choice, how surprising the move is for a human (Allie), and time against Allie's expected time. Stakes only change the weight of a good move; alone they never count.
   Learned on three groups of players, used on the fourth.
2. **Two states, off and on.** Help tends to stay as it is, so neighbouring moves support each other. How often people switch is not learned from the volunteers: we average over a fixed grid of habits.
3. **Result:** one score per game, and the chance of help at every move.

## Results, one game at a time (172 helped, 223 honest, 32 players)
| | AUC, any help | Caught, 5% of honest games flagged | AUC, help on up to 25% of moves (41 games) |
|---|---:|---:|---:|
| Credit above expected | 81% (76-86) | 49% (37-62) | 58% (50-66) |
| Plain sum of the evidence | 80% (74-86) | 51% (39-64) | 58% (48-67) |
| Help somewhere, no order | 85% (82-89) | 55% (43-69) | 64% (56-70) |
| **Help in runs, in order** | **86% (82-90)** | **58% (45-70)** | **66% (58-73)** |

- **Against credit above expected:** +4.8 points of AUC (+2.5 to +7.3); light help +7.5 (+2.3 to +13.7).
- **Against the plain sum of the same evidence:** +5.9 (+3.0 to +9.1).
- **The order alone:** +0.8 (-0.3 to +1.9), not shown.
- **Which moves?** Inside helped games it tells helped moves from his own with AUC 75% (70-80), against 68% for each move alone: +7.3 (+3.7 to +10.7).

## Cautions
- A first run let stakes count as evidence by themselves, against rule 1 of the design. Corrected after seeing that run; results nearly the same (86% and 67%), kept in `data/analysis/help_on_off_stakes_alone.txt`.
- The evidence is learned from ChessFraud's volunteers, who used one plugin with one engine. Real cheaters may differ, and the same 32 players were used for many tests. The 17 locked players decide.
- No threshold for accusing anyone yet: 1% false positives needs many more honest games.
