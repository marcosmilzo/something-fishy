"""Maia-3 (23M) move probabilities for a positions parquet with columns fen, history, elo, opp_elo.

    bash scripts/download/maia3.sh                                                              # first
    Run it locked in, like all code of others: sh scripts/locked_run.sh OUTPUT_FOLDER .venv/bin/python scripts/analysis/maia3_predict.py ...
    uv run python scripts/analysis/maia3_predict.py --check                                     # same answers as the authors' own engine?
    uv run python scripts/analysis/maia3_predict.py POSITIONS.parquet OUT.parquet [--no-history]

Trained by its authors on Lichess blitz, January 2023 to July 2025. It sees the last 8 positions and both ratings, not the clock.
Position encoding and network come from the authors' code (AGPL-3.0) in models/maia3/code, which stays out of this repository.
"""

import argparse
import json
import sys
import time
from collections import deque

import chess
import polars as pl
import torch

sys.path.insert(0, "models/maia3/code")
from maia3 import uci
from maia3.dataset import get_historical_tokens, get_legal_moves_mask, tokenize_board
from maia3.utils import get_all_possible_moves, mirror_move

WEIGHTS, BATCH = "models/maia3/maia3-23m.pt", 256
MOVES = get_all_possible_moves()
INDEX = {m: i for i, m in enumerate(MOVES)}


def config(device: str, *extra: str):
    return uci.parse_args(["--model", "maia3-23m", "--checkpoint-path", WEIGHTS, "--device", device, *extra])


def encode(row: dict, cfg, history: bool):
    board = chess.Board()
    moves = row["history"].split()
    past = deque(maxlen=cfg.history if history else 1)
    for i, m in enumerate(moves):
        if history and len(moves) - i < cfg.history:
            past.append(tokenize_board(board))
        board.push_uci(m)
    past.append(tokenize_board(board))
    assert board.fen() == row["fen"]
    return board, get_historical_tokens(past, cfg, 0.0, 0.0, 0.0, 0.0), get_legal_moves_mask(board, INDEX)


@torch.no_grad()
def predict(rows: list[dict], device: str, history: bool = True) -> list[dict[str, float]]:
    cfg, out = config(device), []
    model = uci.load_model(cfg)
    for i in range(0, len(rows), BATCH):
        part = rows[i : i + BATCH]
        boards, tokens, legal = zip(*(encode(r, cfg, history) for r in part), strict=True)
        own, other = (torch.tensor([int(r[k]) for r in part], device=device) for k in ("elo", "opp_elo"))
        logits = model(torch.stack(tokens).to(device), own, other)[0].float().cpu()
        p = torch.softmax(logits.masked_fill(~torch.stack(legal), float("-inf")), -1)
        for b, q, mask in zip(boards, p, legal, strict=True):
            out.append({MOVES[k] if b.turn else mirror_move(MOVES[k]): round(float(q[k]), 6) for k in mask.nonzero()[:, 0].tolist()})
            assert len(out[-1]) == b.legal_moves.count()
    return out


def check(device: str, n: int = 60) -> None:
    """The authors' engine, one position at a time on the processor, against the batches above."""
    rows = pl.read_parquet("data/analysis/human_models/positions.parquet").sample(n, seed=0).to_dicts()
    ours, engine, worst = predict(rows, device), uci.Maia3UCIEngine(config("cpu", "--use-uci-history", "--multipv", "5")), 0.0
    engine.ensure_model_loaded()
    for r, p in zip(rows, ours, strict=True):
        engine.self_elo, engine.oppo_elo = int(r["elo"]), int(r["opp_elo"])
        engine.cmd_position(f"position startpos moves {r['history']}")
        worst = max(worst, *(abs(m["policy"] - p[m["move"].uci()]) for m in engine.score_moves()[1]))
    print(f"{n} positions, {device}: largest difference from the authors' engine {worst:.5f}")
    assert worst < 0.002


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--no-history", action="store_true")
    a = ap.parse_args()
    gpu = "mps" if torch.backends.mps.is_available() else "cpu"
    if a.check:
        check(gpu)
    else:
        d, start = pl.read_parquet(a.src), time.time()
        p = predict(d.to_dicts(), gpu, not a.no_history)
        pl.DataFrame({"maia3_no_history" if a.no_history else "maia3": [json.dumps(x) for x in p]}).write_parquet(a.dst)
        top = sum(max(x, key=x.get) == m for x, m in zip(p, d["played"], strict=True)) / len(p)
        print(f"Maia-3: {len(p)} positions, exact move {top:.1%}, {time.time() - start:.0f} s")
