"""Which files does Maia4All need to learn the style of one of OUR players, and are the two smaller alternatives any good? Reads text only.

    uv run python scripts/analysis/maia4all_look.py > data/analysis/maia4all_look.txt
"""

import httpx

RAW = "https://raw.githubusercontent.com/CSSLab/maia4all/HEAD/"
with httpx.Client(follow_redirects=True, timeout=30) as web:
    for f in ("src/maia4all/personalization.py", "src/maia4all/adapt.py", "scripts/make_prototype_init.py", "configs/paper.json", "RESULTS.md"):
        r = web.get(RAW + f)
        print(f"\n######## {f}\n{r.text[:9000] if r.status_code == 200 else r.status_code}")
    for repo in ("models/bobren/chess-personalization", "datasets/etaishi/personalized-chess-pretrained"):
        x = web.get(f"https://huggingface.co/api/{repo}", params={"blobs": "true"}).json()
        print(f"\n######## {repo}: {sum(s.get('size') or 0 for s in x.get('siblings', [])) / 1e6:.0f} MB, updated {x.get('lastModified', '')[:10]}, licence {(x.get('cardData') or {}).get('license')}")
        print([(s["rfilename"], s.get("size")) for s in x.get("siblings", [])][:15])
        r = web.get(f"https://huggingface.co/{repo.removeprefix('models/')}/raw/main/README.md")
        print(r.text[:2500] if r.status_code == 200 else "no description")
