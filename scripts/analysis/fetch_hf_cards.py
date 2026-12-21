"""Fetch Hugging Face dataset cards for chess datasets that may contain engine analysis.

Candidates = datasets from data/analysis/hf_datasets.csv whose id/description/tags mention
engine analysis keywords, plus a hand-picked list. Saves each card and file listing to
data/analysis/hf_cards/ and prints a short summary.

    uv run python scripts/analysis/fetch_hf_cards.py
    uv run python scripts/analysis/fetch_hf_cards.py --ids artemlepin/chess-fraud   # specific datasets only
"""

import argparse
import re
from pathlib import Path

import httpx
import polars as pl

KEYWORDS = r"(?i)stockfish|\bsf\b|_sf|eval|analy|centipawn|cp\b|annotat|maia|engine"
EXTRA = ["Lichess/standard-chess-games", "shermansiu/lichess_games", "mauricett/lichess_sf",
         "ezipe/lichess_elo_binned", "ezipe/lichess-elo-binned-2021-and-2024"]
OUT = Path("data/analysis/hf_cards")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", help="fetch only these dataset ids")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.ids:
        ids = args.ids
    else:
        df = pl.read_csv("data/analysis/hf_datasets.csv").fill_null("")
        hits = df.filter(
            pl.col("id").str.contains(KEYWORDS) | pl.col("description").str.contains(KEYWORDS)
            | pl.col("tags").str.contains(KEYWORDS)
        )["id"].to_list()
        ids = list(dict.fromkeys(EXTRA + hits))
    client = httpx.Client(timeout=30, follow_redirects=True)
    rows = []
    for ds in ids:
        card = client.get(f"https://huggingface.co/datasets/{ds}/raw/main/README.md")
        info = client.get(f"https://huggingface.co/api/datasets/{ds}")
        files = [s["rfilename"] for s in info.json().get("siblings", [])] if info.status_code == 200 else []
        text = card.text if card.status_code == 200 else ""
        (OUT / f"{ds.replace('/', '__')}.md").write_text(
            f"# {ds}\n\nfiles ({len(files)}): {', '.join(files[:40])}\n\n---\n\n{text}")
        rows.append({"id": ds, "card_chars": len(text), "n_files": len(files),
                     "mentions_eval": bool(re.search(r"(?i)eval|stockfish|centipawn", text)),
                     "mentions_clock": bool(re.search(r"(?i)clock|%clk", text))})
        print(f"{ds}: card {len(text)} chars, {len(files)} files")
    if not args.ids:
        pl.DataFrame(rows).write_csv(OUT.parent / "hf_candidates.csv")


if __name__ == "__main__":
    main()
