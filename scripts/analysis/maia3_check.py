"""How big is Maia-3, under which licence, and how is it used? Reads the authors' pages only; downloads no weights.

    uv run python scripts/analysis/maia3_check.py        # writes data/analysis/pages/maia3-*.{md,toml}
"""

import json
import re
import shutil
import urllib.request
from pathlib import Path

PAGES = Path("data/analysis/pages")


def get(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        return r.read().decode()


if __name__ == "__main__":
    PAGES.mkdir(parents=True, exist_ok=True)
    text = ""
    for name in ("README.md", "pyproject.toml"):
        try:
            page = get(f"https://raw.githubusercontent.com/CSSLab/maia3/main/{name}")
        except OSError as e:
            print(name, "not read:", e)
            continue
        (PAGES / f"maia3-{name}").write_text(page)
        text += page
    print(text[:9000])
    found = {m["id"] for m in json.loads(get("https://huggingface.co/api/models?search=maia3&limit=50"))}
    linked = set(re.findall(r"huggingface\.co/([\w.-]+/[\w.-]+)", text))
    print("\nLinked by the authors:", sorted(linked), "\nFound by search:", sorted(found))
    for repo in sorted(linked | {f for f in found if f.split("/")[0] in {x.split("/")[0] for x in linked} | {"UofTCSSLab", "CSSLab"}}):
        try:
            info = json.loads(get(f"https://huggingface.co/api/models/{repo}?blobs=true"))
        except OSError as e:
            print(repo, "not read:", e)
            continue
        print(f"\n{repo} revision {info['sha']} licence {[t for t in info.get('tags', []) if 'license' in t]}")
        for f in info["siblings"]:
            print(f"  {f.get('size', 0) / 1e6:9.1f} MB  {f['rfilename']}")
    print(f"\nFree disk: {shutil.disk_usage('.').free / 1e9:.0f} GB")
