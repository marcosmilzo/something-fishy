"""The eight thinking-time variables of a game and the score made of them, shared by think_time.py and think_time_allie.py. Not run by itself.

A game comes as one row per move with: r (log time minus expected log time), want (expected log time), y (log time), t (seconds), top (chance of
Maia-3's first choice), stakes, lost.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

VARS = {"level": "slower than expected on average", "spread": "how uneven his extra time is", "follows": "slows down when a move is hard (slope)",
        "instant": "share of moves within 1 second", "easy": "extra time on obvious moves (Maia-3 80% or more)", "hard": "extra time when much is at stake, minus the rest",
        "memory": "slow or fast moves come in runs", "quality": "more time goes with better moves (correlation)"}


def auc(v, h):
    return ((v[:, None] > h).mean() + (v[:, None] >= h).mean()) / 2


def variables(g):
    r, w, yy = g["r"].to_numpy(), g["want"].to_numpy(), g["y"].to_numpy()
    easy, hard = g["top"].to_numpy() >= 0.8, (g["stakes"].fill_null(0) >= 5).to_numpy()
    lost = g["lost"].to_numpy().astype(float)
    ok = np.isfinite(lost)

    def cor(a, c):
        return np.corrcoef(a, c)[0, 1] if len(a) >= 8 and np.std(a) > 0 and np.std(c) > 0 else np.nan

    return [r.mean(), r.std(), np.polyfit(w, yy, 1)[0] if np.std(w) > 0 else np.nan, (g["t"] <= 1).mean(), r[easy].mean() if easy.sum() >= 3 else np.nan,
            r[hard].mean() - r[~hard].mean() if hard.sum() >= 3 and (~hard).sum() >= 3 else np.nan, cor(r[:-1], r[1:]), -cor(r[ok], lost[ok])]


def turns(z, label, grp):
    out = np.empty(len(z))
    for g in np.unique(grp):
        clf = make_pipeline(StandardScaler(), LogisticRegression(alpha=10, class_weight="balanced")).fit(z[grp != g], label[grp != g])
        out[grp == g] = clf.decision_function(z[grp == g])
    return out
