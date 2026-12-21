# Engine analysis pipeline (plan)

Two engines, two passes. The cheap pass covers every position; the expensive pass covers only
**critical** positions, picked automatically by explainable rules under a fixed compute budget.
Benchmarks behind the numbers: `docs/literature/fast-tools.md`.

## Engines
| Engine | Role | How it runs |
|---|---|---|
| **Stockfish** | main reference: eval, best move, top-k, centipawn loss | 8 single-threaded processes, node limits |
| **lc0** (Leela, neural) | second opinion: catches assistance from a non-Stockfish engine; disagreement between engines is itself a feature | fixed nodes, Metal backend on the Mac, cloud GPU for big runs |
| **Maia-2** (human model) | how likely a human of this rating plays each move | batched on MPS / GPU, every position |

Per player and game we record match rates against **each** engine separately and against
"either engine". A player matching lc0 far more than Stockfish is a signal Stockfish-only
detectors miss. The synthetic benchmark (Phase 5) includes games cheated with each engine.

## Pass 1: every scoreable position (cheap)
- Stockfish ~5k nodes, MultiPV 2 (the second line gives the top-2 gap); about 40 positions/s per core.
- Maia-2 probabilities for all legal moves at the player's and opponent's rating.
- Skipped, not scored: book/opening plies (first 8 moves or in the opening table), forced
  moves (one legal move), threefold-repetition lines, |eval| > 600 cp (any move wins, so no signal).

## What makes a position critical
A position is critical when **(A)** a deeper search is likely to change our measurement, or
**(B)** the move played there says a lot about engine help. ChessForensics uses only (A);
(B) is our addition, from Keren 2026's finding that a few well-timed engine moves are enough to cheat.

| Reason | Rule (thresholds to tune) | Type | Why |
|---|---|---|---|
| only-move | best − 2nd best > 150 cp | hard | shallow eval hinges on finding one move |
| swing | eval changed > 50 cp since previous ply (sign-adjusted) | hard | a mistake or a tactic just happened |
| mate | a mate score in pass 1 | hard | shallow mate scores are unreliable |
| unstable | Stockfish best move changes between iterative depths, or Stockfish and Maia's top move differ with gap > 30 cp | hard | top-1 ranking not settled yet |
| **non-human best** | P_maia(engine best move) < 10% at the player's rating | hard | finding this move is what separates engine help from skill (B) |
| **critical moment** | eval within ±200 cp and best − 2nd > 80 cp | hard | decides the game; where selective cheaters use help (B) |
| ambiguous | best − 2nd < 30 cp | soft | ordering of near-equal moves flips with depth |
| quiet | played move is not a capture or check | soft | where humans fail, but ~75% of plies |
| odd timing | move time unusually fast in a complex position, or slow in a simple one | soft | toggling behaviour (B) |

**Budget:** all hard positions plus the highest-priority soft ones, up to **40% of scoreable plies**
per game (minimum 8). Without a cap, "quiet" and "ambiguous" select almost every ply and the saving
disappears (ChessForensics measured this). Each selected ply stores its reasons, so every deep
analysis can be explained.

**Fairness rule:** selection may depend on the position and on the played move only through rules
that are identical for every player, and never on the label. Features are computed from the same
pass for everyone; deep-pass features are reported as their own columns, not mixed with shallow ones.

## Pass 2: critical positions only (expensive)
- Stockfish 50k nodes (100k if budget allows), MultiPV 5 (needed for Regan-style move models).
- lc0 at fixed nodes, MultiPV 3.

Estimated cost per position (Stockfish, one core): 1/40 s + 0.4 × 1/6.2 s ≈ 0.09 s, versus
0.16 s for the deep settings on every position, **about 1.8× cheaper**, before counting skipped positions.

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
