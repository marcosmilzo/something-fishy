# First test of two detectors: Regan's method and per-move evidence (2026-12-25)

Both are our own Python versions, written from the papers: `src/fishy/baselines/regan.py` (Regan & Biswas 2013) and
`src/fishy/baselines/move_evidence.py` (the method of the ChessForensics paper; their unlicensed code was not read for it or copied).

**In short:** both work well against someone who often plays the engine's move over several games. Neither can judge light help in a single game.
Per-move evidence is better at finding engine moves; Regan's method is better at noticing play that is simply too strong for the rating.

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

## Niemann's 27 events
Measured with `detectors_test.py niemann`: 210 games, compared with 1,308 classical games of other masters rated 2200 and up.

- **All games together: index 51.9** (50 is normal; honest masters mostly fall between 40 and 60). Performance 2630 against an average rating of 2610.
- **No event passes our 1% line** for honest masters over 9 games (61.5). The highest is 59.4.
- This is not proof of honesty: help on a few moves would not show. 48 of the 75 events are missing.

| Do our numbers follow the published ones, event by event? | Correlation (95% range) |
|---|---|
| Our best-move rate and Regan's | 0.54 (0.07 to 0.78), 26 events |
| Our best-move rate and Chess.com's | 0.53 (0.11 to 0.76), 27 events |
| Our index and Regan's | 0.55 (0.25 to 0.75), 26 events |
| Our index and Chess.com's overperformance | 0.36 (−0.05 to 0.67), 27 events |

So we follow them **only moderately**. Likely reasons, not yet tested: they search much deeper than our 20,000 nodes, and they count different moves.
**We should fix this before rebuilding the Strength Score**, because the best-move rate is its main ingredient.

## A mistake we caught
The first run had **computers among the "honest" players**: 12 engine-match games among the masters and 34 bot accounts online. It gave Niemann an index of 61.8 instead of 51.9, which would have looked suspicious.
Lesson: check who is in the honest group first. The same bots were in [hard-moves-by-clock.md](hard-moves-by-clock.md); its conclusions do not change.

## Limits
- The artificial cheater uses the same engine and depth as the detector, and plays its first choice every time. Real cheaters are harder to catch.
- We cannot measure the 0.1% false positive rate with 896 players. That needs several thousand.
- The 4 and 10 games come from different players of similar rating, and games are reused. Real players repeat their own habits, so real false positives could be higher.
- The "honest" online players are ordinary Lichess accounts. Some may have cheated.
- One random split of the players, so differences of a few points mean little.
- Ratings were missing in 42 of Niemann's games; we used the one from his nearest rated game.
