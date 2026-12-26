"""Maia-3 "ponder" (109 MB) and the test games of Allie's authors (about 90 of 536 MB), both from Hugging Face, with checksums.

    uv run python scripts/download/ponder_and_test_games.py

Test games: Lichess, July and September 2026 (two months that Allie 2.2 did not train on), and the answers that Allie and Maia-3 gave to the 80,000
blitz positions of July. Left out: games used to fit Allie's search and playing strength.
Results: models/maia3-ponder/, data/external/allie-2.2-data/. Security check before use: docs/security.md.
"""

import hashlib
from pathlib import Path

import httpx

WANT = (
    ("models/UofTCSSLab/Maia3-23M-ponder", "models/maia3-ponder", ("maia3-23m-ponder.pt",)),
    ("datasets/yimingzhang/allie-2.2-data", "data/external/allie-2.2-data", ("README.md", "strat-eval-v1/", "strat-eval-v2/", "maia3-bench/scores/")),
)
with httpx.Client(follow_redirects=True, timeout=60) as web:
    for repo, folder, names in WANT:
        info = web.get(f"https://huggingface.co/api/{repo}", params={"blobs": "true"}).raise_for_status().json()
        total = 0
        for f in info["siblings"]:
            name = f["rfilename"]
            if not name.startswith(names) or ".." in name:
                continue
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            want = (f.get("lfs") or {}).get("sha256")
            if not path.exists():
                url = f"https://huggingface.co/{repo.removeprefix('models/')}/resolve/{info['sha']}/{name}"
                part = path.with_name(path.name + ".part")
                with web.stream("GET", url) as r, part.open("wb") as out:
                    r.raise_for_status()
                    out.writelines(r.iter_bytes(1 << 20))
                part.rename(path)
            if want and hashlib.sha256(path.read_bytes()).hexdigest() != want:
                raise SystemExit(f"{path} does not match its published checksum")
            total += path.stat().st_size
        (Path(folder) / "version.txt").write_text(f"{repo} {info['sha']}\n")
        print(f"{folder}: {total / 1e6:.0f} MB, checksums match, version {info['sha'][:10]}")
