"""Whom we trust as honest (docs/correction-layer.md, "Whom we trust"). Never looks at how well anyone played."""

from __future__ import annotations

from datetime import UTC, datetime

import polars as pl

YEAR, GAMES = 365.25 * 86400e3, 500


def trust(accounts: pl.DataFrame, game_day: datetime = datetime(2025, 11, 1, tzinfo=UTC)) -> pl.DataFrame:
    """Adds ``titled``, ``long`` (long-standing) and ``trusted``. ``accounts``: as saved by scripts/download/lichess_accounts.py."""
    title = pl.col("title").is_not_null() & (pl.col("title") != "BOT")
    fine = pl.col("created").is_not_null() & ~pl.col("marked") & ~pl.col("closed") & (pl.col("title").fill_null("") != "BOT")
    old = pl.col("created") <= game_day.timestamp() * 1000 - YEAR
    return accounts.with_columns(titled=fine & title, long=fine & old & (pl.col("rated_games") >= GAMES)).with_columns(trusted=pl.col("titled") | pl.col("long"))
