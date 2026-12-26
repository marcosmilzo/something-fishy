"""Which models, datasets and demos on Hugging Face are like ours: human move prediction, or chess cheating? Lists only, downloads nothing.

    uv run python scripts/analysis/huggingface_chess.py > data/analysis/huggingface_chess.txt
"""

import re
import time

import httpx

WORDS = ("chess cheat", "chess fraud", "chess anti-cheat", "chess fair play", "chess human", "human-aligned chess", "maia chess", "maia", "allie chess", "chess elo", "chess rating",
         "lichess", "chess move prediction", "chess policy", "chess style", "chess behavior", "chess clock", "chess blunder", "chess puzzle difficulty", "chess")
KEEP = re.compile(r"chess|maia|allie|lichess|leela|lc0|stockfish", re.IGNORECASE)
with httpx.Client(follow_redirects=True, timeout=30) as web:
    for kind in ("models", "datasets", "spaces"):
        found = {}
        for w in WORDS:
            for sort in ("downloads", "lastModified") if kind != "spaces" else ("likes", "lastModified"):
                r = web.get(f"https://huggingface.co/api/{kind}", params={"search": w, "limit": 100, "sort": sort, "direction": -1})
                if r.status_code != 200:
                    print("refused", kind, w, r.status_code)
                    continue
                found |= {x["id"]: x for x in r.json() if KEEP.search(x["id"])}
                time.sleep(0.15)
        print(f"\n### {kind}: {len(found)}")
        for i, x in sorted(found.items(), key=lambda t: -(t[1].get("downloads") or t[1].get("likes") or 0)):
            lic = [t[8:] for t in x.get("tags", []) if t.startswith("license:")]
            print(f"{i} | downloads {x.get('downloads', '-')} | likes {x.get('likes')} | {(x.get('lastModified') or x.get('createdAt') or '')[:10]} | {','.join(lic)}")
