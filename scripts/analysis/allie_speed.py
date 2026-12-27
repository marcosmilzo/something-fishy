"""Can Allie read our games faster with the same answers? Graphics chip against processor, one game at a time.

    sh scripts/locked_run.sh data/analysis/shown_level .venv/bin/python scripts/analysis/allie_speed.py mps|cpu THREADS
"""

import json
import sys
import time

import polars as pl
import torch
from allie_predict import WEIGHTS, read, reference

net = reference.Engine(WEIGHTS, device=sys.argv[1]).ref
torch.set_num_threads(int(sys.argv[2]))
rows = [{**g, "elo": (g["white_elo"], g["black_elo"])} for g in pl.read_parquet("data/analysis/dated_pilot/games.parquet")[:14].to_dicts()]
read(net, rows[0])
start = time.time()
out = [r for g in rows[2:] for r in read(net, g)]
took = time.time() - start
saved = pl.concat([pl.read_parquet("data/analysis/dated_pilot/allie/part_000.parquet")])
known = {(g, p, i): json.loads(a) for g, p, i, a in saved.select("game", "player", "ply", "allie").iter_rows()}
gap = max(abs(known[r["game"], r["player"], r["ply"]][m] - v) for r in out for m, v in json.loads(r["allie"]).items())
print(f"{sys.argv[1]}, {sys.argv[2]} threads: {took / 12:.2f} s per game; largest difference from the saved answers {gap:.5f}")
