#!/usr/bin/env bash
# Fetch Lichess's public anti-cheating code (AGPL-3.0) into data/external/lichess/ (gitignored).
#   irwin, kaladin: complete, Python, with trained weights.
#   lila: only the Scala modules that flag players and act on the result.
set -euo pipefail
dest="$(cd "$(dirname "$0")/../.." && pwd)/data/external/lichess"
mkdir -p "$dest"
for repo in irwin kaladin; do
  [ -d "$dest/$repo" ] || git clone -q --depth 1 "https://github.com/lichess-org/$repo.git" "$dest/$repo"
done
if [ ! -d "$dest/lila" ]; then
  git clone -q --depth 1 --filter=blob:none --sparse https://github.com/lichess-org/lila.git "$dest/lila"
  git -C "$dest/lila" sparse-checkout set modules/evaluation modules/irwin modules/mod modules/report modules/fishnet modules/game/src/main modules/analyse/src/main modules/evaluation modules/tree/src/main
fi
for repo in irwin kaladin lila; do echo "$repo $(git -C "$dest/$repo" rev-parse HEAD)"; done
du -sh "$dest"/*
