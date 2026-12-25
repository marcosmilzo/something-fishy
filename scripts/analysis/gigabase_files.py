"""Which files does Lumbra's Gigabase (free chess database, CC BY-NC 4.0) offer, and how big are they? Downloads nothing.

Files must be downloaded by a person: the site asks to accept the licence and checks that the download is not automatic.

    uv run python scripts/analysis/gigabase_files.py
"""

import re
import time

import httpx

with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as web:
    for n in (1, 2, 3):  # the PGN file list has three pages
        html = web.get("https://lumbrasgigabase.com/en/download-area-en/", params={"lgbdl_3_314": n}).text
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|svg|head).*?</\1>", "", html)))
        for name, size in re.findall(r"7Z (OTB .{0,40}?) Version: .{0,260}? ([\d.]+ [MG]B) Download", text):
            print(f"{size:>10}  {name}")
        time.sleep(1)
