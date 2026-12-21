"""Read the schema and row count of one remote Hugging Face parquet file with DuckDB
(only the parquet footer is fetched, not the data).

    uv run python scripts/analysis/hf_parquet_schema.py Lichess/standard-chess-games data/year=2025/month=08/train-00000-of-00067.parquet
"""

import argparse

import duckdb
import httpx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("path", nargs="?", help="file in the repo; default: first parquet listed")
    ap.add_argument("--match", default="", help="pick the first parquet whose path contains this")
    args = ap.parse_args()

    path = args.path
    if path is None:
        files = [s["rfilename"] for s in
                 httpx.get(f"https://huggingface.co/api/datasets/{args.dataset}", timeout=60).json()["siblings"]]
        path = next(f for f in files if f.endswith(".parquet") and args.match in f)
    url = f"https://huggingface.co/datasets/{args.dataset}/resolve/main/{path}"
    print("file:", path)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    print(con.sql(f"SELECT name, type FROM parquet_schema('{url}') WHERE name <> 'schema'"))
    print(con.sql(f"SELECT sum(num_rows) AS rows FROM parquet_file_metadata('{url}')"))


if __name__ == "__main__":
    main()
