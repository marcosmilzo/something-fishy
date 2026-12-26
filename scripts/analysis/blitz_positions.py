"""The honest blitz set for the correction layer: one game each of trusted players, in the format of our engine and human passes.

    uv run python scripts/analysis/blitz_positions.py
    caffeinate -i uv run python scripts/analysis/deep_values_pass.py blitz --nodes 300000 --workers 8        # engine time: ask first

Players from trusted_players.py: 400 at random for each 400 rating points, everybody from 2400 up, and every titled player.
Half of the players of each band (at random) is for fitting the layer, the other half for testing it: column ``part``.
Writes data/analysis/detectors/blitz.parquet and human/blitz_positions.parquet (with the moves before, for Maia-3 and Otter).
"""

import random
import re
from io import StringIO
from pathlib import Path

import chess
import chess.pgn
import polars as pl

from fishy.features.choices import decisions

D, PER_BAND = Path("data/analysis/detectors"), 400
rng = random.Random(0)
t = pl.read_parquet("data/tables/trusted_players.parquet").filter((pl.col("set") == "blitz") & pl.col("trusted")).sort("id")
chosen = {}
for (band,), g in t.group_by(["band"], maintain_order=True):
    people = g.to_dicts()
    rng.shuffle(people)
    people.sort(key=lambda p: not p["titled"])  # titled first, the rest stays in random order
    people = people if band == "2400+" else people[:PER_BAND]
    rng.shuffle(people)
    for i, p in enumerate(people):
        chosen[p["game"], p["player"]] = {"part": "fit" if i % 2 else "test", "titled": p["titled"]}
rows = []
for text in ("\n" + Path("data/raw/sample_2025-11_10000_blitz.pgn").read_text()).split("\n[Event ")[1:]:
    tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
    for side, other in (("White", "Black"), ("Black", "White")):
        if (key := (tag["Site"], tag[side])) not in chosen:
            continue
        game = chess.pgn.read_game(StringIO("[Event " + text.strip()))
        line = [m.uci() for m in game.mainline_moves()]
        meta = {"set": "blitz", "game": key[0], "player": key[1], "elo": int(tag[f"{side}Elo"]), "opp_elo": int(tag[f"{other}Elo"]), "white": side == "White",
                "event": tag["TimeControl"], "date": tag["UTCDate"]} | chosen[key]
        rows += [meta | x | {"history": " ".join(line[: x["ply"]])} for x in decisions(game, side == "White")]
d = pl.DataFrame(rows, infer_schema_length=None)
assert d.group_by("part").agg(pl.col("player").unique())["player"].list.set_intersection(d.filter(pl.col("part") == "fit")["player"].unique().to_list()).list.len().min() == 0
d.drop("history").write_parquet(D / "blitz.parquet")
d.select("game", "ply", "fen", "played", "elo", "opp_elo", "history").write_parquet(D / "human/blitz_positions.parquet")
n = d.select("fen", "played").n_unique()
print(f"{len(chosen)} players chosen, {d['player'].n_unique()} with decisions, {len(d)} positions, {n} different; {sum(v['titled'] for v in chosen.values())} titled")
print("players for fitting / testing:", d.filter(pl.col("part") == "fit")["player"].n_unique(), "/", d.filter(pl.col("part") == "test")["player"].n_unique())
