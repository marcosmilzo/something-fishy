"""How does argedrez.com.ar serve a tournament's games, and what does it allow automated visitors to read?

    uv run python scripts/analysis/argedrez_check.py

Answer (2026-12-25): its robots.txt shuts out Claude completely and all robots from the PGN downloads, so a person must download there.
The script stops after reading robots.txt.
"""

import httpx

BASE = "https://argedrez.com.ar"
with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as web:
    r = web.get(f"{BASE}/robots.txt")
    print("robots.txt", r.status_code, "\n", r.text[:2500])
