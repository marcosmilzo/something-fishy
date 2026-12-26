"""Looking for patterns in many variables without being fooled by luck. Rules: docs/patterns.md.

``screen`` compares helped with honest games for every variable at once. It shuffles the labels inside each player, so a difference
between players cannot pass for a sign of help, and it asks how large the *best* of all variables gets by luck alone. Variables that
say nearly the same thing are therefore not punished twice, unlike with a plain division by their number.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np


def holm(p: np.ndarray) -> np.ndarray:
    """Adjusted p-values: below 0.05 means at most a 5% risk of even one false finding in the whole list. For the few main questions."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(1, np.maximum.accumulate(p[order] * (len(p) - np.arange(len(p)))))
    return out


def benjamini_hochberg(p: np.ndarray) -> np.ndarray:
    """Adjusted p-values: keeping those below 0.10 means about 10% of the kept ones are luck. For a first, broad look.

    Needs fine p-values: with 100 variables, at least 10,000 shuffles, or nothing can pass.
   """
    p = np.asarray(p, float)
    order = np.argsort(p)[::-1]
    out = np.empty(len(p))
    out[order] = np.minimum(1, np.minimum.accumulate(p[order] * len(p) / np.arange(len(p), 0, -1)))
    return out


def screen(x: np.ndarray, label: np.ndarray, player: np.ndarray, shuffles: int = 2000, seed: int = 0) -> dict[str, np.ndarray]:
    """``x``: games by variables, no gaps. ``label``: 1 = helped game. Players with one kind of game only carry no information here.

    Returns per variable: ``effect`` (difference inside players, in standard deviations), ``p`` (alone) and ``p_all`` (corrected for the
    whole list).
    """
    rng = np.random.default_rng(seed)
    x, label = np.asarray(x, float), np.asarray(label, float)
    if not np.isfinite(x).all():
        raise ValueError("fill or drop missing values first")
    groups = [np.flatnonzero(player == g) for g in np.unique(player)]
    groups = [g for g in groups if 0 < label[g].mean() < 1]
    if not groups:
        raise ValueError("no player has both kinds of game")
    keep = np.concatenate(groups)
    z = np.concatenate([x[g] - x[g].mean(0) for g in groups])
    z /= np.where(z.std(0) > 0, z.std(0), 1)
    ends = np.cumsum([0] + [len(g) for g in groups])
    y = label[keep]
    centred = np.concatenate([y[a:b] - y[a:b].mean() for a, b in pairwise(ends)])
    size = (centred**2).sum()
    real = centred @ z / size
    fake = np.empty((shuffles, x.shape[1]))
    for i in range(shuffles):
        fake[i] = np.concatenate([rng.permutation(centred[a:b]) for a, b in pairwise(ends)]) @ z / size
    best = np.abs(fake).max(1)
    return {"effect": real, "p": (1 + (np.abs(fake) >= np.abs(real)).sum(0)) / (shuffles + 1),
            "p_all": (1 + (best[:, None] >= np.abs(real)).sum(0)) / (shuffles + 1)}


def rotate(x: np.ndarray, label: np.ndarray, player: np.ndarray, group: np.ndarray, shuffles: int = 2000, seed: int = 0) -> dict[str, np.ndarray]:
    """Find patterns on all groups of players but one, check them on that one, and take turns.

    ``found``: in how many turns the variable passed the strict correction. ``agree``: in how many of the left-out groups it pointed the
    same way as in the other groups. ``unseen``: its average size there (positive = same way). ``confirmed``: found in all turns but at
    most one, and the same way in every left-out group. The rule is fixed here so that it cannot be bent after seeing a result.
    """
    names = np.unique(group)
    found, ahead = [], []
    for g in names:
        out = group == g
        r = screen(x[~out], label[~out], player[~out], shuffles, seed)
        found.append(r["p_all"] < 0.05)
        ahead.append(np.sign(r["effect"]) * screen(x[out], label[out], player[out], 1, seed)["effect"])
    found, ahead = np.sum(found, 0), np.array(ahead)
    agree = (ahead > 0).sum(0)
    return {"found": found, "agree": agree, "unseen": ahead.mean(0), "confirmed": (found >= len(names) - 1) & (agree == len(names))}
