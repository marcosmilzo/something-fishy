# Plan: dated games of the same players (2026-12-26)

Pilot download approved by the owner and finished on 2026-12-26 (`scripts/download/dated_pilot.py`, 28 trusted players our models never used). For the second diagram of [detector-design.md](detector-design.md).

**Question:** how much does an honest player change from month to month, and from how many games can we see a change?

## Why honest players first
We need no labels of cheaters for this: we take trusted players and insert help from a chosen date, so we know the truth. Marked accounts come last, after we settle what counts as a label.
Lichess shows neither when nor why an account was marked.

## Pilot: what came in (2026-12-26)
Measured with `scripts/analysis/dated_pilot_look.py`, output in `data/analysis/dated_pilot_look.txt`.
- **Complete:** 28 players, 100 different rated blitz games each, 10 in each of 10 months, all with clocks; 75,663 moves to analyse. 52 players were asked; the others had a month with fewer than 10 games.
- **28 instead of 30, nobody from 2400 up:** all 56 trusted blitz players of that rating were already used to fit or test our models. The pilot says nothing about the strongest players. Using them again would need a separate group, reported apart.
- **A month's 10 games are often one or two sittings** (median 2 days; one day in 41% of the months), so a "month" partly measures how someone played that day.
- **Ratings move:** median range 158 points in the 10 months, largest 336. Compare with players of the rating at that moment.
- 68 games end before half-move 17 and have nothing to analyse.

## Pilot: result (2026-12-27)
`scripts/analysis/dated_pilot_change.py`, output in `data/analysis/dated_pilot/change.txt`; the reading was fixed before the run. 28 players, 2,726 games, 74,724 moves.
Each move is compared with what is expected in that position: credit above expected, and the engine's first choice against Allie's and Maia-3's chance for it. The human models are not corrected yet, so only a player's change counts here, not the level.

### Honest players show no clear change from month to month
| Measure | Luck in a month's 10 games | Real change between months (95%) |
|---|---:|---|
| Credit above expected | 0.020 | +0.010 (-0.010 to +0.017) |
| First choice against Allie | 0.018 | +0.006 (-0.008 to +0.011) |
| First choice against Maia-3 | 0.019 | +0.008 (-0.007 to +0.014) |

- A negative number means "less than luck would give". No range excludes 0, and all stay below the luck of 10 games.
- **Not proof of no change.** For credit, a real change almost as large as that luck (0.017) is still possible. It would matter when many games are added up, because luck shrinks and a real change does not.
- Games of the same day are not more alike than others of that month, and there is no slow drift over the ten months.
- **Control:** with a made-up monthly change of 0.030 added, the same code finds 0.029 to 0.030 (`change_planted.txt`).

### After how many helped games is a change seen?
Help is inserted from a chosen game on: a share of the moves becomes one of the engine's five that costs at most 3 points of winning chance. The detector knows neither the date nor the share; it tries every moment.
Share of players noticed when 1% of honest players would be flagged (95% range):

| Helped games | Moves helped | Credit above expected | First choice against Allie | against Maia-3 |
|---:|---:|---:|---:|---:|
| 10 | 10% | 2% (0-6) | 3% (0-9) | 3% (0-9) |
| 10 | 25% | 15% (8-24) | 18% (9-29) | 16% (7-26) |
| 10 | 50% | 93% (88-97) | 66% (53-77) | 61% (49-73) |
| 20 | 25% | 54% (39-68) | 36% (24-48) | 33% (21-46) |
| 30 | 25% | 71% (58-84) | 44% (31-57) | 40% (27-53) |
| 50 | 10% | 6% (2-12) | 7% (2-14) | 6% (1-12) |
| 50 | 25% | 77% (65-88) | 47% (34-61) | 39% (27-51) |

- **Half of the moves:** seen after about 10 games. **A quarter:** about 20 games for half of the players. **A tenth:** practically invisible, even over 50 games.
- Credit above expected is best with much help. This cheater varies its moves on the same winning-chance scale as our credit, and uses our own engine search, so **these numbers are optimistic**, for credit most of all.
- **The 1% line cannot be checked with 28 players.** It comes from the same games in shuffled order. In real order 0 of 28 cross it for credit and 1 of 28 for each human model, where 0.3 is expected.
- Only the change against the player's own past is tested. Someone who always cheated is not found this way.
- Help is spread at random and the rating does not rise with it. Real help comes in runs and at certain moments; the way of helping should come from ChessFraud.

### The same with move evidence from human models (2026-12-27)
`scripts/analysis/dated_pilot_evidence.py`, outputs `data/analysis/dated_pilot/evidence*.txt`; design agreed and reading fixed before the first run. Same 28 players and games, 1% line from shuffled games. The method: [human-evidence.md](human-evidence.md).

**The first run was too good to be true.** With the made-up helper used so far, light help went from 5% to 98% noticed. Check (`helper_realism.py`): that helper picks at random among near-equal engine moves, also ones no person would think of. 24% of its moves carry strong evidence, against 8% of ChessFraud's real helped moves.
So the claims rest on two harder helpers, added after that first run, with the same reading:
- **person:** picks among the near-equal moves as a person would, by Allie's own chances (7% strong, close to real help);
- **real:** the helped move gets the evidence of a real helped ChessFraud move from a similar position.

Did this player change? Players noticed, 95% range:

| Helped games | Moves helped | Credit above expected, person / real | **Allie, person** | **Allie, real** |
|---:|---:|---:|---:|---:|
| 10 | 25% | 25% / 2% | 78% (68-86) | 56% (46-66) |
| 10 | 50% | 98% / 33% | 100% | 97% (94-99) |
| **20** | **25%** | 69% / 16% | **97% (96-99)** | **84% (78-90)** |
| 20 | 10% | 5% / 0% | 29% (20-38) | 14% (9-21) |
| **50** | **10%** | 10% / 0% | **49% (37-59)** | **29% (16-41)** |

- **Main test passed:** a quarter of the moves over 20 games, +29 points against credit (+17 to +41) with "person", +69 (+56 to +80) with "real".
- **Hard test:** a tenth of the moves over 50 games is now noticed for 29 to 49% of the players, above the 20% set beforehand. Better, not solved: most still pass, and with "real" the range goes below 20%.
- Maia-3 corrected gives the same picture.
- **Second question, "unusual compared with others?"** also finds people who always cheated: a quarter of all moves 100%, a tenth 47 to 74% (100 games). Honest players flagged: Allie 0 of 28, credit 5 of 28, so credit cannot be used that way.
- Help in runs instead of at random changes little (tested with the first helper only).
- Limits: "real" leaves decided positions (a third) without help, and its credit values come from a slightly different model, so credit may look too weak there. 28 players cannot confirm a 1% line. The table for credit further up used the easy helper.

### What this means for step 2
100 more players would still be too few to check a 1% line (1 false alarm expected). More players with fewer games each serve that better; the proposal is in [DECISIONS.md](DECISIONS.md).

## Steps
| Step | What | Players x games | Download |
|---|---|---:|---:|
| 1. Pilot | trusted players, blitz, 10 games from each of 10 months | 30 x 100 = 3,000 | 7 MB |
| 2. Full honest set | same, more players and games, all rating bands | 100 x 200 = 20,000 | 48 MB |
| 3. Marked accounts | same number, matched by rating and period; **label to be agreed first** | 100 x 200 = 20,000 | 48 MB |

## Time on this Mac (estimates from speeds measured on 2026-12-26)
These assume a quiet Mac. With other work running, the engine took up to twice as long.
| Work | Pilot | Full honest set |
|---|---:|---:|
| Download (Lichess allows up to 25 games per second, one request at a time) | about 10 minutes | about 45 minutes |
| Maia-3 (110 positions per second) | 15 minutes | 1.5 hours |
| Allie (3.3 seconds per game) | 3 hours | 18 hours |
| Engine, 300,000 nodes (8 cores, 210 seconds per 1,000 positions) | 5 hours | 35 hours |
| Engine, 20,000 nodes instead (about 15 times less) | 20 minutes | 2.5 hours |

Counting 30 analysed positions per game for the player we study. Disk: under 1 GB with all results (estimate). Free: 67 GB.
Download times include pauses between requests and are guesses above the pure transfer (2 and 13 minutes).
Checked: a quick search does not give the same answers as 300,000 nodes (`nodes_enough.py`), so the deep search stays.

## Who
4,530 trusted players are ready (`trusted_players.parquet`); 4,366 have at least 1,000 rated games. From 2400 up there are only 67.

## Done when
- we know the normal month-to-month change of an honest player, for each score;
- we know after how many helped games a change is seen, with 1% of honest players flagged, including the search over periods.
