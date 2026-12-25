# Rebuilding Chess.com's Strength Score: first round (2026-12-25)

Measured with `scripts/analysis/strength_score_versions.py` on 616 of Niemann's classical games, 74 events, 22,313 decisions.
Best move: 100,000 nodes. Values of the other moves: 20,000 nodes, five lines, so still noisy.

**In short:** giving **partial credit for near-equal moves** follows their score clearly better than counting best moves only.
But we mostly rebuild how his level rose over the years. What makes one event stand out from his usual level is still nearly unexplained.

## Step 1: do we get their best-move rate?
Correlation with Chess.com's rate over 74 events: **0.79** (0.71 to 0.87) with the deeper search, 0.74 (0.61 to 0.83) with the old one. The ranges overlap, so the gain itself is not proven.
Dropping decided positions or more opening moves changes nothing we can measure, so we cannot tell which moves they count.

## Step 2: three versions, tested on events they have not seen
Share of the differences between event scores that each version explains. 100% would be perfect.

| Version | One event left out (95% range) | One year left out |
|---|---|---:|
| His rating alone: the bar to beat | 51% (32 to 63) | 51% |
| A. Best move only | 37% (13 to 53) | 32% |
| **B. Partial credit for near-equal moves** | **65% (51 to 75)** | **64%** |
| C. Average loss | 52% (36 to 64) | 49% |
| B + how often he was ahead or level | 68% (54 to 78) | 66% |
| Chess.com's own best-move rate | 59% (41 to 70) | 57% |
| Chess.com's own best-move rate + our average loss | 73% (62 to 81) | 72% |

- **Partial credit:** a move that costs x points of win probability earns e^(-x/4), so a move 1 point worse than the best still earns 78%. Rates of 2, 4 and 8 work equally well (63 to 65%).
- **B beats A** by 28 points (11 to 48) and C by 13 (6 to 22). Its lead over his rating alone, 15 points, is not certain (-2 to 31).
- **Their score uses more than the best-move rate:** our average loss adds 14 points (5 to 26) to their own rate.

## Step 3: the harder question
Chess.com looks for events *above a player's usual level*. For that number no version is reliable: the best explains 15% (-5 to 30) of the differences.
Even their own best-move rate explains only 13%. Possible reasons: luck over 5 to 11 games, our noisy values, or an ingredient we do not know.

## Limits
- One player and classical games. Chess.com built the score mainly for online games.
- We compared 14 versions on the same 74 events, so the best one looks a little better than it is.
- A straight line turns each measure into a score. Theirs is probably scaled differently.

## Next
1. Deeper values for the near-equal moves (five lines at 100,000 nodes or more), then repeat step 3.
2. Give credit by the chance that a player of that rating finds the move (Maia, Otter, Regan's model): a hard best move should count more than an obvious one.
3. Try the partial-credit score as a detector on the online games.
