# Does the chess-pro skill get its chess right? (test of 2026-12-22)

20 positions: 10 Lichess puzzles and 10 quiet middlegame positions from our 2024-01 sample, with
player ratings from 1100 to 1900. Two fresh agents answered blind: one followed the skill, the other
had no tools. Neither was told about the answer key. Reference: Stockfish, 5M nodes; all 10 puzzle
solutions match it.

| Measured | With the skill | No tools |
|---|---:|---:|
| Good move (loses ≤ 3 points of win probability) | 20/20 | 17/20 |
| Median win-probability error | 1 point | 9 points |
| Median error on "how many humans find this", vs Maia-1 | 0 points | 17 points |
| True statements about the board (attacks, pins, legal lines) | 80/80 | 80/80 |
| Judgements in the written explanation that hold | 14/15 | 5/12 |

## Reading the result
- The first three rows mostly show that the skill **reports the tools faithfully**: it reads Stockfish
  and Maia, and is scored against Stockfish and Maia. They don't show chess understanding.
- Unaided, the model finds good moves more often than expected. Its **judgement** is what fails: it
  called a slightly worse position winning (88% vs 45%), and dismissed the winning move in another.
- Known failure with the skill: position 3, "the rook is shut in and White will probably have to
  give it up". The move costs only about 6 points. Prose that goes beyond the printed output is the weak spot.

## Limits
- 20 positions and one run per agent: enough to spot big problems, not to measure small ones.
- The prose judgements were picked and given pass ranges by hand, after reading the answers, and several
  no-tools entries are its stated win probabilities. Treat 14/15 vs 5/12 as indicative.
- Puzzles are public, so the model may have seen some before.
- No strong human has reviewed the explanations.

## Changed after the test
The script gave 63% on position 14, where the reference says 89%. It now runs a separate, longer
single-line search and warns when two searches disagree. Rerun on the same 20 positions, the largest
error is 5 points. The agents were not retested with the new version.

## Maia-3 replaces Maia-1 (2026-12-26, `chess_pro_maia3.py`, output `data/analysis/chess_pro_maia3.txt`)
The "human" chances now come from Maia-3, run locked in. On 20,000 positions from real rapid games:

| Rating | Maia-1: exact move | Maia-3, single position | Maia-3, with earlier moves | Gain in log loss, single position (95%) |
|---|---:|---:|---:|---:|
| All | 50.4% | 52.7% | 55.3% | +0.107 (+0.098 to +0.117) |
| Under 1100 | 47.0% | 47.2% | 50.8% | +0.055 (+0.031 to +0.081) |
| 1100-1999 | 50.9% | 53.5% | 55.9% | +0.112 (+0.101 to +0.122) |
| 2000 and up | 52.3% | 56.4% | 58.5% | +0.177 (+0.136 to +0.218) |

- **Fair comparison or better:** Maia-1 had the earlier moves here; in the chess pro it usually did not.
- On the 20 test positions the two name the same most likely move in 13; the chance of the best move differs by 7 points (median), at most 24.
- The agents' test above was done with Maia-1 and not repeated.

## Reproduce
```bash
uv run python scripts/analysis/chess_pro_test.py select --out DIR
uv run python scripts/analysis/chess_pro_test.py score --key docs/chess-pro-test/key.json docs/chess-pro-test/answers_*.json
uv run python scripts/analysis/chess_pro_prose_check.py --key docs/chess-pro-test/key.json
```
For a new test use another `--seed`, and keep `key.json` where the answering agent won't look.
