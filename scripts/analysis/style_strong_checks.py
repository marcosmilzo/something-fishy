"""Is the hint of style in style_strong.py (right player nearer than by luck) really style, or rating and openings?

    uv run python scripts/analysis/style_strong_checks.py | tee data/analysis/style/strong_checks.txt

Checks after the fact, they do not change the reading of style_strong.py.
1. Rating: is the right player still near when only players of about the same rating are compared (nearest third by rating of the two halves)?
   And is a small distance simply a small rating difference?
2. Online: only moves after move 15.
3. Control again with 300 draws instead of 20: games given to random players must give a place of 50%.
"""

import numpy as np
from scipy.stats import spearmanr
from style_strong import H, Set, distance, halves, judge, masters, online

rng = np.random.default_rng(1)


def check(name, s, order):
    a, b = halves(s, order)
    pa, pb = s.profile(a), s.profile(b)
    far = distance(pa, pb)
    gap = np.abs(pb[2][:, None] - pa[2][None])
    off = ~np.eye(s.people, dtype=bool)
    r = judge(far, rng)
    print(f"\n{name}: {s.people} players, {s.n} games: matched {r[0]} (p {r[1]:.4f}), place {r[2]:.0%} (p {r[3]:.4f})")
    print(f"  distance against rating difference, different players: {spearmanr(far[off], gap[off]).statistic:+.2f} (0 = rating plays no part)")
    alone = judge(gap, rng)
    print(f"  matching by rating alone: {alone[0]} right, place {alone[2]:.0%}")
    near, k = [], max(4, s.people // 3)
    for i in range(s.people):
        others = [j for j in np.argsort(gap[i]) if j != i][:k]
        near.append((far[i, others] > far[i, i]).mean())
    boot = np.percentile(rng.choice(near, (5000, len(near))).mean(1), [2.5, 97.5])
    print(f"  against the {k} players nearest in rating only: place {np.mean(near):.0%} (95% range {boot[0]:.0%} to {boot[1]:.0%})")
    fake = []
    for _ in range(300):
        t = Set(rng.permutation(s.player), np.arange(s.n), s.elo, s.x, s.v)
        f = distance(*(t.profile(h) for h in halves(t, order[t.first])))
        fake.append((1 - (f < np.diag(f)[:, None]).sum(1) / (len(f) - 1)).mean())
    print(f"  control, games given to random players: place {np.mean(fake):.1%}; as high as the real one in {np.mean(np.array(fake) >= r[2]):.1%} of the draws")


s, _, game, *_ = masters()
check("A masters, after move 15", s, game)
check("B online, all moves", *online()[:2])
check("B online, after move 15", *online(late=True)[:2])
assert H == 17
