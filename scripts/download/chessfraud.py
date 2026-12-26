"""Download the ChessFraud games (KDD 2026, CC BY 4.0): one file, 2.16 MB, fixed version, checksum compared with Hugging Face's.

    uv run python scripts/download/chessfraud.py

Writes data/external/chessfraud/full.parquet. Notes: docs/literature/chessfraud.md.
"""

import hashlib
from pathlib import Path

import httpx
import polars as pl

REPO, VERSION, FILE = "artemlepin/chess-fraud", "bd2804f268bf07c306217929db9b8dda5803392b", "data/chess_fraud/full.parquet"
OUT = Path("data/external/chessfraud/full.parquet")

with httpx.Client(timeout=120, follow_redirects=True) as web:
    listed = web.post(f"https://huggingface.co/api/datasets/{REPO}/paths-info/{VERSION}", json={"paths": [FILE]}).raise_for_status().json()[0]
    data = web.get(f"https://huggingface.co/datasets/{REPO}/resolve/{VERSION}/{FILE}").raise_for_status().content
assert len(data) == listed["size"], "size differs"
assert hashlib.sha256(data).hexdigest() == listed["lfs"]["oid"], "checksum differs"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_bytes(data)
df = pl.read_parquet(OUT)
print(f"{len(data) / 1e6:.2f} MB, checksum OK, {df.shape[0]} moves, {df['game_id'].n_unique()} player-games, {df['player_id'].n_unique()} players")
print(df.schema)
