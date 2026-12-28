# Correction layer for the human models (started 2026-12-26)

**Why:** Maia-3 misjudges honest players by rating. At hard moments they lose 1.22 times what it expects at 800-1199, and 0.92 times at 2000 and up ([detectors-test.md](detectors-test.md)). Uncorrected, strong honest players look suspicious.
**What it does:** corrects the chances of Allie, our main human model since 2026-12-26 ([DECISIONS.md](DECISIONS.md)), and separately of Maia-3, which always runs next to it, for rating, clock left and how hard the move is, so that "20%" really means 20%.
**Done when:** on players it has not seen, expected and real agree within the 95% range in every rating band, rapid and blitz.

## Whom we trust
A player counts as trusted if one of these holds (`trusted_players.py`; accounts looked up on 2026-12-26 with `scripts/download/lichess_accounts.py`):
- **Long-standing:** account at least a year old on the day of the game (1 November 2025), open and unmarked today, over a year later, with at least 500 games of standard chess.
- **Titled:** a chess title shown by Lichess, open and unmarked, not a computer.

Neither rule looks at how well anyone played, so the detector's own signals do not enter. **Trusted does not mean proven honest:** cheaters who were never caught can be among them.

| Rating | Rapid: trusted of all | Blitz: trusted of all |
|---|---:|---:|
| 800-1199 | 193 of 600 | 536 of 846 |
| 1200-1599 | 356 of 600 | 935 of 1200 |
| 1600-1999 | 431 of 600 | 1000 of 1200 |
| 2000-2399 | 303 of 436 | 715 of 871 |
| 2400+ | 11 of 37 | 56 of 68 |
| **Total** | **1294** | **3242** |

## The set
All from games already on disk (November 2025, after Maia-3's training period): nothing to download.
- **Rapid:** the 1294 trusted players, already analysed by engine and Maia-3.
- **Blitz** (`blitz_positions.py`): 1656 players, one game each, 49,680 positions: 400 per band up to 2399, all 56 from 2400, titled players included. Half for fitting, half for testing, by player.
- Engine search of the blitz set: about 3 hours on 8 cores (estimate), queued on 2026-12-26 after the masters. Maia-3: done.

## Settled: Allie has probably seen these games, and it does not matter (2026-12-26)
Allie was trained on every Lichess month from May 2017 to August 2026 except July 2026 ([github-and-datasets.md](literature/github-and-datasets.md)); our honest games are from November 2025. On games it knows, Allie may look better than it is, and a correction learned there could be wrong on new games.
**Checked with the pilot:** is Allie closer to the moves played in the months it was trained on (February to June, August) than in the others (July, September to November), for the same players, and more so than Maia-3?
**No difference that matters, so the November 2025 games stay** (reading fixed before the run: whole range within ±0.02). `dated_pilot_months.py`, output in `data/analysis/dated_pilot/months.txt`; 28 players, 75,663 moves, 95% ranges from drawing the players again.

| Allie's lead over Maia-3 (log loss) | Trained months minus the others |
|---|---:|
| All ten months | -0.002 (-0.008 to +0.005) |
| July against June and August only | -0.004 (-0.018 to +0.009) |

Allie names the exact move in 59 to 61% of positions in every month, Maia-3 in 57 to 59%; Allie leads by 0.07 to 0.08 log loss in all ten.
Limits: blitz players below 2400 only, and months of 2026, while our honest games are from 2025.

Maia-3's correction does not have this problem.

## Result for blitz (2026-12-27)
**Allie needs no correction for blitz up to 2399. Maia-3 does, and its correction works, with one miss. From 2400 up both need it, and with it both are right (second test, below).** Strictly, "done" is not reached yet: no model is right in *every* rating group.

How it works (`src/fishy/models/correction.py`): every legal move's chance is reweighted by how likely the model finds it, what it costs, and whether the engine lists it, depending on rating and clock. Form and strength were chosen on the fitting players only: `correction_blitz.py choose`. Then tested once on 812 other players, 16,259 positions; reading fixed beforehand (`correction_blitz.py test`, output `data/analysis/correction/blitz.txt`).

Real / expected, 1.00 = right, 95% ranges. "Finds" = plays the engine's first choice. "Loses" = winning chance lost at hard moments (stakes of 5 points or more).

| Rating | Allie as it is: finds | Allie as it is: loses | Maia-3 as it is: finds | Maia-3 corrected: finds | Maia-3 as it is: loses | Maia-3 corrected: loses |
|---|---:|---:|---:|---:|---:|---:|
| 800-1199 | 1.01 (0.98 to 1.05) | 1.01 (0.95 to 1.06) | **1.06** (1.02 to 1.09) | 1.00 (0.97 to 1.04) | **0.94** (0.88 to 0.99) | 1.02 (0.95 to 1.08) |
| 1200-1599 | 1.00 (0.97 to 1.03) | **1.05** (1.00 to 1.11) | 1.03 (1.00 to 1.06) | 0.99 (0.96 to 1.02) | 1.02 (0.97 to 1.07) | **1.09** (1.03 to 1.15) |
| 1600-1999 | 1.02 (0.99 to 1.05) | 1.00 (0.94 to 1.05) | **1.05** (1.02 to 1.08) | 1.01 (0.98 to 1.04) | 0.97 (0.90 to 1.03) | 1.04 (0.97 to 1.11) |
| 2000-2399 | 1.00 (0.98 to 1.03) | 0.94 (0.87 to 1.00) | **1.04** (1.01 to 1.07) | 1.00 (0.97 to 1.02) | **0.87** (0.81 to 0.94) | 0.97 (0.90 to 1.04) |
| 2400+ (28 players) | **1.09** (1.03 to 1.15) | too few | **1.12** (1.05 to 1.19) | 1.07 (1.00 to 1.13) | too few | too few |

Bold = 1.00 is outside the range (before rounding). With ten ranges per model, about one such miss in every second model is luck even when everything is right.

- **Allie** (used as it is up to 2399, decided 2026-12-27)**:** the chosen layer changes almost nothing, and does not predict the unseen players better (log loss 1.2327 before, 1.2328 after). When it says 29%, players find the move 31% of the time; 50% is 50%, 93% is 94%. The one miss below 2400 is just outside its range.
- **Maia-3:** predicts unseen players slightly better (log loss 1.3002 to 1.2976, gain 0.0010 to 0.0042). Finding the best move is now right up to 2399; the losses of strong players too. At 1200-1599 it became worse: they lose 9% more than expected.
- **From 2400 up both models expect too little** of honest players: they find the best move 9 to 12% more often. A detector using the models there would suspect honest strong players. 28 fitting players cannot teach the layer this.
- **With 30 to 60 seconds left** players find the best move 8% (Allie) to 9% (Maia-3 corrected) more often than expected. One of five clock groups, not a main number: a lead.
- A third of the blitz positions are already decided (more than 6 pawns) and left out.
- Losses count a move outside the engine's five as the fifth, both in what is expected and in what was lost. The earlier 1.22 at 800-1199 ([detectors-test.md](detectors-test.md)) used the real cost for the move played, and rapid games, so it cannot be compared with this table.
- One rerun after the test: moves outside the five first counted as the *worst* of the five instead of the *fifth* (the agreed definition). Conclusions are the same; first output in `blitz_worst_of_five.txt`.

### On ChessFraud (32 open players, `critical_corrected.py`)
| | Maia-3 as it is | Maia-3 corrected | Allie as it is |
|---|---:|---:|---:|
| Honest games: lost / expected at hard moments | 0.87 (0.81 to 0.93) | 0.96 (0.90 to 1.02) | 0.95 (0.90 to 1.00) |
| Helped moves: the same | 0.22 | 0.24 | 0.24 |
| "Fails enough?" alone, AUC per game | 77.2% | 76.9% | 77.1% |

**The correction makes the expectation fairer, not the detection better.** Honest games come out close to 1.00 without the stopgap line, on people the layer never saw. Telling helped from honest games stays the same. The critical-moment test is unchanged too ([critical-moments.md](critical-moments.md)).

### From 2400 up: solved by the correction (2026-12-27)
381 more trusted players (`strong_blitz.py`, `strong_positions.py`), one game each, split in halves like the others. Fitted on 1,000 players, tested on 1,003, of whom 220 rated 2400 and up; reading fixed before the run (`correction_blitz.py choose --strong`, `test --strong`; output `data/analysis/correction/blitz_strong.txt`).

| 2400 and up, real / expected | As it is | Corrected |
|---|---:|---:|
| Allie: finds the best move | **1.05** (1.03 to 1.07) | 1.01 (0.99 to 1.03) |
| Allie: loses at hard moments | **0.87** (0.82 to 0.93) | 0.97 (0.90 to 1.03) |
| Maia-3: finds | **1.09** (1.06 to 1.11) | 0.99 (0.97 to 1.01) |
| Maia-3: loses | **0.81** (0.75 to 0.86) | 0.99 (0.92 to 1.06) |

- **Both models are wrong there as they are, and right with the layer.** By the rule set beforehand, the layer is used from 2400 up. "Cannot judge" is lifted ([DECISIONS.md](DECISIONS.md)).
- Below 2400 Allie stays as it is: the new layer gains nothing there. Its one miss (1200-1599, losses 1.05) remains.
- With 30 to 60 seconds left people still find the best move 5 to 6% more often than expected, with either model. The lead from the first test is confirmed on a set that includes the first one; not explained yet.
- Not tested: the detector itself from 2400 up (ChessFraud has only a few such players), and anything above about 2700.

### Chess.com, Titled Tuesday with Proctor: no rating group passes (2026-12-28)
Do the models, with the Lichess correction, fit strong Chess.com players? 538 players, 1,028 games, half for choosing a rating shift, half for the test; reading fixed before the run (`titled_tuesday_check.py`, output `data/analysis/titled_tuesday/check.txt`). A group passes if, with the shift chosen on the first half, 1.00 is inside both ranges and both ranges lie within 0.80 to 1.25.

Real / expected on the test half. Bold = 1.00 is outside the range as printed.

| Chess.com rating | Test players | Allie: shift | Allie: finds | Allie: loses | Maia-3: shift | Maia-3: finds | Maia-3: loses |
|---|---:|---:|---:|---:|---:|---:|---:|
| below 2500 | 60 | 0 | 1.01 (0.96 to 1.05) | 0.91 (0.78 to 1.03) | 0 | 1.01 (0.97 to 1.05) | 0.91 (0.79 to 1.03) |
| 2500-2799 | 60 | -150 | **1.05** (1.01 to 1.10) | **0.85** (0.75 to 0.97) | -150 | **1.07** (1.02 to 1.12) | 0.86 (0.74 to 1.00) |
| 2800-2999 | 60 | -150 | 1.03 (1.00 to 1.07) | **0.90** (0.81 to 0.99) | -300 | **1.05** (1.01 to 1.09) | **0.82** (0.73 to 0.91) |
| 3000-3199 | 50 | -150 | **1.04** (1.01 to 1.07) | **0.73** (0.64 to 0.82) | -300 | **1.05** (1.01 to 1.08) | **0.69** (0.60 to 0.79) |
| 3200 and up | 39 | -300 | **1.08** (1.06 to 1.10) | **0.73** (0.66 to 0.80) | -450 | **1.10** (1.08 to 1.12) | **0.72** (0.66 to 0.79) |

- **From 3000 up both models are clearly wrong, in the dangerous direction:** these players find the best move more often, and lose about 30% less at hard moments, than expected. Our score would suspect them. By the owner's decision ([DECISIONS.md](DECISIONS.md)) players from 3200 up count as honest, so this is a fault of our tool, not a sign against them.
- **Below 2500 is "not shown", not "wrong":** 1.00 is inside every range, but the ranges for losses reach just below 0.80. More games could settle it.
- **Moving the rating does not repair it.** The shift that best predicts the exact moves is downward, and from 2500 to 2999 it makes the expected finds and losses fit slightly worse than the rating as it is. With the rating as it is, Allie has 1.00 inside both ranges in all three groups below 3000. That was not the rule set beforehand, so it is a lead, not a pass.
- A likely reason at the top, not tested: the correction was learned on Lichess players and treats everyone from 2600 up as 2600.
- The output marks a range that reaches outside 0.80 to 1.25 with "?" even when it also misses 1.00, so it shows fewer misses than there are. The verdicts are not affected; the table above marks them all.
- Limits: one or two games per player below 3200, six above; Proctor makes honest play likely, not certain.

**So our score judged nobody on Chess.com after this check.** The next section is the correction made because of it.

### Titled Tuesday, with a correction of its own: right in four of five groups (2026-12-28)
Can a second layer on top of the Lichess correction repair this? Learned on 499 players of the first check, tested on 519 players and 1,458 games used nowhere before; reading fixed before the fit (`titled_tuesday_correction.py`, output `data/analysis/titled_tuesday/correction.txt`). Below 3200 the test players are new; from 3200 up they are the 39 test players of the first check with ten new games each.

Real / expected on the test games. Bold = 1.00 is outside the range.

| Chess.com rating | Players | Allie finds: before | after | Allie loses: before | after | Maia-3 finds: before | after | Maia-3 loses: before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| below 2500 | 120 | **1.02** | 1.00 (0.97 to 1.02) | **0.93** | 1.04 (0.98 to 1.11) | **1.03** | 1.00 (0.97 to 1.02) | 0.95 | 1.04 (0.98 to 1.11) |
| 2500-2799 | 120 | **1.02** | 1.01 (0.99 to 1.03) | **0.90** | 1.01 (0.95 to 1.07) | 1.02 | 1.01 (0.99 to 1.02) | **0.90** | 1.00 (0.94 to 1.07) |
| 2800-2999 | 120 | 1.01 | 0.99 (0.97 to 1.01) | **0.87** | 1.00 (0.94 to 1.06) | **1.03** | 1.00 (0.98 to 1.02) | **0.86** | 0.97 (0.90 to 1.04) |
| 3000-3199 | 120 | **1.05** | 0.99 (0.98 to 1.01) | **0.78** | 0.99 (0.93 to 1.05) | **1.08** | 1.00 (0.99 to 1.02) | **0.73** | 0.99 (0.92 to 1.06) |
| 3200 and up | 39 | **1.09** | 0.99 (0.98 to 1.00) | **0.74** | **1.06** (1.01 to 1.11) | **1.14** | 1.00 (0.98 to 1.01) | **0.66** | 1.03 (0.95 to 1.11) |

- **Up to 3199 both models pass in every group.** Our score may now be tested there, on titled players in these events.
- **From 3200 up: not settled.** Maia-3 passes, Allie misses once: players lose slightly more than it now expects. That is the safe direction (they look weaker, not suspicious), but the rule asks for both models, so nobody is judged there. With 20 ranges about one miss is luck; we cannot tell whether this one is.
- The moves themselves are predicted better in every group but the lowest, where Allie stays the same (log loss 1.0814 before, 1.0816 after).
- Says nothing about ordinary Chess.com players, other time controls or casual games. Proctor makes honest play likely, not certain; the layer learns whatever these players do.

### Rapid on Lichess: both models fit from 800 to 2399, with a correction of their own (2026-12-28)
`scripts/analysis/rapid_check.py`, output `data/analysis/rapid/check.txt`. 1,273 trusted players with open positions, one game each from November 2025, 25,974 positions. Half to fit, half to test, by player; reading fixed before Allie read these games.

**With the blitz chances** neither model passes everywhere (fitting half). Allie: at 2000-2399 players lose less than expected (0.92, 0.87 to 0.97). Maia-3: below 1600 players find the best move less often than expected (0.91 and 0.95) and lose more. So each got a rapid correction, as the reading asked.

Test half, real / expected (1.00 = right), with the rapid correction:

| Rating | Players | Allie finds | Allie loses | Maia-3 finds | Maia-3 loses |
|---|---:|---:|---:|---:|---:|
| 800-1199 | 92 | 1.01 (0.94 to 1.08) | 0.94 (0.86 to 1.02) | 1.01 (0.94 to 1.08) | 0.94 (0.85 to 1.03) |
| 1200-1599 | 174 | 1.01 (0.97 to 1.04) | 1.01 (0.95 to 1.07) | 1.01 (0.97 to 1.05) | 1.00 (0.94 to 1.06) |
| 1600-1999 | 212 | 1.00 (0.97 to 1.03) | 1.01 (0.96 to 1.07) | 1.01 (0.98 to 1.04) | 0.99 (0.94 to 1.05) |
| 2000-2399 | 151 | 1.01 (0.98 to 1.04) | 0.95 (0.88 to 1.03) | 1.01 (0.98 to 1.04) | 0.93 (0.85 to 1.01) |

- **Our score may be tested on rapid in all four groups.** This says that the models fit, not that the score works there: that needs several games per player.
- **From 2400 up: too few players** (5 in the test half), nothing can be said.
- The correction is small. For Allie the moves are predicted no better than with the blitz chances (log loss 1.2181 both, on left-out players of the fitting half), for Maia-3 slightly better (1.2838 against 1.2873).
- At 2000-2399 both still lie a little below 1.00 for "loses", inside the range: a slight real lean cannot be excluded.
- Limits: Allie was trained on this month; experienced players only; trusted is not proven honest.

## Limits
- **Only 28 titled players,** too few for a real comparison with the long-standing ones at the top.
- Few players from 2400 up (11 rapid, 56 blitz): the correction is weak there.
- Requiring 500 games leaves out newcomers, above all at 800-1199. The correction describes experienced players; new accounts need a separate check.
- All blitz and rapid games start on one day, and early in it, so some parts of the world are over-represented.
- One game per player: nothing here shows how a player varies between games.
