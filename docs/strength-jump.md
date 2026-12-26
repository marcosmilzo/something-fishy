# Does playing strength jump when a player gets help? (owner's idea, 2026-12-26)

**Measure:** Regan's Intrinsic Performance Rating (IPR): the rating whose play a set of moves looks like. `scripts/analysis/ipr_jump.py`, output `data/analysis/ipr_jump.txt`; ChessFraud, open players.

- 14 players have 100 or more useful moves in both honest and helped games. **The IPR is higher in the helped games for all 14:** median +667 points (+456 to +808).
- **But luck alone is large.** Two halves of the same player's honest games differ by up to 526 points (95%). 9 of the 14 jumps are larger than that.

| Games in the block | A normal jump stays below (95%) | Helped blocks above that line |
|---:|---:|---:|
| 3 | +615 | 48% (33-63), 20 players |
| 5 | +554 | 55% (36-73), 15 players |
| 10 | +632 | 83% (75-100), only 3 players |

In these blocks every game had help, often heavy; a real cheater mixes honest and helped games, so real jumps are smaller.

## How to use it
- **Yes: inside the detector,** as "compared with his own past" (piece 10 in [detector-design.md](detector-design.md)).
- **No: not to decide who counts as a cheater.** IPR is built from the same engine agreement the detector uses. Choosing the cheaters by a jump and then finding them by engine agreement is the same circle as before.
- **It misses** people who always cheated: they have no jump. **It can flag** honest people: a fast improver, a second person on the account, a strong player on a new account.
- The label stays: marked account, taken as noisy. An independent check could be the *date*: was the account marked soon after the jump? To discuss before Phase 2.

## Compared with his own past: does it catch more? (`own_past.py`, output `data/analysis/own_past.txt`)
Each block of games is judged twice with *credit above expected*: against honest players of his rating only, and after his other games have shown what is usual for him.
How much the past counts is estimated on the other three groups of players. Caught = helped blocks above the line that flags 5% of the honest blocks.

| Games judged | His other games are | Caught, others only | Caught, with own past | Change |
|---:|---|---:|---:|---:|
| 3 | honest | 67% (53-83) | 66% (51-82) | -1 (-4 to +1) |
| 3 | honest and helped | 70% (56-85) | 73% (58-86) | +3 (-2 to +6) |
| 3 | **all helped** | 68% (50-85) | 52% (37-70) | **-16 (-23 to -7)** |
| 5 | honest | 79% (61-97) | 76% (62-95) | -2 (-7 to +3) |
| 5 | **all helped** | 90% (72-100), 6 players | 70% (45-95) | **-20 (-36 to -3)** |

- **No gain here.** Once rating is taken into account, honest players hardly differ from each other (0.00 to 0.02 credit per move, against 0.33 to 0.36 from one move to the next), so there is little personal to learn.
- **It hurts with someone who always cheats:** his past makes his cheating look normal.
- **More games help far more than the past does:** 49%, 67%, 79% caught with 1, 3 and 5 games (different players can be judged each time).
- **Not a verdict on the idea.** Everything was played in two evenings, with 10 to 23 players per line. The question it was meant for, a change over months, needs dated games. The ratings here are also honest ones; a real cheater's rating rises with his cheating, and then his own past should matter more.
- **Rule for the detector:** the comparison with others is always kept; the own past may only add suspicion, never remove it.
