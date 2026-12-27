"""What does the public profile page of each closed Titled Tuesday account say: only "closed", or closed for fair play? The owner's question.

    uv run python scripts/download/titled_tuesday_closed_pages.py [--first N] | tee data/analysis/titled_tuesday/closed_pages.txt

Compares the page a visitor sees (www.chess.com/member/NAME) with the status in Chess.com's public data service (titled_tuesday_accounts.py), for all closed
accounts; two open accounts are read as a comparison. One request at a time with a pause; if the site refuses (403) or asks for a break (429), the script stops.
Prints what each page says about the closure (label and sentence), counted per status, with user names replaced by NAME. Saves nothing else.
Limits: a page can load part of its text later in the browser; then nothing is found here, which is not the same as nothing being written.
"""

import html
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import httpx

ACCOUNTS, PAUSE = Path("data/external/chesscom/titled_tuesday_accounts.json"), 1.0
WORDS = re.compile(r"Closed: [A-Z][A-Za-z ]+?(?= [A-Z<]|$|[\"<])|This account has been closed[^.]{0,120}|NAME closed their own account|NAME[^.]{0,20} account was closed[^.]{0,80}")

accounts = json.loads(ACCOUNTS.read_text())
first = int(sys.argv[sys.argv.index("--first") + 1]) if "--first" in sys.argv else None
groups = defaultdict(list)
for name, a in sorted(accounts.items()):
    if a["status"].startswith("closed"):
        groups[a["status"]].append(name)
groups["open (comparison)"] = [n for n, a in sorted(accounts.items()) if a["status"] == "premium"][:2]

with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
    for status, names in groups.items():
        found, codes = Counter(), Counter()
        for name in names[:first]:
            r = web.get(f"https://www.chess.com/member/{name}")
            time.sleep(PAUSE)
            codes[r.status_code] += 1
            if r.status_code in (403, 429):
                sys.exit(f"The site refuses ({r.status_code}): stopped.")
            text = html.unescape(re.sub(r"<style.*?</style>", "", r.text, flags=re.DOTALL))
            labels = set(re.findall(r'description":"(Closed: [^"]+)"', text))
            text = " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL)).split())
            text = re.sub(re.escape(name), "NAME", text, flags=re.IGNORECASE)
            found[" + ".join(sorted(labels | set(WORDS.findall(text)))) or "nothing about a closure"] += 1
        print(f"\n## {status}: {sum(codes.values())} pages read, answers {dict(codes)}")
        for words, n in found.most_common(25):
            print(f"- {n} pages: {words}")
