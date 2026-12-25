"""Where could we get the moves of Niemann's 75 over-the-board events (2014-2022), and how big are the files?

Asks only for file sizes and page text; downloads no games.

    uv run python scripts/analysis/niemann_games_sources.py
"""

import re

import httpx

with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as web:
    for url in ("https://www.pgnmentor.com/players/Niemann.zip", "https://www.pgnmentor.com/players/Niemann.pgn",
                "https://theweekinchess.com/zips/twic1400g.zip", "https://database.lichess.org/broadcast/"):
        try:
            r = web.head(url)
            print(r.status_code, r.headers.get("content-length"), r.headers.get("content-type"), url)
        except httpx.HTTPError as e:
            print("failed", type(e).__name__, url)
    for url in ("https://www.pgnmentor.com/files.html", "https://theweekinchess.com/twic"):
        try:
            r = web.get(url)
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
            hits = [text[max(0, m.start() - 60) : m.end() + 100] for m in re.finditer("Niemann|copyright|personal use", text, re.IGNORECASE)]
            print(r.status_code, url, hits[:6])
            print("  Niemann links:", sorted(set(re.findall(r'href="([^"]*[Nn]iemann[^"]*)"', r.text))))
            zips = re.findall(r"twic(\d+)g\.zip", r.text)
            if zips:
                print("  weekly files:", min(map(int, zips)), "to", max(map(int, zips)))
        except httpx.HTTPError as e:
            print("failed", type(e).__name__, url)

    # Lichess's archive of broadcast over-the-board events (one zstd file a month)
    for url in ("https://database.lichess.org/broadcast/", "https://database.lichess.org/"):
        page = web.get(url).text
        files = sorted(set(re.findall(r'href="([^"]*broadcast[^"]*\.zst)"', page)))
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
        i = text.lower().find("broadcast")
        print(url, len(files), "files:", files[:2], files[-2:], "| text:", text[max(0, i - 100) : i + 500])
        if files:
            total = 0
            for f in (f for f in files if (m := re.search(r"(20\d\d)-", f)) and int(m[1]) <= 2022):
                size = int(web.head(str(httpx.URL(url).join(f))).headers.get("content-length", 0))
                total += size
                print("  ", f, f"{size / 1e6:.1f} MB")
            print(f"  up to 2022: {total / 1e6:.0f} MB compressed")
            break
