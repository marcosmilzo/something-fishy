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

## Limits
- **Only 28 titled players,** too few for a real comparison with the long-standing ones at the top.
- Few players from 2400 up (11 rapid, 56 blitz): the correction is weak there.
- Requiring 500 games leaves out newcomers, above all at 800-1199. The correction describes experienced players; new accounts need a separate check.
- All blitz and rapid games start on one day, and early in it, so some parts of the world are over-represented.
- One game per player: nothing here shows how a player varies between games.
