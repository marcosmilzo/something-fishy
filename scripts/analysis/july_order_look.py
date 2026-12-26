"""Why do the stored game and move numbers of Allie 2.2S differ from the positions rebuilt by the authors' rule? Prints both.

    uv run python scripts/analysis/july_order_look.py
"""

import numpy as np

z = np.load("data/external/allie-2.2-data/maia3-bench/scores/allie-2.2s.npz")
for k in ("game", "ply", "cell"):
    print(k, z[k][:12], "smallest", z[k].min(), "largest", z[k].max(), "different", len(np.unique(z[k])))
print("sorted by game:", (np.diff(z["game"]) >= 0).all(), "| positions per band", np.unique(z["cell"], return_counts=True))
m = np.load("data/external/allie-2.2-data/maia3-bench/scores/maia3-23m.npz")
print("keep", m["keep"][:12], m["keep"].max())
print("plain answers equal Allie 2.2's:", (z["plain_top1"] == np.load("data/external/allie-2.2-data/maia3-bench/scores/allie-2.2.npz")["top1"]).mean())
