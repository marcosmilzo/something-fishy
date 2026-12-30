"""What do the three mistakes of the final test have in common with ordinary play? The few numbers the film says about them (docs/post/documentary.md).

    uv run python scripts/analysis/documentary_wrong_facts.py      # after documentary_wrong.py; prints only
"""

import json
from pathlib import Path
from statistics import median

d = json.loads(Path("data/analysis/documentary_wrong.json").read_text())
for name in ("missed", "accused"):
    c = d[name]
    n = len(c["moves"])
    print(name, "rated", c["rating"], "| judged moves", n, "| engine's first choice", sum(m["first"] for m in c["moves"]), "| under 5% for a person", sum(m["person"] < 5 for m in c["moves"]))
    h = [m for m, x in zip(c["moves"], c["helped"], strict=True) if x]
    if h:
        print("   helped moves", len(h), "| most people's move (over 50%)", sum(m["person"] > 50 for m in h), "| under 5%", sum(m["person"] < 5 for m in h), "| engine's first", sum(m["first"] for m in h), "| median chance", median(m["person"] for m in h),
              "| first and last helped move", c["helped"].index(True), n - 1 - c["helped"][::-1].index(True))
    for i in sorted(range(n), key=lambda i: -c["evidence"][i])[:4]:
        print("   strongest", i, c["moves"][i]["san"], c["moves"][i]["person"], c["evidence"][i], c["helped"][i], c["moves"][i]["fen"])
s = d["set"]
print("set rated", s["rating"], "games", len(s["games"]), "scores", [g["score"] for g in s["games"]], "| above +1:", sum(g["score"] > 1 for g in s["games"]))
