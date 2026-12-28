# Plan: ordinary Chess.com players (proposed 2026-12-28, waits for the owner's yes)

**Question:** do our models and our score work for normal Chess.com players in blitz, not only for titled players in Titled Tuesday?
Until this is answered, our score judges none of them ([DECISIONS.md](DECISIONS.md)).

## Where the players come from
| Source | What we found | Verdict |
|---|---|---|
| Chess.com's player lists per country | 10,000 names per country at most, only the start of the alphabet. Of 165 random players 20 could be trusted (12%), 12 of them below 800 and none from 2000 up | poor: thousands of requests, no strong players |
| [Kaggle set of 981,618 Chess.com games](https://www.kaggle.com/datasets/leandrocouto/chess-games-from-chess-com) | names, ratings from 100 to 3000, dates, time control, moves with clock times (its description). Listed as public domain, 2023, 578 MB, one file of 2.0 GB unpacked | **first choice** |
| Other sets on Hugging Face and Kaggle | grandmasters, single players, or no moves | not useful |

Measured with `chesscom_ordinary_size.py` (422 requests, nothing saved) and `chesscom_ready_sets.py`.
Not known before the download: games per player, share of blitz, whether the games are rated, whether computers are in it.

## Whom we trust
The same rules as on Lichess ([correction-layer.md](correction-layer.md)): account open today, at least a year old at the time of the game, at least 500 blitz games.
Extra here: a player of 2023 whose account is still open has gone about three years without being closed. That is good evidence, not proof: Proctor does not cover these games.

## Steps
| | Step | Size and time | Stop if |
|---|---|---|---|
| 1 | Download the Kaggle set, security check, count usable players and games | 578 MB, 2.0 GB unpacked (about 55 GB free); packed again afterwards | fewer than 60 usable players in most groups |
| 2 | Ask Chess.com for the profile and statistics of about 1,500 candidates | about 3,000 small requests, 0.7 s each: 35 to 60 minutes | |
| 3 | Only if the set has too few games per player: fetch newer months of the chosen players | about 0.3 MB per player and month passes through, 0.8 kB per game is kept: about 10 MB on disk | |
| 4 | **Do the models fit?** 100 players in each of six rating groups (400-799, 800-1199, 1200-1599, 1600-1999, 2000-2399, 2400 and up), 3 games each. Half of the players to learn a correction if one is needed, half to test | 1,800 games: 2.5 to 4 hours of computing | a group fails: our score does not judge it |
| 5 | **Does the score work?** 12 more games per player, only in groups that pass: 1% line from real players, false alarms, help noticed | at most 7,200 games: 10 to 14 hours, overnight | |

The pass marks go into the scripts before any result: as in the Titled Tuesday check for step 4, as in `honest_line.py` for step 5.
Computing times come from our last run on this Mac (3.8 s per game for the engine, 0.6 s for Allie, 0.1 s for Maia-3).

## Limits
- No known cheating games from Chess.com: help can only be made up there, so false alarms are measured on real players and detection is not.
- Titled players are left out here; they have their own check.
- Below 400 nobody is judged: our models were not made for it.
- The set takes mostly players from the 20 strongest chess countries, by its own description.
- Blitz only.
