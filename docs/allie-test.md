# Allie 2.2 and Maia-3 "ponder" against Maia-3

Question: is there a better human model than Maia-3 for us, and does knowing the clock help? Log loss: lower is better.

## Lichess blitz of July 2026 (`july_table.py`, `july_compare.py`)
80,000 positions from 6,191 games, 20,000 for each rating band. The positions and every answer in this table were **published by Allie's authors**; we rebuilt the positions and compared the answers our own way, but did not rerun the models. Allie was not trained on that month (their statement).

| | Maia-3 23M (ours) | Maia-3 79M | Allie 2.2 |
|---|---:|---:|---:|
| All: exact move | 58.3% | 58.8% | **60.4%** |
| All: log loss | 1.247 | 1.227 | **1.168** |
| Rating under 1400 | 1.419 | 1.408 | **1.356** |
| Rating 1400 to 2000 | 1.264 | 1.250 | **1.197** |
| Rating 2000 to 2400 | 1.193 | 1.169 | **1.111** |
| Rating 2400 and up | 1.114 | 1.080 | **1.008** |
| Under 10 seconds left | 1.370 | 1.343 | **1.065** |
| 10 to 30 seconds left | 1.101 | 1.074 | **0.979** |
| 30 to 60 seconds left | 1.090 | 1.057 | **0.992** |
| 60 seconds or more left | 1.239 | 1.216 | **1.166** |

Clock rows: from half-move 17. All differences between Allie and Maia-3 23M are far outside chance (95% ranges in `data/analysis/july/compare.txt`).

- Allie is better in every band, most of all for strong players and with little time left. It sees the clock and the whole game; the published Maia-3 models do not see the clock.
- A better human model is not yet a better detector. That is the ChessFraud test (`allie_predict.py`, `allie_compare.py`).

## Maia-3 "ponder" (`ponder_predict.py`)
The file has no description. Loading it shows what it is: a Maia-3 of 23M that is also given the **time control and the clock left**, and also **foresees the thinking time**, in 30 steps from under a second upward.

8,000 positions of the same set, ponder run here, the others as published:

| | Exact move | Log loss | Log loss under 30 seconds left (808 positions) |
|---|---:|---:|---:|
| Maia-3 23M | 59.1% | 1.224 | 1.163 |
| Maia-3 ponder 23M | 59.3% | 1.208 | 1.104 |
| Maia-3 79M | 59.6% | 1.200 | 1.130 |
| Allie 2.2 | 60.7% | 1.145 | 0.961 |

- It uses the clock: with the clocks of other positions its log loss worsens from 1.373 to 1.411 (first 1,500 positions).
- Unit: the clock divided by 100, as in the authors' code; dividing by 1, 60 or 1,000 is worse.
- Better than the normal 23M (log loss -0.016, 95% range -0.020 to -0.011), most with little time left; clearly behind Allie. We do not know which months it was trained on.

## ChessFraud, open players (`allie_predict.py`, `allie_compare.py`)
Real games at 5+0, not played on Lichess, so unseen by both. All models run here; same positions, from half-move 17, no forced moves.

| | Maia-3 23M | Allie 2.2 | Average of the two |
|---|---:|---:|---:|
| Moves without help (11,299): exact move | 59.4% | **61.8%** | 61.3% |
| Moves without help: log loss | 1.176 | **1.104** | 1.118 |
| Helped games against honest games (249 / 405): AUC | 62.1% | 60.8% | 61.5% |
| Helped moves against own moves in the same game: AUC | 52.3% | 50.8% | 51.4% |

- **Allie foresees honest moves better** (log loss -0.072, 95% range -0.086 to -0.060), the same gap as on Lichess.
- **It does not catch help better.** Between games the difference is within chance (-1.2 points, -3.4 to +1.0); move by move it is slightly worse. "Unlikely for a human" alone is weak evidence with either model; credit above expected reaches 81% (`docs/detectors-test.md`).
- **Thinking time is where Allie adds something new:** order agreement with the real time 0.72, against 0.19 for the usual time at that clock (10,792 moves without help). As a sign of help it beats our own expected time (69% against 63% AUC): [thinking-time.md](thinking-time.md).

## A fresh comparison: Lichess, September 2026 (`lichess_test_games.py`, `lichess_test_run.sh`, `lichess_test_compare.py`)
After the training of both models, and without published answers. 480 whole games drawn at random (60 for each rating band, blitz and rapid), 31,255 positions, all models run here. The comparison was written before any result was seen.

Check first, on 532 July positions: our Maia-3 gives the published answers exactly; our Allie agrees on 98.9% of the top moves, average log loss 1.204 against 1.206 published.

| | Exact move | Log loss | Difference from Maia-3 (95%) |
|---|---:|---:|---|
| **Blitz** (16,350 positions): Maia-3 23M | 58.2% | 1.238 | |
| Maia-3 ponder 23M | 58.5% | 1.221 | -0.017 (-0.021 to -0.013) |
| **Allie 2.2** | **60.5%** | **1.159** | -0.079 (-0.090 to -0.068) |
| Average of Maia-3 and Allie | 60.2% | 1.175 | -0.063 (-0.071 to -0.055) |
| **Rapid** (14,905 positions): Maia-3 23M | 58.2% | 1.250 | |
| Maia-3 ponder 23M | 56.8% | 1.310 | +0.060 (+0.050 to +0.070) |
| **Allie 2.2** | **60.3%** | **1.179** | -0.071 (-0.079 to -0.063) |
| Average of Maia-3 and Allie | 59.9% | 1.193 | -0.057 (-0.061 to -0.052) |

- **Allie wins in all eight groups** (blitz and rapid, four rating bands each), most from 2400 up in blitz (-0.130) and under 30 seconds left (-0.196).
- **Averaging the two does not help:** Allie alone is better.
- **"Ponder" is worse in rapid.** We do not know why; perhaps it was trained on blitz clocks only. No further use for it.
- Limit: Maia-3 79M was not run here; on July it closed about a quarter of the gap. Allie needs about 3.3 seconds per game on this Mac, Maia-3 about 110 positions per second.
