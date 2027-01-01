# Critical moments: a score for every position (started 2026-12-26)

Goal: tell when a player might want help. Nothing is hard-coded about who cheats when; the score is an input the data can use or ignore.

## Version 1 (agreed 2026-12-26)
**How much winning chance would a typical player of this rating lose here, on average?**

score = Σ over moves of (chance that he plays it, human model) × (winning chance it costs, Stockfish)

This is the *stakes* of `GLOSSARY.md`, now computed. It never looks at the move played or at the clock.
An obvious recapture scores near 0. A position where most players go wrong scores high.

## First look
`scripts/analysis/critical_score_look.py`: 22,313 positions from Niemann's classical games, Maia-3 and Stockfish 300,000 nodes. Half of the positions score below 1.6 points; the top 10% start at 8.3; the highest is 65.5.

| Since his previous turn, his winning chance | Average score | In the top 10% | Positions |
|---|---:|---:|---:|
| fell by 20 points or more | 3.8 | 10% | 116 |
| fell by 10 to 20 | 4.3 | 15% | 385 |
| changed by 2 or less | 2.6 | 6% | 13,223 |
| rose by 10 to 20 | 9.5 | 48% | 506 |
| rose by 20 or more | 15.3 | 62% | 135 |

**It finds the chance to punish a mistake. It mostly misses the moment after one's own mistake.** Among positions that are worse anyway (15 to 45% winning chance), a fall hardly changes the score.

Why: once worse, many moves are about equally bad for an engine, so little can be lost. For a person it is the moment to choose between a trick, a stubborn defence and a fortress.
A lead in the same direction from real cheating: in ChessFraud, help started after 28% of big falls (17 to 42) and 15% of stable moments (12 to 20) ([chessfraud.md](literature/chessfraud.md)).

## Two examples (chess-pro skill, `scripts/position_facts.py`, 2,000,000 nodes)
1. `2r5/1q3p1k/4p1p1/Q6p/1p6/1Pn1N1P1/P3PP1P/3R2K1 w - - 1 35`, slightly worse. Only Rd8 holds (44%). Maia-1 gives it 5%, and 47% to Rd2, which drops to 10%. Version 1 scores it 25: found.
   After Rd2, only Nxe2+ punishes; Maia-1 gives it 1%, and every other main move lets White back to about 50%.
2. `7r/pp2qpkr/2b3p1/3pPpPp/2pP1N1P/P1P2RP1/1P1Q4/5RK1 b - - 0 28`, clearly worse (17%) after a fall of 21 points. The three best moves cost the same. Version 1 scores it 0.1: missed, although a player would think hard here.

## Composite score (owner's idea, 2026-12-26)
Three kinds of critical moment, each with its own score, combined into one. The parts stay visible, so we can always say *why* a position counts as critical.

| Part | Question | How we measure it | Status |
|---|---|---|---|
| **One move decides** | Can he lose a lot by not finding it? | version 1 above | computed |
| **The ground has shifted** | Did his winning chance just change a lot, either way? | change since his previous turn | tested 2026-12-27: not confirmed, adds nothing to part 1 |
| **Choosing how to suffer** | When worse, which move gives a *human* opponent the most ways to go wrong? | human model for the opponent's reply × what each reply costs | tested 2026-12-27: not confirmed, weight zero |

Fortresses belong to the third part but come last: engines may call a position lost that cannot be won.

**Weights come from data, not from us.** Expected: the first part is the strongest. A simple model learns from ChessFraud's open players how much each part helps to predict where help starts, always tested on players it has not seen.
A part that adds nothing gets weight zero. Parts can also work together (a shift *and* one saving move), which a plain sum would miss, so that is tested too.

**Two different jobs, kept apart:**
1. *Where might he want help?* All three parts can speak here.
2. *Is this move evidence?* Mostly the first part: finding the one hard move says a lot. After a shift or in a lost position several moves are equally good, so the move itself says little.

## The selective cheater and the contrast (2026-12-27)
`scripts/analysis/selective_cheater.py`, outputs `data/analysis/selective/`. 28 pilot players, 100 blitz games each; help on 1 to 3 moves per game, positions not yet decided. The detector uses one human model, the cheater picks moments and moves with the other. Readings fixed before each run.

### One move at the right moment is worth three random ones
Winning chance gained per game, in points (an upper bound: gains in one game can overlap):

| Moves helped per game | Most critical moments | By feel | Random moments |
|---:|---:|---:|---:|
| 1 | **+18.8** (17.7 to 19.8) | - | +6.3 (5.6 to 7.0) |
| 2 | +31.6 | - | +12.2 |
| 3 | +41.4 | - | **+17.9** (16.1 to 19.8) |
| 1, careful cheater | +16.7 | +10.1 | +5.6 |

*By feel*: he senses roughly what is critical; moments drawn with a chance proportional to the stakes. *Careful*: helps himself only to moves that a player of his rating finds at least 1 time in 10.

### Do we notice him?
**The first run was too good again:** nearly 100% everywhere, because that cheater knew the critical moments exactly and always played a good move there, however hard to find. Harder cheaters were added, with their own reading fixed before their run; the claims rest on them. *Real*: the helped move gets the evidence of a real helped ChessFraud move from a similar position.

Last 50 games, compared with other honest players, line at 1%, detector Allie / Maia-3. Players above the line:

| What happens in the 50 games | All moves count the same | Only the 3 most critical per game | Contrast |
|---|---:|---:|---:|
| 1 per game, most critical, careful | 21% / 18% | **88% / 57%** | **91% / 56%** |
| 1 per game, most critical, real | 41% / 45% | **94% / 96%** | **92% / 96%** |
| 1 per game, by feel, careful | 12% / 6% | 10% / 4% | 14% / 4% |
| 1 per game, by feel, real | 32% / 31% | 29% / 45% | 22% / 24% |
| 2 per game, by feel, careful | 43% / 21% | 62% / 39% | 51% / 24% |
| 2 per game, by feel, real | 82% / 85% | 85% / 91% | 65% / 70% |
| **No help, 400 points stronger than his account** | **83% / 34%** | 28% / 8% | **10% / 3%** |
| No help, Maia-3 plays at his own rating (control) | 38% / 1% | 4% / 0% | 2% / 0% |

- **Reading 1, looking only at critical moments is better: not met** for the cheater who goes by feel (1 per game: -2 and -3 points with Allie, ranges include 0). It is far better only against someone who picks the *most* critical moment every time. The better he chooses, the more he gains and the easier he is to see.
- **Reading 2, the contrast tells a selective cheater from a stronger player: just met with Allie** (51%, range 38 to 65, and 65% noticed; stronger players 10%, range 6 to 14; needed: at least 50% and at most 10%). Both limits lie inside the ranges, and with Maia-3 the careful cheater is missed (24%). Promising, not settled.
- **Warning about our best score:** counting all moves the same flags most players who are simply 400 points stronger than their account (someone who improved fast, or a strong player on a new account). It says "better than this rating", not "had help". Part of the 83% comes from replacing a person by Maia-3 (control: 38%), so the true number is lower; to be measured with real strong players' games.
- **Still invisible:** one careful move per game, chosen by feel. 50 games show him about 1 time in 8, for +10 points of winning chance per game.
- Consequence for the detector: use both, side by side. All moves: is he better than his account? Contrast: better exactly when it counts?
- Limits: made-up help; ranking the most critical moment needs the whole game, which a real cheater does not have; the opponent's replies do not change; 28 players cannot confirm a 1% line. In real order 2 of the 28 honest players crossed the line of "only critical" when compared with their own past (0.3 expected), so that line may be too low.

## Composite, part 2: the ground has shifted (2026-12-27): not confirmed
`help_starts_shift.py`, output `data/analysis/help_starts_shift.txt`; registered and reading fixed before the run. 2,277 moments in 204 helped ChessFraud games, 30 open players, positions not yet decided.

| Help starts more often after | Extra chance, everything else equal | Turns passed | Left-out groups, same direction |
|---|---:|---:|---:|
| a fall of 15 points or more (133 moments) | +3.2 points (-4.1 to +10.5) | 0 of 4 | 3 of 4 |
| a rise of 15 points or more (63 moments) | +5.5 points (-3.1 to +18.1) | 0 of 4 | 3 of 4 |

- **The striking 36% against 15% does not hold up:** compared inside the same game and at equal stakes, clock and winning chance, little is left. The ranges still allow an effect of about 10 points: too few big shifts to rule it out.
- **Added to stakes it does not help:** of two moments of the same game, stakes alone pick the one where help started 58.2% of the time (50% = luck), with the shift added 57.9% (equal weights, -0.3, range -2.6 to +2.6) or 58.5% (learned weights, +0.3, -1.4 to +2.5).
- Learned weights are not better than equal ones, so equal weights are used, as fixed beforehand.
- The shift stays in the composite as a visible part without proof that it matters. ChessFraud's volunteers had orders to cheat and nothing to lose, so a real shock may work differently.

## Real strong players on a low account (2026-12-27): the contrast does not pass
`scripts/analysis/understated_rating.py`, output `data/analysis/understated/result.txt`; reading fixed before the run. Real trusted players, one blitz game each, both ratings shown to the models 400 points too low. Accounts of 50 games are put together from single games of different players of similar strength. Line at 1%.

| True rating | Players | All moves, Allie / Maia-3 | Contrast, Allie / Maia-3 |
|---|---:|---:|---:|
| 1200-1599 | 392 | 3% / 11% | 13% / 3% |
| 1600-1999 | 400 | 13% / 29% | 1% / 3% |
| 2000-2399 | 400 | 43% / 50% | 12% / 14% |
| **2400-2799** | 434 | 41% / 59% | **15% (6 to 32) / 13% (4 to 27)** |

- **By the limit set beforehand (at most 10%), the contrast fails with both models.** The ranges are wide and include 10%, so it is close, but it cannot be used alone to tell a strong player from a selective cheater.
- **Where the 10% comes from** (the owner asked, 2027-01-01): a judgement written down before the run, without a calculation behind it. It answers "is the harm small enough?". The question "is it more than chance?" has its own yardstick, the 1% line: 15% (6 to 32) and 13% (4 to 27) both lie clearly above it, so honest strong players are flagged more often than chance. Better next time: fix the limit with a reason, and ask that the whole range stays below it.
- Why: stronger players really are a little better exactly at critical moments (+0.05 per game above normal, both ranges above zero).
- It is still much fairer than counting all moves, which flags about half of the strong accounts. The simulated player had given 83% (Allie) and 34% (Maia-3): one too high, the other too low.
- **Idea for a remedy, not tested:** do not take the account's rating as given. Ask which honest rating explains his ordinary moves best, then whether his critical moments fit *that* rating.
- Limits: such an account is an average person and hides that individuals differ; opponents were as strong as the player.

## Judged at the level he shows (2026-12-27): protects strong players, but only Allie still sees enough cheaters
`shown_level.py`, output `data/analysis/shown_level/allie.txt` and `maia3.txt`; score in `src/fishy/models/shown_level.py`; reading fixed before the runs. Help is only looked for at the 3 most critical moves of a game, and any honest level from the account's rating up to 800 above may explain the moves. 50 games, line at 1%.

| Above the line | Allie | Maia-3 | Needed |
|---|---:|---:|---|
| Honest players from 2400 up, shown 400 too low | **1%** (0 to 9) | **6%** (1 to 20) | at most 10%: met |
| the same, counting all moves / contrast | 42% / 16% | 61% / 14% | |
| Careful cheater, 2 moves per game, by feel | **59%** (45 to 72) | **25%** (14 to 38) | at least 50%: only Allie |
| the same, counting all moves / contrast | 41% / 46% | 18% / 20% | |
| Careful cheater, 1 move per game, by feel | 11% | 1% | |

- **By the rule set beforehand it does not replace the account's rating:** both goals had to be met with both models.
- With Allie it beats the contrast on both counts, and it beats counting all moves here too. Maia-3 points the same way with less power.
- It loses something against counting only critical moves at the account's rating (Allie 69%, Maia-3 38%), but that score flags 26% and 42% of the strong players.
- Players of other ratings shown 400 too low: 0 to 5% flagged. None of the 28 honest pilot players is flagged.
- Limits: made-up cheaters; accounts of strong players are put together from single games of different people, with opponents as strong as they are; the upper end of the range for Maia-3 (20%) is above the limit.
- Mended on the way: 2,342 positions a continued run had left out for Maia-3 (`shown_level_fill.py`); in a first reading the cheater used the detector's own model.

## Part 3, choosing how to suffer: sample (2026-12-27)
`suffer_sample.py`, `suffer_boards.py`, output `data/analysis/suffer/`. 60 positions, 262 options, 32 open players; who had help was not looked at.
- **Choice** (best practical value minus the average of the options): middle 3.9 points of winning chance, 1 in 10 above 12.2. The trickiest move is not the engine's best in 40% of the positions.
- **Cost:** 0.88 s per search of 300,000 positions, 0.29 s for 100,000. The small one orders the positions nearly the same (0.87), but single values can move a lot, so the large one is the safer choice. All 3,108 positions need about 13,700 searches.
- Weak points: Maia-3 does not see the clock; "engine value" is against the best of the likely replies only; an option that costs up to 10 points may still count as tricky, so it can be a gamble.

## Composite, part 3: choosing how to suffer (2026-12-27): not confirmed
`help_starts_suffer.py` (values: `suffer_full.py`, `suffer_allie.py`), output `data/analysis/suffer/help_starts.txt`; reading fixed and registered in [patterns.md](patterns.md) before the values existed. 2,453 moments in 210 helped games of 30 open players; in 638 he is worse but not lost, help starts in 117 of them. The owner had seen sample boards and agreed that they show what is meant.

| Replies from | Extra chance that help starts, per standard step of choice | Turns passed | Left-out groups higher |
|---|---:|---:|---:|
| Allie (knows the clock) | +0.3 points (-2.1 to +2.5) | 0 of 4 | 3 of 4 |
| Maia-3 | +1.1 points (-1.7 to +3.8) | 0 of 4 | 3 of 4 |

- **Not confirmed.** The test works: planted help of +5 points per step is found, and none when nothing is planted (`help_starts_invented*.txt`, one draw each). So an effect of that size is unlikely; one below about 2.5 points (Allie) could still hide.
- **The second reading said "adds to stakes" (+3.3 points, +0.1 to +6.3), and it is misleading.** Choice is zero where he is not worse, so adding it also adds "he is worse". Giving every worse position the same value gains as much (+3.2); choice beyond that adds +0.1 (-1.8 to +1.8). Found afterwards with `help_starts_worse.py`; the measure was badly chosen, not the idea confirmed.
- **Lead, nothing more:** help may start more often simply when he is behind (+3.2, -0.5 to +6.8).
- **So the composite is stakes alone:** parts 2 and 3 get weight zero, by the rule agreed beforehand. The selective cheater was already tested with exactly that score, so nothing has to be repeated.
- Limits: volunteers who were ordered to cheat and mostly helped themselves heavily. A real cheater who only asks when in trouble may behave differently; no data we have shows that. Only 638 of the 3,108 worse positions were computed, because help cannot start in the others.
- Changed against the sample before the run: the move he played is no longer added to the options (it would have raised the score exactly where nobody helped).

## How far we really are (2026-12-27, after the owner's question)
*(As of 26 December; everything on this list has been tested since, see the sections above.)* **Not far.** Of what we planned, we tested one part (stakes) with one question (does help start there?).
- **Never tested:** the other two parts (the ground has shifted; choosing how to suffer) and their combination; critical-E against critical-ES; the score inside the detector. (The cheater who gets help *only* at critical moments: tested since, section above.)
- **ChessFraud can say little about real choices:** the volunteers were ordered to cheat in 4 to 8 games and mostly helped themselves heavily.

Next, in this order (agreed 2026-12-27):
1. **The selective cheater: done.** Honest games, help on only 1, 2 or 3 moves per game, at the most critical moments against random ones. How much winning chance does it buy, and after how many games do we notice?
2. **The contrast: first version done, promising.** Checked with real strong players: not good enough alone (section above). Does a player's evidence rise exactly where much is at stake, compared with his ordinary moves? A strong honest player is good everywhere; a selective cheater is good when it counts. The honest pilot players show how large this contrast normally is.
3. **The composite score** (agreed 2026-12-26, see above; the owner reminded us 2026-12-27). Everything tested so far, the selective cheater included, uses only its first part, *one move decides*. Build the other two, *the ground has shifted* and *choosing how to suffer* (needs extra engine work), and test how hidden the good move is and the clock as further ingredients. Weights from data, parts stay visible. Judge each part by whether it predicts where help starts and whether it makes 1 and 2 work better. Weights learned from ChessFraud describe volunteers, so also test equal weights.
4. **Shock: done, not confirmed** (section above).

## Test
Does help in ChessFraud (open players) start more often where the score is high, beyond what rating, move number and clock already say? Then the same for each part and for the composite. Limits: volunteers who were allowed to cheat, 32 players, blitz.

## Result (2026-12-26, `help_starts.py`, output `data/analysis/help_starts.txt`)
3,053 moments in 223 helped games of 30 open players, where the previous move was the player's own. Help starts in 17% of them. Compared inside the same game, after move number, clock and winning chance; four questions corrected together.

| Question | Change in the chance that help starts | p, corrected | Same direction in the four groups |
|---|---:|---:|---:|
| **Higher stakes (one standard step)** | **+3.7 points (+1.8 to +5.6)** | 0.001 | 4 of 4 |
| Winning chance fell by 10 more points | +2.0 (-0.4 to +5.0) | 0.32 | 4 of 4 |
| Winning chance rose by 10 more points | +2.1 (-0.6 to +6.1) | 0.34 | 2 of 4 |
| Stakes matter more for stronger players (300 points higher) | -0.1 (-1.6 to +1.4) | 0.94 | 2 of 4 |

- **Help starts more often where more is at stake: supported.** But the effect is small: 16% of the moments with the lowest stakes, 20% of those with the highest. Most help starts at ordinary moments.
- **Stronger players choosing more critical moments: no sign of it,** and the range leaves room only for a small effect.
- **After a big fall (more than 15 points) help starts 36% of the time** (25 to 49; 156 moments) against 15% when little changed. The straight-line test above does not confirm it: a lead.
- These players had orders to cheat, nothing to lose, and advice to use help "moderately". Real cheaters may choose differently.
- **Repeated with the correction layer (2026-12-27): same answer.** `help_starts.py --stakes ...`, only on moments that are not already decided (outputs `data/analysis/correction/help_starts_*.txt`). One standard step of stakes adds +3.7 points with Maia-3 as it is, +3.6 corrected, +3.4 with Allie, each time clearly above zero and in 4 of 4 groups. Still no sign that stronger players choose more critical moments.
