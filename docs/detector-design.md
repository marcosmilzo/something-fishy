# The detector: how the pieces fit together (agreed 2026-12-26)

**State 2026-12-29: built and frozen** as one command ([player-score.md](player-score.md)); reviewed in [peer-review.md](peer-review.md); the final test was passed on 2026-12-30. What follows is the plan it was built from.

The main plan for objective 1. It says what each tool is for, what is missing and in which order we build it. Terms: `GLOSSARY.md`.

**Main question, for every move: how much more likely is this move with help than without?**
The answers are added up over the game and over the player's games. We judge the **player**, never a single move or game.

## Rules
1. **A high critical moment score is never evidence by itself.** Everyone meets hard moments; it only says where help would be useful.
2. **Save every variable for every move,** also for the moves that do not count as evidence. Patterns may only show over many games.
3. **A pattern found by looking is a lead, not a result.** With many variables some will match by luck, so each is confirmed on players it was not found on. How: [patterns.md](patterns.md).
4. **Start simple, add one piece at a time.** The start is plain engine agreement. A piece stays only if it raises recall at the same false positive rate, on unseen players.
5. **Do not count one clue three times.** Regan, move evidence and Strength Score all rest on engine analysis, so their results are not added as if they were independent.
6. **Always show the moments behind an answer.**

## Inside one game
```mermaid
flowchart TD
    G["One game: moves, ratings, clock"] --> M
    subgraph M["For every move, in order"]
        H["Human models: honest choice?"] --> E["Move evidence"]
        S["Engines: helped choice?"] --> E
        K["Critical score: help wanted here?"] --> E
        C["Clock: does the time fit?"] --> E
        O["Opponent's reply changes the position"] --> H
    end
    M --> R["Help on or off? The game as a series"]
    M --> F["Check: fails enough?"]
    M --> P["Check: does the plan continue?"]
    M --> T["Check: overall strength"]
    R --> X["Game record: every variable saved"]
    F --> X
    P --> X
    T --> X
```

### The game is a time series
Each move depends on the ones before it, and the opponent has a say in between. So we read the game in order and estimate at each move whether help is probably **on** or **off**.

Why (`scripts/analysis/help_runs.py`, ChessFraud, open players):

| Games with some help, not on every decision | After a helped move | After an own move |
|---|---:|---:|
| Real order (218 games): next decision helped | 88% | 18% |
| Same games, order shuffled | 73% | 38% |

Part of the difference comes from some games having more help than others, but not all: no shuffle out of 2,000 came near the real gap.
Limit: volunteers who were allowed to cheat. Real cheaters may switch more often, so the switching rates must not be fixed from this set alone.

### The opponent's reply
- **For move evidence** it is already included: the reply creates a new position, and everything is measured again from there.
- **For "does the plan continue?"** it matters a lot. After an unexpected or weak reply, changing plan is normal. So we only compare what follows a deep move when the opponent answered roughly as expected, and always with honest players in the same situation.
- **For help on/off** we see at most a small effect. Help continued after 89% (87 to 90) of ordinary replies, 84% (79 to 88) of small mistakes and 81% (72 to 91) of big ones; it started equally often (18%, 18%, 14%). A lead, not a result.

### The separate checks
- **Fails enough?** Does the player go wrong at hard moments as often as people of this level do? The human model gives the expected number.
- **Does the plan continue?** Does the level drop right after a deep move, more than for honest players? Finds people who were handed one move; misses people who keep the engine on.
- **Overall strength** (credit above expected, Regan). Finds help that does not look like our engine, such as a strong friend.

## Between games of the same player
```mermaid
flowchart TD
    A["Game records, in date order"] --> B["Normal level at this rating and time control"]
    A --> D["The player's own past"]
    A --> E["Repeated patterns"]
    B --> S["Player's series: when did something change?"]
    D --> S
    E --> S
    S --> V["Continuous score for the player, with the moments behind it"]
```
- **Others at this level:** is the player unusual for the rating and time control? Also works for someone who cheated from the first game.
- **Own past:** did something change, and when? Fails for someone who always cheated; a serious improver also changes, but usually gradually. To test, not to assume.
- **Repeated patterns:** help mostly when losing, at critical moments, in certain time controls, against stronger opponents, for a whole game and then not at all. Rule 3 applies.
- **The games are a series too:** help may start in one period. Evidence is added up by period as well as overall. Looking at many periods creates more false alarms, so the threshold must include that.
- **Account age** only decides whom to check first.
- ChessFraud cannot test this part: it does not say in which order the games were played, and it has few games per player.

## What we tested and left out
Asked for by the owner on 2026-12-27: the ideas that did not make it stay visible, with the reason. "Not confirmed" does not mean "not there": small effects can be missed ([patterns.md](patterns.md)).

```mermaid
flowchart LR
    subgraph IN["In the detector"]
        E["Move evidence: Allie, Maia-3 next to it"] --> O["Order of the moves (critical decision, may change)"]
        O --> P["Several games: one score per player"]
        S["Stakes: where help is wanted"]
    end
    subgraph WAIT["Waiting or parked"]
        C2["Second score: only the critical moves"]
        L["Shown level as a safeguard"]
        PL["Does the plan continue?"]
        FE["Fails enough?"]
    end
    subgraph OUT["Tested and left out"]
        T["Thinking time"]
        ST["Playing style"]
        SH["The ground has shifted"]
        SU["Choosing how to suffer"]
        CO["Contrast alone"]
        CR["Credit above expected as main score"]
        LR["Shown level instead of the rating"]
        OP["Jump in playing strength"]
    end
    T -.->|adds nothing over the moves| P
    ST -.->|too faint| P
    OP -.->|luck is as large| P
    CR -.->|move evidence is better| E
    LR -.->|misses careful cheaters| E
    SH -.->|not confirmed| S
    SU -.->|not confirmed| S
    CO -.->|flags strong honest players| C2
    classDef out stroke-dasharray: 5 5
    class T,ST,SH,SU,CO,CR,LR,OP out
```

| Idea | What we expected | What came out | Decision |
|---|---|---|---|
| **Thinking time** | help makes time more even and less tied to difficulty | true (confirmed pattern), but adds nothing to the moves over 1 or 3 games, and 2 of 28 honest players would be flagged | out of the score, still saved ([player-score.md](player-score.md), [thinking-time.md](thinking-time.md)) |
| **Playing style** | a player has a lasting style; a sudden change is suspicious | strong players have a faint one: 3 of 24 masters and 1 of 15 online players recognised, 5 needed | out ([playing-style.md](playing-style.md)) |
| **The ground has shifted** (composite, part 2) | help starts right after a shock | not confirmed, adds nothing to stakes | weight zero ([critical-moments.md](critical-moments.md)) |
| **Choosing how to suffer** (composite, part 3) | when worse, help starts where the choice matters most | not confirmed: +0.3 points (Allie), +1.1 (Maia-3), both ranges include zero | weight zero ([critical-moments.md](critical-moments.md)) |
| **Contrast alone** | a selective cheater is better only when it counts, a strong player everywhere | flags 13 to 15% of strong honest players on a low account, limit 10% | not usable alone ([critical-moments.md](critical-moments.md)) |
| **Shown level instead of the account's rating** | protects strong players and still sees cheaters | protects them (1% and 6%), but notices only 25% of careful cheaters with Maia-3, 50% needed | left out, also as a safeguard (owner, 2026-12-29; [critical-moments.md](critical-moments.md)) |
| **Credit above expected as main score** | counts near-equal moves fairly | AUC 81% per game against 90% for move evidence | replaced ([human-evidence.md](human-evidence.md)) |
| **Jump in playing strength** | the level jumps when help starts | it does for all 14 players, but luck alone makes jumps almost as large | not used ([strength-jump.md](strength-jump.md)) |
| **Strong players cheat at more critical moments** | they sense where it counts | no sign in ChessFraud, whose volunteers say little about masters | open, not built in ([critical-moments.md](critical-moments.md)) |
| **A 1% line** | a fixed limit says who is unusual | worked, but the limit is a chosen rate and its end an assumed curve | replaced by a count of honest players who scored higher (owner, 2026-12-29) |
| **Both models must agree** | fewer false alarms | keeps only about half of what Allie alone notices | replaced by the mean of the two |
| **Does the plan continue?** | the level drops after one deep, borrowed move | not tested: only 53 usable cases | parked, not dropped ([DECISIONS.md](DECISIONS.md)) |

## What we save
One row per move, one per game, one per player. Each row names the engine, model and code version.

| Row | Variables |
|---|---|
| **Move** | position, move played, opponent's reply, ply, ratings; clock left, think time; five best moves and values; win probability before and after; chance of every move from Allie (main) and Maia-3; critical score, each part apart; move evidence; chance that help is on; used as evidence or not, and why |
| **Game** | date, time control, opponent, colour, result; evidence total and strongest run; share of moves with help probably on; expected and real mistakes at hard moments; level after deep moves; credit above expected; number of useful moves |
| **Player** | games and dates; comparison with others and with own past; periods; patterns; the continuous score, and the moments behind it |

## Missing pieces, in order of work
| # | Piece | State | Done when |
|---|---|---|---|
| 1 | Table of moves, games and players | **built** (`build_tables.py`) for ChessFraud's open players and the honest Lichess players; the finished command saves its own steps per player | one command fills it for ChessFraud's open players |
| 2 | Starting line: engine agreement, Regan, move evidence, credit above expected on ChessFraud | **done** (`detectors_real.py`): credit above expected is the score to beat, AUC 81% per game, 49% caught at 5% false positives ([detectors-test.md](detectors-test.md)) | recall at 1% false positives on the open players |
| 3 | Correction layer for the human models | **blitz built and tested** ([correction-layer.md](correction-layer.md)): Allie needs none up to 2399, Maia-3's works with one miss; from 2400 up both need it and are then right; rapid: both fit from 800 to 2399, the command takes it after the final test | expected and real find rates agree in every rating band |
| 4 | Move evidence with human models and several good engine moves | **built, our best score** ([human-evidence.md](human-evidence.md)): AUC 90% per game, 73% with light help, nothing learned from cheaters | better than line 2, or dropped: **better** |
| 5 | Critical score: shift, then tricks for a human opponent | version 1 built; **help starts more often where it is high**, small effect ([critical-moments.md](critical-moments.md)) | help starts more often where it is high, on unseen players |
| 6 | Clock and think time | **tested per game** ([thinking-time.md](thinking-time.md)): two confirmed patterns, no gain over line 2; tested again over several games in the player score: **no gain, out** ([player-score.md](player-score.md)) | adds recall beyond line 4 |
| 7 | Help on or off, as a series | **first version is our best score** ([help-on-off.md](help-on-off.md)): AUC 86% per game, 66% with light help; the order alone adds little in one game; over many games it helps when help comes in runs and costs a little when it does not. Kept, confirmed 2026-12-29 ([player-score.md](player-score.md)) | adds recall beyond a plain sum |
| 8 | Check: fails enough? | **first version works** (`fails_enough.py`): AUC 77% alone; its gain on top of credit above expected is not certain yet | honest players pass at the expected rate |
| 9 | Check: does the plan continue? | **parked** (owner, 2026-12-26): ChessFraud has 53 usable cases, enough only for very large effects (`plan_continues_cases.py`) | same |
| 10 | Between games: own past, periods, patterns ([between-games-plan.md](between-games-plan.md)) | games can be added up; own past tested on ChessFraud: no gain inside two evenings ([strength-jump.md](strength-jump.md)); the score itself looks for a game from which help goes on | honest pilot done: no clear monthly change, light help stays invisible; larger honest set done, 279 players |
| 11 | Second engine (lc0) | **tested** as the helper's engine ([player-score.md](player-score.md)): robust by the fixed reading; the detector itself stays on Stockfish | detection holds when the cheater uses another engine |

Final test: once, on ChessFraud's 17 locked players. With so few honest player-games a 1% false positive rate is only a rough number there, so false positives are measured on Lichess players.
