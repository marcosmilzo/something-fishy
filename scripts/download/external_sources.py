"""Download external sources into data/external/ (gitignored).

Repos are shallow-cloned (code is NOT executed). Large files are verified by SHA-256.
A file packed afterwards with scripts/pack_checked.sh (FILE.zst) counts as present: its unpacked content is verified.

    uv run python scripts/download/external_sources.py            # all
    uv run python scripts/download/external_sources.py chessforensics tosviolation
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import httpx
import zstandard
from tqdm import tqdm

OUT = Path("data/external")

REPOS = {
    "chessforensics": "https://github.com/mlab-1/ChessForensics.git",
    "maksym-anti-cheat": "https://github.com/MaksymSakundiak/chess-anti-cheat.git",
}
FILES = {
    "tosviolation": {
        # Git LFS object served by GitHub's media host
        "url": "https://media.githubusercontent.com/media/0x64RT/lichess_tosViolation_dataset/main/"
               "lichess_db_standard_rated_2026-05_flagged_games.pgn",
        "dest": "0x64RT-tosviolation/lichess_db_standard_rated_2026-05_flagged_games.pgn",
        "sha256": "550479e2dfa7f02c05e04c76aceee0da9fb3c0e3e50ac2fb05f680ac0476638a",  # from its README
        "size": 994_875_835,
    },
}


def clone(name: str, url: str) -> None:
    dest = OUT / name
    if dest.exists():
        print(f"[skip] {name}: {dest} exists")
        return
    subprocess.run(["git", "clone", "--depth", "1", "--quiet", url, str(dest)], check=True,
                   env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
    rev = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    (dest / ".source-revision").write_text(f"{url}\n{rev}\n")
    print(f"[ok] {name}: {url} @ {rev[:10]}")


def sha256(path: Path) -> str:
    """Checksum of the content; a .zst file is unpacked on the way."""
    h = hashlib.sha256()
    with open(path, "rb") as raw, (zstandard.ZstdDecompressor().stream_reader(raw, read_across_frames=True) if path.suffix == ".zst" else raw) as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(name: str, spec: dict) -> None:
    dest = OUT / spec["dest"]
    if dest.exists() and dest.stat().st_size == spec["size"] and sha256(dest) == spec["sha256"]:
        print(f"[skip] {name}: already downloaded and verified")
        return
    packed = dest.with_name(dest.name + ".zst")
    if packed.exists() and sha256(packed) == spec["sha256"]:
        print(f"[skip] {name}: present as {packed.name}, unpacked content verified")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT).free < spec["size"] * 1.2:
        sys.exit(f"not enough free disk for {name}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with httpx.stream("GET", spec["url"], follow_redirects=True, timeout=60) as r:
        r.raise_for_status()
        with open(tmp, "wb") as fh, tqdm(total=spec["size"], unit="B", unit_scale=True, desc=name) as bar:
            for chunk in r.iter_bytes(1 << 20):
                fh.write(chunk)
                bar.update(len(chunk))
    digest = sha256(tmp)
    if digest != spec["sha256"]:
        tmp.unlink()
        sys.exit(f"[FAIL] {name}: sha256 {digest} != expected {spec['sha256']}")
    tmp.rename(dest)
    print(f"[ok] {name}: {dest} ({dest.stat().st_size:,} bytes, sha256 verified)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help=f"subset of: {', '.join([*REPOS, *FILES])}")
    args = ap.parse_args()
    names = args.names or [*REPOS, *FILES]
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        if n in REPOS:
            clone(n, REPOS[n])
        elif n in FILES:
            fetch(n, FILES[n])
        else:
            sys.exit(f"unknown source {n}")


if __name__ == "__main__":
    main()
