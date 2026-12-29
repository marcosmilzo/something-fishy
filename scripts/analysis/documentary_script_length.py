"""How long is each part of the documentary's script when read aloud? docs/post/documentary_script.md

    uv run python scripts/analysis/documentary_script_length.py

Counts only the spoken lines (those starting with ">"), without notes in brackets or stage directions. The speed is an assumption, not measured:
140 words a minute, calm reading; pauses, pictures and live reactions come on top.
"""

import re
from pathlib import Path

SCRIPT, SPEED = Path("docs/post/documentary_script.md"), 140

part, words = "", {}
for line in SCRIPT.read_text().splitlines():
    if line.startswith("## "):
        part = line[3:]
    elif line.startswith(">"):
        said = re.sub(r"\*\*\[.*?\]\*\*|\*\(.*?\)\*", "", line[1:])
        words[part] = words.get(part, 0) + len(re.findall(r"[\w’']+", said))
for name, n in words.items():
    print(f"{name:45} {n:5} words  {n / SPEED:4.1f} min")
print(f"{'together (both endings counted)':45} {sum(words.values()):5} words  {sum(words.values()) / SPEED:4.1f} min")
