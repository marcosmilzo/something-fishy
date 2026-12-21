"""Report download sizes of the external sources we want, vs free disk space.

    uv run python scripts/analysis/external_sizes.py
"""

import base64
import json
import re
import shutil
import subprocess
from collections import defaultdict

import httpx

GITHUB = ["mlab-1/ChessForensics", "MaksymSakundiak/chess-anti-cheat", "0x64RT/lichess_tosViolation_dataset"]
HF = ["mauricett/lichess_sf", "shermansiu/lichess_games"]


def gb(n: float) -> str:
    return f"{n / 1e9:,.2f} GB"


def gh_json(path: str) -> dict:
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout)


def lfs_size(repo: str, path: str) -> int | None:
    """Real size of a Git LFS file, read from its pointer ("size <bytes>")."""
    content = base64.b64decode(gh_json(f"repos/{repo}/contents/{path}")["content"]).decode("utf-8", "replace")
    m = re.search(r"^size (\d+)$", content, re.MULTILINE) if content.startswith("version https://git-lfs") else None
    return int(m.group(1)) if m else None


def main() -> None:
    print("free disk:", gb(shutil.disk_usage(".").free))
    for repo in GITHUB:
        meta = gh_json(f"repos/{repo}")
        blobs = [t for t in gh_json(f"repos/{repo}/git/trees/HEAD?recursive=1")["tree"] if t["type"] == "blob"]
        for b in blobs:  # LFS pointers are ~130 bytes; replace with the real size
            if b.get("size", 0) < 200 and not b["path"].startswith("."):
                b["size"] = lfs_size(repo, b["path"]) or b.get("size", 0)
        total = sum(b.get("size", 0) for b in blobs)
        big = sorted(blobs, key=lambda t: -t.get("size", 0))[:3]
        print(f"\n[github] {repo}: {gb(total)} incl. LFS ({meta['size'] / 1e3:,.1f} MB git), {len(blobs)} files; largest:",
              ", ".join(f"{b['path']} ({b.get('size', 0) / 1e6:,.1f} MB)" for b in big))
    c = httpx.Client(timeout=120, follow_redirects=True)
    for ds in HF:
        # paths-info via the tree API (recursive) gives per-file sizes, incl. LFS
        files, url = [], f"https://huggingface.co/api/datasets/{ds}/tree/main?recursive=true&expand=false"
        while url:
            r = c.get(url)
            r.raise_for_status()
            files += [f for f in r.json() if f["type"] == "file"]
            nxt = r.links.get("next", {}).get("url")
            url = nxt
        total = sum(f.get("size", 0) for f in files)
        by_top: dict[str, int] = defaultdict(int)
        for f in files:
            parts = f["path"].split("/")
            # group by folder (two levels if the first is a generic container like fen/ or pgn/)
            key = "/".join(parts[:2]) if len(parts) > 2 else parts[0]
            year = re.search(r"(20\d\d)", key)
            by_top[year.group(1) if year and len(parts) == 2 else key] += f.get("size", 0)
        print(f"\n[hf] {ds}: {len(files)} files, total {gb(total)}")
        for k, v in sorted(by_top.items(), key=lambda kv: kv[0])[:20]:
            print(f"   {k}: {gb(v)}")


if __name__ == "__main__":
    main()
