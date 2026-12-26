"""How big is ChessFraud, file by file, and is its paper on arXiv?

    uv run python scripts/analysis/chessfraud_size.py

Asks Hugging Face for file sizes only; downloads no data.
"""

import shutil

import httpx

REPO = "artemlepin/chess-fraud"

with httpx.Client(timeout=60, follow_redirects=True) as web:
    info = web.get(f"https://huggingface.co/api/datasets/{REPO}").raise_for_status().json()
    print("version", info["sha"], "| changed", info["lastModified"], "| licence", info.get("cardData", {}).get("license"))
    files = web.get(f"https://huggingface.co/api/datasets/{REPO}/tree/main?recursive=true").raise_for_status().json()
    for f in sorted((f for f in files if f["type"] == "file"), key=lambda f: -f["size"]):
        print(f"{f['size'] / 1e6:>10,.2f} MB  {f['path']}")
    for q in ("ChessFraud", "chess cheating human-aligned models"):
        r = web.get("https://export.arxiv.org/api/query", params={"search_query": f'all:"{q}"', "max_results": 5})
        print("arXiv", q, r.status_code, [t.split("</title>")[0] for t in r.text.split("<title>")[2:]])
print(f"free disk {shutil.disk_usage('.').free / 1e9:.0f} GB")
