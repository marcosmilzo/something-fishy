#!/bin/bash
# Question: how do the owner's three pieces on camera look and sound, each on its own (opening, end of chapter 11, before the credits)?
#
#   bash scripts/analysis/documentary_pieces.sh voice          # cleans the sound of the three chosen takes, one after the other (they share one folder)
#   bash scripts/analysis/documentary_pieces.sh picture        # then cuts out the person and puts them over the film's water, all three at once
#   bash scripts/analysis/documentary_pieces.sh closer         # the same with the person bigger: documentary/video/closer_*.mp4; "closer 14" makes only that video
#
#   bash scripts/analysis/documentary_pieces.sh room           # as "closer", with the real room behind, nothing cut out: documentary/video/room_*.mp4
#
# Before it: documentary_sync.py for each pair; its voice.wav and sync.json lie in data/film/camera/v14, v15, v16.
# Chosen: the last take of each. Columns: video, name, camera seconds from and to, quiet voice seconds, brighter, to the right, pixels down and how much closer (for "closer"; the opening is matched to the other two with documentary_face_match.swift, its light is for both).
# Writes documentary/video/piece_*.mp4 (local only). Replaces only its own files.
set -e
cd "$(dirname "$0")/../.."
D=data/film/camera
LIST="14 piece_1_opening 32.25 40.45 26.2-27.5 0.48 -8 107 1.204
15 piece_2_end_of_chapter_11 67.11 78.40 76.3-77.3 0.65 42 184 1.35
16 piece_3_before_the_credits 17.88 21.23 14.2-16.3 0.7 24 271 1.35"
if [ "$1" = voice ]; then
  while read -r v name from to quiet ev right down zoom; do
    echo "== $name"
    cp $D/v$v/voice.wav $D/v$v/camera.wav $D/v$v/sync.json $D/
    data/film/isolate $D/voice.wav $D/voice_isolated.wav 100 > /dev/null
    uv run python scripts/analysis/documentary_denoise.py "$quiet"
    uv run python scripts/analysis/documentary_clean.py
    uv run python scripts/analysis/documentary_voice.py "$from" "$to" voice_clean.wav
    cp $D/voice_ready.m4a $D/v$v/
  done <<< "$LIST"
else
  swiftc -O scripts/analysis/documentary_camera.swift -o data/film/camera_piece
  while read -r v name from to quiet ev right down zoom; do
    case "$1" in closer|room) name=$1_${name#piece_};; *) down=0; zoom=1;; esac; last=; [ "$1" = room ] && last=room
    [ -n "$2" ] && [ "$2" != "$v" ] && continue
    mkdir -p $D/v$v/out
    data/film/camera_piece documentary/video/DO010300$v.MP4 data/film/water/01_two_moves.mp4 $D/v$v/voice_ready.m4a "$from" "$to" $D/v$v/out/$name.mp4 alone "$ev" "$right" $zoom "$down" $last && cp $D/v$v/out/$name.mp4 documentary/video/$name.mp4 &
  done <<< "$LIST"
  wait
fi
