"""Which ready-made sets of Chess.com games are on Hugging Face and Kaggle, how big are they, under which licence, and what does a game hold?

    uv run python scripts/download/chesscom_ready_sets.py | tee data/analysis/chesscom_ready_sets.txt

    uv run python scripts/download/chesscom_ready_sets.py look OWNER/NAME ...     # description, files and columns of some Kaggle sets
Reads only the public search answers and set descriptions, no games. Generic name, nothing about us is sent.
A useful set needs: player names, clock times, dates in 2025 or 2026, several blitz games per player, ordinary ratings, a licence that allows research.
"""

import re
import sys

import httpx

HF, KAGGLE, WORDS = "https://huggingface.co/api/datasets", "https://www.kaggle.com/api/v1/datasets/list", ("chess.com", "chesscom", "chess com games", "chess-com", "chess blitz")


def main():
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        found = {}
        for w in WORDS:
            r = web.get(HF, params={"search": w, "limit": 100, "full": "true"})
            for d in r.json() if r.status_code == 200 else []:
                found[d["id"]] = d
        print(f"# Hugging Face: {len(found)} sets found by name\n")
        for name, d in sorted(found.items(), key=lambda t: -t[1].get("downloads", 0)):
            card = web.get(f"https://huggingface.co/datasets/{name}/raw/main/README.md")
            text = card.text if card.status_code == 200 else ""
            if not re.search(r"chess\.?-?_?com", name + text, re.I):
                continue
            size = web.get(f"{HF}/{name}", params={"expand[]": "usedStorage"})
            used = size.json().get("usedStorage", 0) if size.status_code == 200 else 0
            licence = [t[8:] for t in d.get("tags", []) if t.startswith("license:")]
            hints = [h for h in ("%clk", "clock", "username", "blitz", "2025", "2026", "rating", "elo") if h in text.lower()]
            says = " ".join(line.strip() for line in re.sub(r"^---.*?---", "", text, flags=re.S).splitlines() if re.search(r"chess\.com", line, re.I))[:260]
            print(f"- {name}: {used / 1e6:.0f} MB, licence {licence or 'none given'}, changed {d.get('lastModified', '')[:10]}, downloads {d.get('downloads')}, words {hints}\n    {says}")
        sets = {}
        for w in WORDS[:4]:
            for page in (1, 2):
                r = web.get(KAGGLE, params={"search": w, "page": page})
                if r.status_code != 200:
                    print(f"\nKaggle answers {r.status_code} for '{w}'")
                    break
                sets |= {d["ref"]: d for d in r.json()}
        print(f"\n# Kaggle: {len(sets)} sets found\n")
        for ref, d in sorted(sets.items(), key=lambda t: -(t[1].get("downloadCount") or 0)):
            text = f"{ref} {d.get('title')} {d.get('subtitle')} {d.get('description')}"
            if re.search(r"chess\.?-?_? ?com", text, re.I):
                print(f"- {ref}: {(d.get('totalBytes') or 0) / 1e6:.0f} MB, licence {d.get('licenseName')}, changed {str(d.get('lastUpdated'))[:10]}, downloads {d.get('downloadCount')} | {d.get('title')} | {d.get('subtitle')}")


def look(refs):
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        for ref in refs:
            d = web.get(f"https://www.kaggle.com/api/v1/datasets/view/{ref}")
            f = web.get(f"https://www.kaggle.com/api/v1/datasets/list/{ref}")
            print(f"\n## {ref} (answers {d.status_code}, {f.status_code})")
            if d.status_code == 200:
                print(str(d.json().get("description"))[:6000])
            for x in f.json().get("datasetFiles", [])[:8] if f.status_code == 200 else []:
                print(f"  file {x.get('name')}, {(x.get('totalBytes') or 0) / 1e6:.1f} MB, columns {[c.get('name') for c in x.get('columns') or []][:30]}")


if __name__ == "__main__":
    look(sys.argv[2:]) if sys.argv[1:2] == ["look"] else main()
