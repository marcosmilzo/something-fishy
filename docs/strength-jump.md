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
