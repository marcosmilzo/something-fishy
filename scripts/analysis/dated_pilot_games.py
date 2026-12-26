"""Prepares the pilot of dated games for the models: whole games for Allie, the player's own positions for Maia-3 and the engine.

    uv run python scripts/analysis/dated_pilot_games.py

Player's moves from half-move 17 on, as in the other sets. Clocks are seconds left after each move; `clock` is what the player had before moving.
Writes data/analysis/dated_pilot/games.parquet and positions.parquet, and data/analysis/detectors/pilot.parquet for the engine
(deep_values_pass.py pilot): the same positions without forced moves, which the engine measures never count.
"""

import io
import json
from pathlib import Path

import chess
import chess.pgn
import polars as pl

SRC, OUT, FIRST = Path("data/raw/dated_pilot"), Path("data/analysis/dated_pilot"), 16  # half-moves counted from 0
OUT.mkdir(parents=True, exist_ok=True)
tried, games, positions = json.loads((SRC / "tried.json").read_text()), [], []
for f in sorted(SRC.glob("*.pgn")):
    text = io.StringIO(f.read_text())
    while (g := chess.pgn.read_game(text)) is not None:
        h, nodes = g.headers, list(g.mainline())
        side = 0 if h["White"].lower() == f.stem.lower() else 1
        moves, clocks = [n.move.uci() for n in nodes], [n.clock() for n in nodes]
        elo, base = (int(h["WhiteElo"]), int(h["BlackElo"])), int(h["TimeControl"].split("+")[0])
        key = {"game": h["Site"].rsplit("/", 1)[1], "player": f.stem, "month": h["UTCDate"][:7].replace(".", "-")}
        games.append({**key, "band": tried[f.stem]["band"], "date": h["UTCDate"], "time": h["UTCTime"], "tc": h["TimeControl"], "white_elo": elo[0], "black_elo": elo[1], "side": side,
                      "result": h["Result"], "moves": moves, "clocks": clocks})
        board = chess.Board()
        for ply, m in enumerate(moves):
            if ply >= FIRST and ply % 2 == side:
                positions.append({**key, "ply": ply, "fen": board.fen(), "history": " ".join(moves[:ply]), "played": m, "elo": elo[side], "opp_elo": elo[1 - side],
                                  "clock": clocks[ply - 2], "opp_clock": clocks[ply - 1], "base": base, "n_legal": board.legal_moves.count()})
            board.push_uci(m)
games, positions = pl.DataFrame(games), pl.DataFrame(positions)
# Two pilot players may have met each other: then the game appears once for each of them.
assert not games.select("game", "player").is_duplicated().any()
games.write_parquet(OUT / "games.parquet")
positions.write_parquet(OUT / "positions.parquet")
engine = positions.filter(pl.col("n_legal") > 1)
engine.drop("history").write_parquet("data/analysis/detectors/pilot.parquet")
print(f"{games.height} games of {games['player'].n_unique()} players, {positions.height} positions; played by two pilot players: {games['game'].is_duplicated().sum() // 2}")
print(f"for the engine: {engine.height} positions, {engine.select('fen', 'played').n_unique()} different")
