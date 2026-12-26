"""Take the games of the 12 players compared with Niemann in Chess.com's report out of the Gigabase archives, without unpacking to disk.

    uv run python scripts/analysis/gigabase_peers.py

Reads data/raw/LumbrasGigabase_OTB_*.7z (over-the-board games, 2015-2024; Michael Jansen, CC BY-NC 4.0). Games after September 2022 are left out:
the report is from October 2022. Writes data/raw/manual/peers_<archive>.pgn and prints every spelling of the names, to spot namesakes.
"""

import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NAMES = rb"Abdusattorov, ?N|Carlsen, ?M|Deac, ?B|Erigaisi|Arjun, ?E|Esipenko, ?A|Firouzja, ?A|Gukesh|Keymer, ?V|Nihal|Sarin, ?N|Praggnanandhaa|Van Foreest, ?J|Xiong, ?J"
PLAYER = re.compile(rb'^\[(?:White|Black) "((?:' + NAMES + rb')[^"]*)"', re.MULTILINE | re.IGNORECASE)
DATE = re.compile(rb'^\[Date "(\d{4})\.(\d\d|\?\?)', re.MULTILINE)


def wanted(game: bytes) -> bool:
    if not PLAYER.search(game):
        return False
    d = DATE.search(game)
    return bool(d) and (d[1] < b"2022" or (d[1] == b"2022" and d[2] <= b"09"))


def extract(archive: Path) -> str:
    found, rest = [], b""
    with subprocess.Popen(["tar", "-xOf", str(archive)], stdout=subprocess.PIPE) as p:
        while block := p.stdout.read(1 << 24):
            *whole, rest = re.split(rb"\n(?=\[Event )", rest + block)
            found += [g for g in whole if wanted(g)]
    if p.returncode:
        raise RuntimeError(f"tar failed on {archive}")
    found += [rest] if wanted(rest) else []
    out = Path("data/raw/manual") / f"peers_{archive.stem.removeprefix('LumbrasGigabase_')}.pgn"
    out.write_bytes(b"\n\n".join(g.strip() for g in found) + b"\n")
    names = Counter(n.decode("utf-8", "replace") for g in found for n in PLAYER.findall(g))
    return f"{archive.name}: {len(found)} games -> {out}\n  " + ", ".join(f"{n} {c}" for n, c in sorted(names.items()))


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(extract, sorted(Path("data/raw").glob("LumbrasGigabase_OTB_*.7z"))):
            print(line)
