#!/bin/zsh
# How do I watch my own opening running into the intro? Double-click: starts the small local server if it is not running (YouTube refuses pages opened as files), then opens the page.
cd "$(dirname "$0")/.." || exit 1
page=http://localhost:8018/documentary_intro.html
if ! curl -sf -o /dev/null "$page"; then
  nohup python3 -m http.server 8018 --bind 127.0.0.1 --directory docs/post >/dev/null 2>&1 &
  for i in {1..20}; do curl -sf -o /dev/null "$page" && break; sleep 0.25; done
fi
open "$page?opening"
