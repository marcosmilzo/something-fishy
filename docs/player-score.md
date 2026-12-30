# One score per player (started 2026-12-27)

**Question:** how much likelier are all of this player's games with help than without?
One continuous number per player, in units of evidence. **There is no threshold any more:** the finished detector counts honest players who scored higher ([section](#the-frozen-detector-one-command-2026-12-29)). Sections that speak of a 1% line are the tests on the way there.
Code: `src/fishy/models/player_score.py`, test: `scripts/analysis/player_score_test.py`.

## How the pieces fit together
| Piece | How it goes in | Learned from cheaters? |
|---|---|---|
| Move evidence with Allie (Maia-3 corrected next to it) | log(chance of the move with help / without), every move not yet decided | no |
| Order inside a game | help comes in runs; averaged over 13 habits of switching help on and off | no |
| Several games | help on from some game until the last; averaged over every possible starting game (5 games or more), and over the habits | no |
| Thinking time | one number per player: how much he slows down when a move calls for thought, against Allie's expected time. Only this one of the eight time signs, because it was confirmed twice | yes, one number: how much weaker this is with help (ChessFraud, always learned on the other three groups) |

Averaging over what we do not know (since when, how often, how long) is the price for looking everywhere: no extra false alarms from picking the best period.
Thinking time gets a limit: honest players differ from each other for good, so more games never make it count without end.
Left out: critical moments (stakes beat counting all moves only against a cheater who hits the very top moments), shift, choosing how to suffer, playing style, credit above expected (the same engine clue again, rule 5). The shown level is left out too (owner, 2026-12-29).

## What it must achieve (fixed 2026-12-27, before any result)
1. **It works as a player score:** of the 28 honest pilot players at most 1 is above the 1% line with all 100 games, and help on a quarter of the moves over 20 games is noticed for at least 80%, with Allie and with Maia-3.
2. **Order stays** unless it does harm: help at random moments (a quarter over 20 games, a tenth over 50) must not be noticed less, that is the whole 95% range of the difference below zero in neither.
3. **Thinking time stays only if it helps:** ChessFraud, accounts of 3 games, AUC with time minus without: the whole 95% range above zero, AND at most 1 of the 28 honest pilot players above the line with it.
Lines come from made-up honest accounts of other Lichess players of nearly the same rating.

## Result (2026-12-27)
`data/analysis/player_score/test.txt`. Honest: 28 Lichess pilot players (up to 100 dated blitz games each). Real help: ChessFraud's 32 open players, 172 helped and 223 honest games.

| Fixed goal | Allie | Maia-3 | |
|---|---:|---:|---|
| Honest players above the 1% line (at most 1 of 28) | 0 | 0 | **met** |
| A quarter of the moves helped, 20 games: noticed (at least 80%) | 93% (87 to 98) | 90% (81 to 96) | **met** |
| Order does no harm when help is at random | 3 to 4 points less | 1 to 7 points less | **not met: out by the rule** |
| Thinking time adds with 3 games, and at most 1 honest player above the line | -1.7 points (-4.6 to +0.0); 2 players | -1.2 (-3.6 to +0.0); 2 players | **not met: out** |

### Players noticed at the 1% line (made-up help, in brackets the rough 0.1% line)
| Help | Moves helped | Games | Allie, in order | Allie, without order | Maia-3, in order | Maia-3, without order |
|---|---:|---:|---:|---:|---:|---:|
| at random | 10% | 50 | 62% (37) | 66% (47) | 49% (27) | 56% (32) |
| at random | 25% | 20 | 93% (80) | 96% (88) | 90% (70) | 91% (77) |
| at random | 50% | 10 | 100% (96) | 99% (98) | 99% (92) | 99% (94) |
| in runs | 10% | 50 | **87% (75)** | 64% (45) | **79% (65)** | 53% (32) |
| in runs | 25% | 20 | 97% (91) | 94% (82) | 94% (88) | 90% (74) |
| in runs | 50% | 10 | 99% (96) | 98% (93) | 99% (93) | 96% (89) |

### Real help (ChessFraud), Allie in order
| | AUC | Helped above the 1% line | Honest above it |
|---|---:|---:|---:|
| One game | 89% (85 to 94) | 53% | 0% |
| One game, light help (up to 25% of moves) | 72% (66 to 80) | 15% | 0% |
| Three games of one player | 97% (94 to 100) | 85% | 0% |

### What it means
- **Several games are what makes the score strong:** 53% of helped single games are above the line, 85% of accounts with three helped games.
- **Order is a trade:** it costs a little if help is scattered and gains a lot if light help comes in runs. In ChessFraud help does come in runs ([detector-design.md](detector-design.md)), but those are volunteers. My rule looked only at the possible harm, not at the gain. **The owner decided on 2026-12-27 to keep the order,** as an exception made after seeing the result ([DECISIONS.md](DECISIONS.md)).
- **Thinking time stays out.** It says something alone (three games: AUC 74%) but adds nothing to the moves, and it can point at honest people: one honest player alone got +5.9 from it. It is still saved for every game.

### Critical decision, may change: order
Keeping the order assumes that help comes in runs. **Look at it again for:**
- **Very high rated players.** The owner expects them to need only one move at the right time. One helped move has no neighbours, so order cannot help there and probably costs a little. Nobody in the pilot is above 2434, so this is an expectation, not a result.
- **Anyone who takes one or two moves per game,** at any rating.
- **Real cheaters who scatter their help** more than ChessFraud's volunteers.

What we know so far ([critical-moments.md](critical-moments.md)): one careful move per game, chosen by feel, is nearly invisible (about 1 player in 8 after 50 games, counting all moves without order), so dropping the order would not solve it. In ChessFraud there was no sign that stronger players choose more critical moments, but they are volunteers and that says little about very strong players.
**Tested the same day:** next section. The decision stands for now.

### One or two helped moves per game, also from 2400 up (2026-12-27)
`scripts/analysis/player_score_few_moves.py`, outputs `data/analysis/player_score/few_moves_allie.txt` and `few_moves_maia3.txt`. Accounts of 100 games, help in the last 50. Reading fixed before the run: order *loses* in a group if, over the four careful cases, it costs at least 5 points and the whole range is below zero.

| Order: gain or cost, in points of players noticed | Allie | Maia-3 |
|---|---:|---:|
| **Pilot (28 players), careful cheater: main number** | +2 (-4 to +7) | -4 (-9 to -0) |
| **From 2400 up (436 games), careful cheater: main number** | -0 (-8 to +7) | -0 (-5 to +9) |
| Pilot: 1 critical move per game, less careful | -8 (-18 to +0) | **-17 (-31 to -5)** |
| From 2400 up: 1 critical move per game, less careful | -12 (-26 to -0) | -13 (-22 to -0) |
| Pilot: a tenth of the moves in runs, less careful | **+20 (+13 to +27)** | **+24 (+16 to +31)** |
| From 2400 up: the same | +26 (-8 to +41) | +18 (-14 to +36) |

*Careful*: only takes moves a player of his rating finds at least 1 time in 10. *Less careful* ("person"): any near-equal move.

- **By the rule, order does not lose in either group: the decision stands.** The ranges from 2400 up are wide, so a cost or a gain of up to about 8 points is still possible there.
- **The owner's concern is partly right** (side result): against someone who takes one critical move per game and is less careful, order costs 8 to 17 points, in both groups and with both models.
- **For the careful one-move cheater, order is not the problem.** From 2400 up he is noticed 4 to 12% of the time with Allie, and 5 to 15% without order: missed either way.
- **Counting only the 3 most critical moves sees one-move cheaters far better:** pilot, careful, most critical moment 91% against 29% (Allie), 57% against 14% (Maia-3), with 0 of 28 honest players flagged. By feel it does not help in the pilot (13% and 7%). It misses help in runs (4% and 0% if careful), so it can only be a second score, not a replacement.
- **From 2400 up that second score cannot be trusted yet:** its line should flag 1% of honest accounts but flags 5% (1 to 19) with Allie and 17% (1 to 27) with Maia-3. Its high numbers there are therefore too kind. Reason: about 218 honest games for the line, one per player.
- Limits: accounts from 2400 up are put together from different people's games, and games come back more than once; half of them median 2464 or lower, so this says little about masters; made-up help.

### The larger honest set, first round (2026-12-27, interim, replaced by the next section)
`scripts/analysis/honest_set_test.py`, outputs `data/analysis/honest_set/test_allie_1.txt` and `test_maia3_1.txt`. 279 trusted Lichess players, 5 blitz games each (1,350 games with open positions); help in the last half of a player's games, so 2 or 3 games. Each game's line comes from other honest players only. Reading fixed before the run, in the script's header; 15 games per player are being computed and the last round counts.

| Honest players above the 1% line, with order | Allie | Maia-3 |
|---|---:|---:|
| Below 2400 (206) | 3 = 1.5% (0.3 to 4.2) | 3 = 1.5% (0.3 to 4.2) |
| From 2400 up (73, by the average rating in the games) | 2 = 2.7% (0.3 to 9.5) | 2 = 2.7% (0.3 to 9.5) |

| Helped players noticed, 1% line: main score / only the 3 most critical moves | Allie, below 2400 | Allie, from 2400 up | Maia-3, below 2400 | Maia-3, from 2400 up |
|---|---:|---:|---:|---:|
| Careful, 1 critical move per game | 3 / 8 | 4 / 10 | 4 / 7 | 4 / 4 |
| Careful, 2 critical moves per game | 9 / 21 | 6 / 29 | 5 / 12 | 4 / 11 |
| Less careful, 2 critical moves per game | 32 / 62 | 22 / 68 | 27 / 56 | 10 / 41 |
| Less careful, a tenth of the moves in runs | 18 / 7 | 16 / 5 | 15 / 6 | 10 / 3 |

- **The 1% line holds below 2400,** with both models. **From 2400 up it is not settled:** no sign against it, but up to 9.5% would still fit. That needs more strong players, not more games.
- **Order does not lose:** over the four careful cases from 2400 up -1 (-2 to +1) with Allie, 0 with Maia-3; it would take -5.
- **The second score is not worth proposing yet:** +5 (-1 to +14) points with Allie and 0 (-5 to +5) with Maia-3 for the careful one-move cheater from 2400 up; 20 were asked for. It does see less careful cheaters far better.
- With so few games the score misses nearly all careful cheaters.

### The larger honest set, 15 games per player (2026-12-28): this one counts
The same test and the same reading, with three times the games: 279 players, 4,050 games with open positions; help in the last half of a player's games, so 7 or 8. Outputs `data/analysis/honest_set/test_allie_3.txt` and `test_maia3_3.txt`.

| Honest players above the 1% line, with order | Allie | Maia-3 | By the rule |
|---|---:|---:|---|
| Below 2400 (205) | 4 = 2.0% (0.5 to 4.9): holds | 7 = **3.4% (1.4 to 6.9): does not hold** | **not settled,** the models disagree |
| From 2400 up (74) | 1 = 1.4% (0.0 to 7.3) | 2 = 2.7% (0.3 to 9.4) | not settled, too few players |

At the rough 0.1% line: below 2400 0 (Allie) and 1 (Maia-3) of 205, from 2400 up 0 of 74 with both.

| Helped players noticed (%), 1% line: main score / only the 3 most critical moves | Allie, below 2400 | Allie, from 2400 up | Maia-3, below 2400 | Maia-3, from 2400 up |
|---|---:|---:|---:|---:|
| Careful, 1 critical move per game | 7 / 19 | 8 / 31 | 6 / 14 | 4 / 11 |
| Careful, 2 critical moves per game | 18 / 60 | 22 / 68 | 8 / 44 | 5 / 27 |
| Less careful, 2 critical moves per game | 73 / 99 | 63 / 96 | 62 / 99 | 28 / 93 |
| Less careful, a tenth of the moves in runs | 38 / 13 | 32 / 13 | 30 / 12 | 14 / 5 |

- **The interim "the 1% line holds below 2400" is withdrawn.** With Maia-3 more honest players are above it than there should be. By the rule its line must then be made from real players instead of accounts mixed from many people's games. The numbers for noticed help with Maia-3 below 2400 are therefore on the kind side.
- **Order does not lose** by the rule: over the four careful cases from 2400 up -1 (-4 to +4) with Allie, +1 (0 to +3) with Maia-3. Side result: below 2400 it costs 6 to 11 points against a less careful cheater with one or two critical moves per game, and gains 11 to 12 when help comes in runs.
- **The second score improves with more games, but is not settled.** For the careful one-move cheater from 2400 up it notices +22 (+14 to +32) points more with Allie, above the 20 asked for, but only +7 (-1 to +15) with Maia-3, and both must agree. Its line there: Allie 3 of 74 = 4.1% (0.8 to 11.4), Maia-3 0 of 74.
- **More games help a lot against the less careful,** as expected (two critical moves per game, below 2400, Allie: 32% to 73%). The careful one-move cheater is still missed.
- Limits: made-up help; trusted does not mean proven honest, so a player above the line is not necessarily a false alarm; three rounds of the same players, so the group of 74 stays small whatever we compute.

### A 1% line from real honest players (2026-12-28): it holds, and replaces the mixed line
`scripts/analysis/honest_line.py`, line in `src/fishy/eval/real_line.py`, outputs `data/analysis/honest_set/line_allie.txt` and `line_maia3.txt`. Every honest player counts once, with his own games; the highest 15% of the scores are smoothed; one line for all ratings, and nobody helps to make his own. Tested on 10 games per player that no test had used (279 players, 2,674 games with open positions). Reading fixed before.

| Honest players above the 1% line, main score | Allie, real | Allie, mixed | Maia-3, real | Maia-3, mixed |
|---|---:|---:|---:|---:|
| **10 new games,** below 2400 (206) | 2 = 1.0% (0.1 to 3.5) | 2 = 1.0% | 3 = 1.5% (0.3 to 4.2) | 3 = 1.5% |
| **10 new games,** from 2400 up (73) | 1 = 1.4% (0.0 to 7.4) | 1 = 1.4% | 2 = 2.7% (0.3 to 9.5) | 1 = 1.4% |
| Side check, all 25 games, below 2400 (205) | 1 = 0.5% (0.0 to 2.7) | **7 = 3.4% (1.4 to 6.9)** | 3 = 1.5% (0.3 to 4.2) | 5 = 2.4% (0.8 to 5.6) |
| Side check, all 25 games, from 2400 up (74) | 0 = 0.0% (0.0 to 4.9) | 2 = 2.7% (0.3 to 9.4) | 1 = 1.4% (0.0 to 7.3) | **4 = 5.4% (1.5 to 13.3)** |

Bold = clearly above 1%.

- **By the rule the real line holds in both groups with both models and replaces the mixed one.** Below 2400 it is *shown*. From 2400 up it *holds so far*: with 73 players up to 9.5% would still fit.
- **On the 10 new games alone the mixed line held too,** so that test does not show that the real line is better. The side check does: with more games the mixed line lets too many honest players through, the real one does not. The side check was added after seeing the first result, and 15 of its 25 games had been tested before.
- **Habits are a likely reason:** a player's score in the 15 old games says a little about his 10 new ones (rank correlation +0.23 Allie, +0.24 Maia-3). Mixed accounts have no habits, and habits add up over games.
- **The line depends on the number of games:** 0.71 after 10 and 1.58 after 25 with Allie, 1.60 and 2.69 with Maia-3. So it must be made from accounts with as many games as the account being judged.
- **The price:** with 10 games almost none (-3 to +6 points). With 25 games, for example, a tenth of the moves in runs, less careful, below 2400: 41% instead of 51% (Allie), 26% instead of 37% (Maia-3). Part of what the mixed line noticed was bought with false alarms, so earlier numbers for many games are on the kind side.
- The second score's line made from real players holds as well: with 25 games 0 (Allie) and 1 (Maia-3) of 74 from 2400 up.
- Limits: the 0.1% line rests on the smoothed curve alone; an undetected cheater among the trusted players would raise the line; made-up help.

### Titled Chess.com players in Titled Tuesday (2026-12-29): the score works there up to 3199
`scripts/analysis/titled_tuesday_score.py`, outputs `data/analysis/titled_tuesday_score/test_allie.txt` and `test_maia3.txt`. 240 players, 60 in each of four rating groups, 10 games each that no correction was fitted on. Reading fixed before.

| Honest players above the 1% line, main score | Allie, own line | Allie, Lichess line | Maia-3, own line | Maia-3, Lichess line |
|---|---:|---:|---:|---:|
| below 2500 (60) | 1 | 1 | 1 | 1 |
| 2500 to 2799 (60) | 1 | 0 | 0 | 0 |
| 2800 to 2999 (60) | 1 | 0 | 2 | 2 |
| 3000 to 3199 (60) | 0 | 0 | 1 | 2 |
| **all (240)** | 3 = 1.2% (0.3 to 3.6) | 1 = 0.4% (0.0 to 2.3) | 4 = 1.7% (0.5 to 4.2) | 5 = 2.1% (0.7 to 4.8) |

| Helped players noticed (%), own 1% line: main score / only the 3 most critical moves | Allie | Maia-3 |
|---|---:|---:|
| Careful, 1 critical move per game | 5 / 12 | 3 / 8 |
| Careful, 2 critical moves per game | 11 / 40 | 5 / 17 |
| Less careful, 1 critical move per game | 13 / 36 | 7 / 19 |
| Less careful, 2 critical moves per game | 33 / 82 | 19 / 68 |
| Less careful, a tenth of the moves in runs | 25 / 8 | 12 / 5 |
| Average of all ten cases, main score (Lichess from 2400 up, 10 games) | 12 (15) | 6 (9) |

- **By the rule both lines are *shown* for all together, and no group fails, with both models.** So the Lichess line can be used unchanged for these players; whether there is one line for both sites is the owner's decision.
- **Each group alone is weak evidence:** with 60 players, 2 above the line still allow up to 11.5%.
- **Help is noticed about as often as on Lichess, which is rarely:** 12% and 6% on average with 10 games. A player below the line is therefore not shown to be honest.
- **The two models largely point at the same honest players** (asked by the owner, `line_overlap.py`): above the own line 3 and 4, of whom 2 with both; above the Lichess line 1 and 5, 1 with both; among the 279 Lichess players 3 and 5, 2 with both. By pure chance it would be about 0.05. All those flagged by one model are among the other's top 23 of 240 here; on Lichess one is only 72nd of 279. So these alarms come mostly from how the player plays, not from the model. Asking for both models would lower the false alarms; how much help it would miss is not measured.
- Side results, not deciding: the score on the 3 most critical moves again sees far more help on critical moves and less help in runs. Its own line lets 2 (Allie) and 3 (Maia-3) of 240 through, but the 3 are all at 3000 to 3199, and that group fails there (5.0%, 1.0 to 13.9). Without order, Allie fails at 2800 to 2999 (also 3 of 60).
- Limits: only strong titled players in these 5-minute events; Proctor makes honest play likely, not certain, and an undetected cheater would raise the own line; made-up help, noticed among the last 5 of 10 games.

### Accounts marked by Lichess (2026-12-29): the score sees them as a group
`scripts/analysis/marked_accounts_score.py`, outputs `data/analysis/marked_score/test_allie.txt` and `test_maia3.txt`. 200 marked accounts at random, their last 10 blitz games of May 2026, the Lichess 1% line unchanged. Reading fixed before.

| Above the 1% line | Accounts | Allie | Maia-3 |
|---|---:|---:|---:|
| **All marked accounts** | 200 | 85 = 42% (36 to 50) | 93 = 46% (39 to 54) |
| younger than 30 days | 43 | 56% | 60% |
| 30 days to 1 year | 57 | 60% | 61% |
| older than 1 year | 100 | 27% | 32% |
| below 1600 | 87 | 40% | 49% |
| 1600 to 1999 | 71 | 31% | 30% |
| 2000 to 2399 | 31 | 61% | 65% |
| 2400 and up | 11 | 82% (48 to 98) | 82% (48 to 98) |

- **By the rule the score sees them as a group with both models:** the lower ends, 36% and 39%, are far above the 5% asked for. Honest Lichess players give about 1%. The median score is -0.46 (Allie) and +0.01 (Maia-3), against -2.38 and -2.31.
- **Most of them are above the 0.1% line too:** 77 and 83 of 200.
- **This is not a detection rate.** A mark can have other reasons than engine help, and a cheater need not cheat in these ten games. No account is called a cheater.
- **Not independent either:** Lichess marks partly from accuracy, and the file holds only games that were analysed there, often because they looked suspicious. So the share is likely on the high side.
- Older accounts are above the line half as often. Shown, not explained. The check with many quick losses says nothing: only one such account came in.
- **Both models at once** (`line_overlap.py`, looked at after the result): 81 of 200 marked accounts are above the line with both, against 85 and 93 alone. Honest players above the line with both: 1 of 240 titled, 0 of 78 ordinary Chess.com, 2 of 279 on Lichess, together 3 of 597 = 0.5%, against 7 (Allie) and 11 (Maia-3) alone. With the 259 ordinary Chess.com players from 1200 to 2399 added later: 4 of 856 = 0.5%, against 14 = 1.6% and 12 = 1.4%.

### A cheater with another engine (2026-12-29): help from lc0 is noticed nearly as well
`lc0_helper.py`, outputs `data/analysis/lc0_helper/test_allie.txt` and `test_maia3.txt`. 120 honest Lichess players, 10 games each, made-up help in the last 5: once from Stockfish (which our detector also uses), once from lc0, on the same games and moments. Reading fixed before.

lc0's first choice is Stockfish's first in 67% of 12,469 positions.

| Helped players noticed, 1% line (%) | Allie: Stockfish | Allie: lc0 | Maia-3: Stockfish | Maia-3: lc0 |
|---|---:|---:|---:|---:|
| person's way, 2 per game, critical moments | 53 | 40 | 31 | 21 |
| person's way, 2 per game, by feel | 34 | 26 | 20 | 13 |
| person's way, 1 per game, critical moments | 24 | 20 | 10 | 8 |
| person's way, a tenth of the moves, in runs | 27 | 21 | 18 | 12 |
| careful, 2 per game, critical moments | 15 | 10 | 6 | 4 |

- **Robust by the rule, with both models:** over all ten cases lc0's help is noticed 4 points less with Allie (2 to 6) and 3 less with Maia-3 (1 to 4). The limit was 10.
- **The average hides the larger losses.** The ten cases include several where almost nothing is noticed with either engine. Where we notice most, the loss is 13 points (Allie, 53 to 40) and 10 (Maia-3, 31 to 21): a quarter to a third of the detections. The write-up says so.
- Limits: made-up help, one other engine, at a small search (400 nodes).

### What if both models had to agree? (2026-12-29): about half the detections are lost
`both_models_cost.py`, output `data/analysis/honest_set/both_models.txt`. The 279 honest Lichess players, made-up help in the last 5 of 10 games, each model's own 1% line. Both models judge the same helped games; the helper chooses once with Allie and once with Maia-3, averaged. No pass mark: it informs the owner.

| Noticed at the 1% line (%) | Allie alone | Maia-3 alone | Both | At least one |
|---|---:|---:|---:|---:|
| person's way, 2 per game, critical moments | 56 | 37 | 35 | 58 |
| person's way, 2 per game, by feel | 35 | 21 | 19 | 37 |
| person's way, a tenth of the moves, in runs | 25 | 18 | 16 | 27 |
| careful, 2 per game, critical moments | 12 | 7 | 5 | 14 |
| **Average of all ten cases** | **18.2** | **11.2** | **9.7** | **19.7** |
| Honest players above the line, of 279 | 3 | 5 | 2 | 6 |

- **"Both" keeps 53% (48% to 58%) of what Allie alone notices.** Careful help is hit hardest.
- **The gain in false alarms is small on Lichess** (2 against 3) and larger over all honest groups (4 of 856 against 14, see above).
- Limits: made-up help from our own engine; very few honest alarms.

### The frozen detector: one command (2026-12-29)
`uv run python scripts/judge_player.py GAMES.pgn --player NAME --site lichess|chesscom [--title GM]` applies the owner's final rules ([DECISIONS.md](DECISIONS.md)). Rules in `src/fishy/models/verdict.py`, numbers in `configs/frozen/` (`freeze_detector.py`).

- **Same scores as the tests** (`frozen_detector_check.py`): equal for 200 marked Lichess accounts and 240 honest titled players; ordinary Chess.com players differ by 0.02 (median, at most 0.32), because the command averages both correction layers.
- **One score and a count** (owner, 2026-12-29; [drawing](how-the-score-works.svg)): the score is the mean of the two models' scores; the command says how many of the 279 honest Lichess players scored higher over about the same number of judged moves (their newest games; until the evening of 29 December: the same number of games). No line, no curve. At most the newest 25 games are used.
- **Limits:** help is assumed to start at some game and go on to the latest one, so help in only some middle games is harder to see; light help needs more than 25 games; the count cannot say more than "none of 279".

| Ten games each: share with ... honest players scoring higher | none | at most 3 | at most 28 |
|---|---:|---:|---:|
| Marked Lichess accounts (200) | 42.5% | 44.0% | 56.0% |
| Honest titled, Chess.com (240) | 0.0% | 0.4% | 12.1% |
| Honest ordinary Chess.com, 400 to 1199 (78) | 1.3% | 1.3% | 17.9% |

**What the finished score notices** (`review_detection.py`, output `data/analysis/review/detection.txt`; share in the top 1%, at most 3 honest players higher):

| Made-up help in half of a player's games | 10 games | 25 games |
|---|---:|---:|
| Two moves per game at critical moments, no care | 37% | 75% |
| One move per game at critical moments, no care | 11% | 23% |
| Two moves per game at critical moments, careful | 6% | 9% |
| One move per game at critical moments, careful | 3% | 4% |
| **Average of ten kinds of help** | **11%** | **21%** |
| The same, if the help stopped halfway | 7% | 9% |

The tables above this section use the replaced 1% line, model by model; this one is the finished score. More: [peer-review.md](peer-review.md).

### Rapid (2026-12-29): it works, and catches less than in blitz
`rapid_score.py`, outputs `data/analysis/rapid_score/test_allie.txt` and `test_maia3.txt`. 169 honest Lichess players, 10 games each, rapid correction; reading fixed before. Run when the 1% line was still in use.

| | Allie | Maia-3 |
|---|---:|---:|
| Honest above the own 1% line | 2 of 169 | 2 of 169 |
| Honest above the blitz line | 2 of 169 | 4 of 169 |
| Made-up help noticed, average of ten cases (blitz) | 14% (21%) | 8% (12%) |

- **By the fixed reading it works** with both models: false alarms hold in every rating group, and help is noticed less than 10 points below blitz. The models fit on these games in all four groups.
- **With the count** (`rapid_count.py`, added afterwards, honest players over the same number of games): 1 of 169 honest rapid players (0.6%) scores above all 279 honest blitz players, 24 (14%) have at most 28 above them.
- Limits: nothing from 2400 up; only 15 players below 1200; made-up help.

### The final test on the 17 locked players (2026-12-30): passed, at the limit for honest games
`scripts/analysis/final_test.py locked`, output `data/analysis/final_test/locked.txt`. Run once, with the detector frozen; reading fixed before. 125 helped and 151 honest games.

| | Needed | Locked players | Open players |
|---|---:|---:|---:|
| One game at a time: AUC | 78% or more | **87%** (80 to 93) | 88% (83 to 92) |
| Honest sets with 3 or fewer of 279 higher | at most 1 | **1 of 8** | 0 of 17 |
| Helped sets with 3 or fewer of 279 higher | not part of the reading | 7 of 7 | 11 of 11 |

- **What it says:** the score did not fall apart on people it had never seen. **What it does not say:** that false alarms are rare. 1 of 8 is the most we had allowed, and 8 sets cannot measure a rate.
- **The largest mistakes** (`scripts/analysis/documentary_wrong.py`, chosen by rule):
  - *Missed:* a helped game, rated about 2600, 119 of 279 higher. 27 of 62 judged moves had help, but 19 of those are what most people would play anyway.
  - *Honest, looked helped:* rated about 1900, 0 of 279 higher. 40 of 49 judged moves were the engine's first choice; no help recorded.
  - *The honest set at the top:* rated about 2250, 19 games, 0 of 279 higher. 16 games look normal, 3 do not. Without those 3, 96 honest players are higher (looked at afterwards).
- "Honest" means: no help recorded in that game by ChessFraud. Nothing was changed because of these mistakes.

### Cautions
- The made-up helper picks among near-equal moves by Allie's own chances and from our engine's search, so Allie's numbers in the first table are on the kind side. Maia-3 does not have the first advantage.
- 0 of 28 honest players cannot prove a 1% false alarm rate: up to about 1 in 10 would still fit. That needs the full honest set.
- The lines come from accounts put together from other players' single games, without personal habits.
- The same 32 open players were used for many earlier tests. The locked 17 were the clean check: passed, see above.
- Honest players much stronger than their account are still flagged ([human-evidence.md](human-evidence.md)); not tested here.
- **A mistake on the way:** the first run counted the noise in thinking time per game instead of per move. A unit test caught it and the run was repeated with the same pass mark. Only the thinking-time numbers changed; both runs put time out.
