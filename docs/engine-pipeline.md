# Engine analysis pipeline (plan)

Two engines, two passes. The cheap pass covers every position; the expensive pass covers only
**critical** positions, picked automatically by explainable rules under a fixed compute budget.
Benchmarks behind the numbers: `docs/literature/fast-tools.md`.

## Engines
| Engine | Role | How it runs |
|---|---|---|
| **Stockfish** | main reference: eval, best move, top-k, centipawn loss | 8 single-threaded processes, node limits |
| **lc0** (Leela, neural) | second opinion: catches assistance from a non-Stockfish engine; disagreement between engines is itself a feature | fixed nodes, Metal backend on the Mac, cloud GPU for big runs |
| **Maia-3** (main human model) | how likely a human of this rating plays each move | batched on MPS / GPU, every position |
| **Otter** (second human model) | the same, knowing the clock: second opinion, above all in time trouble | batched on the CPU |

Per player and game we record match rates against **each** engine separately and against
"either engine". A player matching lc0 far more than Stockfish is a signal Stockfish-only
detectors miss. The synthetic benchmark (Phase 5) includes games cheated with each engine.

## Pass 1: every scoreable position (cheap)
- Stockfish, few nodes, MultiPV 5, plus an evaluation of the likeliest human moves outside those five.
  Near-equal moves and stakes both need more than the top move. 5k nodes was measured at ~40 positions/s per core
  with MultiPV 1 only; the node count that keeps five lines reliable still has to be measured.
- Maia-3 and Otter probabilities for all legal moves at the player's and opponent's rating.
- Skipped, not scored: book/opening plies (first 8 moves or in the opening table), forced
  moves (one legal move), threefold-repetition lines, |eval| > 600 cp (any move wins, so no signal).

## Which positions get the deep pass
Decided 2026-12-22. Two different questions, kept apart (terms: `GLOSSARY.md`):

**1. Is it critical?** Two definitions, both computed for every scoreable position:

| | Score | Favours |
|---|---|---|
| **critical-E** | expected evidence | unusual engine choices anywhere in the game |
| **critical-ES** | expected evidence × stakes | the moments that decide the game |

- *Expected evidence*: distance (KL divergence) between the assisted and the honest move distributions.
  Assisted = engine moves weighted by win probability, so near-equal moves share the credit.
  Honest = the human model at the player's rating.
- *Stakes*: win probability of the best move minus the average over the honest distribution.

**2. Is it unreliable?** Rules from ChessForensics, computed on the quick pass: only-move
(gap > 150 cp), swing (> 50 cp since the previous ply), mate score, best move changing during the
search, near-equal top moves (gap < 30 cp). They set the order within the critical positions and
fill any budget left over.

## Time
The human model sees the board, not the clock. A move that is hard to find in blitz can be routine
with ten minutes to think, so ignoring time overstates evidence against honest players in slow games.
- **Clock left** and **time control** are known before the move: they may change the honest distribution, and so the critical score.
- **Think time** is known only after the move: it changes the evidence of that move, never the selection.
- Think time cuts both ways. A hard move found instantly is more suspicious; the same move after a long
  think is less so, but a cheater can also wait. It is a signal to learn from data, not a rule.

**Tested 2026-12-22** (`docs/otter-test.md`): Otter predicts rapid moves better than Maia-2, mostly because it sees the
previous moves; its clock input adds little. All models underestimate how often honest players find only moves, so the
correction in (b) is needed whichever model we use.

How: (a) start with Maia-3 plus time as separate features (Maia-3 replaced Maia-2 on 2026-12-25); (b) measure on honest
games how often Maia's unlikely best moves are found, by clock left and think time, and correct the honest
distribution with that; (c) compare with Otter, a human model that takes the clock as input (rapid only).
Our samples hold blitz and rapid only. Classical needs its own data and baseline before we judge those games.

## Benchmark: critical-E against critical-ES
- Same games, same engine output, same detector; only the weighting changes. Baseline: all scoreable positions weighted equally.
- Judge by recall at 1% and 0.1% false positive rate, per player, split by time control and rating band.
- Build the synthetic cheating games with **several triggers**: high stakes (Keren's), random moves, and whole-game.
  High-stakes triggers alone would favour critical-ES by construction.
- Choose the winner on validation players, then report once on untouched test players. Small run first, repeated at scale.

## Budget and fairness
**Budget:** up to **40% of scoreable plies** per game (minimum 8). While we compare the two definitions, take the
top positions of **both**, so neither is judged on worse engine data. Each selected ply stores its reasons, so every deep
analysis can be explained.

**Fairness rule:** selection depends on the position, rating, time control and clock left, with the same rules
for every player. It never uses the move played, its think time or the label. Features are computed from the same
pass for everyone; deep-pass features are reported as their own columns, not mixed with shallow ones.

## Pass 2: critical positions only (expensive)
- Stockfish 50k nodes (100k if budget allows), MultiPV 5 (needed for Regan-style move models).
- lc0 at fixed nodes, MultiPV 3.

Estimated cost per position (Stockfish, one core): 1/40 s + 0.4 × 1/6.2 s ≈ 0.09 s, versus
0.16 s for the deep settings on every position, **about 1.8× cheaper**, before counting skipped positions.
**To redo:** this assumed a MultiPV 1 quick pass, so the real saving will be smaller.

## Automation
1. `features/schedule.py`: pure function `pass-1 results → [(ply, priority, reasons)]` with
   thresholds in a YAML config; unit-tested on hand-picked positions (an only-move, a quiet draw, a mate).
2. `features/engine.py` runs pass 1 → schedule → pass 2 as one job per game, with a process pool
   of single-threaded engines, cached by (FEN, engine, limit) so reruns cost nothing.
3. Output: one Parquet row per position with both passes, the reasons and a `pass` column.

## Tuning the thresholds with data, not guesses
On a calibration set (~300 games):
1. Run pass 2 on **every** position once.
2. For each reason and threshold, measure how often pass 2 changes the result (best move,
   eval beyond 30 cp, rank of the played move) and how much the detection features move.
3. Choose thresholds and budget that capture most of those changes for the least compute.
   Optionally replace the hand-made priority with a small classifier that predicts
   "deep search changes the answer" from pass-1 features.
4. Re-check the budget when we move from blitz/rapid to other time controls.

Note: ChessForensics' code says a 45% budget, its paper says ~40%. We start at 40%, then tune.
Their repository has no licence file, so we reimplement the idea rather than copy their code.
