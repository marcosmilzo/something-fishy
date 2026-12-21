"""Peek at rows of Hugging Face datasets via the datasets-server API (no download).

    uv run python scripts/analysis/inspect_hf_rows.py avewright/chess-positions-lichess-sf --split test --n 5
"""

import argparse
import json

import httpx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--config", default="default")
    ap.add_argument("--split", default="train")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--maxlen", type=int, default=300, help="truncate long string values")
    args = ap.parse_args()

    base = "https://datasets-server.huggingface.co"
    c = httpx.Client(timeout=60)
    size = c.get(f"{base}/size", params={"dataset": args.dataset}).json()
    print("size:", json.dumps(size.get("size", {}).get("dataset", size), indent=1)[:600])
    r = c.get(f"{base}/rows", params={"dataset": args.dataset, "config": args.config,
                                     "split": args.split, "offset": args.offset, "length": args.n})
    if r.status_code != 200:
        print("rows unavailable:", r.status_code, r.text[:300])
        return
    for row in r.json()["rows"]:
        out = {k: (v[: args.maxlen] + "…" if isinstance(v, str) and len(v) > args.maxlen else v)
               for k, v in row["row"].items()}
        print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
