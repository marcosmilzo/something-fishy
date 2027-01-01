"""Does the video description fit YouTube and the film, and is the licence notice of the chess pieces word for word the one on its page?

    uv run python scripts/analysis/documentary_description_check.py

YouTube: at most 5,000 characters (counted as bytes, to be safe), no < or >; chapters start at 0:00, at least three, 10 seconds or more each. Times: data/film/whole/parts.txt and the length of the film.
Reads one public page (Wikimedia Commons) and sends nothing about us.
"""
import html
import re
import urllib.request
from pathlib import Path

TEXT = Path("docs/post/documentary_description.txt").read_text()
PAGE = "https://commons.wikimedia.org/wiki/File:Chess_plt45.svg"


def words(s):
    return re.sub(r"[^a-z]+", " ", s.lower()).strip()


if __name__ == "__main__":
    print(f"{len(TEXT)} characters, {len(TEXT.encode())} bytes of 5000; < or >: {'yes' if re.search('[<>]', TEXT) else 'none'}")
    log = Path("data/film/whole/parts.txt").read_text()
    film = [int(m) * 60 + float(s) for m, s in re.findall(r"^\s*(\d+):([\d.]+)  ", log, re.M)]
    marks = [int(m) * 60 + int(s) for m, s in re.findall(r"^(\d+):(\d\d) ", TEXT, re.M)]
    far = [t for t in marks if min(abs(t - f) for f in film) > 1]
    print(f"{len(marks)} chapters, first at {marks[0]}, shortest {min(b - a for a, b in zip(marks, [*marks[1:], film[-1]], strict=True)):.1f} s; further than 1 s from a real beginning: {far or 'none'}")
    ask = urllib.request.Request(PAGE, headers={"User-Agent": "licence-check/1.0"})
    page = words(html.unescape(re.sub(r"<[^>]+>", " ", urllib.request.urlopen(ask, timeout=30).read().decode())))
    notice = TEXT[TEXT.index("Copyright © The author") :].strip().splitlines()
    for line in notice:
        print("on the page " if words(line) in page else "NOT FOUND   ", line[:90])
