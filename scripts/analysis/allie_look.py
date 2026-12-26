"""What is Allie, and could we test it here? Licence, size of the model files, training games. Reads pages only, downloads no model.

    uv run python scripts/analysis/allie_look.py
"""

import re
import subprocess

import httpx


def gh(path):
    return subprocess.run(["gh", "api", f"repos/y0mingzhang/allie/{path}", "-H", "Accept: application/vnd.github.raw"], capture_output=True, text=True, check=False).stdout


with httpx.Client(follow_redirects=True, timeout=30) as web:
    for repo in ("yimingzhang/allie-2.2",):
        info = web.get(f"https://huggingface.co/api/models/{repo}").json()
        print(repo, [t for t in info.get("tags", []) if "license" in t], "restricted:", info.get("gated"))
        for f in web.get(f"https://huggingface.co/api/models/{repo}/tree/main", params={"recursive": "true"}).json():
            print(f"   {f.get('size', 0) / 1e6:9.1f} MB  {f['path']}")
for name in ("contents/README.md", "contents/docs/DETAILS.md"):
    text = gh(name)
    print(f"\n### {name}")
    for line in text.splitlines():
        if re.search(r"python|install|mps|\bcpu\b|apple|mac|train(ed|ing) (on|data|games)|left out|clock|pondering|think time|licen[cs]e|caveat|parameters", line, re.IGNORECASE):
            print("  ", line.strip()[:420])
