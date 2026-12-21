"""Check Lichess account status (tosViolation / disabled) for players in a sample.

Uses POST /api/users (up to 300 ids per request). Set LICHESS_TOKEN for the higher
authenticated limit (10,000 users / 10 min). One request at a time.

    uv run python scripts/analysis/account_status_check.py --n 300
"""

import argparse
import collections
import os
from pathlib import Path

import httpx
import polars as pl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, default=Path("data/raw/sample_2024-01_2000.parquet"))
    ap.add_argument("--n", type=int, default=300, help="number of users to check (max 300 per request)")
    args = ap.parse_args()

    df = pl.read_parquet(args.parquet)
    users = sorted(set(df["white"].to_list() + df["black"].to_list()))
    print("unique players in sample:", len(users))

    headers = {"Content-Type": "text/plain", "Accept": "application/json"}
    if tok := os.environ.get("LICHESS_TOKEN"):
        headers["Authorization"] = f"Bearer {tok}"
    batch = users[: min(args.n, 300)]
    r = httpx.post("https://lichess.org/api/users", content=",".join(batch), headers=headers, timeout=60)
    r.raise_for_status()
    data = r.json()
    fields = collections.Counter(k for u in data for k in u)
    print(f"returned {len(data)} of {len(batch)}")
    print("fields:", dict(fields))
    print("tosViolation:", sum(1 for u in data if u.get("tosViolation")),
          "| disabled (closed):", sum(1 for u in data if u.get("disabled")))


if __name__ == "__main__":
    main()
