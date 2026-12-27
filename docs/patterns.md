# Looking for patterns without being fooled by luck (2026-12-26)

We save every variable, so we will see many "patterns". Some are luck: at the usual 5% limit, 100 meaningless variables give about 5 that look real.
Measured with invented variables on ChessFraud's real structure (`lucky_patterns.py`, 300 searches; 654 player-games, 30 players with both kinds of game):

| Meaningless variables | Look real without correction | A search with at least one after correction |
|---:|---:|---:|
| 1 | 0.1 | 5% |
| 20 | 0.9 | 4% |
| 100 | 5.0 | 4% |

The price: among 100 variables, a real but small effect (0.3 standard deviations) is still found in 52% of searches; from 0.5 on, always.

How strict is confirming by turns (rule 5)? `rotation_check.py`, 200 searches each with 100 variables, one of them real:

| Size of the real effect (standard deviations) | Confirmed | A meaningless variable confirmed too |
|---:|---:|---:|
| 0.3 | 27% | none in 200 |
| 0.5 | 94% | none in 200 |
| 0.8 | 100% | none in 200 |

So luck hardly ever passes, but small effects are often missed: "not confirmed" does not mean "not there".

## Two different problems
1. **Is this pattern real?** We try many variables on the same data.
2. **Is this player suspicious?** The detector looks at many moments, periods and players. Each look is another chance for a false accusation.

Correcting the first does nothing for the second.

## Rules for patterns
1. **Write the idea down first,** in the register below, before looking: variable, expected direction, why. Ideas that fail stay in it, because their number is what we correct for.
2. **Few main questions, many side ones.** Main questions get the strict correction (Holm). For a broad first look we accept that about 10% of the kept leads are luck (Benjamini-Hochberg), and call them leads.
3. **Shuffle, not formulas.** `fishy.eval.patterns.screen` shuffles which games were helped, inside each player, and asks how large the best of *all* variables gets by luck. This handles variables that overlap, and moves of one player are never treated as independent.
4. **Size before significance.** We report how big an effect is, with its range. A tiny real effect does not enter the detector.
5. **Confirm by taking turns (owner's decision, 2026-12-26).** The 32 open players form four fixed groups of 8 with similar ratings (`configs/chessfraud_rotation.json`). Find a pattern on three groups, check it on the fourth, four times.
   **Confirmed** = passes the strict correction in at least three turns *and* points the same way in all four left-out groups (`fishy.eval.patterns.rotate`).
   The 17 locked players are opened **once**, for the final detector, not once per pattern.
   Limit: the turns share players, so this is weaker than new players. Patterns we already saw on all open players (first look, runs) were not found this way.
6. **A reason in chess terms.** Without one, a pattern needs stronger confirmation.

## Rules for accusing a player
1. **Test the whole procedure on honest players,** with every search it does (best period, longest run, strongest check), and set the line there. The false positive rate then already includes all those looks.
2. **Say how many players were checked.** At 0.1%, 10,000 honest players still give about 10 false alarms.
3. **An alarm is a reason to look closer,** with new games of the same player where possible.

## Register of ideas
| Idea | Expected | Status |
|---|---|---|
| Help comes in runs inside a game | after a helped move, help is likelier | supported, open players (`help_runs.py`) |
| Reading the game in order (help on or off) catches more help than adding up the same evidence, most with light help | higher recall | against adding up: **yes** (+5.9 points of AUC, +3.0 to +9.1); the order alone: not shown (+0.8, -0.3 to +1.9) ([help-on-off.md](help-on-off.md)) |
| Help continues less after the opponent's mistake | lower | lead only: ranges touch |
| Help starts more often after the winning chance has moved | higher | lead only (`chessfraud_describe.py`) |
| Help starts more often where the stakes are high | higher | **supported**, small effect (`help_starts.py`): 16% to 20% |
| **Composite, part 2:** help starts more often right after a big fall of his winning chance (15 points or more since his previous turn), beyond stakes, move number, clock and winning chance. Reason: a shock is when a person wants help (owner's composite, 2026-12-26). Written down 2026-12-27 before the test; the lead came from the same players, so it must pass the rotation | higher | **not confirmed** by rotation, 0 of 4 turns (`help_starts_shift.py`) |
| The same after a big rise (the opponent's mistake: how do I punish it?) | higher | **not confirmed** by rotation, 0 of 4 turns (`help_starts_shift.py`) |
| **Composite, part 3, choosing how to suffer:** when he is worse (winning chance 10 to 40), help starts more often where it matters more *how* he suffers (best practical value of the good moves minus their average, the opponent's replies from a human model), beyond stakes, move number, clock and winning chance. Reason: setting a human the hardest problems is hard to do alone (owner's composite). Written down 2026-12-27 before the test; Allie decides, Maia-3 must point the same way. About 640 moments with 117 starts, so only a clear effect can be found | higher | **not confirmed** by rotation, 0 of 4 turns (`help_starts_suffer.py`) |
| Help starts more often simply when he is behind (came out of the check on part 3) | higher | lead only: +3.2 points in telling moments apart, -0.5 to +6.8 (`help_starts_worse.py`) |
| Honest players have a stable style: matched from their first five months to their last five by trades, pawns and attack (owner's idea) | at least 5 of 28 right (luck: 1) | **not found:** 1 of 28 (`style_match.py`); stopped, [playing-style.md](playing-style.md) |
| Stronger players ask for help at more critical moments (owner) | higher | **no sign of it** in ChessFraud (`help_starts.py`) |
| Helped players fail less than expected at hard moments (chess pro) | lower loss | **confirmed** by rotation (`fails_vs_credit.py`); whether it adds to the best detector is open |
| Level drops after a deep move when help stops (chess pro) | lower | not tested: only 53 usable cases (`plan_continues_cases.py`); parked until dated games exist |
| Stronger players cheat in fewer games | lower | **dropped:** the number of cheated games was ordered (4 to 8 per tournament) |
| Thinking time is more even with help | lower spread | **confirmed** by rotation with our expected time (`think_time.py`), **not** with Allie's (`think_time_allie.py`) |
| Helped players slow down less when a move is hard | lower slope | **confirmed** by rotation, twice: with our expected time (`think_time.py`) and more strongly with Allie's (`think_time_allie.py`) |
| Thinking time compared with what **Allie** expects gives help away better than with our own expected time | higher AUC alone; adds to credit above expected, most over several games | alone: **yes**, 69% against 63%; added to credit: lead only (+2.5 points, -0.0 to +4.9); over several games: not shown (`think_time_allie.py`) |
| Helped players use times that are unlikely for a human in that position (Allie) | higher | not confirmed (`think_time_allie.py`) |
| Playing strength (IPR) jumps in helped games (owner) | higher | seen in 14 of 14 players (`ipr_jump.py`); luck alone is large below 10 games |
| Comparing with his own past catches more help (owner) | higher | no gain in ChessFraud, and a loss for those who always cheat (`own_past.py`); needs games spread over months |
