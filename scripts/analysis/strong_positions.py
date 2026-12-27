"""The honest blitz players from 2400 up for the correction layer: positions in the format of blitz_positions.py.

    uv run python scripts/download/strong_blitz.py && uv run python scripts/download/lichess_accounts.py     # first
    uv run python scripts/analysis/strong_positions.py

One game each of every trusted new player (rule: fishy.label.trusted). Half at random for fitting, half for testing; two players of the same game
always go to the same half. Writes data/analysis/detectors/strong.parquet and human/strong_positions.parquet.
"""

import random
import re
from io import StringIO
from pathlib import Path

import chess.pgn
import polars as pl

from fishy.features.choices import decisions
from fishy.label.trusted import trust

D = Path("data/analysis/detectors")
acc = trust(pl.read_parquet("data/external/lichess/accounts.parquet"))
p = pl.read_parquet("data/raw/strong_blitz/players.parquet").with_columns(id=pl.col("player").str.to_lowercase()).join(acc, on="id", how="left", maintain_order="left")
gone = pl.col("closed") | pl.col("created").is_null()
print(f"{len(p)} players: {p.filter('trusted').height} trusted ({p.filter('titled').height} titled), {p.filter('marked').height} marked, {p.filter(gone & ~pl.col('marked')).height} closed or not found; the rest too new or too few games")
p = p.filter("trusted").sort("game", "player")
old = set(pl.read_parquet(D / "blitz.parquet")["player"])
assert not old & set(p["player"]), "a player is already in the blitz set"
games = p["game"].unique().sort().to_list()
random.Random(0).shuffle(games)
part = {g: "fit" if i % 2 else "test" for i, g in enumerate(games)}
chosen = {(r["game"], r["player"]): {"part": part[r["game"]], "titled": r["titled"]} for r in p.to_dicts()}
rows = []
for text in ("\n" + Path("data/raw/strong_blitz/games.pgn").read_text()).split("\n[Event ")[1:]:
    tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
    for side, other in (("White", "Black"), ("Black", "White")):
        if (key := (tag["Site"], tag[side])) not in chosen:
            continue
        game = chess.pgn.read_game(StringIO("[Event " + text.strip()))
        line = [m.uci() for m in game.mainline_moves()]
        meta = {"set": "strong", "game": key[0], "player": key[1], "elo": int(tag[f"{side}Elo"]), "opp_elo": int(tag[f"{other}Elo"]), "white": side == "White",
                "event": tag["TimeControl"], "date": tag["UTCDate"]} | chosen[key]
        rows += [meta | x | {"history": " ".join(line[: x["ply"]])} for x in decisions(game, side == "White")]
d = pl.DataFrame(rows, infer_schema_length=None)
d.drop("history").write_parquet(D / "strong.parquet")
d.select("game", "ply", "fen", "played", "elo", "opp_elo", "history").write_parquet(D / "human/strong_positions.parquet")
print(f"{d['player'].n_unique()} players with decisions, {len(d)} positions, {d.select('fen', 'played').n_unique()} different")
print(d.group_by("part").agg(pl.col("player").n_unique().alias("players"), pl.len().alias("positions"), pl.col("elo").median().alias("median rating")).sort("part"))
