"""Where could the games of the 2016 North American Youth championship in Windsor be? Lists the organiser's links; downloads no games.

    uv run python scripts/analysis/windsor_links.py
"""

import re
import time

import httpx

BASE = "https://windsorchess.org/"
seen, todo = set(), ["naycc.php", "NAYCC-News.php", "cycc.php", "index.php"]
with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as web:
    while todo and len(seen) < 25:
        page = todo.pop(0)
        if page in seen:
            continue
        seen.add(page)
        r = web.get(BASE + page)
        print(f"\n== {page} {r.status_code}")
        for link, label in re.findall(r'(?is)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text):
            text = re.sub(r"<[^>]+>|\s+", " ", label).strip()[:60]
            if re.search(r"pgn|cbv|zip|game|pairing|result|standing|2016|naycc|tournament", link + text, re.IGNORECASE):
                print("  ", text, "->", link[:150])
                name = link.removeprefix(BASE)
                if re.fullmatch(r"[\w-]+\.(php|html?)", name) and name not in seen:
                    todo.append(name)
        time.sleep(1)
