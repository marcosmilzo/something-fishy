"""How many ordinary Chess.com players are ready for the model check, once every trust rule is applied to their games too?

    uv run python scripts/analysis/chesscom_ordinary_ready.py | tee data/analysis/chesscom_ordinary/ready.txt

Kaggle games since 2020 (blitz, 40 clock times) of the players asked in chesscom_ordinary_accounts.py. Trusted players: only games at least a year after joining.
Accounts closed for fair play: all their games, because we do not know when they were closed; a noisy label, not proof. Prints counts, no names.
The model check needs 3 games per player, the score test 15 in all.
"""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

sys.path.insert(0, "scripts/download")
from chesscom_ordinary_accounts import OUT, SINCE, SRC, trusted  # noqa: E402

BANDS = ((400, 800), (800, 1200), (1200, 1600), (1600, 2000), (2000, 2400))


def main() -> None:
    accounts = json.loads(OUT.read_text())
    tc = pl.col("time_control").str.split("+")
    seconds = tc.list.get(0).cast(pl.Int64, strict=False) + 40 * tc.list.get(1, null_on_oob=True).cast(pl.Int64, strict=False).fill_null(0)
    good = pl.scan_parquet(SRC).filter(pl.col("UTC_date") >= SINCE, seconds.is_between(180, 599), pl.col("moves").str.count_matches("%clk", literal=True) >= 40).unique("URL").select("UTC_date", "white", "white_elo", "black", "black_elo").collect()
    sides = pl.concat([good.select("UTC_date", player=pl.col(s).str.to_lowercase(), elo=pl.col(f"{s}_elo")) for s in ("white", "black")])
    who = pl.DataFrame([{"player": n, "kind": "trusted", "start": datetime.fromtimestamp(a["joined"] + 365 * 86400, UTC).strftime("%Y.%m.%d")} for n, a in accounts.items() if trusted(a)]
                       + [{"player": n, "kind": "fair play", "start": SINCE} for n, a in accounts.items() if a["status"] == "closed:fair_play_violations"])
    per = sides.join(who, on="player").filter(pl.col("UTC_date") >= pl.col("start")).group_by("player", "kind").agg(games=pl.len(), elo=pl.col("elo").median())
    print("| Rating in these games | Trusted, 3 games | Trusted, 15 games | Closed for fair play, 3 games | Closed for fair play, 15 games |\n|---|---:|---:|---:|---:|")
    for lo, hi in BANDS:
        g = per.filter(pl.col("elo") >= lo, pl.col("elo") < hi)
        print(f"| {lo}-{hi - 1} | " + " | ".join(str(g.filter(pl.col("kind") == k, pl.col("games") >= n).height) for k in ("trusted", "fair play") for n in (3, 15)) + " |")

    # why so many trusted players drop out: how old were their accounts when they played the games of the set?
    joined = pl.DataFrame([{"player": n, "joined": datetime.fromtimestamp(a["joined"], UTC).date(), "group": a["group"]} for n, a in accounts.items() if trusted(a)])
    age = sides.join(joined, on="player").with_columns(days=(pl.col("UTC_date").str.to_date("%Y.%m.%d") - pl.col("joined")).dt.total_days())
    one = age.group_by("player", "group").agg(days=pl.col("days").median(), low=pl.col("days").min(), months=pl.col("UTC_date").str.slice(0, 7).n_unique(), year=pl.col("joined").first().dt.year())
    print(f"\nage of the account in the middle game, players: {one.select(under_a_month=(pl.col('days') < 30).sum(), under_a_year=(pl.col('days') < 365).sum(), older=(pl.col('days') >= 365).sum()).row(0, named=True)}")
    print(f"games before the account existed (should be 0): {(one['low'] < -1).sum()}; months with games per player, median {one['months'].median():.0f}; joined in: {sorted(one['year'].value_counts().rows())[-6:]}")


if __name__ == "__main__":
    main()
