#!/usr/bin/env bash
# Download Maia-1 lc0 weights (CSSLab, https://github.com/CSSLab/maia-chess) into models/maia/.
set -euo pipefail
dest="$(dirname "$0")/../models/maia"
mkdir -p "$dest"
for elo in 1100 1200 1300 1400 1500 1600 1700 1800 1900; do
  f="maia-${elo}.pb.gz"
  [ -f "$dest/$f" ] && continue
  curl -fsSL -o "$dest/$f" "https://github.com/CSSLab/maia-chess/releases/download/v1.0/$f"
  echo "got $f"
done
