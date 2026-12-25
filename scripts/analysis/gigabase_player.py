"""Take one player's games out of the Lumbra's Gigabase archives, without unpacking them to disk.

    uv run python scripts/analysis/gigabase_player.py            # Niemann, all data/raw/LumbrasGigabase_OTB_*.7z

Archives: https://lumbrasgigabase.com/en/download-area-en/ (by Michael Jansen, CC BY-NC 4.0, downloaded by hand).
Writes data/raw/manual/gigabase_<archive>.pgn, which niemann_games_coverage.py reads. macOS's own tar opens .7z files.
"""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLAYER = re.compile(rb'^\[(?:White|Black) "Niemann, ?H', re.MULTILINE | re.IGNORECASE)


def extract(archive: Path) -> str:
    found, games, size, rest = [], 0, 0, b""
    with subprocess.Popen(["tar", "-xOf", str(archive)], stdout=subprocess.PIPE) as p:
        while block := p.stdout.read(1 << 24):
            size += len(block)
            *whole, rest = re.split(rb"\n(?=\[Event )", rest + block)
            games += len(whole)
            found += [g for g in whole if PLAYER.search(g)]
    if p.returncode:
        raise RuntimeError(f"tar failed on {archive}")
    games += 1
    found += [rest] if PLAYER.search(rest) else []
    out = Path("data/raw/manual") / f"gigabase_{archive.stem.removeprefix('LumbrasGigabase_')}.pgn"
    out.write_bytes(b"\n\n".join(g.strip() for g in found) + b"\n")
    return f"{archive.name}: {games:,} games, {size / 1e9:.1f} GB unpacked, {len(found)} of his -> {out}"


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(extract, sorted(Path("data/raw").glob("LumbrasGigabase_OTB_*.7z"))):
            print(line)
