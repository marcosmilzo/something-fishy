"""Maia-3's chance of every legal move in one position. Called locked in by fishy.features.human.human_chances; not meant to be run by hand.

    echo '{"fens": ["<earlier FEN>", "<FEN now>"], "rating": 1500}' | sh scripts/locked_run.sh OUTPUT_FOLDER .venv/bin/python scripts/maia3_position.py

fens: up to the last 8 positions, oldest first; the last one is the position asked about. With fewer, the model repeats the oldest, as its authors do.
Both players get the same rating. Prints one JSON object, move (UCI) -> chance.
"""

import json
import sys

import chess
import torch

sys.path.insert(0, "scripts/analysis")
from maia3_predict import (
    INDEX,
    MOVES,
    config,
    get_historical_tokens,
    get_legal_moves_mask,
    mirror_move,
    tokenize_board,
    uci,
)

ask = json.load(sys.stdin)
cfg = config("cpu")
boards = [chess.Board(f) for f in ask["fens"]][-cfg.history :]
now = boards[-1]
tokens = get_historical_tokens([tokenize_board(b) for b in boards], cfg, 0.0, 0.0, 0.0, 0.0)
legal, rating = get_legal_moves_mask(now, INDEX), torch.tensor([int(ask["rating"])])
with torch.no_grad():
    logits = uci.load_model(cfg)(tokens[None], rating, rating)[0].float()[0]
p = torch.softmax(logits.masked_fill(~legal, float("-inf")), -1)
print(json.dumps({MOVES[k] if now.turn else mirror_move(MOVES[k]): float(p[k]) for k in legal.nonzero()[:, 0].tolist()}))
