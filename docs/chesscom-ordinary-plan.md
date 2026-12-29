# Plan: ordinary Chess.com players (2026-12-28; the owner said yes to steps 1 and 2, and to step 3 for 2000 to 2399)

**Question:** do our models and our score work for normal Chess.com players in blitz, not only for titled players in Titled Tuesday?
**Answered (2026-12-29):** the score judges ordinary players from 400 to 2399, with a warning from 800 up ([player-score.md](player-score.md), [peer-review.md](peer-review.md)). The plan below is kept as it was.

## Where the players come from
| Source | What we found | Verdict |
|---|---|---|
| Chess.com's player lists per country | 10,000 names per country at most, only the start of the alphabet. Of 165 random players 20 could be trusted (12%), 12 of them below 800 and none from 2000 up | poor: thousands of requests, no strong players |
| [Kaggle set of 981,618 Chess.com games](https://www.kaggle.com/datasets/leandrocouto/chess-games-from-chess-com) | names, ratings from 100 to 3000, dates, time control, moves with clock times (its description). Listed as public domain, 2023, 578 MB, one file of 2.0 GB unpacked | **first choice** |
| Other sets on Hugging Face and Kaggle | grandmasters, single players, or no moves | not useful |

Measured with `chesscom_ordinary_size.py` (422 requests, nothing saved) and `chesscom_ready_sets.py`.
Not known before the download: games per player, share of blitz, whether the games are rated, whether computers are in it.

## Whom we trust
The same rules as on Lichess ([correction-layer.md](correction-layer.md)): account open today, at least a year old at the time of the game, at least 500 blitz games.
Extra here: a player of 2023 whose account is still open has gone about three years without being closed. That is good evidence, not proof: Proctor does not cover these games.

## Steps
| | Step | Size and time | Stop if |
|---|---|---|---|
| 1 | Download the Kaggle set, security check, count usable players and games | 578 MB, 2.0 GB unpacked (about 55 GB free); packed again afterwards | fewer than 60 usable players in most groups |
| 2 | Ask Chess.com for the profile and statistics of about 1,500 candidates | about 3,000 small requests, 0.7 s each: 35 to 60 minutes | |
| 3 | Only if the set has too few games per player: fetch newer months of the chosen players | about 0.3 MB per player and month passes through, 0.8 kB per game is kept: about 10 MB on disk | |
| 4 | **Do the models fit?** 100 players in each of six rating groups (400-799, 800-1199, 1200-1599, 1600-1999, 2000-2399, 2400 and up), 3 games each. Half of the players to learn a correction if one is needed, half to test | 1,800 games: 2.5 to 4 hours of computing | a group fails: our score does not judge it |
| 5 | **Does the score work?** 12 more games per player, only in groups that pass: 1% line from real players, false alarms, help noticed | at most 7,200 games: 10 to 14 hours, overnight | |

The pass marks go into the scripts before any result: as in the Titled Tuesday check for step 4, as in `honest_line.py` for step 5.
Computing times come from our last run on this Mac (3.8 s per game for the engine, 0.6 s for Allie, 0.1 s for Maia-3).

## Step 1: result (2026-12-28)
`scripts/analysis/chesscom_kaggle_count.py`, output `data/analysis/chesscom_ordinary/count.txt`. The download passed the security check: one table, no code. It is kept packed (402 MB).

| Rating (median of his usable games) | Players | with at least 3 usable games | with at least 15 |
|---|---:|---:|---:|
| 0-399 | 12,606 | 1,176 | 355 |
| 400-799 | 28,258 | 2,390 | 772 |
| 800-1199 | 47,649 | 3,672 | 1,286 |
| 1200-1599 | 54,699 | 5,366 | 1,560 |
| 1600-1999 | 23,339 | 2,456 | 581 |
| 2000-2399 | 1,257 | 96 | **15** |
| 2400 and up | 30 | 5 | **1** |

- *Usable*: blitz, at least 40 half-moves, all with clock times: 197,851 games. 950,844 of the 981,618 games are different ones.
- **Enough from 400 to 1999.** From 2000 to 2399 there are names but few games, so newer games must come from Chess.com (step 3). From 2400 up 30 players are too few for a group of 100.
- **Other than the description suggests:** the games run from 2007 to January 2023. Only games since 2020 are used, because an old rating need not mean the same as a new one.
- The set does not say whether a game was rated or casual.

## Step 2: result (2026-12-28)
`scripts/download/chesscom_ordinary_accounts.py`, 1,424 players of the Kaggle set, asked on 28 December 2026.

| Rating then | Asked | Trusted | Closed for fair play | Closed for other or no reason given | Not found | Titled |
|---|---:|---:|---:|---:|---:|---:|
| 400-799 | 250 | **49** | 10 | 1 | 13 | 0 |
| 800-1199 | 250 | 71 | 12 | 2 | 11 | 0 |
| 1200-1599 | 250 | 75 | 9 | 9 | 15 | 0 |
| 1600-1999 | 250 | 75 | 9 | 15 | 8 | 0 |
| 2000-2399 | 400 | 237 | 32 | 33 | 17 | 15 |
| 2400 and up | 24 | 5 | 0 | 0 | 2 | 15 |

- *Trusted*: open, untitled, joined before 2021, at least 500 blitz games. The lower groups have fewer than the 100 planned; more candidates are there to ask.
- **72 accounts (5%) are closed for fair play.** 40 of them, rated 400 to 1999, have at least 15 usable games in the set. A noisy label: it does not say which rule was broken, nor in which games or when.
- 2400 and up: 5 trusted players without a title. That group is left to the titled players.

## Step 3: result for 2000 to 2399 (2026-12-28)
`scripts/download/chesscom_newer_games.py`, checked with `scripts/analysis/chesscom_newer_count.py` (output `data/analysis/chesscom_ordinary/newer_count.txt`).

- All 237 trusted players were asked; **97 have at least 15 usable rated blitz games** in the five months of 2026: 2,254 games, 15 to 25 each, 1.7 MB. No faulty and no double games.
- **Rated now** (median of these games): 85 players from 2000 to 2399, 7 from 2400 up, 5 below 2000. Each player is counted where they are rated in the games we use, so the group has **85**, not the 100 planned.
- These are the players who still play often, not the average player of 2020 to 2023.

## More accounts, and who is left after every rule (2026-12-28)
819 more accounts were asked (all the set had, up to 500 per group). Together 2,243 accounts: 706 trusted, 104 closed for fair play (5%).
Then the last trust rule, a game counts only at least a year after joining (`scripts/analysis/chesscom_ordinary_ready.py`, output `data/analysis/chesscom_ordinary/ready.txt`):

| Rating | Trusted accounts | left with 15 games from the set | Closed for fair play, with 15 games |
|---|---:|---:|---:|
| 400-799 | 104 | **31** | 18 |
| 800-1199 | 127 | **32** | 20 |
| 1200-1599 | 144 | **43** | 21 |
| 1600-1999 | 89 | **38** | 13 |

- **Why so few:** of the 706 trusted players, 244 played their games of the set mostly in the first month of the account. A new account has no settled rating, so the rule stays.
- No group reaches the 60 players the plan asks for. **Decided:** newer rated games of 2026 for the 464 trusted players below 2000, as done for 2000 to 2399. All groups would then hold rated games of the same months.
- 72 accounts closed for fair play have at least 15 games in the set, all rated 400 to 1999. Many of those games may also be from new accounts, which has to be looked at before comparing them with anybody.

## Players for the model check (2026-12-28)
All 464 trusted players below 2000 were asked for newer games: 187 have enough. With the 97 from before that makes **284 players and 6,471 rated games of 2026**, none faulty.
Many have improved since the Kaggle games, so the low groups lost players. They are filled with other trusted players and their settled games from the Kaggle set, decided before any result.

| Rating in the games used | Players | with games of 2026 | from the Kaggle set |
|---|---:|---:|---:|
| 400-799 | 38 | 13 | 25 |
| 800-1199 | 41 | 25 | 16 |
| 1200-1599 | 73 | 49 | 24 |
| 1600-1999 | 89 | 69 | 20 |
| 2000-2399 | 100 | 100 | 0 |
| 2400 and up | 7 | 7 | 0 |

- 348 players, 3 games each, half to choose the rating shift and half to test (`scripts/analysis/chesscom_ordinary_check.py`, pass mark in its header).
- Below 1200 the groups are small, so a pass is harder to reach there: "too few to say" is a possible answer. From 2400 up nothing can be said.
- Three of the six groups are below the 60 players of the stop rule (400-799, 800-1199, 2400 and up). That is not "most groups", so the check goes on.

## Result of the model check: both models fit from 1200 to 2399, not below (2026-12-28)
`scripts/analysis/chesscom_ordinary_check.py`, output `data/analysis/chesscom_ordinary/check.txt`. Test half, 172 players, real / expected (1.00 = right), with the rating shift chosen on the other half. "Finds" above 1.00 is the dangerous direction: honest players would look suspicious.

| Chess.com rating | Players | Shift, Allie / Maia-3 | Allie finds | Allie loses | Maia-3 finds | Maia-3 loses | Reading |
|---|---:|---:|---:|---:|---:|---:|---|
| 400-799 | 19 | -150 / +150 | **1.08** (1.01 to 1.16) | **0.91** (0.83 to 0.99) | 1.04 (0.95 to 1.13) | 0.97 (0.86 to 1.07) | not settled |
| 800-1199 | 20 | +150 / +150 | 1.06 (0.97 to 1.14) | **0.82** (0.73 to 0.93) | 1.05 (0.96 to 1.13) | **0.85** (0.74 to 0.96) | no model fits |
| 1200-1599 | 36 | +150 / +150 | 1.03 (0.99 to 1.07) | 0.99 (0.93 to 1.07) | 1.02 (0.98 to 1.06) | 0.98 (0.93 to 1.05) | **both fit** |
| 1600-1999 | 44 | +150 / +150 | 1.02 (0.98 to 1.05) | 0.94 (0.87 to 1.01) | 1.00 (0.96 to 1.04) | 0.98 (0.90 to 1.07) | **both fit** |
| 2000-2399 | 50 | 0 / 0 | 1.00 (0.98 to 1.02) | 0.97 (0.92 to 1.02) | 0.99 (0.97 to 1.02) | 1.03 (0.96 to 1.09) | **both fit** |
| 2400 and up | 3 | -150 / -150 | 1.04 | 1.03 | 1.02 | 1.15 | too few players |

- **Below 2000 ordinary Chess.com players play better than Lichess players with the same number.** From 800 to 1999 both models chose the largest upward shift we allowed (+150), so the true one may be larger.
- From 2000 to 2399 no shift is needed.
- The script prints "no model fits" for 2400 and up; with 3 players the fixed rule says "too few players", and that is what counts.
- **What follows, fixed before the result:** not all five groups pass, so the score test adds a correction for ordinary players, checks the models again on new games, and judges only groups where both then fit (`chesscom_ordinary_score.py`).

## Result of the score test: judged only from 400 to 1199 (2026-12-29)
`scripts/analysis/chesscom_ordinary_score.py`, outputs `data/analysis/chesscom_ordinary_score/models.txt`, `test_allie.txt`, `test_maia3.txt`. 337 players, 10 new games each, with the second correction layer. All ifs and readings fixed before.

**1. Do the models fit on the new games?** Real / expected; a group is judged only if 1.00 is inside every range with both models.

| Chess.com rating | Players | Allie finds | Allie loses | Maia-3 finds | Maia-3 loses | By the rule |
|---|---:|---:|---:|---:|---:|---|
| 400-799 | 38 | 0.98 (0.95 to 1.02) | 1.03 (0.97 to 1.08) | 0.99 (0.95 to 1.03) | 1.01 (0.95 to 1.07) | **judged** |
| 800-1199 | 40 | 1.02 (1.00 to 1.05) | 0.99 (0.94 to 1.03) | 1.02 (0.99 to 1.05) | 0.99 (0.94 to 1.04) | **judged** |
| 1200-1599 | 72 | **1.02** (1.00 to 1.04) | **0.97** (0.94 to 1.00) | 1.01 (1.00 to 1.03) | 0.99 (0.96 to 1.03) | not judged |
| 1600-1999 | 87 | **1.01** (1.00 to 1.02) | 1.02 (0.99 to 1.04) | 1.01 (1.00 to 1.02) | 1.01 (0.98 to 1.04) | not judged |
| 2000-2399 | 100 | **1.02** (1.01 to 1.03) | **0.96** (0.94 to 0.99) | 1.01 (0.99 to 1.02) | **0.94** (0.92 to 0.97) | not judged |

Bold = misses the pass mark.

**2. The score in the two groups that are left** (78 players, too few for a line of their own, so only the Lichess line):

| | Allie | Maia-3 |
|---|---:|---:|
| Honest players above the 1% line | 3 = 3.8% (0.8 to 10.8) | 1 = 1.3% (0.0 to 6.9) |
| Made-up help noticed, average of ten cases (Lichess below 2400) | 21% (21%) | 15% (12%) |

- **The Lichess line holds so far, not shown:** 78 players cannot say more. Help is noticed about as on Lichess.
- **The three groups left out miss by little:** 1 to 2% on finding good moves, up to 6% on losing. They have the most positions, so their ranges are the narrowest, and the pass mark ("1.00 inside the range") gets stricter with more data. The two small groups pass partly because their ranges are wide.
- The misses are nearly all in the dangerous direction: honest players do slightly better than expected and would look slightly more suspicious.
- **By the rule nobody from 1200 to 2399 is judged.** The rule is not changed after the result. The false alarms there were then measured directly, see the next section.
- A few games in the raw files cannot be replayed; they were left out before choosing.

## False alarms from 1200 to 2399, measured directly (2026-12-29, added afterwards)
Added after the models had missed their pass mark there, with the owner's yes; the reading was written down and committed before any score of these 259 players was computed. `scripts/analysis/chesscom_middle_alarms.py`, outputs `data/analysis/chesscom_ordinary_middle/`.

| Honest players above the Lichess 1% line | Allie | Maia-3 | Both | By the rule |
|---|---:|---:|---:|---|
| 1200-1599 (72) | 3 = 4.2% (0.9 to 11.7) | 0 = 0.0% (0.0 to 5.0) | | holds so far |
| 1600-1999 (87) | 1 = 1.1% (0.0 to 6.2) | 0 = 0.0% (0.0 to 4.2) | | holds so far |
| 2000-2399 (100) | 3 = 3.0% (0.6 to 8.5) | 1 = 1.0% (0.0 to 5.4) | | holds so far |
| **all (259)**, shown, not deciding | **7 = 2.7% (1.1 to 5.5)** | 1 = 0.4% (0.0 to 2.1) | 1 = 0.4% | |

- **By the rule every group holds so far with both models,** so the score may be used there, with this history told.
- **But Allie gives too many false alarms over all three groups together:** the lower end, 1.1%, is just above 1%. This was fixed as "shown, not deciding"; it is a warning all the same, and it fits the models' miss: honest players look slightly too good.
- Maia-3 stays well below the line. With both models asked for, 1 of 259 is left.
- With a line made from these players themselves Allie holds: 6 = 2.3% (0.9 to 5.0). Side result.
- **Help is noticed less than on Lichess below 2400,** but within the 10 points allowed: 13% against 21% (Allie), 9% against 12% (Maia-3), average of ten cases with 10 games.
- Side result: the score on the 3 most critical moves has a line of its own that fails here with Maia-3, 7 of 259 = 2.7% (1.1 to 5.5).

## Limits
- No known cheating games from Chess.com: help can only be made up there, so false alarms are measured on real players and detection is not.
- Titled players are left out here; they have their own check.
- Below 400 nobody is judged: our models were not made for it.
- The set takes mostly players from the 20 strongest chess countries, by its own description.
- Blitz only.
