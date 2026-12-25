"""May our scripts read this address? Prints the site's robots.txt and terms links; opens nothing else.

    uv run python scripts/analysis/site_rules.py https://chesstempo.com/game-database/player/hans-niemann/338703
"""

import sys
from urllib.parse import urlsplit

import httpx

for url in sys.argv[1:]:
    p = urlsplit(url)
    r = httpx.get(f"{p.scheme}://{p.netloc}/robots.txt", follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    print(f"{p.netloc}: robots.txt {r.status_code}, wanted path {p.path}\n{r.text[:5000]}")
