# ChessForensics: evidence added up move by move (2026)

Mirandola, "ChessForensics: Bayesian Detection of Engine Assistance in Competitive Chess", November 2026. [Paper and code](https://github.com/mlab-1/ChessForensics) (no licence: we reimplement ideas, never copy code).
Local copy `papers/chessforensics-2026.pdf`, **read in full on 2026-12-26**. One author; no peer review is mentioned. All numbers below are self-reported.

## Method
1. **Chance of finding the engine's move.** One logistic regression per 200-point rating band, from six facts about the position: gap between the first two moves, number of legal moves, complexity, spread, share of near-equal moves, practically-only move.
2. **Evidence of each move:** how much more likely it is if the player gets help on a share *r* of his moves. A hidden engine move counts a lot, an obvious one almost nothing.
3. **Unknown amount of help:** averages over r = 10%, 25%, 50% and 100%.
4. **Correction per rating band** from honest games, then a probability that starts at 1%.
5. **Several games** are added up per player, paying the price for the unknown *r* only once.

**Fifteen further signals** are shown but do not enter the verdict: accuracy (4), shape of the errors (3), time (4), sudden improvement and performance above rating (2), second engine (2).

**Engine use:** three passes of growing depth, the deepest on about 40% of the positions.

## Data
3.4 million rated rapid and classical games (Lichess, and TWIC for strong players), marked accounts removed. Thresholds were set on 28,670 Chess.com games and checked on 22,932 others, with no shared players.

## Results
| Test | Result |
|---|---|
| Artificial help on 25% of moves, 4 games, 1% false positives | 87%, against 64% for a two-signal method inspired by Regan |
| Same, combining six accuracy and error signals | 67% |
| Help on 50%, single game, 0.1% false positives | 57.5%, against 41.0% |
| Honest Chess.com games, 1% target | 0.47% and 0.59% flagged in the two rating bands |
| Ten sanctioned players | all above zero, seven above +10 dB; the two weakest would not be flagged alone |
| An eleventh, Nigalidze | negative with every method |

## Assessment
- **Convincing:** weighing each move by how hidden it was; adding games correctly; thresholds checked on other players.
- **Circular help:** their artificial cheater plays the first choice of the detector's own engine at the same depth. The paper admits it. We measured how much this flatters such methods: [strength-score.md](../strength-score.md), "As a detector".
- **Only the first choice counts,** so a cheater who varies between good moves escapes. In our test it caught 21% where credit above expected caught 68% (varied moves on half the turns, 4 games).
- The combined-signals comparison left out time, sudden improvement and the second engine, so those are untested, not refuted. For the last two their effect sizes are mostly assumptions.
- "Expected" moves come from engine values, not from a model of human play. That is the gap we want to fill.

## What we took, and what is left
- **Taken:** the main method, in our own version (`src/fishy/baselines/move_evidence.py`, tested in [detectors-test.md](../detectors-test.md)); the idea of spending more engine time on critical positions.
- **Worth testing later:** time signals, sudden improvement in the middle of a game, second engine.
