"""How much would we have to download for enough honest blitz players rated 2400 and up? Only counts what is on disk, downloads nothing.

    uv run python scripts/analysis/strong_players_estimate.py

Goal: 400 trusted players, like the other rating groups (200 for fitting, 200 for testing). Our sample is the first 10,000 blitz games of November 2025
that passed the filter of sample_lichess.py; the count of its strong trusted players says how many games must be read to find the rest.
"""

import shutil
from pathlib import Path

import polars as pl

GOAL, SAMPLE = 400, Path("data/raw/sample_2025-11_10000_blitz.pgn")
text = SAMPLE.read_text()
games = text.count("\n[Event ") + text.startswith("[Event ")
t = pl.read_parquet("data/tables/trusted_players.parquet").filter(pl.col("set") == "blitz", pl.col("elo") >= 2400)
have = t.filter("trusted")["player"].n_unique()
print(f"{games} games on disk, {SAMPLE.stat().st_size / 1e6:.0f} MB as text: {t['player'].n_unique()} players from 2400 up, {have} of them trusted")
print(f"trusted by rating: 2400-2499 {t.filter('trusted', pl.col('elo') < 2500).height}, 2500-2599 {t.filter('trusted', pl.col('elo').is_between(2500, 2599)).height}, 2600+ {t.filter('trusted', pl.col('elo') >= 2600).height}")
need = games * GOAL / have
size = SAMPLE.stat().st_size / games
print(f"for {GOAL} players: about {need:,.0f} blitz games to read through, {need * size / 1e6:.0f} MB as text; more, as strong players return and repeat")
print(f"keeping only one game of each: {GOAL * size / 1e6:.1f} MB on disk; free now: {shutil.disk_usage('.').free / 1e9:.0f} GB")
