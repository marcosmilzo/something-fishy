"""The Kaggle set of 981,618 Chess.com games from 2023, for ordinary players (owner's yes: 2026-12-28; docs/chesscom-ordinary-plan.md).

    caffeinate -i uv run python scripts/download/chesscom_kaggle.py        # 578 MB, packed; 2.0 GB unpacked, which is not done here

Source: https://www.kaggle.com/datasets/leandrocouto/chess-games-from-chess-com, listed there as public domain (CC0). Public address, no login, nothing about us is sent.
Writes data/external/chesscom/kaggle_2023/games.zip (local only) and prints size and SHA-256. The security check comes afterwards, in its own command, before any use.
"""

import hashlib
import shutil
from pathlib import Path

import httpx

URL, OUT = "https://www.kaggle.com/api/v1/datasets/download/leandrocouto/chess-games-from-chess-com", Path("data/external/chesscom/kaggle_2023/games.zip")
MOST, FREE = 700e6, 10e9  # stop if the file is much larger than agreed, or the disk gets full


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} is already there")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT.parent).free < FREE:
        raise SystemExit("less than 10 GB free")
    part, seen, digest = OUT.with_suffix(".unfinished"), 0, hashlib.sha256()
    with httpx.stream("GET", URL, follow_redirects=True, timeout=60, headers={"User-Agent": "chess-research-script"}) as r, part.open("wb") as f:
        r.raise_for_status()
        kind, said = r.headers.get("content-type", ""), int(r.headers.get("content-length", 0))
        if "html" in kind or said > MOST:
            raise SystemExit(f"not the file we expect: {kind}, {said / 1e6:.0f} MB")
        for block in r.iter_bytes(1 << 20):
            f.write(block)
            digest.update(block)
            seen += len(block)
            if seen > MOST:
                raise SystemExit("larger than agreed, stopped")
    if said and seen != said:
        raise SystemExit(f"incomplete: {seen} of {said} bytes")
    part.rename(OUT)
    print(f"COMPLETE: {seen / 1e6:.0f} MB, SHA-256 {digest.hexdigest()}")


if __name__ == "__main__":
    main()
