"""How big is each file of the tools we may download, and is there a lighter way to get Maia4All? Lists only, downloads no model or data.

    uv run python scripts/analysis/huggingface_files.py > data/analysis/huggingface_files.txt

Also reads the text descriptions of the Maia4All code (GitHub) and searches for smaller personal-style models.
"""

import re

import httpx

REPOS = ("models/UofTCSSLab/Maia3-23M-ponder", "datasets/yimingzhang/allie-2.2-data", "datasets/lilvjosephtang/maia4all")
WORDS = ("maia4all", "maia individual", "chess personal", "chess player style", "chess stylometry", "chess embedding", "chess player embedding", "chess behavioral", "maia2", "chess individual")
with httpx.Client(follow_redirects=True, timeout=30) as web:
    for repo in REPOS:
        files = web.get(f"https://huggingface.co/api/{repo}", params={"blobs": "true"}).json()["siblings"]
        print(f"\n### {repo}: {sum(f.get('size') or 0 for f in files) / 1e6:.0f} MB")
        for f in sorted(files, key=lambda f: f["rfilename"]):
            print(f"{(f.get('size') or 0) / 1e6:9.2f} MB  {f['rfilename']}")
    print("\n### search for smaller personal-style models")
    seen = {}
    for kind in ("models", "datasets"):
        for w in WORDS:
            r = web.get(f"https://huggingface.co/api/{kind}", params={"search": w, "limit": 50})
            seen |= {f"{kind}/{x['id']}": x for x in r.json()} if r.status_code == 200 else {}
    for k in sorted(k for k in seen if re.search(r"chess|maia", k, re.IGNORECASE)):
        print(k, "| downloads", seen[k].get("downloads"))
    print("\n### Maia4All code on GitHub")
    info = web.get("https://api.github.com/repos/CSSLab/maia4all").json()
    print({k: info.get(k) for k in ("size", "license", "pushed_at", "description")})
    r = web.get("https://raw.githubusercontent.com/CSSLab/maia4all/HEAD/README.md")
    print(r.text[:9000] if r.status_code == 200 else f"no description: {r.status_code}")
