"""Where does the gain of "stakes + choice" in help_starts_suffer.py come from: from HOW he suffers, or only from the fact that he is worse?

    uv run python scripts/analysis/help_starts_worse.py | tee data/analysis/suffer/help_starts_worse.txt

A check after the fact (2026-12-27), because the two answers of help_starts_suffer.py contradict each other. Choice is zero where he is not worse, so
adding it also adds "he is worse". Three replacements, same measure (pairs of moments of the same game, 50% = luck):
  worse only      every worse position gets the same average value: no information on how he suffers
  shuffled        choice values dealt at random among the worse positions, mean of 200 deals
  centred         choice minus its average: only how he suffers, nothing about being worse
If "worse only" and "shuffled" gain as much as the real one, and "centred" gains nothing, part 3 as such adds nothing.
"""

import io
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    from help_starts_suffer import base, draw, one, on, pairs, part, rate, rng

print("| Added to stakes | Allie: against stakes alone | Maia-3 |\n|---|---:|---:|")


def show(name, make):
    cells = []
    for z in part.values():
        won = make(z)
        lo, hi = np.percentile(rate(won, draw) - rate(base, draw), [2.5, 97.5])
        cells.append(f"{rate(won) - rate(base):+.1f} ({lo:+.1f} to {hi:+.1f})")
    print(f"| {name} | " + " | ".join(cells) + " |", flush=True)


def deal(z):
    out = z.copy()
    out[on] = rng.permutation(z[on])
    return out


show("choice, as registered", lambda z: pairs(one + z))
show("worse only", lambda z: pairs(one + np.where(on, z[on].mean(), 0)))
show("shuffled among the worse positions", lambda z: np.mean([pairs(one + deal(z)) for _ in range(200)], 0))
show("centred", lambda z: pairs(one + np.where(on, z - z[on].mean(), 0)))
for name, z in part.items():
    a = pairs(one + z)
    b = pairs(one + np.where(on, z[on].mean(), 0))
    lo, hi = np.percentile(rate(a, draw) - rate(b, draw), [2.5, 97.5])
    print(f"choice against worse only, {name}: {rate(a) - rate(b):+.1f} ({lo:+.1f} to {hi:+.1f})")
