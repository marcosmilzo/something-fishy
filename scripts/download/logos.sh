#!/bin/zsh
# The logos of Chess.com and Lichess for the film, from their own pages. Stay local (gitignored).
#
#   zsh scripts/download/logos.sh          # then: python3 ~/.claude/hooks/download_guard.py check data/external/logos
#
# Chess.com: "Chess.com logo", the one with light letters for dark backgrounds ("negative" there means dark letters), from https://www.chess.com/article/view/chess-com-brand-resources, offered for use in content.
#   Rules (https://support.chess.com/en/articles/8709017): do not change it, do not look sponsored or endorsed, not in content that explains how to cheat.
# Lichess: the white logo from its Streamer Kit. Rule (COPYING.md of lila): "Only use to refer to lichess.org".
set -e
cd "$(dirname "$0")/../.."
mkdir -p data/external/logos
curl -fsS -o data/external/logos/chesscom.png https://images.chesscomfiles.com/uploads/v1/images_users/tiny_mce/Wind/phpj5m64df058h63fznrZf.png
curl -fsS -o data/external/logos/lichess.svg "https://raw.githubusercontent.com/lichess-org/files/refs/heads/lichess/Streamer%20Kit/lichesslogowhite.svg"
ls -l data/external/logos
