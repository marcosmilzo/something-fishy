"""Save the readable text of web pages, with the date and the PDF links found, to data/analysis/pages/.

    uv run python scripts/analysis/read_page.py URL [URL ...]
    uv run python scripts/analysis/read_page.py --list scripts/analysis/fair_play_pages.txt
"""

import argparse
import html
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

OUT = Path("data/analysis/pages")


def readable(source: str) -> str:
    source = re.sub(r"(?s)<(script|style|svg).*?</\1>", "", source)
    source = re.sub(r"(?i)</(p|div|li|h\d|tr)>|<br\s*/?>", "\n", source)
    text = html.unescape(re.sub(r"<[^>]+>", " ", source))
    return "\n".join(t for line in text.splitlines() if (t := re.sub(r"\s+", " ", line).strip()))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("urls", nargs="*")
ap.add_argument("--list", type=Path)
a = ap.parse_args()
urls = a.urls + ([u for u in a.list.read_text().split("\n") if u.startswith("http")] if a.list else [])
OUT.mkdir(parents=True, exist_ok=True)
with httpx.Client(follow_redirects=True, timeout=40, headers={"User-Agent": "Mozilla/5.0"}) as web:
    for i, url in enumerate(urls):
        if i:
            time.sleep(1)
        r = web.get(url)
        is_html = "html" in r.headers.get("content-type", "")
        text = readable(r.text) if is_html else r.text
        links = sorted(set(re.findall(r'https?://[^"<> ]+\.pdf|(?:https?:)?//drive\.google[^"<> ]+', r.text)))
        name = re.sub(r"\W+", "-", url.split("//")[1]).strip("-")[-90:] + ".txt"
        (OUT / name).write_text(f"{url}\nread {datetime.now(UTC):%Y-%m-%d}\nPDF links: {links}\n\n{text}")
        print(r.status_code, len(text), OUT / name)
