#!/usr/bin/env bash
# Chess.com's "Hans Niemann Report" (Oct 2022), from the Google Drive file embedded in Chess.com's own post:
# https://www.chess.com/blog/CHESScom/hans-niemann-report
set -euo pipefail
out="$(cd "$(dirname "$0")/../.." && pwd)/docs/literature/papers/chesscom-niemann-report-2022.pdf"
[ -f "$out" ] || curl -fsSL -o "$out" "https://drive.usercontent.google.com/download?id=11IokKgTVSXdpYEzAuyViIleSZ_2wl0ag&export=download&confirm=t"
file "$out"; ls -l "$out"; shasum -a 256 "$out"

# FIDE Ethics & Disciplinary Commission, Case 2/2023 (Dec 2023), linked from
# https://www.fide.com/decision-on-the-magnus-carlsen-hans-niemann-case/
out="$(dirname "$out")/fide-edc-carlsen-niemann-2023.pdf"
[ -f "$out" ] || curl -fsSL -A "Mozilla/5.0" -o "$out" "https://ethics.fide.com/wp-content/uploads/2023/12/Decision_Case_2_2023_final_final.pdf"
file "$out"; shasum -a 256 "$out"
