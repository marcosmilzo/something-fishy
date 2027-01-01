#!/bin/bash
# The entire film as one video, the short version (the long one of 1 January 2027, with the seven ideas and the machine room, is documentary/video/something-fishy_long.mp4) (documentary_whole.swift), three parts at a time. Needs the "documentary-replay" server on port 8018.
#
#   bash scripts/analysis/documentary_whole.sh                 # everything, made new
#   bash scripts/analysis/documentary_whole.sh 11 title        # only these parts, then joined again
#   bash scripts/analysis/documentary_whole.sh join            # only the sound of the clips and the joining
set -e
cd "$(dirname "$0")/../.."
swiftc -O scripts/analysis/documentary_whole.swift -o data/film/whole_maker 2>/dev/null
[ "$1" = join ] && PARTS= || PARTS="${*:-13 12 2 title 10 11 4 5 0b 1 3 7 8 credits}"      # the longest first
[ -n "$PARTS" ] && for p in $PARTS; do [ "$p" = title ] && echo "title" || echo "chapter $p"; done | xargs -P 3 -L 1 data/film/whole_maker
uv run python scripts/analysis/documentary_clips_level.py
data/film/whole_maker join
