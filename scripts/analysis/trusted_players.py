"""Which players in our Lichess samples can we trust as honest, and is that enough for the correction layer?

    uv run python scripts/download/lichess_accounts.py          # first
    uv run python scripts/analysis/trusted_players.py | tee data/analysis/trusted_players.txt

Trusted (long-standing): at the time of the game (1 November 2025) the account was at least a year old; today, over a year later, it is
open and not marked; at least 500 games of standard chess
on Lichess (counted today, puzzles and variants left out). Trusted (titled): a chess title shown by Lichess, not BOT, open and not marked.
Neither rule looks at how well anyone played, so the detector's own signals do not enter. Unmarked is not proof of honesty.
Writes data/tables/trusted_players.parquet. Engine time: 69,766 rapid positions of 2,273 player-games took about 4 hours on 8 cores.
"""

from datetime import UTC, datetime

import polars as pl

GAME_DAY = datetime(2025, 11, 1, tzinfo=UTC).timestamp() * 1000
YEAR, GAMES = 365.25 * 86400e3, 500
BANDS = [1200, 1600, 2000, 2400]
LABELS = ["800-1199", "1200-1599", "1600-1999", "2000-2399", "2400+"]

acc = pl.read_parquet("data/external/lichess/accounts.parquet")
title = pl.col("title").is_not_null() & (pl.col("title") != "BOT")
fine = pl.col("created").is_not_null() & ~pl.col("marked") & ~pl.col("closed") & (pl.col("title").fill_null("") != "BOT")
acc = acc.with_columns(titled=fine & title, long=fine & (pl.col("created") <= GAME_DAY - YEAR) & (pl.col("rated_games") >= GAMES))
rapid = pl.read_parquet("data/analysis/detectors/online.parquet").group_by("player").agg(pl.col("elo").first(), pl.col("game").first()).with_columns(set=pl.lit("rapid"))
blitz = pl.read_parquet("data/external/lichess/blitz_candidates.parquet").select("player", "elo", "game").with_columns(set=pl.lit("blitz"))
d = pl.concat([rapid, blitz]).with_columns(id=pl.col("player").str.to_lowercase()).join(acc, on="id", how="left", maintain_order="left").with_columns(
    band=pl.Series([LABELS[sum(e >= b for b in BANDS)] for e in pl.concat([rapid, blitz])["elo"]]))
d = d.with_columns(trusted=pl.col("titled") | pl.col("long"))
for name in ("rapid", "blitz"):
    s = d.filter(pl.col("set") == name)
    print(f"\n{name}: {len(s)} players\n| Rating | Players | Marked | Closed or not found | Too new or too few games | Trusted | of whom titled |\n|---|---:|---:|---:|---:|---:|---:|")
    for b in LABELS:
        x = s.filter(pl.col("band") == b)
        gone = x.filter(pl.col("closed") | pl.col("created").is_null()).height
        marked = x.filter(pl.col("marked") & ~pl.col("closed")).height
        t = x.filter("trusted").height
        print(f"| {b} | {len(x)} | {marked} | {gone} | {len(x) - gone - marked - t} | {t} | {x.filter('titled').height} |")
    print(f"Trusted in total: {s.filter('trusted').height} of {len(s)}; marked {s['marked'].mean():.1%}")
n = d.filter((pl.col("set") == "blitz") & pl.col("trusted")).height
print(f"\nEngine search for the trusted blitz players: about {n} x 31 = {n * 31} positions, {n * 31 / 69766 * 4:.1f} hours on 8 cores (estimate from the rapid search)")
print("Players in both sets:", len(set(rapid["player"]) & set(blitz["player"])))
d.write_parquet("data/tables/trusted_players.parquet")
