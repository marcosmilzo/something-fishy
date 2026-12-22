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
