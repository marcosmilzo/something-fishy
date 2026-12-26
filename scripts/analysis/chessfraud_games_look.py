"""Can whole ChessFraud games be rebuilt move by move, with both clocks? Allie reads the game so far, not one position. Open players only.

    uv run python scripts/analysis/chessfraud_games_look.py
"""

import itertools
import json

import chess
import polars as pl

split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
df = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"])).sort("game_id", "player_id", "half_move")
print(df.schema)
print(df.head(4).to_dicts()[1])
whole = start = both = 0
for (_g, _p), g in df.group_by("game_id", "player_id", maintain_order=True):
    r = g.to_dicts()
    start += r[0]["position_before"].startswith(chess.STARTING_BOARD_FEN) or r[0]["half_move"] == 2
    ok = True
    for a, b in itertools.pairwise(r):  # one opponent move must join two of the player's positions
        x = chess.Board(a["position_before"])
        x.push_uci(a["move_player"])
        ok &= b["half_move"] == a["half_move"] + 2 and any((x.push(m), x.fen() == b["position_before"], x.pop())[1] for m in list(x.legal_moves))
    whole += ok
n = df.select("game_id", "player_id").n_unique()
print(f"{n} player-games; from the first move {start}; every opponent move found {whole}")
print("games with both players open:", (df.group_by("game_id").agg(pl.col("player_id").n_unique())["player_id"] == 2).sum(), "of", df["game_id"].n_unique())
