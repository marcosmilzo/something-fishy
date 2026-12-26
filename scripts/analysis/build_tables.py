"""One table with every variable: a row per move, per game and per player (docs/detector-design.md, "What we save").

    uv run python scripts/analysis/build_tables.py chessfraud        # and: online (honest Lichess rapid players)

Writes data/tables/<set>_{moves,games,players}.parquet. Every move of the player is there, also the ones that never count as
evidence, with the reason in ``skipped``. Not in the table yet: move evidence, help on or off, Otter. Missing values stay empty.

Per move: before / after = win probability (0-100) before the move and after it; lost = the difference; stakes = the critical moment
score, version 1; shift = change of win probability since the player's previous turn; gift = part of it that came from the
opponent's reply; p_played, p_best, p_good = Maia-3's chance of the move played, of the engine's first choice, and of any move
within 2 points of it.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import polars as pl

D, OUT = "data/analysis/detectors", Path("data/tables")
GOOD = 2.0  # points of win probability


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def human_columns(d: pl.DataFrame) -> pl.DataFrame:
    """What Maia-3 expects here, against what each move costs. Moves outside the engine's five count as the fifth."""
    out = {k: [] for k in ("stakes", "p_played", "p_best", "p_good")}
    for moves, values, played, played_cp, text in d.select("moves", "values", "played", "played_cp", "maia3").iter_rows():
        if values is None or text is None:
            for v in out.values():
                v.append(None)
            continue
        chance = json.loads(text)
        total, w = sum(chance.values()), wp(values)
        p, cost = np.array([chance.get(m, 0.0) for m in moves]) / total, np.maximum(0, w[0] - w)
        out["stakes"].append(float(p @ cost + max(0, 1 - p.sum()) * cost[-1]))
        out["p_played"].append(chance[played] / total)
        out["p_best"].append(float(p[0]))
        out["p_good"].append(float(p[cost <= GOOD].sum()))
    return d.with_columns(**{k: pl.Series(v, dtype=pl.Float64) for k, v in out.items()})


def chessfraud_moves() -> pl.DataFrame:
    split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
    raw = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"])).sort("game_id", "half_move")
    d = raw.select(pl.col("game_id").alias("game"), pl.col("player_id").cast(pl.String).alias("player"), pl.col("player_elo").alias("elo"), pl.col("opponent_elo").alias("opp_elo"),
                   (pl.col("player_color") == "white").alias("white"), pl.col("time_control").cast(pl.String), pl.col("game_result").cast(pl.String).alias("result"),
                   (pl.col("half_move") - 1).alias("ply"), pl.col("position_before").alias("fen"), pl.col("move_player").alias("played"),
                   pl.col("clock_remaining_time").alias("clock_after"), pl.col("move_thinking_time").alias("think"),
                   pl.col("is_cheating_move").alias("helped"), pl.col("is_cheating_player_game").alias("helped_game"), pl.col("assistance_line_rank").alias("help_line"))
    return d.with_columns(clock_before=pl.col("clock_after") + pl.col("think"))


def online_moves() -> pl.DataFrame:
    from detectors_test import load

    d = load("online").select("game", "player", "elo", "opp_elo", "white", pl.col("event").alias("time_control"), "date", "ply", "fen", "played", "clock_before", "clock_after")
    return d.with_columns(helped=pl.lit(False), helped_game=pl.lit(False))


def build(name: str) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    d = chessfraud_moves() if name == "chessfraud" else online_moves()
    n = len(d)
    used = pl.read_parquet(f"{D}/{name}.parquet").select("game", "ply", "n_legal", decision=pl.lit(True))
    engine = pl.read_parquet(f"{D}/{name}_values_300000.parquet").unique(["fen", "played"])
    human = pl.read_parquet(f"{D}/human/{name}_positions.parquet").select("game", "ply").with_columns(pl.read_parquet(f"{D}/human/{name}_maia3.parquet")["maia3"])
    d = (d.join(used, on=["game", "ply"], how="left", maintain_order="left").join(engine, on=["fen", "played"], how="left", maintain_order="left")
         .join(human, on=["game", "ply"], how="left", maintain_order="left"))
    assert len(d) == n, "a join added rows"
    first = pl.col("values").list.first()
    d = d.with_columns(skipped=pl.when(pl.col("ply") < 16).then(pl.lit("opening")).when(pl.col("decision").is_null()).then(pl.lit("forced or repeated"))
                       .when(first.is_null()).then(pl.lit("no engine values")).when(first.abs() > 600).then(pl.lit("decided")))
    d = d.with_columns(before=pl.Series(wp(d["values"].list.first().fill_null(float("nan")))).fill_nan(None), worth=pl.Series(wp(d["played_cp"].cast(pl.Float64).fill_null(float("nan")))).fill_nan(None))
    d = d.with_columns(lost=(pl.col("before") - pl.col("worth")).clip(0), match=pl.col("moves").list.first() == pl.col("played"),
                       rank=pl.when(pl.col("values").is_not_null()).then(pl.coalesce(*[pl.when(pl.col("moves").list.get(i, null_on_oob=True) == pl.col("played")).then(i + 1) for i in range(5)], pl.lit(0))))
    d = d.with_columns(after=pl.col("before") - pl.col("lost")).sort("game", "player", "ply")
    prev = pl.col("ply").shift(1).over("game", "player") == pl.col("ply") - 2
    d = d.with_columns(shift=pl.when(prev).then(pl.col("before") - pl.col("before").shift(1).over("game", "player")),
                       gift=pl.when(prev).then(pl.col("before") - pl.col("after").shift(1).over("game", "player")))
    d = human_columns(d).drop("decision", "worth")
    version = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    d = d.with_columns(engine=pl.lit("Stockfish, 300000 nodes, 5 lines"), human_model=pl.lit("Maia-3 23M"), code=pl.lit(version))

    ok = pl.col("skipped").is_null()
    hard = ok & (pl.col("stakes") >= 5)
    games = d.group_by("game", "player", maintain_order=True).agg(
        pl.col("elo", "opp_elo", "white", "time_control", "helped_game").first(), pl.len().alias("moves"), ok.sum().alias("useful_moves"), pl.col("helped").filter(ok).mean().alias("helped_share"),
        pl.col("match").filter(ok).mean().alias("match_rate"), pl.col("p_best").filter(ok).mean().alias("match_expected"), pl.col("lost").filter(ok).mean().alias("lost_mean"),
        pl.col("stakes").filter(ok).mean().alias("lost_expected"), hard.sum().alias("hard_moves"), pl.col("lost").filter(hard).mean().alias("hard_lost"), pl.col("stakes").filter(hard).mean().alias("hard_expected"),
        pl.col("think").filter(ok).median().alias("think_median") if "think" in d.columns else pl.lit(None).alias("think_median"))
    players = games.group_by("player", maintain_order=True).agg(pl.col("elo").mean(), pl.len().alias("games"), pl.col("helped_game").sum().alias("helped_games"), pl.col("useful_moves").sum())
    return d, games, players


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set", choices=("chessfraud", "online"))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tables = build(a.set)
    for kind, t in zip(("moves", "games", "players"), tables, strict=True):
        t.write_parquet(OUT / f"{a.set}_{kind}.parquet")
        print(f"{a.set}_{kind}: {len(t)} rows, {t.width} columns")
    m = tables[0]
    print("skipped:", dict(m["skipped"].fill_null("counts").value_counts(sort=True).iter_rows()))
    u = m.filter(pl.col("skipped").is_null())
    print("empty values among the moves that count:", {c: k for c, k in zip(u.columns, u.null_count().row(0), strict=True) if k})
