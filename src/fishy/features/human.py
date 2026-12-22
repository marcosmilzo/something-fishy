"""Human move probabilities from the Maia-1 networks, run through lc0."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import chess
import chess.engine

MAIA_DIR = Path(__file__).parents[3] / "models" / "maia"
MAIA_RATINGS = range(1100, 2000, 100)

_STATS = re.compile(r"^(\w+)\s.*\(P:\s*([\d.]+)%\)")


def nearest_maia(rating: int) -> int:
    """Rating of the Maia-1 network closest to ``rating`` (they cover 1100-1900 only)."""
    return min(MAIA_RATINGS, key=lambda r: abs(r - rating))


def open_maia(rating: int) -> chess.engine.SimpleEngine:
    weights = MAIA_DIR / f"maia-{nearest_maia(rating)}.pb.gz"
    exe = shutil.which("lc0")
    if exe is None or not weights.exists():
        raise FileNotFoundError("need lc0 (brew install lc0) and Maia weights (scripts/download_maia.sh)")
    eng = chess.engine.SimpleEngine.popen_uci([exe, f"--weights={weights}"])
    # lc0's default temperature flattens the policy; 1.0 gives the network's own probabilities.
    eng.configure({"VerboseMoveStats": True, "PolicyTemperature": 1.0})
    return eng


def move_probabilities(engine: chess.engine.SimpleEngine, board: chess.Board) -> dict[chess.Move, float]:
    """Probability of each legal move, most likely first. Sums to 1."""
    probs: dict[chess.Move, float] = {}
    with engine.analysis(board, chess.engine.Limit(nodes=1)) as analysis:
        for info in analysis:
            m = _STATS.match(info.get("string", ""))
            if m and m.group(1) != "node":
                probs[board.parse_uci(m.group(1))] = float(m.group(2)) / 100
    missing = set(board.legal_moves) - set(probs)
    if missing:
        raise RuntimeError(f"no Maia probability for {[m.uci() for m in missing]}")
    total = sum(probs.values())
    return dict(sorted(((m, p / total) for m, p in probs.items()), key=lambda kv: -kv[1]))
