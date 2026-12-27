"""Move evidence with a human model: how much likelier is this move with help than from an honest player of this rating?

evidence of a move = log( chance that a helped player plays it / chance that an honest player plays it )

Honest: the human model's chance (Allie, or Maia-3 corrected). Helped: any of the engine's five best moves, the more so the less it costs, because an
engine or its user may choose among near-equal moves. How fast that falls is not tuned: we average over three settings (0.5, 2 and 5 points of win
probability). Nothing is learned from cheaters.
Both chances have a floor, so that no single move decides a game: 1% of the honest chance is spread over all legal moves (the model can be wrong), and
2% of the helped player's choices are his own.
"""

from __future__ import annotations

import numpy as np
from scipy.special import logsumexp

from fishy.models.correction import Options

SHARING, MODEL_WRONG, OWN_CHOICE, RATES = (0.5, 2.0, 5.0), 0.01, 0.02, (0.10, 0.25, 0.50, 1.0)


def move_evidence(o: Options, chance: np.ndarray | None = None) -> np.ndarray:
    """One number per position, for the move played. Positive favours help. ``chance``: corrected chances, else the model's own."""
    return evidence_of_all(o, chance)[o.played]


def evidence_of_all(o: Options, chance: np.ndarray | None = None) -> np.ndarray:
    """The evidence every legal move would give if it were played, in the order of ``o.moves``."""
    chance = o.chance if chance is None else chance
    size, pos = np.diff(np.r_[o.start, len(o.moves)]), o.position
    honest = (1 - MODEL_WRONG) * chance + MODEL_WRONG / size[pos]
    helped = np.zeros(len(chance))
    for s in SHARING:
        w = np.exp(-o.cost / s) * (1 - o.outside)
        helped += w / o.add(w)[pos] / len(SHARING)
    helped = (1 - OWN_CHOICE) * helped + OWN_CHOICE * honest
    return np.log(helped / honest)


def add_up(evidence: np.ndarray) -> float:
    """A game without looking at the order: help on an unknown share of the moves, averaged over four shares."""
    r = np.array(RATES)[:, None]
    return float(logsumexp(np.log(1 - r + r * np.exp(evidence)).sum(1)) - np.log(len(RATES)))
