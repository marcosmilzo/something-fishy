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

First trial, 1,500 positions of the same set, run here:

| | Exact move | Log loss |
|---|---:|---:|
| Maia-3 23M | 57.4% | 1.269 |
| Maia-3 ponder 23M | 58.7% | 1.245 |
| Maia-3 79M | 58.1% | 1.238 |
| Allie 2.2 | 58.1% | 1.191 |

- It uses the clock: with the clocks of other positions its log loss worsens from 1.245 to 1.275.
- Unit: the clock divided by 100, as in the authors' code; dividing by 1, 60 or 1,000 is worse.
- Better than the normal 23M (log loss -0.025, 95% range -0.035 to -0.013), behind Allie. We do not know which months it was trained on.
