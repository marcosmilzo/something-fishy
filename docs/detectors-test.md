# First test of two detectors: Regan's method and per-move evidence (2026-12-25)

Both are our own Python versions, written from the papers: `src/fishy/baselines/regan.py` (Regan & Biswas 2013) and
`src/fishy/baselines/move_evidence.py` (the method of the ChessForensics paper; their unlicensed code was not read for it or copied).

**In short:** both work well against someone who often plays the engine's move over several games. Neither can judge light help in a single game.
Per-move evidence is better at finding engine moves; Regan's method is better at noticing play that is simply too strong for the rating.

**Update, same day:** repeated with a 300,000-node search, the Strength Score and cheaters who do *not* copy our engine's first choice: [strength-score.md](strength-score.md), "As a detector".
The table below is optimistic: with 25% help over ten games, both methods fall to 25% caught when the cheater uses another search.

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
Measured with `detectors_test.py niemann`: 616 games from 74 of the 75 events in the Chess.com report, against 1,308 classical games of other masters rated 2200 and up.

- **All games together: index 50.0** (50 is normal). Performance 2480 against an average rating of 2473.
- **No event passes our 1% line** for honest masters over 9 games (60.6). The highest is 59.4 (US Chess Masters 2018); across 74 events, one or two that high are expected by luck.
- This is not proof of honesty: help on a few moves would not show. In 2015-2018 he was rated below 2200 to 2330, at or under the edge of our comparison group.

| Do our numbers follow the published ones, event by event? | Correlation (95% range) |
|---|---|
| Our best-move rate and Chess.com's | 0.73 (0.60 to 0.82), 74 events |
| Our best-move rate and Regan's | 0.53 (0.23 to 0.75), 38 events |
| Our index and Regan's | 0.48 (0.19 to 0.72), 38 events |
| Our index and Chess.com's overperformance | 0.41 (0.21 to 0.58), 74 events |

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
