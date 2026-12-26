"""What do the ChessFraud authors publish next to the data: method, code, results?

    uv run python scripts/analysis/chessfraud_repo.py

Saves the README and lists the files of their GitHub repository; reads no code. Output in data/analysis/pages/chessfraud-repo.txt.
"""

import base64
import json
import subprocess
from pathlib import Path

REPO, OUT = "artem-lepin-ml/chess-fraud", Path("data/analysis/pages/chessfraud-repo.txt")


def gh(path: str) -> dict:
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout)


meta, tree = gh(f"repos/{REPO}"), gh(f"repos/{REPO}/git/trees/HEAD?recursive=1")["tree"]
lines = [f"{REPO}, licence {(meta['license'] or {}).get('spdx_id')}, updated {meta['pushed_at']}"]
lines += [f"{t.get('size', 0):>9} {t['path']}" for t in tree if t["type"] == "blob"]
lines += [base64.b64decode(gh(f"repos/{REPO}/readme")["content"]).decode()]
OUT.write_text("\n".join(lines))
print(OUT.read_text()[:22000])
