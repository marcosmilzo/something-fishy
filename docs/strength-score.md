# Rebuilding Chess.com's Strength Score (2026-12-25)

Measured with `scripts/analysis/strength_score_versions.py` on 616 of Niemann's classical games, 74 events, 22,313 decisions.
Best move: 100,000 nodes. Values of the other moves: 20,000 nodes, five lines, so still noisy.

**Conclusion (2026-12-26):** a simple formula, partial credit for near-equal moves after a deep search, reproduces most of Chess.com's Strength Score in classical games.
Fitted on Niemann alone, it explains **74%** of the differences between his event scores and, unchanged, **73%** (54 to 84) between those of 11 other players. Typical error: about 3.5 points.
This was the third and last attempt; the formula stays as it is. Rewarding hard moves adds nothing.

**As a detector:** the score as it is catches little online. Compared with what honest players earn in the same kind of position, it catches cheaters who vary their moves better than Regan's method or move evidence. See "As a detector" below.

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

## As a detector: it must be compared with the position, not only the rating
`scripts/analysis/strength_score_detector.py`, full output in `data/analysis/detectors/strength_detector.txt`. 2,239 Lichess rapid players (November 2025, computers removed),
one game each, 300,000-node search. Every player is scored by models fitted on other players only.

**The cheating is artificial:** a share of the moves is replaced. Three kinds of cheater:
- **same engine:** plays the detector's own first choice. Optimistic.
- **other search:** plays the first choice of our old quick search, which is the same move only 60% of the time.
- **varied moves:** plays any of the detector's five moves that costs at most 3 points of winning chance.

**Three versions of the score:** average credit as it is; minus what honest players of that rating earn; minus what honest players of that rating earn *in the same kind of position*
(learned from the engine values of the position, never from the move played). The last one is called **credit above expected** here.

Share caught when 1% of honest players are wrongly flagged (95% range):

| Games | Cheater, share of moves | Regan | Move evidence | Score as it is | **Credit above expected** | It + move evidence |
|---:|---|---:|---:|---:|---:|---:|
| 1 | same engine, 25% | 18% (14-21) | 20% (14-29) | 6% (4-8) | 11% (6-16) | 21% (15-28) |
| 1 | other search, 50% | 17% (14-21) | 11% (6-18) | 9% (5-11) | 19% (10-28) | 16% (10-22) |
| 1 | varied moves, 50% | 15% (11-18) | 7% (3-11) | 8% (5-11) | 20% (12-29) | 12% (7-17) |
| 4 | same engine, 25% | 34% (29-39) | 59% (49-66) | 14% (10-16) | 39% (33-47) | 59% (52-67) |
| 4 | other search, 50% | 42% (36-47) | 36% (27-44) | 27% (19-31) | 68% (61-75) | 54% (46-64) |
| 4 | varied moves, 50% | 37% (31-43) | 21% (15-28) | 25% (17-29) | 68% (61-74) | 41% (34-51) |
| 10 | same engine, 10% | 14% (9-18) | 29% (20-36) | 5% (3-7) | 15% (11-20) | 26% (19-34) |
| 10 | same engine, 25% | 69% (58-76) | 95% (90-97) | 34% (23-44) | 84% (77-89) | 95% (91-97) |
| 10 | other search, 25% | 25% (16-33) | 25% (16-32) | 12% (7-17) | 44% (34-56) | 38% (27-49) |
| 10 | varied moves, 25% | 22% (14-29) | 15% (9-19) | 11% (6-17) | 44% (35-54) | 29% (19-39) |
| 10 | none: 1800-2199 player on a "1000" account | 87% | 70% | 1% | 98% | 93% |

- **As it is, the Strength Score is a poor detector online.** Average credit is nearly the same at every rating (0.71 at 800-999, 0.71 at 1800-1999, 0.73 at 2200-2399):
  the rating explains 0% of the differences between single moves, rating and position together 23%. A simple position gives anyone a high score.
- **Credit above expected is the best detector over several games when the cheater does not copy our engine's first choice.** Varied moves, 50%, four games: 30 points above Regan (23 to 38) and 46 above move evidence (38 to 53).
- **Move evidence stays best against exact copying:** 19 points ahead (10 to 26) at 25% over four games. It only asks "was it the first choice?", so a cheater who varies escapes it.
- **They complement each other.** The simple sum of the two is never far from the better one with the same engine, but loses part of the gain otherwise. A better way to combine them is still to be found.
- **10% help stays nearly invisible** unless the engine is the same: 3 to 6% caught over ten games.
- **The deep search does not prove itself here.** With the cheater on the deep engine, detectors using the deep search catch far more than with the quick search (move evidence, 25%, ten games: 95% against 28%).
  But then cheater and detector use the very same search. The lesson is that **agreement between the two engines matters more than depth**, and that the results in [detectors-test.md](detectors-test.md) were optimistic.
  A fair test of depth needs a cheater with a third engine, such as lc0.

**Limits**
- Several games of a "player" are games of different people with similar ratings, as in the first detector test. A real player's habits repeat, so real false positives could be higher.
- 1,178 of the 2,239 games had enough moves for a verdict on a single game. A 0.1% line then rests on one or two players; those numbers are in the output file and too uncertain to use.
- "Varied moves" is defined with the same values and winning-chance scale as our credit, which favours the score somewhat. For "other search", 6.9% of the moves were outside our five and got the value of the fifth, slightly generous to the score and to Regan.
- Seven scores were compared on the same players. The players are ordinary accounts; some may have cheated.

## What the missing 26% looks like (2026-12-26)
`scripts/analysis/strength_score_missing.py`, output in `data/analysis/detectors/strength_missing.txt`. Every event is predicted by a line fitted on the other 73.

- **In points:** their scores run from 67 to 100. Always guessing the average misses by 7.2 points, our formula by 3.7. "74% explained" compares the squares of those two numbers. 62% of the events are within 3 points, 80% within 5.
- **Best lead: we do not reproduce their best-move rate.** Where their rate is higher than ours, their score is also higher than ours (correlation of the misses +0.45, 0.28 to 0.60). They use another engine setting, count other moves, or both.
- **Counting other moves could matter:** leaving out a random quarter of the moves shifts our scores by 1.8 points.
- **But simple rules for leaving moves out do not help:** 13 variants gave 66 to 76%, against 74% now. Counting only positions with more than 14 pieces gave 76%, well within luck.
- Weighting moves by how much the choice matters is much worse (44%).
- A higher rating goes with a higher score than ours (+0.28, 0.01 to 0.51).

### Attempt 1 at their best-move rate: we are close to the limit
`scripts/analysis/t1_match.py`, output in `data/analysis/detectors/t1_match.txt`. Their rate averages 55.6% over the 74 events.

| Our setting, all moves from move 9 | Level | Correlation (95%) | Typical difference |
|---|---:|---|---:|
| 20,000 nodes | 54.3% | 0.74 (0.61 to 0.83) | 3.7 points |
| 100,000 nodes, one line | 57.5% | 0.79 (0.71 to 0.86) | 3.7 |
| **300,000 nodes** | **55.0%** | **0.83 (0.76 to 0.89)** | **2.8** |
| 300,000 nodes, near-equal moves count too (within 0.5 points) | 66.6% | 0.71 (0.60 to 0.80) | 11.6 |

- **They count the first choice only,** as far as we can see: every looser rule is worse, and gives a much higher level.
- **No rule for leaving out moves helps.** 120 settings were tried; choosing among them does not improve events not used for the choice.
- **What is left is mostly the engine's own instability.** Two of our own searches differ from each other by 2.3 points per event; our best one differs from theirs by 2.8.
- So the exact engine matters more than cleverer rules. Next attempt: a Stockfish version from the time of the report (2022).

### Attempt 2: a Stockfish from 2022 comes less close, not closer
`engine_2022_compare.py`: same 74 events, 22,313 moves, 300,000 nodes and rules; only the engine changes to Stockfish 15 (April 2022).

| Engine | Correlation with their best-move rate | Typical difference | Share of their event score explained |
|---|---:|---:|---:|
| **Stockfish today** | **0.83** (0.76 to 0.89) | 2.8 | **74%** (63 to 81) |
| Stockfish 15 | 0.75 (0.65 to 0.83) | 3.8 | 65% (51 to 75) |
| Average of both | 0.81 (0.74 to 0.87) | 3.0 | 72% (60 to 80) |

- The loss is probably not luck: -0.08 (-0.14 to -0.01) in correlation, -8 points (-16 to -2) in the score.
- **Our guess from attempt 1 was wrong:** matching the version of the time does not help.
- It does not show which engine they used. At equal nodes the older engine is weaker, so its first choice may be further from a long search than today's; they may have searched much longer. The two engines agree on the best move in only 67% of positions.

**Did we overfit to today's engine?** Tested with `engine_overfit_check.py`: each engine chooses its own settings (60 combinations of credit rate and first counted move), always without seeing the event it is judged on.

| Engine | Our setting | Chooses its own, blindly | Fit on half of the events, test on the other half |
|---|---:|---:|---:|
| Stockfish today | 74% (63 to 81) | 73% (62 to 81) | 72% (55 to 80) |
| Stockfish 15 | 65% (51 to 75) | 65% (50 to 74) | 62% (39 to 74) |

The settings are not the reason: today's engine keeps its result, Stockfish 15 gains nothing from its own settings, and today's engine wins in 96% of the random halves.
What this cannot rule out: everything rests on **one player and 74 events**, and we tried several searches on them. The formula may not hold for other players. Decision: Stockfish 15 is dropped.

## Attempt 3: the frozen formula on 11 other players (set up 26 Dec 2026, before any engine result)
**Question:** does the formula fitted on Niemann alone reproduce Chess.com's scores of other players? Nothing is refitted: rate 4, from move 9, −65.1 + 179.7 × credit.

- **Their scores:** read from the dot charts in the report (`strength_score_dots.py`), typical reading error 0.01 points on 43 of Niemann's events.
- **Games:** slow over-the-board games only, from Gigabase 2015-2022 (`gigabase_peers.py`). Rapid, blitz and online events are filtered out by name, time control and games per day.
- **Matching** (`match_peer_events.py`): by date and number of games only, never by our own score. 349 tournaments, 2,964 games. Unclear dots are dropped.
- **Test set** (`peer_positions.py`): 14 tournaments per player at random, 154 tournaments, 1,313 games, 47,358 moves.
- **Test** (`peer_strength_test.py`): share explained by the frozen formula, against rating alone and best-move rate (their lines also from Niemann).
  Success: clearly above 0 and above rating alone, ranges included. The other 195 tournaments stay unused, for a check if we ever change the formula.
- **Limits:** all young, very strong players, classical games; the dots do not say which games Chess.com used, so some of ours may differ from theirs.

### Result: the formula holds for other players
`peer_strength_test.py`, output in `data/analysis/detectors/peer_strength.txt`. 154 tournaments, 11 players, 47,358 moves. All three lines are fitted on Niemann only; 95% ranges.

| | Share explained | Correlation | Correlation inside a player | Average error | Typical error |
|---|---:|---:|---:|---:|---:|
| **Our formula** | **73%** (54 to 84) | 0.85 (0.75 to 0.92) | 0.85 (0.71 to 0.93) | -0.1 | 3.5 |
| Best-move rate | 25% (-17 to 47) | 0.63 | 0.65 | -2.6 | 5.8 |
| Rating alone | 23% (4 to 35) | 0.49 | 0.45 | -0.3 | 5.9 |

- **Success by the rule set beforehand:** clearly above 0 and above rating alone, by 49 points (31 to 68). It also beats best-move rate, by 48 points (25 to 84).
- **No shift:** on average our scores are 0.1 points below theirs, so the two constants fitted on Niemann also fit players they have never seen.
- **It follows a player's good and bad tournaments,** not only who is stronger.
- **Not equally well for everyone:** correlation is 0.73 to 0.97 for nine players, 0.59 for Van Foreest and 0.15 for Xiong (14 tournaments each, so uncertain). The largest misses are 9 to 11 points.
  Possible reasons, not tested: luck, or games of ours that differ from the ones Chess.com counted.
- **What it does not show:** that this is their exact formula, that it works for rapid, blitz or weaker players, or that a high score means cheating.

**How to go on** (written before attempt 1): first reproduce their published best-move rate for the 74 events (engine version, depth, which moves count), and only then touch the score. That gives a second published number per event to check against, which protects us from fitting luck.

## Next
1. Use credit above expected and move evidence side by side; find a better way to combine them.
2. Replace the position model by the corrected human models once the correction layer exists, and try hard moves again.
3. Repeat with a cheater who uses another engine (lc0).
