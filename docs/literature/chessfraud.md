# ChessFraud: real games with logged engine help (KDD 2026)

Linich, Lepin, Sakhovskiy, Toleutaeva, Lepa, Neznamov & Budennyy, "ChessFraud: Exploring the Capabilities of Human-Aligned Models for Cheating Detection in Online Chess", KDD 2026, Datasets and Benchmarks.
[DOI 10.1145/3770855.3817587](https://doi.org/10.1145/3770855.3817587) · [data](https://huggingface.co/datasets/artemlepin/chess-fraud) (CC BY 4.0) · [code](https://github.com/artem-lepin-ml/chess-fraud) (GPL-3.0)

**What we read (2026-12-26):** the abstract, the dataset card and the repository's front page (`chessfraud_size.py`, `chessfraud_repo.py`). **Not the full paper, and not the data.** Its results tables are still missing here.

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

## What they found (abstract only)
- Simple engine agreement "remain[s] a strong baseline".
- Detectors trained on the inner representations of human-like models add a complementary signal.

## Assessment
**Strong points:** real decisions about when to ask for help, logged by the software instead of guessed; open data and licence.

**Cautions**
- The volunteers were allowed to cheat and risked nothing. Real cheaters may hide more, or choose other moments.
- 49 players is few. About 600 honest player-games mean that a 1% false positive rate rests on about 6 games; 0.1% cannot be measured.
- 40% assisted player-games is far above real life, so "how many flags are right" in this set says nothing about real play.
- Four players only had a Chess.com rating; the authors added 300 points to estimate a Lichess one.
- The label follows the *line*: an assisted move may also be one the player would have found alone.
- Their positions carry one evaluation and first choices only. Our detectors need the five best moves, so our own Stockfish pass is still needed.
- It is blitz. Our detectors were tested on rapid so far.

## How we use it
1. Outside test for our detectors, never training data for the final model. Part of the players stays locked until the end.
2. Test the owner's hypothesis: do stronger players ask for help at more critical moments?
3. First thing to beat: plain engine agreement.

## To complete with the full paper
Results and false positive rates per method; how players were told to cheat; which games were left out and why; how good the opponents' accusations were.
