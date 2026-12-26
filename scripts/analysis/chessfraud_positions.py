"""The decisions of ChessFraud's open players, in the format of our engine passes and detectors.

    uv run python scripts/analysis/chessfraud_positions.py
    caffeinate -i uv run python scripts/analysis/deep_values_pass.py chessfraud --nodes 300000 --workers 6

Same rules as fishy.features.choices.decisions: from half-move 17 on, no forced moves. Repeated positions of one player in one
game are dropped. Only the open players' own moves (configs/chessfraud_split.json). Writes data/analysis/detectors/chessfraud.parquet.
"""

import json

import chess
import polars as pl

split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
df = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"]) & (pl.col("half_move") > 16)).sort("game_id", "half_move")
boards = [chess.Board(f) for f in df["position_before"]]
for b, m, colour in zip(boards, df["move_player"], df["player_color"], strict=True):
    assert chess.Move.from_uci(m) in b.legal_moves, (b.fen(), m)
    assert (b.turn == chess.WHITE) == (colour == "white"), "a row holds the opponent's move"
df = df.select("tournament_id", pl.col("game_id").alias("game"), pl.col("player_id").alias("player"), pl.col("player_elo").alias("elo"), pl.col("opponent_elo").alias("opp_elo"),
               (pl.col("half_move") - 1).alias("ply"), pl.col("position_before").alias("fen"), pl.col("move_player").alias("played"),
               pl.col("move_thinking_time").alias("think"), pl.col("clock_remaining_time").alias("clock_after"), pl.col("player_hint_shown").alias("hint"),
               pl.col("is_cheating_move").alias("helped"), pl.col("is_cheating_player_game").alias("assisted_game"), pl.col("assistance_line_rank").alias("line"),
               pl.col("assistance_search_depth").alias("help_depth"))
df = df.with_columns(n_legal=pl.Series([b.legal_moves.count() for b in boards]), key=pl.Series([" ".join(b.fen().split()[:4]) for b in boards]))
before = len(df)
df = df.filter(pl.col("n_legal") > 1).unique(["game", "key"], keep="first", maintain_order=True).drop("key")
df.write_parquet("data/analysis/detectors/chessfraud.parquet")
n = df.select("fen", "played").n_unique()
print(f"{len(df)} of {before} moves kept, {df['player'].n_unique()} players, {df['game'].n_unique()} player-games, {n} different positions; about {n * 0.22 * 8 / 6 / 3600:.1f} hours on 6 cores")
