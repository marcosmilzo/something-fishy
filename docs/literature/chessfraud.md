# ChessFraud: real games with logged engine help (KDD 2026)

Linich, Lepin, Sakhovskiy, Toleutaeva, Lepa, Neznamov & Budennyy, "ChessFraud: Exploring the Capabilities of Human-Aligned Models for Cheating Detection in Online Chess", KDD 2026, Datasets and Benchmarks.
[DOI 10.1145/3770855.3817587](https://doi.org/10.1145/3770855.3817587) · [data](https://huggingface.co/datasets/artemlepin/chess-fraud) (CC BY 4.0) · [code](https://github.com/artem-lepin-ml/chess-fraud) (GPL-3.0)

**What we read (2026-12-26):** the full paper (`papers/chessfraud-kdd2026.pdf`, 12 pages), the dataset card, and the public code and notebooks (`chessfraud_method.py`, `chessfraud_repo.py`). Per-player results in the notebooks were not opened, because 17 players are locked. The data was downloaded the same day (`scripts/download/chessfraud.py`).

## Why it matters to us
It is the only public set we found where the truth is known move by move. Marked accounts only tell us that Lichess acted against someone, at some point, for some reason.

## The real games
| | |
|---|---|
| Games | 505, seen from both sides: 1,010 player-games |
| Players | 49 volunteers under pseudonyms, paid a fixed amount whatever their result |
| Time control | 5+0 blitz only |
| Help | a plugin showing Stockfish 15 lines; each player had a fixed search depth of 12, 14, 16 or 18 |
| Labelled as assisted | 407 player-games (40.3%), 9,405 moves (24.4%) |
| Also recorded | clock, think time, rating, whether a hint was shown, which of the five lines was followed, whether the opponent accused the player |
| Size | 2.16 MB |

**How a move gets its label:** assistance starts when the player follows a line shown by the plugin, and lasts while he keeps following that line. A hint can be asked for during the opponent's turn, so an assisted move does not always have "hint shown" on its own row.

## The artificial games (ChessFraud-Synth)
12,000 player-games from Lichess blitz, March 2025, ratings up to 2200. For each position they give the move that Stockfish (several depths), lc0, Maia-1, Maia-2 or Allie would have played instead. 69 MB, plus 9.4 GB of model data that we do not need.
Split by player; no player is in both sets.

## How the games were collected (paper, section 3 and appendix C.4)
- Two online arenas of 120 minutes, 5+0, on the authors' own site; 39 and 38 participants, 49 different people, members of two Moscow chess clubs (a university and a bank).
- Paid $36.50 for at least 12 games, whatever the result.
- **Everybody had to cheat in 4 to 8 games per tournament** and chose which ones. No limit on the number of moves.
- Told to avoid suspicion: not the first line many moves in a row, help "moderately", not on opening moves.
- Search depth (12, 14, 16 or 18) drawn at random **per game**. The player chose how many lines to see (up to 5), each up to nine half-moves long.
- After every game both players had to say whether the opponent had cheated. Games under 20 full moves were removed.
- A *game* counts as cheated once a hint was requested; 9% of the hints were not followed.

## Their detectors and results on the real games
Trained only on the artificial games, tested on the real ones. Macro-F1: average of how well both classes are found; a random guess gives 0.50 per move.

| Per game (Table 5) | Honest games left alone | Helped games caught | Macro-F1 |
|---|---:|---:|---:|
| **More than half of the moves are Stockfish's first choice** | 77% | 62% | **0.70** |
| The opponent's accusation | 71% | 52% | 0.62 |
| Neural network on Allie's inner values | 57% | 52% | 0.54 |
| Neural network on Maia-2's inner values | 48% | 58% | 0.52 |
| Irwin (Lichess's old detector) | 58% | 47% | 0.52 |

| Per move (Table 4) | Macro-F1 |
|---|---:|
| The opponent's accusation | 0.61 |
| Allie + nine simple signals (engine agreement, loss, ratings, thinking time) | 0.59 |
| Engine's first choice | 0.58 |
| Allie alone / Maia-2 alone | 0.53 / 0.51 |

- **On real games none of their networks beats plain engine agreement,** and every method in the table flags at least 23% of the honest games. They report no result at a low false positive rate.
- Artificial training transfers badly: the best move detector falls from 0.71 to 0.59.
- Human-like models are harder to catch as helpers: caught less often than Stockfish or lc0 for every rating group (Figure 8).
- Help pays most for weak players: +0.63 points per game up to 1400, +0.05 above 2200.
- Players start getting help about equally often in winning, equal and losing positions. They looked only at the evaluation, not at how critical the position was.
- Thinking time: median 2.6 s for honest moves, 3.4 s for helped ones; "strongly overlap". Not compared with the difficulty of the move.
- The notebook's repeat of the per-game baseline gives slightly lower numbers (74%, 62%, 0.68): it does not leave out the opening.

## Assessment
**Strong points:** real decisions about when to ask for help, logged by the software instead of guessed; open data and licence.

**Cautions**
- **The number of cheated games was ordered** (4 to 8 per tournament), so *how often* a player cheats here says nothing about real life. Our finding that stronger players cheated in fewer games may only reflect that rule and must not be used.
- The volunteers were allowed to cheat and risked nothing. Real cheaters may hide more, or choose other moments.
- 49 players is few. About 600 honest player-games mean that a 1% false positive rate rests on about 6 games; 0.1% cannot be measured.
- 40% assisted player-games is far above real life, so "how many flags are right" in this set says nothing about real play.
- Four players only had a Chess.com rating; the authors added 300 points to estimate a Lichess one.
- The label follows the *line*: an assisted move may also be one the player would have found alone.
- Their positions carry one evaluation and first choices only. Our detectors need the five best moves, so our own Stockfish pass is still needed.
- It is blitz. Our detectors were tested on rapid so far.

## How we use it
1. The open players teach us only when and how help is used; honest play is learned from Lichess. The locked players are the final test.
2. Test the owner's hypothesis: do stronger players ask for help at more critical moments?
3. First thing to beat: plain engine agreement.

## Our split (fixed 2026-12-26)
By **player**, not by game: 32 open players (654 player-games), 17 locked (356), drawn inside groups of similar rating without looking at who cheated (`chessfraud_split.py`, `configs/chessfraud_split.json`).
The locked players stay unopened until the final test. A game between an open and a locked player is cut in two: we use only the open player's own moves.

## First look, open players only
`chessfraud_describe.py`; decisions from half-move 21 on; 95% ranges from drawing players again.

- **Mostly heavy help.** Of 249 assisted player-games, 110 have help on more than 75% of the decisions, and only 48 on 25% or less.
- **Help comes in runs.** After an assisted move the next one is assisted 90% of the time, after an own move 18%. Partly because some games have more help than others, but not only: shuffled inside each game the gap shrinks from 71 to about 35 points (`help_runs.py`).
- **Help starts more often after the balance has moved.** When the winning chance changed by 5 points or less since the previous turn: 15% (12 to 20). When it had risen by more than 5: 25% (18 to 34).
  When it had fallen by more than 15: 28% (17 to 42). The ranges touch, so this is a lead, not a result.
- **No clear link** with how good the position is, how far the game has gone, or the clock.
- **Stronger players cheated in fewer games** (correlation -0.42, -0.71 to -0.03), but not on fewer moves once they did (-0.04, -0.40 to +0.28).
- **Assisted moves are not always the engine's first choice:** 72% followed the first line, 20% the second. Only 62% match Stockfish 17 at depth 15, against 43% of the moves in honest games.
- Assisted moves were not slower or faster (median 3.3 s; honest games 3.0 s).
- Three honest-labelled games contain an assisted move. The paper does not explain them; we leave them out.

This says little yet about critical moments: it uses one evaluation per position. A real test needs our own five-line search and the human models.

