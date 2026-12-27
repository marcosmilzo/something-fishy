# Playing style (owner's idea, 2026-12-27)

Players differ in taste: some trade pieces, some push pawns, some attack. Could a drastic change of taste say something about help?

**Agreed** ([DECISIONS.md](DECISIONS.md)): style may drift; a drastic change only adds a little when the main evidence rises too; it never flags or clears anyone alone.

## How it is measured
Only where at least two of the engine's five moves are about equally good (3 points of winning chance) and he played one of them: there the choice shows taste, not strength.
Each choice is compared with what a typical player of his rating would choose among the same moves (human model), so an opening that forces a kind of move does not count as taste.

| Habit | A move counts when | |
|---|---|---|
| Trades | it takes a piece of about the same value that the opponent can take back | |
| Pawns | a pawn moves forward without taking | |
| Attack | the moved piece attacks more squares next to the enemy king than before, or gives check | stands in for "risk"; true sharpness would need more model time |

The chess pro also named: giving up material, setting traps when worse (part 3 of the composite critical score), and use of the clock. The pro doubts that players below about 1400 show a stable style.

## First test (2026-12-27): no stable style found, we stop here
`scripts/analysis/style_match.py`, output `data/analysis/style/match.txt`; reading fixed before the run. 28 pilot players, 100 blitz games in 10 months, 18,397 choices (657 per player). What goes along with rating is taken out.

| Matched right, of 28 (luck: 1) | Allie | Maia-3 |
|---|---:|---:|
| **First five months to last five** (needed: 5) | **1** | **2** |
| Odd to even games, same months | 5 | 5 |
| Odd to even games, only after move 15 | 0 | 0 |

- **By the rule set beforehand we stop.** A player's choices in the first half do not lead back to him in the second.
- Within the same months 5 of 28 are matched, but only when the opening counts. After move 15 nothing is left, so what we recognise is probably the opening he played at the time, not his taste.
- One habit at a time, first against last five months: trades +0.17, pawns +0.40, attack -0.19 (rank correlation); none clear after correction (pawns p = 0.10).
- **Lower against higher rated:** the right player comes slightly nearer than by luck from 1400 up (place 63%, luck 50%), not below (46%). It points the way the chess pro expected, but no player from 1400 up is matched, and 15 players are too few to say more.
- Control: choices drawn from Allie's own chances give 1.1 of 28, as they should.
- **Not proof that style does not exist.** Only three simple habits, "attack" stands in for risk, and trades are open in just 9% of the choices. Published work recognises players with learned models (see [ml-detectors.md](literature/ml-detectors.md)); Maia4All, which learns one player's style, waits by an earlier decision.

## Second look (2026-12-27): strong players do have a faint style, too faint to use
Asked by the owner: stronger players only, more habits. `scripts/analysis/style_strong.py`, output `data/analysis/style/strong.txt`; reading fixed before the run.
Now 17 habits (`src/fishy/features/style.py`): the three above plus which piece moves, checks, retreats, entering the other half, offering material, moving an attacked piece, long moves.

- **A, masters over the board:** 24 players (mean rating 2300 or more, 82 to 1,146 games each, 2015 to 2024), moves 16 to 40, compared with what others did after the same opening. No engine, so skill can mix with taste.
- **B, Lichess blitz:** the 15 pilot players from 1400 up, about equally good moves only, compared with Allie.

| First half to last half | Matched right (needed: 5) | Place of the right player (luck: 50%) |
|---|---:|---:|
| A, masters | 3 of 24 (luck 1) | 64%, p = 0.0004 |
| A, White games early against Black games late | 2 of 24 | 55%, p = 0.057 |
| A, every other game, same years | 7 of 24 | 70% |
| A, slow games against fast ones | 3 of 24 | 58%, p = 0.03 |
| B, online | 1 of 15 | 76%, p = 0.0001 |

**By the rule set beforehand, all three answers are no:** no lasting style clear enough to recognise a player, not proven apart from the opening in A, not usable online.

**But there is a trace.** The right player comes nearer than by luck in both sets. Checked afterwards (`style_strong_checks.py`, `strong_checks.txt`), so a hint and not a confirmed result:
- Not rating: among the players nearest in rating only, the place stays 70% (A, 58 to 81) and 77% (B, 67 to 87).
- Not only the opening online: after move 15 still 72%.
- Games given to random players: 52% (A) and 50% (B).

**Why it does not help the detector**
- If somebody else played a master's whole second half, only 9% of the swaps would stand out, with a line that 1 of 24 honest masters also crosses. A selective cheater changes far less than that.
- It takes many games: with 50 per half 1.3 of 22 matched, about luck; with 150 the place is 59%.
- Drift: for the 12 masters with most games, style does not move away steadily with the years (distance 33 between neighbouring blocks of games, 33 five blocks apart; two different players 37; noise alone 29).
- Steadiest habits in A: aiming at the king +0.53, retreating +0.49, moving an attacked piece +0.45, offering material +0.44 (likeness of the halves). Trades +0.09, pawn moves +0.07: two of our first three habits were poor choices. 17 habits on 24 players, not corrected: a hint for later.

**Limits:** few players; A are the players of the Niemann report and those they met, many of them young and improving.
**Left:** a model that learns one player's style (Maia4All, waiting by an earlier decision) could see more than counted habits.
