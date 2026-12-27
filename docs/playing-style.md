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
