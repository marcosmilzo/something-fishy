"""Otter: human move probabilities that take the clock into account (rapid games).

Calls the network directly instead of ``OtterModel.predict`` for two reasons: batching, and because
the published ``predict`` always passes a zero increment although the network was trained with the real one.

Inputs follow the training code: ``clock_after`` is the player's clock once the move is played
(that is what a PGN ``%clk`` comment holds), and ``history`` is the moves of the game so far.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import chess
import fastchess
import torch
from otter_chess.api import (
    OtterModel,
    canonicalize_move,
    elo_to_bucket,
    encode_history,
    get_legal_move_mask,
    time_control_to_bucket,
)

WEIGHTS = Path(__file__).parents[3] / "models" / "otter" / "model.safetensors"


@dataclass
class OtterQuery:
    fen: str
    elo: int
    opponent_elo: int
    time_control: str  # "600+5"
    clock_after: float  # seconds
    history: list[str] = field(default_factory=list)  # UCI, from the start of the game


def load_otter(device: str = "cpu") -> OtterModel:
    """CPU by default: PyTorch lacks an operation Otter needs on Apple GPUs."""
    if not WEIGHTS.exists():
        raise FileNotFoundError("run scripts/download_otter.sh first")
    return OtterModel(checkpoint_path=str(WEIGHTS), device=device)


def _encode(model: OtterModel, q: OtterQuery) -> tuple:
    board = fastchess.Board(q.fen)
    # White moves on even plies; Black's moves are mirrored, as in training.
    history = [canonicalize_move(m, fastchess.WHITE if i % 2 == 0 else fastchess.BLACK) for i, m in enumerate(q.history)]
    ids, mask = encode_history(history, model.history_to_id, model.history_k)
    base, inc = map(int, q.time_control.split("+"))
    clock = [q.clock_after / base, inc / base] if base > 0 else [0.0, 0.0]
    return (torch.from_numpy(board.to_tensor(canonical=True)), ids, mask, elo_to_bucket(q.elo),
            elo_to_bucket(q.opponent_elo), time_control_to_bucket(q.time_control), torch.tensor(clock, dtype=torch.float32),
            get_legal_move_mask(board, model.policy_to_id))


@torch.no_grad()
def otter_probabilities(model: OtterModel, queries: list[OtterQuery], batch_size: int = 512) -> list[dict[str, float]]:
    """For each query, the probability of every legal move (UCI), most likely first."""
    out: list[dict[str, float]] = []
    for i in range(0, len(queries), batch_size):
        chunk = queries[i : i + batch_size]
        board, ids, mask, elo, opp, tc, clock, legal = zip(*(_encode(model, q) for q in chunk), strict=True)
        dev = model.device
        logits, _, _ = model.model(
            torch.stack(board).to(dev), torch.stack(ids).to(dev), torch.stack(mask).to(dev), torch.tensor(elo, device=dev),
            torch.tensor(opp, device=dev), torch.tensor(tc, device=dev), torch.stack(clock).to(dev),
        )
        logits = logits.float().cpu().masked_fill(~torch.stack(legal), float("-inf"))
        for q, probs in zip(chunk, torch.softmax(logits, dim=-1), strict=True):
            b = chess.Board(q.fen)
            turn = fastchess.WHITE if b.turn else fastchess.BLACK
            moves = {m.uci(): float(probs[model.policy_to_id[canonicalize_move(m.uci(), turn)]]) for m in b.legal_moves}
            out.append(dict(sorted(moves.items(), key=lambda kv: -kv[1])))
    return out
