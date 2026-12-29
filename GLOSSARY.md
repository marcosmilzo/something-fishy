# something-fishy

The shared language of our research on detecting engine assistance in online chess games.
Terms marked *(open)* are proposals we have not agreed yet (none at the moment).

## Measuring a position

**Ply**:
One move by one player. A 40-move game has about 80 plies.
_Avoid_: half-move; "move" when counting

**Evaluation (eval)**:
An engine's judgement of who is better in a position and by how much, given in **centipawns** or as a forced mate.
_Avoid_: score

**Centipawn (cp)**:
One hundredth of a pawn, the unit of an **evaluation**. +100 cp means "as good as being one pawn ahead".

**Win probability (WP)**:
The expected result of a position on a 0–100% scale, computed from its **evaluation**. Unlike **centipawns**, equal differences in WP matter equally in every position.
_Avoid_: win chance, expected score

**Best move**:
The move an engine ranks first in a position. It depends on the engine and on how long it searched, so always say whose best move it is.
_Avoid_: correct move, top move

**Gap**:
The difference in **evaluation** between an engine's first and second choices. A large gap means one move stands out.

**Multi-PV**:
The number of top moves an engine is asked to rank and evaluate, instead of only the **best move**.

**Scoreable position**:
A position where the move played can say something about the player. Excludes opening-book moves, forced moves, repetitions and positions already decided.

## Measuring a move

**Centipawn loss (CPL)**:
How much worse the played move is than the **best move**, in **centipawns**. Zero for the best move itself.
_Avoid_: error, inaccuracy

**Average centipawn loss (ACPL)**:
The mean **centipawn loss** of one player over a game.

**Match**:
A played move that equals an engine's **best move**. A match alone is not **evidence**: honest players match often.
_Avoid_: hit, top-1

**Match rate**:
The share of a player's **scoreable positions** that are **matches**, for one named engine.

**Think time**:
The clock time a player spent on a move. It is known only after the move, so it affects **evidence**, never whether a position is **critical**.

**Clock left**:
The time a player has when their turn starts. It is known before the move, so it can affect whether a position is **critical**.
_Avoid_: remaining time, time pressure

**Time control**:
The time each player gets for a game: a starting amount plus seconds added per move. Lichess groups them into bullet, blitz, rapid and classical.

## Players and engines

**Engine**:
A program that searches for the strongest move. We use Stockfish as the main one and lc0 as a second opinion.
_Avoid_: bot, computer

**Human model**:
A model that predicts how likely a player of a given rating is to choose each move. **Allie** is our main one; **Maia-3** always runs next to it as a check. Always say which gave a number. It aims to be typical, not strong.
_Avoid_: human engine

**Honest player**:
A player choosing moves without outside help. The **human model** is our approximation of one.
_Avoid_: clean player, legit player

**Assisted player**:
A player receiving moves or hints from an **engine** during the game.
_Avoid_: engine user

**Selective cheating**:
Assistance used on only a few moves of a game, usually the ones that decide it. The hard and realistic case.
_Avoid_: partial assistance, toggling

**Help run**:
Consecutive moves of one player during which help is probably on. We estimate it from the moves in order, not from one move.
_Avoid_: streak

## What makes a position matter

**Unreliable position**:
A position where a deeper search would probably change our measurement: its **evaluation**, or which move is the **best move**. This is a fact about our engine budget, not about the player.
_Avoid_: measurement-critical

**Stakes**:
How much the result depends on this one move: the difference in **win probability** between the **best move** and the moves an **honest player** of that rating would typically choose.
_Avoid_: importance, stakes-critical

**Critical moment score**:
The **stakes** of a position as a number: the winning chance a typical player of that rating would lose there on average. Version 1, agreed 2026-12-26; it may gain more ingredients once they are tested.
_Avoid_: difficulty

**Evidence**:
How much a played move shifts belief towards assistance: how likely an **assisted player** is to play it, compared with an **honest player** of the same rating, with the same **clock left** and **think time**. It can also point towards honesty.
_Avoid_: suspicion, proof

**Expected evidence**:
How much **evidence** a position can be expected to give, judged before seeing the move or its **think time**. When an **engine** rates several moves about equal, they share the credit, because an **assisted player** could have been given any of them.
_Avoid_: evidence-critical, information

**Critical position**:
A position whose move we weigh most heavily when judging a player. We compare two definitions, so always say which:
- **Critical-E**: high **expected evidence**.
- **Critical-ES**: high **expected evidence** multiplied by **stakes**.
_Avoid_: key moment, critical moment, turning point

**Quick pass / Deep pass**:
The short engine search run on every **scoreable position**, and the longer one run only on selected positions. **Critical** and **unreliable** positions are selected first.
_Avoid_: pass 1, pass 2, lite pass

## Labels

**Marked account**:
An account Lichess has flagged for breaking its terms of service. This includes engine use but also other offences, such as deliberately losing to lower a rating.
_Avoid_: cheater, banned account

**Closed account**:
An account that is no longer active, for an unknown reason. Its label is unknown, not honest.
_Avoid_: disabled account

**Label noise**:
The mismatch between our labels and the truth: a **marked account** did not cheat in every game, and some **assisted players** are never marked.

## The answer about a player

**Score**:
One number per player: how much likelier all their judged moves are with help than without, averaged over the two **human models**. Higher means more like engine help. It is not a probability.
_Avoid_: verdict, chance of cheating

**Judged move**:
A **scoreable position** from half-move 17 on whose result was still open (within 600 **centipawns**). Only these enter the **score**.

**Comparison group**:
The 279 **honest players** on Lichess whose **scores** we compare with. All have long-standing, active accounts.
_Avoid_: normal players

**Count**:
How many players of the **comparison group** have a higher **score** over about as many **judged moves**. "3 of 279" is what we report instead of a limit or a label.
_Avoid_: flagged, line, percentile

**Top 1%, top 10%**:
Short for a **count** of at most 3, or at most 28, of 279. Used to report tests, never as a label for a person.

## Judging a detector

**False positive**:
An **honest player** the detector flags. The most costly mistake, because it is a false accusation.

**False positive rate (FPR)**:
The share of **honest players** who are flagged. We compare detectors at very low rates, 1% and 0.1%.

**Recall**:
The share of **assisted players** the detector catches, always quoted at a stated **false positive rate**.
_Avoid_: accuracy, detection rate

**Base rate**:
The share of players who are actually assisted. When it is low, even a good detector's flags can be mostly **false positives**.
_Avoid_: prior

**Baseline**:
How **honest players** of the same rating and time control score on the same measurement. A number means nothing without one.

**z-score**:
How far a player's result is from their **baseline**, in units of normal variation.

## Examples

**Centipawns versus win probability.** Both rows lose 100 cp, but only the first one hurts:

| Before | After | Win probability | Lost |
|---|---|---|---|
| 0 cp | −100 cp | 50% → 41% | 9 points |
| +800 cp | +700 cp | 95% → 93% | 2 points |

**Evidence.** The probabilities here are invented for illustration:

| Played move | Assisted plays it | Honest plays it | Evidence |
|---|---|---|---|
| Obvious recapture | 95% | 90% | about 1×: says nothing |
| Quiet move few people find | 80% | 3% | about 27× more likely if assisted |

**Stakes and expected evidence are independent:**

| | Low expected evidence | High expected evidence |
|---|---|---|
| **High stakes** | Recapturing a queen: decisive, but everyone does it | A hidden winning move in an equal game |
| **Low stakes** | Any normal move when far ahead | An odd engine preference between two moves that both keep the game equal |

The bottom-right cell is where the two definitions differ: **critical-E** counts those positions, **critical-ES** mostly ignores them.
