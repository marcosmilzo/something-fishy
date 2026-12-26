"""What are Lichess's own rules and speed for exporting the games of one player? Prints that part of their public API description.

    uv run python scripts/analysis/lichess_games_limits.py > data/analysis/lichess_games_limits.txt
"""

import httpx

r = httpx.get("https://raw.githubusercontent.com/lichess-org/api/master/doc/specs/tags/games/api-games-user-username.yaml", follow_redirects=True, timeout=30)
print(r.status_code)
print(r.text[:9000])
