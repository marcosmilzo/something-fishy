# Is Otter a better human model than Maia? (test of 2026-12-22)

[Otter](https://github.com/PeargentLabs/otter-chess) (MIT, 61 MB) predicts human moves from the board, the last 20
moves, both ratings, the time control and the clock. Tested on 20,000 moves (5 per game, from ply 11 on) from 4,000
rated rapid games of October 2025, later than the training data of all three models.

| Model | Exact move | Log loss (lower is better) | Difference from Maia-2, 95% interval |
|---|---:|---:|---|
| Maia-1 (nearest rating) | 50.4% | 1.542 | +0.038 to +0.056 |
| Maia-2 rapid | 51.4% | 1.495 | reference |
| **Otter** | **54.1%** | **1.415** | −0.086 to −0.072 |
| Otter, clock before the move | 54.0% | 1.421 | −0.081 to −0.067 |
| Otter, wrong clock (shuffled) | 53.8% | 1.432 | −0.069 to −0.055 |
| Otter, everyone rated 1500 | 53.1% | 1.462 | −0.041 to −0.024 |
| Otter, no previous moves | 50.8% | 1.533 | +0.031 to +0.047 |

## Update, 2026-12-25: Maia-3 is better than Otter
Maia-3 (23M version, trained on Lichess **blitz** from January 2023 to July 2025) on the same 20,000 moves:

| Model | Exact move | Log loss | Difference from Otter, 95% interval |
|---|---:|---:|---|
| Otter | 54.1% | 1.415 | reference |
| **Maia-3** | **55.3%** | **1.368** | −0.053 to −0.041 |
| Maia-3, no previous moves | 52.7% | 1.435 | +0.012 to +0.027 |

- It wins in every rating band and at every clock level, although these are rapid games and it does not see the clock. The lead is
  largest at 2000+ (1.198 against 1.301, n = 1,372).
- Previous moves matter for it too: without them it loses 0.067.
- **It still underestimates humans on only moves:** with over 60% of the clock left they find 68.8% (66–72%, n = 1,030); it says 63.5%, Otter 65.1%.
- Run: `scripts/download/maia3.sh`, `scripts/analysis/maia3_predict.py` (`--check`: identical to the authors' engine on 60 positions).
- Licence AGPL-3.0: fine for private research; a public service built on it would probably have to publish its code.

### Blitz: Maia-3 wins again
20,000 moves from 4,000 blitz games of November 2025, after the training data of all four models.

| Model | Exact move | Log loss | Difference from Otter, 95% interval |
|---|---:|---:|---|
| Maia-1 | 51.7% | 1.518 | +0.119 to +0.137 |
| Maia-2 blitz | 52.0% | 1.481 | +0.085 to +0.099 |
| Otter (not trained on blitz) | 54.9% | 1.390 | reference |
| **Maia-3** | **56.4%** | **1.325** | −0.071 to −0.058 |

It wins in every rating band and at every clock level. At 2000+, people only: 59.1% against Otter's 55.2% (3,269 moves).
Leaving out computer accounts changes nothing (`scripts/analysis/hard_moves_bots.py`).

### Only moves: how much more often people find them than the model expects (points, people only)

| Group | Maia-1 | Maia-2 | Otter | Maia-3 (95%) |
|---|---:|---:|---:|---|
| Rapid, all | +8.7 | +4.3 | +2.4 | +3.1 (+2.3 to +4.0) |
| Rapid, 2000+ | +16.4 | +11.9 | +8.2 | **+5.1** (+2.5 to +7.6) |
| Blitz, all | +7.8 | +4.1 | +2.3 | +1.7 (+0.7 to +2.7) |
| Blitz, 2000+ | +12.2 | +8.7 | +6.3 | **+2.8** (+1.0 to +4.6) |

- Maia-3 has the smallest gap for strong players, but a gap remains, so the correction layer is still needed.
- **It expects too much of people in time trouble,** because it does not see the clock: with under 10 seconds left, −4.8 points in blitz (−7.7 to −2.2) and
  −6.3 in rapid (−11.9 to −1.2), bots included. Otter, which sees the clock, is about right there. That is the case for combining the two.

The findings below are from the first test, before Maia-3.

## Findings
1. **Otter is the best of the three on rapid**, at every rating band and clock level tested.
2. **Its advantage comes from seeing the previous moves, not from the clock.** Without them it is worse than Maia-2.
   Scrambling the clock costs only 0.017; removing the moves costs 0.118.
3. **All three underestimate humans on only moves** (best move ≥ 10 win-probability points ahead; Stockfish 20k nodes,
   first 10,000 positions). With over 60% of the clock left, players find them 69% of the time (66–72%, n = 1,030);
   Otter says 65%, Maia-2 63%, Maia-1 60%. Used as they are, they would **overstate evidence against honest players**.
4. **A long think does not mean a better chance** on hard only moves (Maia-2 gives them under 30%): found 31% after
   2–5 s (n = 67), 27% after 5–15 s (n = 113), 19% after 15–45 s (n = 77). The intervals overlap, so this is a hint, not
   a result. Likely reason: people think longest when they do not see the answer.
5. **Whether more time left helps on hard only moves is still open**: only 18 of the 285 had under 30% of the clock left.

## Limits
- "Hard" is defined with Maia-2, which biases its own number down in that group; compare the other two there.
- The sample may include undetected cheaters, who would push the "really found" rates up.
- Rapid only. Otter was not trained on blitz and has not been tested on it here.
- Otter puts all players rated 2000+ in one group, like Maia-2.
- Position 16 of the chess-pro test: Otter gives Kh5 24–33% in a 10-minute game whatever the clock, and about the
  same for an 1100 as for a 2000. Maia-1 gives 4%. Single positions can be far off.

## Using Otter correctly
- Its published `predict` always sends a zero increment, though it was trained with the real one. `src/fishy/features/otter.py`
  calls the network directly and sends the right value.
- It was trained with the clock *after* the move. The clock before it works nearly as well, and is the one we
  know when deciding whether a position is critical.
- It does not run on Apple GPUs (missing PyTorch operation). On the CPU, five versions of 20,000 positions took 15 minutes.

## Reproduce
`scripts/download_otter.sh`, then the commands at the top of `scripts/analysis/human_models_by_clock.py`.
Games: `uv run python scripts/sample_lichess.py --month 2025-10 --n 4000 --speeds rapid`.
