"""Does Chess.com's database of master games list Niemann's events that we are missing? Reads his public page only, no games.

Chess.com's robots.txt forbids automated reading of /games/search and /games/archive, so the search by event and year has to be
done by a person in a browser. (Python's own robots parser missed that rule here, so the check below is a plain, stricter one.)

    uv run python scripts/analysis/chesscom_games_check.py            # robots.txt and his page
"""

import re
import time
from pathlib import Path

import httpx

AGENT = "Mozilla/5.0"
URLS = ["https://www.chess.com/games/hans-niemann"]
OUT = Path("data/analysis/pages")

with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": AGENT}) as web:
    robots = web.get("https://www.chess.com/robots.txt")
    robots.raise_for_status()
    banned = [m[1].split("*")[-1] for x in robots.text.splitlines() if (m := re.match(r"Disallow:\s*(\S+)", x))]  # for any visitor
    print("robots.txt", robots.status_code, "| lines about games:", [x for x in robots.text.splitlines() if "/games" in x])
    for i, url in enumerate(URLS):
        if any(b and b in url for b in banned if b != "/"):
            print("not allowed by robots.txt, skipped:", url)
            continue
        time.sleep(2)
        r = web.get(url)
        (OUT / f"chesscom-games-{i}.html").write_text(r.text)
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|svg).*?</\1>", "", r.text)))
        k = text.find("Niemann")
        print(r.status_code, url, len(r.text), "| years:", sorted(set(re.findall(r"\b20[12]\d\b", text)))[:20])
        print("   ", text[max(0, k - 100) : k + 1500])
        print("    links:", sorted(set(re.findall(r'href="([^"]*(?:download|games/search|games/view)[^"]*)"', r.text)))[:12])
