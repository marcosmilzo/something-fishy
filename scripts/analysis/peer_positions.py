"""Positions to search for the test of our Strength Score formula on 11 other players: 14 matched tournaments each, drawn at random.

    uv run python scripts/analysis/peer_positions.py
    caffeinate -i uv run python scripts/analysis/deep_values_pass.py peers --nodes 300000 --workers 8

Same choice of moves as for Niemann: from move 9, no forced moves, no repeated positions. The draw (seed 0) was made before any engine
result existed. Reads data/raw/peer_events.pgn (match_peer_events.py), writes data/analysis/detectors/peers.parquet.
"""

import random
import re
from io import StringIO
from pathlib import Path

import chess.pgn
import polars as pl

from fishy.features.choices import decisions

PER_PLAYER = 14
events = pl.read_csv("data/analysis/niemann/peer_events.csv")
rng, chosen = random.Random(0), set()
for who in sorted(set(events["player"])):
    names = sorted(events.filter(player=who)["event"])
    chosen |= set(rng.sample(names, min(PER_PLAYER, len(names))))
rows, broken = [], 0
for text in re.split(r"\n\n(?=\[Subject )", Path("data/raw/peer_events.pgn").read_text()):
    label = re.search(r'^\[ReportEvent "([^"]*)"\]', text, re.MULTILINE)[1]
    if label not in chosen:
        continue
    game = chess.pgn.read_game(StringIO(text))
    if game.errors:
        broken += 1
        continue
    h, white = game.headers, game.headers["Subject"] == "White"
    me, you = ("White", "Black") if white else ("Black", "White")
    elo, opp = (int(e) if (e := h.get(f"{s}Elo", "")).isdigit() and int(e) else None for s in (me, you))
    meta = {"set": "peers", "game": " | ".join(h.get(k, "?") for k in ("Event", "Date", "Round", "White", "Black")), "player": label.split(" | ")[0],
            "elo": elo, "opp_elo": opp, "white": white, "event": label, "date": h["Date"]}
    rows += [meta | x for x in decisions(game, white)]
d = pl.DataFrame(rows, infer_schema_length=None)
d.write_parquet("data/analysis/detectors/peers.parquet")
print(f"{d['event'].n_unique()} tournaments, {d['game'].n_unique()} games ({broken} unreadable), {len(d)} decisions, {d.select('fen', 'played').n_unique()} different")
print(d.group_by("player").agg(pl.col("event").n_unique(), pl.len(), no_rating=pl.col("elo").is_null().mean().round(2)).sort("player"))
