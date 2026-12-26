"""Which Stockfish versions existed when Chess.com wrote its report (October 2022), and which files would we need?

    uv run python scripts/analysis/stockfish_2022_files.py

Only lists releases, sizes and the name of the neural network each version expects; downloads no program.
"""

import base64
import json
import re
import subprocess

import httpx

REPO = "official-stockfish/Stockfish"


def gh(path):
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout)


for tag in ("sf_14.1", "sf_15", "sf_15.1"):
    try:
        r = gh(f"repos/{REPO}/releases/tags/{tag}")
        print(f"\n{tag}: {r['published_at'][:10]}", [(a["name"], f"{a['size'] / 1e6:.1f} MB") for a in r["assets"]] or "no ready-made programs")
    except subprocess.CalledProcessError:
        print(f"\n{tag}: no release page")
    source = base64.b64decode(gh(f"repos/{REPO}/contents/src/evaluate.h?ref={tag}")["content"]).decode()
    net = re.search(r"nn-[0-9a-f]+\.nnue", source)[0]
    head = httpx.head(f"https://tests.stockfishchess.org/api/nn/{net}", follow_redirects=True, timeout=30)
    print(f"  network {net}: status {head.status_code}, {int(head.headers.get('content-length', 0)) / 1e6:.1f} MB")
    size = sum(t.get("size", 0) for t in gh(f"repos/{REPO}/git/trees/{tag}?recursive=1")["tree"])
    print(f"  source code {size / 1e6:.1f} MB; Apple chips supported by its Makefile: {'apple-silicon' in base64.b64decode(gh(f'repos/{REPO}/contents/src/Makefile?ref={tag}')['content']).decode()}")
