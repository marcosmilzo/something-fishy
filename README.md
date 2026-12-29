# something-fishy 🐟

*Stockfish, but suspicious.* A research project: can you tell from the moves when an online chess player gets help from a computer, **without accusing honest players?**

Built with public data and one laptop. State: 28 December 2026. Work in progress; nothing here is proof against a person.

## The idea
Good players often play the engine's move simply because they are good, and some moves everybody finds. So we do not ask "was it the best move?" but:

> **How much more likely is this move with help than without?**

- **Human models** ([Allie](docs/allie-test.md), with [Maia-3](docs/correction-layer.md) always next to it) say what a person of that rating would play.
- **An engine** (Stockfish) says what a helper would play.
- The answers are added up over the moves of a game, in order, and over the player's games. The result is **one score per player**, never a verdict on one move or one game.

It learns nothing from cheaters: it only knows what people normally play and what the engine recommends. How the pieces fit together: [detector-design.md](docs/detector-design.md).

## Results so far
Measured here; each link holds the method, the sample and the limits. *Line at 1%*: set so that about 1 in 100 honest players would be above it.

**One game** (ChessFraud: volunteers who really used an engine, 32 open players; [human-evidence.md](docs/human-evidence.md)). AUC: 50% is a coin flip, 100% is perfect.

| Score | Any help | Light help (up to 25% of moves) |
|---|---:|---:|
| Credit above expected (best older-style score) | 81% | 58% |
| **Move evidence with Allie, in order** (30 players below 2400) | **90%** | **73%** |

**Several games of one player** ([player-score.md](docs/player-score.md))

| Test | Result |
|---|---|
| Real help, accounts of three helped games | 85% above the 1% line, with Allie |
| Made-up help on a quarter of the moves, 20 games | noticed for 93% (Allie) and 90% (Maia-3) |
| Honest players above the 1% line, 28 players with up to 100 games | 0 |
| Honest players above the 1% line, larger set, below 2400 (206 players, 10 unused games each, line from real players) | Allie 2 = 1.0% (0.1 to 3.5); Maia-3 3 = 1.5% (0.3 to 4.2) |
| The same from 2400 up (73 players) | Allie 1 = 1.4% (0.0 to 7.4); Maia-3 2 = 2.7% (0.3 to 9.5). *Too few players to be sure* |

**Rebuilding Chess.com's Strength Score** (smaller goal, finished): our formula explains 73% (54 to 84) of the differences between the published scores of 11 top players it was not fitted on ([strength-score.md](docs/strength-score.md)).

### What does not work yet
- **Careful cheaters who take one or two moves per game** are mostly missed, at every rating.
- **From 2400 up** the false alarm rate is not known well enough; the human models need a correction there.
- **On Chess.com** our score judges nobody yet: from 3000 up the human models clearly expect too little of honest players, and below that the fit is not shown ([correction-layer.md](docs/correction-layer.md)).
- **Real cheaters may differ from volunteers,** who were told to cheat and used an engine of the same family as ours.
- **In rapid** the score works too for honest and made-up cheating players rated 800 to 2399, but catches less than in blitz (14% and 8% of made-up help, against 21% and 12%). The command does not take rapid games yet ([player-score.md](docs/player-score.md)).

Ideas we tested and dropped, with the reason (thinking time, playing style, jumps in strength and more): [detector-design.md](docs/detector-design.md#what-we-tested-and-left-out).

## Status
- [x] Literature review ([review.md](docs/literature/review.md))
- [x] Strength Score rebuilt as far as published facts allow
- [x] Human models tested, with a correction for strong players in blitz ([correction-layer.md](docs/correction-layer.md))
- [x] Move evidence, and one score per player
- [x] Larger honest set from Lichess: 279 trusted players, 25 games each
- [x] One score per player and a count of the honest players who scored higher, in one command (it replaced a 1% line)
- [ ] Chess.com as the second site: 69 Titled Tuesdays played with Proctor downloaded, human models corrected for these titled players: right up to 3199, not settled above, and the player score works there (false alarms near 1%, help noticed as rarely as on Lichess); for ordinary players the false alarms hold so far from 400 to 2399, with a warning from 1200 up: the models miss our pass mark there by little, and Allie flags somewhat too many honest players
- [x] A cheater with another engine (lc0): noticed on average 3 to 4 points less than one using our own engine, up to 13 less where we notice most
- [x] Rapid games tested, 800 to 2399
- [ ] Final test, once, on 17 locked ChessFraud players
- [ ] A page with four tools; [mock-up](docs/mockup/index.html) with invented numbers

## Our rules
- A false accusation is the costliest error. We report recall at 1% and 0.1% false alarms.
- What counts as success is written down before looking at the result.
- Players, not games, are split into test groups, so nobody is on both sides.
- An account marked or closed by a site is a noisy label, not proof of cheating.
- Every number comes from a saved script, listed in [CODE-LOG.md](docs/CODE-LOG.md).

## Judge a player
```
uv run python scripts/judge_player.py GAMES.pgn --player NAME --site lichess
```
One score and how many honest players scored higher ([how the score works](docs/how-the-score-works.svg)). Never proof that anyone cheated.

## Where to look
| | |
|---|---|
| [docs/post/simple.md](docs/post/simple.md) | The story in simple words (draft); [technical version](docs/post/technical.md) |
| [docs/NEXT.md](docs/NEXT.md) | Current state and next steps |
| [docs/DECISIONS.md](docs/DECISIONS.md) | What was decided, when and why |
| [docs/detector-design.md](docs/detector-design.md) | The detector, with diagrams |
| [GLOSSARY.md](GLOSSARY.md) | What our terms mean |
| [docs/security.md](docs/security.md) | How downloaded code and models are checked before use |
| `src/fishy/` | The package: `ingest`, `label`, `features`, `baselines`, `models`, `eval` |
| `scripts/` | `download/` fetches data and models, `analysis/` answers one question per script |

## Setup (macOS)
```bash
brew install uv stockfish lc0
uv sync --extra ml                          # with torch
bash scripts/download/maia3.sh              # Maia-3
uv run python scripts/download/allie.py     # Allie
uv run pytest
```
Games, model weights and papers are not in this repository. The scripts in `scripts/download/` fetch them again; each says at its top what it takes, and most say how big it is. Check whatever you download before running it, and run other people's code through `scripts/locked_run.sh`.

## Thanks to
[ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud), [Allie](https://github.com/y0mingzhang/allie), [Maia](https://github.com/CSSLab/maia3), the [Lichess open database](https://database.lichess.org/), [Stockfish](https://stockfishchess.org/), and Ken Regan, whose papers started much of this field.
