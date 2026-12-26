"""Two of our PDFs were flagged for active content: what is it exactly? Prints the objects, opens nothing.

    uv run python scripts/analysis/pdf_active.py
"""

import re
import zlib
from pathlib import Path

for name in ("fide-edc-carlsen-niemann-2023", "chesscom-niemann-report-2022"):
    raw = Path(f"docs/literature/papers/{name}.pdf").read_bytes()
    parts = [raw]
    for m in re.finditer(rb"stream\r?\n", raw):
        try:
            parts.append(zlib.decompressobj().decompress(raw[m.end():], 5_000_000))
        except zlib.error:
            continue
    print("\n##", name)
    for p in parts:
        for m in list(re.finditer(rb"/(JavaScript|JS|Launch|EmbeddedFile|RichMedia|SubmitForm|ImportData)\b", p))[:6]:
            print("  ", m.group(1).decode(), "|", p[max(0, m.start() - 120):m.end() + 200])
