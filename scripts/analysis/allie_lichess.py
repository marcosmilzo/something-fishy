"""Allie 2.2 on whole Lichess games prepared by lichess_test_games.py: its chance for every legal move and the expected thinking time.

    sh scripts/locked_run.sh data/analysis/lichess_test .venv/bin/python scripts/analysis/allie_lichess.py NAME        # july or september

Always inside locked_run.sh (docs/security.md). No search, plain model. Each game is read once; the model cannot see later moves.
Writes data/analysis/lichess_test/NAME_allie.parquet, one row for every position in NAME.parquet.
"""

import json
import sys
import time
from pathlib import Path

import chess
import polars as pl
import torch

sys.path.insert(0, "models/allie/code/src")
from allie.lichess import reference
from allie.lichess.behaviour import CENTRES
from allie.lichess.tokens import MOVE_ID

OUT, name, start = Path("data/analysis/lichess_test"), sys.argv[1], time.time()
torch.set_num_threads(2)
wanted: dict[int, set[int]] = {}
for g, m in pl.read_parquet(OUT / f"{name}.parquet").select("game", "ply").iter_rows():
    wanted.setdefault(g, set()).add(m)
ref, rows = reference.Engine("models/allie/model.safetensors", device="mps").ref, []
with torch.no_grad():
    for g in json.loads((OUT / f"{name}_games.json").read_text()):
        assert g["tokens"][11:] == [MOVE_ID[m] for m in g["moves"]]
        z = ref.read(g["tokens"], g["feats"], room=0).every.float().cpu()
        board = chess.Board()
        for ply, m in enumerate(g["moves"]):
            if ply in wanted[g["game"]]:
                legal = [x.uci() for x in board.legal_moves]
                lp = z[ply][[MOVE_ID[x] for x in legal]].log_softmax(-1)
                rows.append({"game": g["game"], "ply": ply, "allie": json.dumps({a: round(b, 6) for a, b in zip(legal, lp.exp().tolist(), strict=True)}), "allie_loss": -float(lp[legal.index(m)]),
                             "allie_top": legal[int(lp.argmax())] == m, "allie_think": float(z[ply][reference.TIME].softmax(-1).numpy() @ CENTRES)})
            board.push_uci(m)
d = pl.DataFrame(rows)
d.write_parquet(OUT / f"{name}_allie.parquet")
print(f"Allie: {len(d)} positions, exact move {d['allie_top'].mean():.1%}, log loss {d['allie_loss'].mean():.3f}, {time.time() - start:.0f} s")
