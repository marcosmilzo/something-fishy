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
Before step 2: check on data we already have whether 20,000 nodes give the same answers as 300,000; if so, the full set takes one night instead of two or three.

## Who
4,530 trusted players are ready (`trusted_players.parquet`); 4,366 have at least 1,000 rated games. From 2400 up there are only 67.

## Done when
- we know the normal month-to-month change of an honest player, for each score;
- we know after how many helped games a change is seen, with 1% of honest players flagged, including the search over periods.
