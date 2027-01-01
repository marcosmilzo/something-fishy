"""Question: are all ideas of docs/ideas.md open items (issues) on GitHub?

Makes one item per "## " heading that has none with the same title yet, open or closed.
Nothing is changed or closed. Without --make it only shows what it would do.
It writes to the GitHub project this folder belongs to, so it also fills a new, empty project.

Run: uv run python scripts/analysis/ideas_to_github.py [--make]
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]


def gh(*args):
    return subprocess.run(["gh", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


url = json.loads(gh("repo", "view", "--json", "url"))["url"]
have = {i["title"] for i in json.loads(gh("issue", "list", "--state", "all", "--limit", "500", "--json", "title"))}


def full_link(match):
    """Links in the page start at docs/; on GitHub items they need the whole address."""
    path, _, part = match[1].partition("#")
    assert (ROOT / "docs" / path).exists(), f"no such file: {path}"
    return f"]({url}/blob/main/docs/{path}{'#' + part if part else ''})"


for section in (ROOT / "docs/ideas.md").read_text().split("\n## ")[1:]:
    title, body = section.split("\n", 1)
    body = re.sub(r"\]\((?!http)([^)]+)\)", full_link, body.strip())
    body += f"\n\nFrom [docs/ideas.md]({url}/blob/main/docs/ideas.md). "
    if title in have:
        print("there already:", title)
    elif "--make" in sys.argv:
        print(gh("issue", "create", "--title", title, "--body", body, "--label", "enhancement"), title)
    else:
        print("would make:", title)
