# Detecting engine assistance with human move models: technical summary

*Draft, updated 30 December 2026, with the final test. Simple version: [simple.md](simple.md). Every number links to a note that names the script and sample behind it.*

## Abstract
We score each move by the log-likelihood ratio between an assisted player and an honest player of the same rating, taking the honest side from a pretrained human move model. On ChessFraud (KDD 2026; hint-level ground truth, 5+0 blitz) this reaches a per-game AUC of **0.90** (95% CI 0.85–0.94) on 364 player-games of 30 open players rated below 2400, against 0.81 for the best score without a human model, and **0.73** (0.67–0.81) against 0.58 when at most 25% of moves were assisted. No parameter was fitted to assisted games. At a threshold set for 1% FPR on 1,279 honest Lichess blitz games, recall is 49% (38–61) and 0 of 200 honest ChessFraud games are flagged. The finished detector returns one score per player and its rank among 279 honest players, with no threshold; synthetic assistance on two critical moves per game over half of 25 games puts 75% of accounts in the top 1%, careful assistance on one move per game 4%. A held-out set of 17 players is still unopened. Separately, a three-constant formula reproduces 73–74% of the variance in Chess.com's published Strength Scores.

## Setup

| Component | Choice |
|---|---|
| Engine | Stockfish, 300,000 nodes, MultiPV 5, clean hash per position |
| Win probability | W(cp) = 100 / (1 + e^(−0.00368208·cp)), mate = ±1000 cp |
| Positions | from half-move 17; forced and repeated positions dropped; for most tests also \|eval\| > 600 cp |
| Human models | [Allie 2.2](https://github.com/y0mingzhang/allie) (main), [Maia-3 23M](https://github.com/CSSLab/maia3) (always run next to it) |
| Ground truth | [ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud): 505 games, 49 consenting players; split by player into 32 open (654 player-games) and 17 locked |
| Honest null | Lichess, November 2025: accounts at least a year old with 500+ games, or titled; unmarked a year later |
| Intervals | 95%, bootstrap over whole players unless noted |

**Safeguards.** Splits are by player. For the main tests the decision rule was written into the script header before the run. Patterns found on ChessFraud must pass a Holm-corrected permutation test in at least 3 of 4 rotations and keep their sign in all 4 left-out groups ([patterns.md](../patterns.md)).

## Hypotheses and results

| # | Hypothesis | Verdict | Key number |
|---|---|---|---|
| H1 | Engine agreement separates assisted from honest games | yes, weakly at low assistance | AUC 0.76; best baseline 0.81, and 0.58 at ≤25% assistance |
| H2 | A human move model as the null improves detection | **supported** | AUC 0.90 / 0.73 |
| H3 | The human models are calibrated for honest players | Allie yes below 2400 (one marginal miss); at 2400+ only after correction; Maia-3 only after correction | find ratio 1.00–1.02; at 2400+ 1.05 raw, 1.01 corrected |
| H4 | Assistance starts at high-stakes moments | supported, small | +3.7 points per SD |
| H4b | Stronger players choose more critical moments | no evidence | −0.1 points (−1.6 to +1.4) |
| H4c | Stakes-weighted evidence beats uniform evidence against selective assistance | only if the cheater hits the top-stakes move; not when he goes by feel | 1 move/game, 50 games: 88–94% vs 21–41%; by feel 10–29% vs 12–32% |
| H4d | A within-player contrast separates selective cheaters from under-rated strong players | not sufficient alone | 51–65% of cheaters; 13–15% of real players under-rated by 400 (limit set at 10%) |
| H5 | Time use reveals assistance | pattern confirmed, added value not | AUC 0.69 alone |
| H6 | Assisted players err less than expected at hard moments | supported | loss ratio 0.24 vs 0.95; AUC 0.77 |
| H7 | Assistance is serially dependent, and modelling order helps | dependence yes, gain from order not shown | +0.8 points AUC (−0.3 to +1.9) |
| H8 | Comparing with a player's own past improves detection | no gain over two evenings; harmful for constant cheaters | −16 points recall |
| H9 | Honest players are stable from month to month | no clear change found | SD +0.010 (−0.010 to +0.017) |
| H10 | Aggregating games exposes light assistance | at 25% yes; at 10% partly | 84–97% after 20 games; 29–49% after 50 |
| H11 | The Strength Score can be reconstructed | largely | R² 0.74 fitted, 0.73 on other players |
| H12 | Detection survives a different assisting engine | yes, reduced | lc0: −4 points (Allie), −3 (Maia-3) on average; −13 and −10 where detection is highest |
| H13 | The score transfers to rapid | partly | see *The finished detector* |

### H1. Baselines
395 player-games with enough moves for all detectors (223 honest, 172 assisted); null models fitted on Lichess rapid only ([detectors-test.md](../detectors-test.md)).

| Detector | AUC | Recall at 5% FPR |
|---|---:|---:|
| First-choice match rate | 0.76 (0.71–0.81) | 35% |
| Match-based LLR (our version of ChessForensics' method) | 0.79 (0.73–0.84) | 44% |
| Regan-style choice model, z-score | 0.79 (0.73–0.84) | 42% |
| Average partial credit ("Strength Score") | 0.79 (0.74–0.85) | 44% |
| **Credit above expected** | **0.81 (0.77–0.86)** | **49%** |

Credit is e^(−loss/4), with loss in win-probability points. "Above expected" subtracts a gradient-boosting prediction from rating and the engine values of the position, never from the move played. All detectors here are our own reimplementations from papers.

### H2. Human-model likelihood ratio
For the move played *m* in position *x*:

LLR(m) = log [ E(m | x) / H(m | x, rating, clock) ]

- **H** is the human model, mixed with 1% uniform over legal moves.
- **E** spreads over the five engine lines in proportion to e^(−cost/τ), averaged over τ ∈ {0.5, 2, 5} points, plus 2% of H.
- A game is scored by a two-state hidden Markov model (assistance off/on), averaged over a fixed grid of switching habits, or by a mixture over assistance rates that ignores order.

364 player-games below 2400: 164 assisted, 200 honest ([human-evidence.md](../human-evidence.md)).

| Score | AUC, any | AUC, ≤25% (39 games) | Δ against credit above expected |
|---|---:|---:|---:|
| Credit above expected | 0.81 (0.76–0.86) | 0.58 (0.48–0.66) | |
| Multi-feature HMM trained on ChessFraud, cross-fitted by player | 0.86 (0.82–0.90) | 0.66 (0.57–0.74) | +4.6 (+2.1 to +7.3) |
| **LLR Allie, HMM (primary)** | **0.90 (0.85–0.94)** | **0.73 (0.67–0.81)** | **+8.4 (+3.3 to +13.6)** |
| LLR Allie, no order | 0.89 (0.84–0.93) | 0.70 (0.63–0.77) | +7.4 (+2.4 to +12.4) |
| LLR Maia-3 corrected, HMM | 0.89 (0.84–0.93) | 0.70 (0.63–0.78) | +7.3 (+2.6 to +12.1) |

The primary score's lead over the trained HMM is +3.7 (+0.2 to +7.1), marginal. Recall at the 1% Lichess threshold by share of assisted moves: ≤25%: 10% (0–23); 25–75%: 47% (35–60); >75%: 72% (53–91). Honest ChessFraud games flagged: 0% (0–2).

A surprise score alone ("this move is unlikely for a human") is weak: AUC about 0.61. The gain comes from the ratio, which needs both the human and the engine side.

### H3. Calibration of the null
Ratio of observed to expected on 812 unseen honest players, one blitz game each ([correction-layer.md](../correction-layer.md)). "Find" is playing the engine's first choice.

| Rating | Allie, find | Maia-3 raw, find | Maia-3 corrected, find |
|---|---:|---:|---:|
| 800–1199 | 1.01 (0.98–1.05) | 1.06 (1.02–1.09) | 1.00 (0.97–1.04) |
| 1200–1599 | 1.00 (0.97–1.03) | 1.03 (1.00–1.06) | 0.99 (0.96–1.02) |
| 1600–1999 | 1.02 (0.99–1.05) | 1.05 (1.02–1.08) | 1.01 (0.98–1.04) |
| 2000–2399 | 1.00 (0.98–1.03) | 1.04 (1.01–1.07) | 1.00 (0.97–1.02) |
| 2400+ (n = 28) | **1.09 (1.03–1.15)** | **1.12 (1.05–1.19)** | 1.07 (1.00–1.13) |

The correction is a ridge-penalised conditional logit over legal moves (log-probability, cost and engine-rank terms, interacted with rating and clock), selected by cross-validation on the fitting players. For Allie it changes nothing below 2400. Corrected Maia-3 still misses on loss at hard moments at 1200–1599 (1.09, 1.03–1.15). Calibration does not change detection (AUC of the H6 check 0.77 before and after). A second test added 381 trusted players rated 2400+ (1,003 test players, 220 of them 2400+). There, raw Allie is off in finds (1.05, 1.03–1.07) and losses at hard moments (0.87, 0.82–0.93); corrected it is not (1.01, 0.99–1.03; 0.97, 0.90–1.03). Corrected Maia-3 likewise (0.99; 0.99). The detection results in this post still cover players below 2400 only.

Allie's training data includes the month of our honest games. A test over ten months, against Maia-3 as control, found no advantage on trained months: −0.002 log loss (−0.008 to +0.005).

### H4. Stakes
Stakes = Σ over moves of p_human(m) × win probability lost. 3,053 moments in 223 assisted games where the previous move was unassisted. Within-game regression, controlling for ply, clock and evaluation: +3.7 points in the chance that assistance starts per SD of log stakes (+1.8 to +5.6), Holm p = 0.001, same sign in 4 of 4 groups. Raw rates: 16% (lowest stakes) to 20% (highest). After a fall of more than 15 points it starts 36% of the time (25–49), against 15% when little changed; this is a lead, not confirmed by the linear test. Repeated on the 2,277 of these moments that were not already decided, the result holds with either model, corrected or not ([critical-moments.md](../critical-moments.md)). A second component, a shift of 15+ points in win probability since the player's previous turn, was not confirmed (falls +3.2 points, −4.1 to +10.5; rises +5.5, −3.1 to +18.1; 0 of 4 rotation turns) and does not improve on stakes ([critical-moments.md](../critical-moments.md)). Nor was a third: in worse positions, how much the choice among sound moves changes what a human opponent is likely to give away (+0.3 points per SD, −2.1 to +2.5; 0 of 4 turns). Both carry zero weight.

### H5. Time
Assisted players slow down less on hard moves: confirmed in 4 of 4 rotations, 0.52 SD with Allie's expected time. Alone AUC 0.69 (0.64–0.74). Added to credit above expected: +2.5 points (−0.0 to +4.9), not established. Within assisted games, single-move timing is uninformative (49–51%) ([thinking-time.md](../thinking-time.md)).

### H6. Error deficit
At positions with stakes ≥ 5 points, observed over expected loss with Allie: assisted moves 0.24 (0.15–0.34), honest games 0.95 (0.90–1.00). Per-game AUC 0.77. Added to credit above expected in an earlier version: +1.9 points (−0.5 to +4.3), not established.

### H7. Serial dependence
An assisted move is followed by another 90% of the time, an unassisted one by an assisted one 18%. Shuffling within games shrinks the gap from 71 to about 35 points, so part of it is real clustering. Modelling order helps to locate assisted moves (AUC 0.75 against 0.68 per move) but its gain on the game score is not shown ([help-on-off.md](../help-on-off.md)).

### H8–H10. Across games
- **Own past** (ChessFraud, blocks of 3 games, 5% FPR): no change when the other games are honest (−1, −4 to +1); recall falls 68% → 52% when all are assisted. More games help far more: 49%, 67% and 79% recall with 1, 3 and 5 games. Rule adopted: the own past may add suspicion, never remove it ([strength-jump.md](../strength-jump.md)).
- **Stability** (28 trusted players, 100 games each over ten months): between-month SD of credit above expected +0.010 (−0.010 to +0.017), against 0.020 sampling noise for 10 games; negative values mean less variation than chance. A real change nearly as large as the noise is not excluded. A planted SD of 0.030 is recovered as 0.029–0.030.
- **Change detection** (assistance inserted from a hidden date, nominal 1% FPR from shuffled histories). Two assistance models: *person* samples near-equal engine moves in proportion to Allie's probabilities; *real* transplants the evidence of actual assisted ChessFraud moves, matched on how findable the first choice was.

| Assisted moves | Games | Credit above expected (person / real) | LLR Allie, person | LLR Allie, real |
|---:|---:|---:|---:|---:|
| 25% | 10 | 25% / 2% | 78% (68–86) | 56% (46–66) |
| 25% | 20 | 69% / 16% | 97% (96–99) | 84% (78–90) |
| 10% | 20 | 5% / 0% | 29% (20–38) | 14% (9–21) |
| 10% | 50 | 10% / 0% | 49% (37–59) | 29% (16–41) |

The two realistic models were added after a first run with uniformly sampled near-equal moves gave an implausible 98% at 10%/50 games; 24% of those moves had LLR > 2, against 8% of real assisted moves. 28 players cannot verify a 1% FPR ([between-games-plan.md](../between-games-plan.md)).

### H11. Chess.com's Strength Score
S = −65.1 + 179.7 × mean(e^(−loss/4)) from move 9 on, forced moves excluded. Fitted on 74 events from the [2022 report](https://www.chess.com/blog/CHESScom/hans-niemann-report): cross-validated R² 0.74 (0.63–0.81). Frozen, on 154 tournaments of 11 other players (47,358 moves): R² 0.73 (0.54–0.84), typical error 3.5 points; rating alone 0.23, match rate 0.25. Uneven by player (correlation 0.15 to 0.97). Classical games only. Rewarding hard moves adds nothing ([strength-score.md](../strength-score.md)).

As a detector of online assistance the raw score is poor, because position difficulty dominates it. Our reconstruction says nothing about whether any player cheated.

## The finished detector
Per player: move LLRs with Allie and Maia-3, each game through the HMM of H2, games combined by a mixture over every possible first assisted game (assistance then lasts to the newest), mean of the two models. Newest 10 to 25 rated blitz games. **No threshold:** the output is how many of 279 trusted Lichess players score higher over about the same number of judged moves. An earlier 1% line was dropped as a parametric choice ([player-score.md](../player-score.md), [peer-review.md](../peer-review.md)).

Synthetic assistance in half of the games, share of accounts with at most 3 of 278 other honest players higher (chance: 1.4%):

| Assistance | 10 games | 25 games |
|---|---:|---:|
| 2 critical moves per game, any near-equal move | 37% | 75% |
| 1 critical move per game, any near-equal move | 11% | 23% |
| 2 critical moves per game, only moves with human probability ≥ 10% | 6% | 9% |
| 1 critical move per game, only moves with human probability ≥ 10% | 3% | 4% |
| Mean of ten scenarios | 11% | 21% |
| Mean, assistance in the older half instead | 7% | 9% |

- **Rapid** (Lichess 800–2399, 169 players, still with the 1% line): 2 honest players above it with each model; synthetic assistance noticed 14% (Allie) and 8% (Maia-3), against 21% and 12% in blitz.
- **Marked accounts:** 44% of 200 in the top 1%. Not a recall: marks are noisy and partly based on accuracy.
- **Robustness:** AUC of marked against honest accounts stays within 76.8–79.0% over eight alternative settings and four simpler versions (ours 78.1%).
- **Residual bias:** accounts with few judged moves still rank slightly higher (rank correlation 0.15 at 10 games, 0.24 at 25).

## Methodological findings
1. **Shared-engine leakage.** With synthetic cheaters at 25% over ten games and 1% FPR, a match-based LLR falls from 95% to 25% recall when the cheater uses a different search than the detector. Results from synthetic cheaters need a mismatched engine, and human-plausible move choice (see H10).
2. **Contaminated null.** Engine-match games and bot accounts in the "honest" sample shifted one player's index from 51.9 to 61.8 (50 = normal) on the 27 events available then.
3. **Search depth.** Two quick searches (20,000 nodes) of the same 7,931 positions agreed on the best move only 67% of the time.

## Limitations
- **Few players.** The headline AUC rests on 30 volunteers who were instructed to cheat, the ≤25% result on 39 games.
- **Reused open set.** Many scores were tried on the same open players, so optimism from selection is possible. The 17 locked players are the only clean confirmation (AUC 0.87).
- **Same engine family.** ChessFraud's plugin showed Stockfish 15 lines; we use Stockfish too. lc0 was tested with synthetic assistance only (H12); a language model is untested.
- **FPR.** The per-game 1% rests on about 13 honest games, and by rating varies between 0.3% and 1.9%. The rank of a player cannot resolve below 1 in 279.
- **Comparison group.** Long-standing, active accounts only; new or fast-improving players can rank high without assistance.
- **Inflated ratings.** Synthetic assistance leaves the rating unchanged. A long-term cheater's rating has risen, which should lower the evidence. Not measured.
- **Null purity.** "Trusted" players may include undetected cheaters.
- **Scope.** H1–H10 cover blitz below 2400 only; the finished detector's scope is given in its section.

## Final evaluation
One evaluation on the 17 locked players, with everything frozen. Its reading was fixed in `scripts/analysis/final_test.py`: single-game AUC at most 10 points below the open players' (0.88 with the finished score, both models, all ratings), and at most one honest set of 10 to 25 games with 3 or fewer of 279 honest players above it.

**Result: passed, at the limit on honest play.** AUC 0.87 (95% range 0.80 to 0.93; 125 helped and 151 honest games) against 0.88. One of 8 honest sets had 3 or fewer of 279 above it, the maximum allowed; so did 7 of 7 helped sets. Eight honest sets cannot measure a false positive rate. Details and the largest mistakes: [player-score.md](../player-score.md).

A remedy for under-rated strong players was tested and left out: marginalising over an honest level 0–800 points above the account flags 1% (Allie) and 6% (Maia-3) of the 2400+ group, but detects careful two-moves-per-game assistance at only 59% and 25%; the pre-set criterion (≥50% with both) is not met ([critical-moments.md](../critical-moments.md)).

## Main sources
- Linich et al., *ChessFraud*, KDD 2026, [doi:10.1145/3770855.3817587](https://doi.org/10.1145/3770855.3817587) (data CC BY 4.0)
- Regan & Biswas 2013, [paper](https://cse.buffalo.edu/faculty/regan/papers/pdf/ReBiNF13.pdf)
- Mirandola, *ChessForensics*, 2026, [repository](https://github.com/mlab-1/ChessForensics)
- [Allie](https://github.com/y0mingzhang/allie), [Maia-3](https://github.com/CSSLab/maia3), [Lichess open database](https://database.lichess.org/)
- Full review: [literature/review.md](../literature/review.md)
