# Looking for patterns without being fooled by luck (2026-12-26)

We save every variable, so we will see many "patterns". Some are luck: at the usual 5% limit, 100 meaningless variables give about 5 that look real.
Measured with invented variables on ChessFraud's real structure (`lucky_patterns.py`, 300 searches; 654 player-games, 30 players with both kinds of game):

| Meaningless variables | Look real without correction | A search with at least one after correction |
|---:|---:|---:|
| 1 | 0.1 | 5% |
| 20 | 0.9 | 4% |
| 100 | 5.0 | 4% |

The price: among 100 variables, a real but small effect (0.3 standard deviations) is still found in 52% of searches; from 0.5 on, always.

## Two different problems
1. **Is this pattern real?** We try many variables on the same data.
2. **Is this player suspicious?** The detector looks at many moments, periods and players. Each look is another chance for a false accusation.

Correcting the first does nothing for the second.

## Rules for patterns
1. **Write the idea down first,** in the register below, before looking: variable, expected direction, why. Ideas that fail stay in it, because their number is what we correct for.
2. **Few main questions, many side ones.** Main questions get the strict correction (Holm). For a broad first look we accept that about 10% of the kept leads are luck (Benjamini-Hochberg), and call them leads.
3. **Shuffle, not formulas.** `fishy.eval.patterns.screen` shuffles which games were helped, inside each player, and asks how large the best of *all* variables gets by luck. This handles variables that overlap, and moves of one player are never treated as independent.
4. **Size before significance.** We report how big an effect is, with its range. A tiny real effect does not enter the detector.
5. **Confirm on other players.** Search on the 32 open players; confirm on players not used for the search. The 17 locked players are opened **once**, for the final detector, not once per pattern.
6. **A reason in chess terms.** Without one, a pattern needs stronger confirmation.

## Rules for accusing a player
1. **Test the whole procedure on honest players,** with every search it does (best period, longest run, strongest check), and set the line there. The false positive rate then already includes all those looks.
2. **Say how many players were checked.** At 0.1%, 10,000 honest players still give about 10 false alarms.
3. **An alarm is a reason to look closer,** with new games of the same player where possible.

## Register of ideas
| Idea | Expected | Status |
|---|---|---|
| Help comes in runs inside a game | after a helped move, help is likelier | supported, open players (`help_runs.py`) |
| Help continues less after the opponent's mistake | lower | lead only: ranges touch |
| Help starts more often after the winning chance has moved | higher | lead only (`chessfraud_describe.py`) |
| Help starts more often where the stakes are high | higher | main question, not tested yet |
| Stronger players ask for help at more critical moments (owner) | higher | main question, not tested yet |
| Helped players fail less than expected at hard moments (chess pro) | lower loss | main question, running (`fails_enough.py`) |
| Level drops after a deep move when help stops (chess pro) | lower | not tested yet |
| Stronger players cheat in fewer games | lower | seen without being planned: a lead |
