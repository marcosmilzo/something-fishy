"""How many ordinary players with enough blitz games does the Kaggle set of Chess.com games hold? docs/chesscom-ordinary-plan.md, step 1

    uv run python scripts/analysis/chesscom_kaggle_count.py | tee data/analysis/chesscom_ordinary/count.txt

First run: packs chess_data.csv (2.0 GB) into games.parquet and compares both; the CSV may be deleted afterwards. Prints counts, no names.
A usable game: blitz as Chess.com counts it (start time plus 40 times the increment from 3 to under 10 minutes), at least 40 half-moves, all with clock times,
normal starting position is assumed (the set has no field for variants, nor for rated or casual: that is said again wherever these games are used).
A player's rating is the median of his usable games. Fixed before counting (plan, step 1): stop if most rating groups have fewer than 60 usable players.
"""

from pathlib import Path

import polars as pl

SRC, OUT = Path("data/external/chesscom/kaggle_2023"), Path("data/analysis/chesscom_ordinary")
BANDS = ((0, 400), (400, 800), (800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 4000))


def main() -> None:
    csv, packed = SRC / "chess_data.csv", SRC / "games.parquet"
    if not packed.exists():
        raw = pl.scan_csv(csv, separator=";", quote_char=None, schema_overrides={"white_elo": pl.Int32, "black_elo": pl.Int32, "time_control": pl.String})
        raw.drop("tcn", "ECO_URL").sink_parquet(packed, compression="zstd", compression_level=9)
        a, b = (x.select(pl.len(), n=pl.col("moves").str.len_bytes().sum(), e=pl.col("white_elo").sum()).collect().row(0) for x in (raw, pl.scan_parquet(packed)))
        assert a == b, (a, b)
        print(f"packed: {a[0]} games, {packed.stat().st_size / 1e6:.0f} MB, same number of games, ratings and move text as the CSV")
    tc = pl.col("time_control").str.split("+")
    seconds = tc.list.get(0).cast(pl.Int64, strict=False) + 40 * tc.list.get(1, null_on_oob=True).cast(pl.Int64, strict=False).fill_null(0)
    d = pl.scan_parquet(packed).with_columns(seconds=seconds, clocks=pl.col("moves").str.count_matches("%clk", literal=True))
    every = d.select(pl.len(), pl.col("URL").n_unique().alias("different"), pl.col("UTC_date").min().alias("first"), pl.col("UTC_date").max().alias("last"), blitz=pl.col("seconds").is_between(180, 599).sum(), clocks=(pl.col("clocks") >= 40).sum()).collect().row(0, named=True)
    print(f"all games: {every}")
    good = d.filter(pl.col("seconds").is_between(180, 599), pl.col("clocks") >= 40).unique("URL").select("URL", "UTC_date", "time_control", "white", "white_elo", "black", "black_elo").collect()
    print(f"usable blitz games: {len(good)}; per year {good.group_by(pl.col('UTC_date').str.slice(0, 4).alias('y')).len().sort('y').rows()}\ntime controls: {good['time_control'].value_counts(sort=True).head(8).rows()}")
    sides = pl.concat([good.select("URL", "UTC_date", "time_control", player=pl.col(s).str.to_lowercase(), elo=pl.col(f"{s}_elo")) for s in ("white", "black")])
    who = sides.group_by("player").agg(games=pl.len(), elo=pl.col("elo").median(), first=pl.col("UTC_date").min(), last=pl.col("UTC_date").max())
    OUT.mkdir(parents=True, exist_ok=True)
    who.write_parquet(OUT / "players.parquet")
    print(f"players: {len(who)}\n\n| Rating | Players | at least 3 games | at least 10 | at least 15 | at least 25 | at least 100 |\n|---|---:|---:|---:|---:|---:|---:|")
    for lo, hi in BANDS:
        g = who.filter(pl.col("elo") >= lo, pl.col("elo") < hi)["games"]
        print(f"| {lo}-{hi - 1} | {len(g)} | " + " | ".join(str((g >= n).sum()) for n in (3, 10, 15, 25, 100)) + " |")


if __name__ == "__main__":
    main()
