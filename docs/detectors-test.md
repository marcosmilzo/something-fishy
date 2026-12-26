# First test of two detectors: Regan's method and per-move evidence (2026-12-25)

Both are our own Python versions, written from the papers: `src/fishy/baselines/regan.py` (Regan & Biswas 2013) and
`src/fishy/baselines/move_evidence.py` (the method of the ChessForensics paper; their unlicensed code was not read for it or copied).

**In short:** both work well against someone who often plays the engine's move over several games. Neither can judge light help in a single game.
Per-move evidence is better at finding engine moves; Regan's method is better at noticing play that is simply too strong for the rating.

**Update, same day:** repeated with a 300,000-node search, the Strength Score and cheaters who do *not* copy our engine's first choice: [strength-score.md](strength-score.md), "As a detector".
The table below is optimistic: with 25% help over ten games, both methods fall to 25% caught when the cheater uses another search.

## First test on real cheating: ChessFraud (2026-12-26)
Measured with `detectors_real.py`: 32 open players, blitz 5+0, one game at a time. Models of honest play come from Lichess rapid players only.
395 of 654 player-games have enough useful moves for every detector (223 honest, 172 helped); the other 40% get no verdict here.

AUC = chance that a helped game scores above an honest one; 50% is guessing. Ranges: 95%, whole players drawn again.

| Detector | AUC, all helped games | Caught, 5% of honest games flagged | Caught, 1% (rough) |
|---|---:|---:|---:|
| Best-move rate | 76% (71-81) | 35% (21-49) | 16% (1-30) |
| Move evidence | 79% (73-84) | 44% (35-56) | 24% (11-47) |
| Regan | 79% (73-84) | 42% (28-54) | 25% (8-45) |
| Strength Score | 79% (74-85) | 44% (30-55) | 21% (11-40) |
| **Credit above expected** | **81% (77-86)** | **49% (38-62)** | **34% (20-50)** |

- **Credit above expected is the only one clearly better than the plain best-move rate:** +5.3 points of AUC (+1.7 to +9.0).
- **How much help there was decides nearly everything.** Credit above expected: help on more than 75% of the moves 94% AUC (68 games), 25-75% 82% (63), up to 25% 58% (50 to 65; 41 games): little better than guessing.
- **The line set on honest Lichess rapid players roughly carries over to blitz:** meant to flag 1%, it flags 0 to 2.2% of the honest ChessFraud games, depending on the detector.
- 1% of 223 honest games is about two games, so that column is rough.

### The check "fails enough?" (`fails_enough.py`, `fails_vs_credit.py`)
At hard moments (a typical player would lose 5 points or more), compare what the player lost with what Maia-3 expects.
- Helped moves lose 0.23 times the expected amount (0.15 to 0.34), honest games 1.13 (1.07 to 1.20).
- It can score 591 of 641 player-games, more than the detectors above: AUC 77% (73-82).
- On the same 381 games: credit above expected 81%, this check 78%, their plain sum 83%. The gain of the sum, +1.9 points (-0.5 to +4.3), is not certain. Under light help the check looks best (66%, 55 to 76, against 59%), also not certain with 41 games.
- Both pass the rotation rule of [patterns.md](patterns.md): found in 4 of 4 turns, same direction in 4 of 4 unseen groups.

### Maia-3 needs the correction layer
Honest Lichess players, points lost at hard moments compared with Maia-3's expectation: 1.22 times at 800-1199, 1.18 at 1200-1599, 1.06 at 1600-1999, **0.92 (0.88 to 0.97) at 2000 and up**.
Uncorrected, honest strong players would look a little suspicious and cheating by lower-rated players would be easier to miss. The check uses a simple line in rating as a stopgap.
Part of the gap at low ratings comes from our five-line search: moves outside the five best are counted as the fifth in the expectation, but with their real cost when played.

## Online rapid games
Measured with `detectors_test.py online`: 2,239 Lichess players rated 800 and up, one game each, November 2025. Models fitted on 1,343 players, tested on the other 896.
**The cheating is artificial:** we replaced a share of the moves with the engine's first choice. Table: share caught when 1% of honest players are wrongly flagged.

| Moves from the engine | 1 game: Regan | 1 game: evidence | 4 games: Regan | 4 games: evidence | 10 games: Regan | 10 games: evidence |
|---|---:|---:|---:|---:|---:|---:|
| 10% | 4% | 6% | 10% | 13% | 17% | 36% |
| 25% | 16% | 28% | 41% | 69% | 75% | 97% |
| 50% | 52% | 77% | 89% | 99% | 100% | 100% |
| 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| **none**, but a 1800-2199 player on a "1000" account | 18% | 14% | 57% | 34% | 90% | 77% |

- About a third of the single games (308 of 896) had too few countable moves for at least one of the two methods. They are left out of the 1-game columns: "not enough information" is a common answer.
- The last row stands for a chat assistant or a strong friend ([llm-assistance.md](literature/llm-assistance.md)). It needs several games, and it cannot tell help from a strong player with a new account.
- The honest predictions are well calibrated: where the model says 48.6%, players find the move 48.7% of the time.

## Niemann's 74 events
Measured with `detectors_test.py niemann` (quick search, 20,000 nodes; the deep search is below): 611 games from 74 of the 75 events in the Chess.com report, against 1,308 classical games of other masters rated 2200 and up.

- **All games together: index 50.0** (50 is normal). Performance 2480 against an average rating of 2473.
- **No event passes our 1% line** for honest masters over 9 games (60.6). The highest is 59.4 (US Chess Masters 2018); across 74 events, one or two that high are expected by luck.
- This is not proof of honesty: help on a few moves would not show. In 2015-2018 he was rated below 2200 to 2330, at or under the edge of our comparison group.

| Do our numbers follow the published ones, event by event? | Correlation (95% range) |
|---|---|
| Our best-move rate and Chess.com's | 0.73 (0.60 to 0.82), 74 events |
| Our best-move rate and Regan's | 0.53 (0.23 to 0.75), 38 events |
| Our index and Regan's | 0.48 (0.19 to 0.72), 38 events |
| Our index and Chess.com's overperformance | 0.41 (0.21 to 0.58), 74 events |

### The same with a 300,000-node search (2026-12-26)
Measured with `detectors_test.py niemann --deep` and `niemann_deep_compare.py`; output in `data/analysis/detectors/niemann_report_deep.txt` and `niemann_deep_compare.txt`. Same 611 games, 74 events and 1,308 games of other masters.

- **All games together: index 47.6** (50 is normal; 50.0 with the quick search). Performance 2465 against an average rating of 2473.
- **Each method now has one event just at or above our 1% line, and not the same one.** About 0.7 per method are expected by luck, so this is no sign of cheating:
  - Regan's method: 12th Philadelphia Int 2018, index 61.98, line 61.96 (1.1% of the honest masters' units reach it). Move evidence there: 0.9 dB, far below its line.
  - Move evidence: US Chess Masters 2018, 21.6 dB, line 11.8 (0.4% of honest units reach it). Its index, 60.9, is below the line. It is a short event (144 moves); the line comes from units of nine games.
- As before, this is not proof of honesty: help on a few moves would not show.

| Do our numbers follow the published ones? | Events | Quick | Deep | Gain (95% range) |
|---|---:|---:|---:|---:|
| **Our index and Regan's** | 38 | 0.48 | **0.71** | **+0.23 (+0.04 to +0.43)** |
| **Move evidence and Chess.com's overperformance** | 74 | 0.25 | **0.42** | **+0.17 (+0.02 to +0.31)** |
| Best-move rate and Chess.com's | 74 | 0.73 | 0.79 | +0.05 (-0.02 to +0.14) |
| Best-move rate and Regan's | 38 | 0.53 | 0.64 | +0.11 (-0.09 to +0.33) |
| Our index and Chess.com's overperformance | 74 | 0.41 | 0.49 | +0.08 (-0.05 to +0.21) |
| Move evidence and Regan's index | 38 | 0.38 | 0.48 | +0.10 (-0.13 to +0.31) |

All six move closer; two of the six gains are clear of chance taken one at a time. Part of the earlier disagreement was our own shallow search. Use the deep values from here on.

## Our engine search is too shallow
`best_move_stability.py`: two runs on the same 7,931 positions named **the same best move only 67% of the time**. A match rate per event then moves by 3.0 points (standard deviation; at most 7.6).
So part of the disagreement above is our own noise, and the online results have the same weakness.

Agreement with a search of 2,000,000 nodes, on 400 random positions:

| Nodes | Lines | Same best move | Seconds per position (one core, eight busy) |
|---:|---:|---:|---:|
| 20,000 (used here) | 5 | 64.5% | 0.11 |
| 20,000 | 1 | 73.0% | 0.14 |
| 100,000 | 5 | 72.0% | 0.63 |
| **100,000** | **1** | **79.0%** | 0.75 |
| 300,000 | 1 | 82.5% | 2.08 |

**Decision:** name the best move with 100,000 nodes and one line (`best_move_pass.py`), and keep the five-line search for the values of the other moves.

## A mistake we caught
The first run had **computers among the "honest" players**: 12 engine-match games among the masters and 34 bot accounts online. On the 27 events we had then, it gave Niemann an index of 61.8 instead of 51.9, which would have looked suspicious.
Lesson: check who is in the honest group first. The same bots were in [hard-moves-by-clock.md](hard-moves-by-clock.md); its conclusions do not change.

## Limits
- The artificial cheater uses the same engine and depth as the detector, and plays its first choice every time. Real cheaters are harder to catch.
- We cannot measure the 0.1% false positive rate with 896 players. That needs several thousand.
- The 4 and 10 games come from different players of similar rating, and games are reused. Real players repeat their own habits, so real false positives could be higher.
- The "honest" online players are ordinary Lichess accounts. Some may have cheated.
- One random split of the players, so differences of a few points mean little.
- Ratings were missing in 42 of Niemann's games; we used the one from his nearest rated game.
