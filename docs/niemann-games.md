# Niemann's games: what we have and what to find by hand

Written by `scripts/analysis/niemann_games_coverage.py --write`; do not edit by hand. The Chess.com report scores 75 over-the-board events.
We have **74 events, 616 games** (71 events complete). Games are in `data/raw/`, on this Mac only. Sources:

- **[Lumbra's Gigabase](https://lumbrasgigabase.com/en/download-area-en/)** by Michael Jansen (free, CC BY-NC 4.0), files "OTB 2015-2019" and "OTB 2020-2024". Downloaded by hand into `data/raw/`; `gigabase_player.py` takes his games out without unpacking them.
- **Lichess's broadcast archive** (`scripts/download/niemann_games.py`), preferred when both have a game, because it has the clock times.
- **Argedrez** and **ChessTempo**: a few games, by hand. Both sites forbid our scripts.

To add games, save any `.pgn` or `.rtf` file in `data/raw/manual/` and run the script again. Games are matched by date; a file whose games have no date must start with one, like `2016.08.07_windsor.pgn`.

## Missing completely: 1

| Starts | Event | Games | His points | His rating | Average opponent | Strength Score | Above or below his usual | Priority |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 2016.08.07 | Windsor NAYCC U18 | 9 | 7 | 2298 | 2241 | 86.9 | +12.7 | **first** |

**Windsor** (North American Youth Chess Championship, 7-11 August 2016): searched on the organiser's site, a Canadian federation forum thread and all 2016 games in Gigabase, without success (`windsor_links.py`, `gigabase_windsor.py`). The organiser published games only for its other youth event that summer.

## Almost complete (low priority)

| Date | Event | Missing |
|---|---|---|
| 2016.03.23 | COCSA IM 2016 | 2 of 9 |
| 2018.03.28 | 12th Philadelphia Open | 1 of 9 |
| 2022.03.02 | St Louis Spring A | 1 of 9 |

A few events differ slightly from the report (for example 67% instead of 61% at the 4th Sharjah Masters), probably a wrong result in one source.
