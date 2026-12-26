"""How did the ChessFraud authors collect their games and test their detectors? Reads the text of their public code and notebooks.

    uv run python scripts/analysis/chessfraud_method.py            # README, notes and headings
    uv run python scripts/analysis/chessfraud_method.py PATH ...   # one file: notebooks as notes, code and printed results

Reads https://github.com/artem-lepin-ml/chess-fraud (GPL-3.0: read, not copied) and keeps the files in data/external/chessfraud/repo/.
Printed results that list single players are masked, because 17 players are locked until the final test.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

OUT = Path("data/external/chessfraud/repo")


def fetch(path: str) -> bytes:
    f = OUT / path
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["gh", "api", f"repos/artem-lepin-ml/chess-fraud/contents/{path}", "-H", "Accept: application/vnd.github.raw"], capture_output=True, check=True)
        f.write_bytes(r.stdout)
    return f.read_bytes()


def notebook(raw: bytes) -> str:
    out = []
    for i, c in enumerate(json.loads(raw)["cells"]):
        src = "".join(c["source"])
        out.append(f"\n[{i} {c['cell_type']}]\n{src[:1500]}")
        for o in c.get("outputs", []):
            text = "".join(o.get("text", o.get("data", {}).get("text/plain", "")))
            if re.search(r"player_?(id|name)|\bnick|user_?name|pseudonym", text, re.IGNORECASE):
                text = "(result per player: not shown)"
            if text.strip():
                out.append("  -> " + text[:1200].replace("\n", "\n     "))
    return "\n".join(out)


if __name__ == "__main__":
    for path in sys.argv[1:] or ["README.md", "data_generation/synth/README.md", "assets/figures/chessfraud-dataset-collection.png"]:
        raw = fetch(path)
        if path.endswith(".png"):
            print(path, len(raw), "bytes, saved")
        else:
            print(f"##### {path}\n" + (notebook(raw) if path.endswith(".ipynb") else raw.decode()))
