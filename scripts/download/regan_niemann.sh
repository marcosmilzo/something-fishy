#!/usr/bin/env bash
# Ken Regan's published screening results for Niemann (small text files) -> data/external/regan_niemann/ (gitignored)
# Source: https://cse.buffalo.edu/~regan/chess/fidelity/data/Niemann/
set -euo pipefail
base="https://cse.buffalo.edu/~regan/chess/fidelity/data/Niemann/"
dest="$(cd "$(dirname "$0")/../.." && pwd)/data/external/regan_niemann"
mkdir -p "$dest"
curl -fsSL -A "Mozilla/5.0" -o "$dest/index.html" "$base"
sed 's/<[^>]*>/ /g' "$dest/index.html" | grep -vE '^\s*$'
for f in ReadMe.txt NiemannROI.txt; do curl -fsSL -A "Mozilla/5.0" -o "$dest/$f" "$base$f"; sleep 1; done
wc "$dest"/*.txt
