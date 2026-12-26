"""Human move probabilities for one position: ``human_chances`` (Maia-3, used by the chess pro).

``open_maia`` and ``move_probabilities`` run the older Maia-1 through lc0. Only finished tests of December 2026 use them; the networks were
deleted, ``scripts/download_maia.sh`` fetches them again.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import chess
import chess.engine

ROOT = Path(__file__).parents[3]
MAIA_DIR = ROOT / "models" / "maia"
MAIA3 = ROOT / "models" / "maia3" / "maia3-23m.pt"
MAIA_RATINGS = range(1100, 2000, 100)

_STATS = re.compile(r"^(\w+)\s.*\(P:\s*([\d.]+)%\)")


def human_chances(board: chess.Board, rating: int) -> dict[chess.Move, float]:
    """Maia-3's chance of each legal move, most likely first. Sums to 1. Moves already played on ``board`` are used as history.

    The model is other people's code, so it runs in its own process without internet or personal files (scripts/locked_run.sh).
    """
    if not MAIA3.exists():
        raise FileNotFoundError("need Maia-3 (scripts/download/maia3.sh)")
    past, fens = board.copy(), [board.fen()]
    while past.move_stack and len(fens) < 8:
        past.pop()
        fens.append(past.fen())
    with tempfile.TemporaryDirectory() as out:
        run = subprocess.run(["sh", "scripts/locked_run.sh", out, ".venv/bin/python", "scripts/maia3_position.py"], cwd=ROOT, check=False,
                             input=json.dumps({"fens": fens[::-1], "rating": rating}), capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"Maia-3 failed: {run.stderr[-800:]}")
    p = {chess.Move.from_uci(m): x for m, x in json.loads(run.stdout.splitlines()[-1]).items()}
    if set(p) != set(board.legal_moves):
        raise RuntimeError("Maia-3 did not answer for every legal move")
    total = sum(p.values())
    return dict(sorted(((m, x / total) for m, x in p.items()), key=lambda kv: -kv[1]))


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
