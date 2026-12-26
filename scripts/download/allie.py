"""Download Allie 2.2 (human move prediction with clocks, MIT): the plain model, 736 MB, checked against the published SHA-256, and its source code.

    uv run python scripts/download/allie.py

Into models/allie/ (gitignored). The .safetensors file is used, not the .pt one: it cannot contain code. The search files (Allie 2.2S) are left out.
"""

import hashlib
import subprocess
from pathlib import Path

import httpx

OUT, BASE = Path("models/allie"), "https://huggingface.co/yimingzhang/allie-2.2/resolve/main/"
OUT.mkdir(parents=True, exist_ok=True)
with httpx.Client(follow_redirects=True, timeout=60) as web:
    for name in ("README.md", "SHA256SUMS", "model.safetensors"):
        if (OUT / name).exists():
            continue
        with web.stream("GET", BASE + name) as r, open(OUT / "part", "wb") as f:
            r.raise_for_status()
            f.writelines(r.iter_bytes(1 << 20))
        (OUT / "part").rename(OUT / name)
want = {line.split()[-1].lstrip("*"): line.split()[0] for line in (OUT / "SHA256SUMS").read_text().splitlines() if line.strip()}
with open(OUT / "model.safetensors", "rb") as f:
    got = hashlib.file_digest(f, "sha256").hexdigest()
print("model.safetensors", "matches the published checksum" if got == want.get("model.safetensors") else f"DOES NOT MATCH: {got}")
if not (OUT / "code").exists():
    subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/y0mingzhang/allie.git", str(OUT / "code")], check=True)
print("code at commit", subprocess.run(["git", "-C", str(OUT / "code"), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip())
