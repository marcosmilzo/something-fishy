"""At which ratings and with which titles were Titled Tuesday accounts closed later? The owner's point: from 3200 up almost surely nobody cheats.

    uv run python scripts/analysis/titled_tuesday_closed.py | tee data/analysis/titled_tuesday/closed.txt

Groups by the player's highest Chess.com rating in the 69 events. Range: exact 95% range (Clopper-Pearson). No account names are printed.
Limits: only cheating that was caught shows here; a closure is about the account, not about Titled Tuesday; "closed" without a reason can be the player's wish.
"""

import gzip
import json
from collections import Counter
from pathlib import Path

from scipy.stats import beta

SRC, ACCOUNTS = Path("data/raw/titled_tuesday"), Path("data/external/chesscom/titled_tuesday_accounts.json")
GROUPS = ((0, 2500, "below 2500"), (2500, 2800, "2500 to 2799"), (2800, 3000, "2800 to 2999"), (3000, 3200, "3000 to 3199"), (3200, 9999, "3200 and up"))

accounts, highest = json.loads(ACCOUNTS.read_text()), {}
for f in sorted(SRC.glob("*.json.gz")):
    for r in json.loads(gzip.decompress(f.read_bytes()))["rounds"]:
        for g in r.get("games", []):
            for side in ("white", "black"):
                name = g[side]["username"].lower()
                highest[name] = max(highest.get(name, 0), g[side]["rating"])

print("| Highest rating in the events | Players | Closed for fair play | 95% range | Titles of these | Closed, no reason given |\n|---|---:|---:|---:|---|---:|")
for lo, hi, title in GROUPS:
    mine = [accounts[n] for n, r in highest.items() if lo <= r < hi]
    fair = [a for a in mine if a["status"] == "closed:fair_play_violations"]
    n, k = len(mine), len(fair)
    low, high = (beta.ppf(0.025, k, n - k + 1) if k else 0), beta.ppf(0.975, k + 1, n - k)
    titles = ", ".join(f"{t or 'none'} {c}" for t, c in Counter(a["title"] for a in fair).most_common())
    print(f"| {title} | {n} | {k} = {100 * k / n:.1f}% | {100 * low:.1f} to {100 * high:.1f}% | {titles or '-'} | {sum(a['status'] == 'closed' for a in mine)} |")
print("\nTitles in the group from 3200 up:", dict(Counter(accounts[n]["title"] or "none" for n, r in highest.items() if r >= 3200)))
