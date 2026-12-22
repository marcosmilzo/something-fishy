"""Is a Lichess monthly dump made of one zstd frame or many? Checks the first bytes via an HTTP range request.

    uv run python scripts/analysis/check_dump_frames.py --month 2024-01 --mb 20
"""

import argparse

import httpx

from fishy.ingest.lichess_dump import month_url

MAGIC = b"\x28\xb5\x2f\xfd"

ap = argparse.ArgumentParser()
ap.add_argument("--month", default="2024-01")
ap.add_argument("--mb", type=int, default=20)
args = ap.parse_args()

r = httpx.get(month_url(args.month), headers={"Range": f"bytes=0-{args.mb * 1_000_000 - 1}"}, timeout=120)
r.raise_for_status()
hits = [i for i in range(len(r.content)) if r.content.startswith(MAGIC, i)]
print(f"{args.month}: {len(r.content):,} bytes read (HTTP {r.status_code}); zstd frame headers at {hits[:5]} ({len(hits)} total)")
