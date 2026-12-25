# Niemann's games: what we have and what to find by hand

Written by `scripts/analysis/niemann_games_coverage.py --write`; do not edit by hand. The Chess.com report scores 75 over-the-board events.
We have **28 events, 218 games** (21 events complete), from Lichess's broadcast archive (`scripts/download/niemann_games.py`). Games are in `data/raw/`, on this Mac only.

## What to download
**47 events are missing completely** (386 games). No need to go event by event:

1. **Chess.com:** log in, open [his page](https://www.chess.com/games/hans-niemann), choose Advanced search and look for his games by year, **2015 to 2021**.
2. **[Argedrez](https://argedrez.com.ar):** has tournaments by round and seems to have a PGN download for a whole tournament. By hand only: the site does not allow our scripts.
3. **FIDE, for what is missing there:** [his page](https://ratings.fide.com/view_games.phtml?id=2093596) seems to offer a free PGN download event by event.
4. Save the files in the folder `data/raw/manual/`, with any names. Several files, extra games and repeated games are fine: the script picks the right ones by date.
5. If a game has no date inside, start the file name with the event's date from the table, like `2016.07.05_round1.rtf`.
6. Run the script again (command in its first lines).

chessgames.com needs a paid subscription and ChessBase a licence, so we do not use them.

If you only want a few, take the ten marked **first**: the scores furthest above or below his usual level, which teach us the most about the Strength Score.

| Date | Event | Games | Strength Score | Above or below his usual | Priority |
|---|---|---:|---:|---:|---|
| 2015.03.10 | Reykjavik Open 2015 | 10 | 80.77 | +6.6 |  |
| 2015.05.21 | 24th Chicago Open 2015 | 5 | 70.91 | -5.5 |  |
| 2015.06.19 | National Open 2015 | 6 | 76.34 | +0.6 |  |
| 2015.06.25 | 3rd DC International 2015 | 6 | 77.06 | +1.4 |  |
| 2015.10.25 | World Youth Boys U12 2015 | 7 | 72.06 | -4.4 |  |
| 2015.12.11 | 99th Edward Lasker Mem | 8 | 75.91 | +0.1 |  |
| 2015.12.26 | 25th North American Open | 6 | 73.89 | -2.1 |  |
| 2016.03.23 | COCSA IM 2016 | 9 | 74.11 | -2.0 |  |
| 2016.06.08 | St Louis Inv IM 2016 | 9 | 69.97 | -7.0 |  |
| 2016.08.07 | Windsor NAYCC U18 | 9 | 86.9 | +12.7 | **first** |
| 2016.10.17 | SPICE Cup Open 2016 | 9 | 76.31 | +0.6 |  |
| 2016.11.18 | UT Dallas Fall Open 2016 | 6 | 67.28 | -9.3 | **first** |
| 2017.05.25 | 26th Chicago Open 2017 | 7 | 73.01 | -3.1 |  |
| 2017.06.24 | 11th Philadelphia Int | 9 | 74.94 | -1.0 |  |
| 2017.06.30 | 45th Annual World Open | 8 | 69.43 | -7.4 | **first** |
| 2017.08.02 | 10th Calgary Int 2017 | 9 | 71.45 | -5.0 |  |
| 2017.08.17 | ch-USA Cadet 2017 | 9 | 79.19 | +4.0 |  |
| 2017.12.26 | 27th North American Open | 8 | 82.76 | +8.6 | **first** |
| 2018.03.28 | 12th Philadelphia Open | 9 | 79.81 | -2.7 |  |
| 2018.06.28 | 12th Philadelphia Int | 7 | 89.65 | +8.9 | **first** |
| 2018.07.04 | 46th Annual World Open | 9 | 73.19 | -10.2 | **first** |
| 2018.08.17 | US Chess Masters 2018 | 6 | 90.86 | +9.5 | **first** |
| 2018.08.30 | CCCSA Labor Day IM 2018 | 8 | 75.85 | -7.2 | **first** |
| 2018.11.16 | St Louis Inv GM 2018 | 9 | 81.23 | -1.1 |  |
| 2018.11.25 | World Youth U16 Olympiad | 9 | 86.5 | +5.2 |  |
| 2019.04.17 | 13th Foxwoods Open | 8 | 86.04 | +5.2 |  |
| 2019.06.19 | ch-USA Cadet 2019 | 7 | 81.61 | +0.2 |  |
| 2019.06.27 | 13th Philadelphia Int | 8 | 75.13 | -7.2 |  |
| 2019.07.03 | 47th Annual World Open | 7 | 75.05 | -7.1 |  |
| 2019.07.11 | ch-USA Junior 2019 | 9 | 80.75 | -0.8 |  |
| 2019.08.21 | US Chess Masters 2019 | 7 | 88.84 | +8.2 | **first** |
| 2019.10.02 | World Youth Open U16 2019 | 10 | 78.92 | -2.9 |  |
| 2019.11.14 | 103rd ch-Marshall CC 2019 | 9 | 83.46 | +2.3 |  |
| 2019.12.26 | 29th North American Open | 9 | 83.95 | +2.9 |  |
| 2020.02.27 | Marshall GM Norm 2020 | 9 | 81.96 | -4.4 |  |
| 2020.09.30 | COCSA Fall GM 2020 | 8 | 92.09 | +7.6 | **first** |
| 2020.10.20 | SPICE Cup Open 2020 | 9 | 85.86 | +0.3 |  |
| 2021.01.29 | Paracin Winter GM 2021 | 9 | 87.76 | -0.2 |  |
| 2021.02.05 | Paracin Orbis 1 GM 2021 | 9 | 81.88 | -6.3 |  |
| 2021.02.14 | Third Sat Mix 157 2021 | 9 | 88.95 | +1.1 |  |
| 2021.02.19 | RADNICKICHESS T2R-GM 202 | 9 | 91.8 | +4.0 |  |
| 2021.03.17 | First GM Mix Bassano 2021 | 9 | 84.97 | -3.0 |  |
| 2021.03.24 | 2nd GM Mix Bassano 2021 | 9 | 87.15 | -0.8 |  |
| 2021.04.07 | Third Sat Mix 200 2021 | 9 | 84.08 | -4.0 |  |
| 2021.04.16 | Vladimir Bato Kontic Mem | 9 | 85.37 | -2.7 |  |
| 2021.04.23 | Niksic Mem 2021 | 9 | 87.01 | -0.9 |  |
| 2021.06.26 | 14th Philadelphia Int | 8 | 90.18 | +2.4 |  |

## Almost complete (low priority)

| Date | Event | Missing |
|---|---|---|
| 2021.04.01 | 1st Easter Bassano Open A | 6 of 8 |
| 2021.07.01 | 49th Annual World Open | 1 of 9 |
| 2021.09.07 | TCh-SRB Premier 2021 | 4 of 11 |
| 2021.11.12 | President of UZB Prizes | 8 of 10 |
| 2021.12.13 | 8th Sunway Sitges 2021 | 1 of 9 |
| 2022.03.02 | St Louis Spring A | 1 of 9 |
| 2022.08.16 | TCh-TUR Super League 2022 | 1 of 5 |

A few events differ slightly from the report (for example 67% instead of 61% at the 4th Sharjah Masters), probably a wrong result in one source.
