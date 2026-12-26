"""Help on or off: reads the moves of one game in order and asks when help was probably on. Design: docs/detector-design.md.

Input: for each move the evidence, log(chance of what we saw with help / without help). Two hidden states, off and on. Help tends to stay on or
off for a while, so evidence from neighbouring moves counts together. How often real cheaters switch is unknown, and ChessFraud's volunteers must
not decide it, so ``game_score`` averages over a fixed grid of switching habits.
"""

from __future__ import annotations

import numpy as np

SHARES = (0.1, 0.3, 0.6, 0.9)  # part of the moves with help
STAYS = (0.5, 0.7, 0.9, 0.97)  # chance that help stays on at the next move


def habits(order: bool = True) -> list[tuple[float, float, float]]:
    """(share, chance on -> on, chance off -> on). ``order=False``: help falls on moves at random, so the order of the moves says nothing."""
    out = []
    for share in SHARES:
        for stay in STAYS if order else (share,):
            start = share * (1 - stay) / (1 - share)  # keeps the share the same all through the game
            if start <= stay:  # help comes in runs, or at random; never "less likely after help"
                out.append((share, stay, start))
    return out


def forward(evidence: np.ndarray, share: float, stay: float, start: float) -> tuple[float, np.ndarray]:
    """log(chance of the game with this habit / with no help at all), and the chance that help is on after each move, looking only back."""
    on, total, chances = share, 0.0, np.empty(len(evidence))
    for i, e in enumerate(evidence):
        a, b = np.log(max(on, 1e-300)) + e, np.log(max(1 - on, 1e-300))
        both = np.logaddexp(a, b)
        total += both
        chances[i] = np.exp(a - both)
        on = chances[i] * stay + (1 - chances[i]) * start
    return float(total), chances


def moments(evidence: np.ndarray, share: float, stay: float, start: float) -> tuple[float, np.ndarray]:
    """As ``forward``, but the chance at each move also uses the moves that came after it."""
    total, past = forward(evidence, share, stay, start)
    out = past.copy()
    for i in range(len(evidence) - 2, -1, -1):
        next_on = past[i] * stay + (1 - past[i]) * start
        out[i] = past[i] * (stay * out[i + 1] / max(next_on, 1e-300) + (1 - stay) * (1 - out[i + 1]) / max(1 - next_on, 1e-300))
    return total, out


def read_game(evidence: np.ndarray, order: bool = True) -> tuple[float, np.ndarray]:
    """The game's score (log of how much likelier it is with help on some moves than with none) and the chance of help at every move."""
    evidence = np.asarray(evidence, float)
    if not np.isfinite(evidence).all():
        raise ValueError("evidence has gaps")
    parts = [moments(evidence, *h) for h in habits(order)]
    logs = np.array([p[0] for p in parts])
    top = logs.max()
    w = np.exp(logs - top)
    return float(top + np.log(w.mean())), (w[:, None] * np.array([p[1] for p in parts])).sum(0) / w.sum()
