<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/logo-dark.svg">
    <img src="docs/logo/logo-light.svg" alt="something-fishy" width="560">
  </picture>
</h1>

*Stockfish, but suspicious.* A research project: can you tell from the moves when an online chess player gets help from a computer, **without accusing honest players?**

Built with public data and one laptop. State: 29 December 2026. Work in progress; nothing here is proof against a person.

## The documentary
If you want to skip the code, and just watch a video...

[![[IMAGE ALT TEXT HERE](https://www.youtube.com/watch?v=g3m4F9k8TLc&t=2s)]([https://img.youtube.com/vi/YOUTUBE_VIDEO_ID_HERE/0.jpg](https://github.com/marcosmilzo/something-fishy/edit/main/README.md#:~:text=2_would_you.png))]([https://www.youtube.com/watch?v=YOUTUBE_VIDEO_ID_HERE](https://www.youtube.com/watch?v=g3m4F9k8TLc&t=2s))



## The idea
Good players often play the engine's move simply because they are good, and some moves everybody finds. So we do not ask "was it the best move?" but:

> **How much more likely is this move with help than without?**

- **Human models** ([Allie](docs/allie-test.md), with [Maia-3](docs/correction-layer.md) always next to it) say what a person of that rating would play.
- **An engine** (Stockfish) says what a helper would play.
- The answers are added up over the moves of a game, in order, and over the player's games. The result is **one score per player and a count: how many of 279 honest players scored higher**. Never a verdict.

It learns nothing from cheaters: it only knows what people normally play and what the engine recommends. How the pieces fit together: [detector-design.md](docs/detector-design.md).

## Results so far
Measured here; each link holds the method, the sample and the limits. The one clean confirmation, on 17 players nobody has looked at, is still to come.

**One game** (ChessFraud: volunteers who really used an engine, 32 open players; [human-evidence.md](docs/human-evidence.md)). AUC: 50% is a coin flip, 100% is perfect.

| Score | Any help | Light help (up to 25% of moves) |
|---|---:|---:|
| Credit above expected (best older-style score) | 81% | 58% |
| **Move evidence with Allie, in order** (30 players below 2400) | **90%** | **73%** |

**One player, the finished score** ([peer-review.md](docs/peer-review.md)). Share of players in the top 1%: at most 3 of the 279 honest players score higher.

| Made-up help in half of a player's games | 10 games | 25 games |
|---|---:|---:|
| Two moves per game at critical moments, no care | 37% | 75% |
| One move per game at critical moments, no care | 11% | 23% |
| Two moves per game at critical moments, careful | 6% | 9% |
| One move per game at critical moments, careful | 3% | 4% |
| **Average of ten kinds of help** | **11%** | **21%** |
| The same, if the help stopped halfway | 7% | 9% |

Real help is easier, because the volunteers used much more of it (about 23 moves per helped game): all 11 sets of 10 or more helped games from the open players land in the top 1%, and 0 of 17 honest sets.

**Rebuilding Chess.com's Strength Score** (smaller goal, finished): our formula explains 73% (54 to 84) of the differences between the published scores of 11 top players it was not fitted on ([strength-score.md](docs/strength-score.md)).

### What does not work yet
- **Careful cheaters who take one or two moves per game** are mostly missed, at every rating. So is help that stopped a while ago.
- **New or fast-improving players** can score high without cheating: the honest players we compare with all have long-standing accounts.
- **Long-time cheaters** whose rating has already risen are probably harder to see than our tests say. Not measured.
- **From 2400 up** the human models need a correction, and we have fewer honest players to check it with.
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
- [x] A second site: tried on Chess.com games as a side check, then **left out of everything we publish**, because its terms may not allow our way of collecting them ([audit](docs/audit-before-publishing.md)). No main result depends on it
- [x] A cheater with another engine (lc0): noticed on average 3 to 4 points less than one using our own engine, up to 13 less where we notice most
- [x] Rapid games tested, 800 to 2399
- [x] Peer review of the whole method, and its fixes ([peer-review.md](docs/peer-review.md))
- [x] Final test, once, on 17 locked ChessFraud players: **passed.** One helped and one honest game are told apart 87% of the time (88% on the players we knew); 1 of 8 honest sets ended at the very top, the most we had allowed ([player-score.md](docs/player-score.md))
- [ ] A page with four tools; [mock-up](docs/mockup/index.html) with invented numbers

## Our rules
- A false accusation is the costliest error. We always say how honest players do on the same measure.
- What counts as success is written down before looking at the result.
- Players, not games, are split into test groups, so nobody is on both sides.
- An account marked or closed by a site is a noisy label, not proof of cheating.
- Every number comes from a saved script, listed in [CODE-LOG.md](docs/CODE-LOG.md).

## Judge a player
```
uv run python scripts/judge_player.py GAMES.pgn --player NAME --site lichess
```
One score and how many of 279 honest Lichess players scored higher over about as many moves ([how the score works](docs/how-the-score-works.svg)). At least 10 blitz games are needed; where it cannot judge, it says so. Never proof that anyone cheated.

## Where to look
| | |
|---|---|
| [docs/post/simple.md](docs/post/simple.md) | The story in simple words (draft); [technical version](docs/post/technical.md) |
| [docs/NEXT.md](docs/NEXT.md) | Current state and next steps |
| [docs/ideas.md](docs/ideas.md) | Ideas for further work |
| [docs/DECISIONS.md](docs/DECISIONS.md) | What was decided, when and why |
| [docs/detector-design.md](docs/detector-design.md) | The detector, with diagrams |
| [docs/peer-review.md](docs/peer-review.md) | What holds, what does not, what the final test can show |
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
