# Rebuilding Chess.com's Strength Score (2026-12-25)

Measured with `scripts/analysis/strength_score_versions.py` on 616 of Niemann's classical games, 74 events, 22,313 decisions.
Best move: 100,000 nodes. Values of the other moves: 20,000 nodes, five lines, so still noisy.

**In short:** partial credit for near-equal moves with a deep search explains **74%** of the differences between their event scores. Rewarding hard moves adds nothing. See round two below.

**Round one:** giving **partial credit for near-equal moves** follows their score clearly better than counting best moves only.
But we mostly rebuild how his level rose over the years. What makes one event stand out from his usual level is still nearly unexplained.

## The formula
`scripts/analysis/strength_score_formula.py`, fitted on all 74 events:

1. Take his moves from move 9 on, except forced ones (only one legal move).
2. Stockfish values its five best moves and the move played (300,000 nodes).
3. Turn values into winning chances: 100 / (1 + e^(−0.00368208 × centipawns)), as Lichess does.
4. Loss = chance after the best move − chance after the move played, never below 0.
5. Credit = e^(−loss / 4): 1.00 for the best move, 0.78 for a loss of 1 point, 0.29 for 5, 0.08 for 10.
6. **Score = −65.1 + 179.7 × average credit of the event.**

As one formula, for an event with N counted moves, where bᵢ and pᵢ are the centipawn values of the best move and of the move played:

$$S = -65.1 + 179.7 \cdot \frac{1}{N}\sum_{i=1}^{N} \exp\left(-\frac{\max(0,\; W(b_i) - W(p_i))}{4}\right), \qquad W(x) = \frac{100}{1 + e^{-0.00368208\,x}}$$

Values are from the side of the player to move; a forced mate counts as ±1000.

The 4, −65.1 and 179.7 are ours, chosen to follow Chess.com's numbers for one player in classical games; expect to refit the last two for other players and speeds.
Typical error: 3.6 points on these events.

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

## Round two, same day: deeper values help, rewarding hard moves does not
`scripts/analysis/strength_score_hard_moves.py`, same 22,313 decisions, now with the five best moves and the move played searched to 300,000 nodes
(15 times deeper). The credit rule was not tuned again. Hard moves: a model says what a player of his rating would score on average in each position.
*Extra credit* is what he earned minus that; *weighted credit* counts a position more when that average is low.

| Version | Score of the event (95%) | Score minus his usual score (95%) |
|---|---|---|
| His rating alone | 51% (32 to 63) | −5% (−13 to −3) |
| Partial credit, old quick search | 65% (50 to 75) | 18% (−4 to 34) |
| **Partial credit, deep search** | **74% (63 to 81)** | **21% (1 to 38)** |
| Partial credit + rating | 77% (67 to 84) | 34% (14 to 50) |
| Weighted credit, five difficulty models | 69 to 75% | 15 to 22% |
| Extra credit, five difficulty models | 8 to 23% | −5 to 12% |
| Chess.com's own best-move rate | 59% (42 to 70) | 13% (−6 to 27) |
| Chess.com's own rate + our partial credit | 81% (73 to 87) | 20% (0 to 37) |

- **Depth:** the deep search gains 9 points (2 to 17) for the event score. Partial credit now clearly beats his rating alone, by 23 points (8 to 40).
- **Hard moves:** no weighted version is better than plain partial credit (differences −5 to +1 points, every range includes 0). Extra credit alone is much worse, as
  expected for the event score: it takes out the level the score is meant to show. It does not help against his usual score either.
- **This says Chess.com's score probably does not reward hard moves. It does not say hard moves are useless for finding cheating:** here the target is their score, not known cheating.
- **The human models expect too little of him:** he earned 0.830 credit per move; Maia-1 expects 0.622, Maia-2 0.639, Otter 0.654, Maia-3 0.698. Regan's formula, fitted to master games, expects 0.832.
  Part of this is classical games, which none of the human models learned from.
- About 20 versions were compared on the same 74 events, one player only, so small differences mean nothing.

## Next
1. Use plain partial credit with deep values as our Strength Score.
2. Test it as a detector on the online games, alone and next to Regan's method and move evidence.
3. Try hard moves there again, after the correction layer for the human models.
