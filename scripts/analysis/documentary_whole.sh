#!/bin/bash
# The entire film as one video (documentary_whole.swift), three parts at a time. Needs the "documentary-replay" server on port 8018.
#
#   bash scripts/analysis/documentary_whole.sh                 # everything, made new
#   bash scripts/analysis/documentary_whole.sh 11 title        # only these parts, then joined again
set -e
cd "$(dirname "$0")/../.."
swiftc -O scripts/analysis/documentary_whole.swift -o data/film/whole_maker 2>/dev/null
PARTS="${*:-13 12 2 title 10 11 4 5 0b 1 3 6 7 8 credits}"      # the longest first
for p in $PARTS; do [ "$p" = title ] && echo "title" || echo "chapter $p"; done | xargs -P 3 -L 1 data/film/whole_maker
data/film/whole_maker join
