# Lichess data and labels

## Open database ([database.lichess.org](https://database.lichess.org/), read 2026-12-21)
- Monthly, non-cumulative `.pgn.zst` files, one per variant. Standard rated: ≈8.4B games, ≈2.67 TB (figures from a summarised part of the page).
- `%clk` clock annotations since April 2017. About 6% of games carry `%eval` (Stockfish, White's POV).
- Separate exports: a position evaluation DB (`lichess_db_eval.jsonl.zst`, ≈419M positions with multi-PV evals) and puzzles. The eval DB could **save engine time** by looking up common positions.
- Licence: "Database exports are released under the Creative Commons CC0 license." This is a site-wide statement; the Standard section itself has no separate licence line.
- **No cheating labels or mention of marked accounts.** One known issue: some players played themselves in rated games (June 2020; before March 2016).

## Account status
Official spec: [lichess-org/api `lichess-api.yaml`](https://raw.githubusercontent.com/lichess-org/api/master/doc/specs/lichess-api.yaml) (`tags/users/api-users.yaml`, `schemas/User.yaml`), read 2026-12-21.
- `POST /api/users`: "Get up to 300 users by their IDs" (text/plain, comma-separated). Rate limit: "10,000 users every 10 minutes, and 150,000 every day, when the request is authenticated. Fewer when the request is anonymous." → **use a personal API token** and space requests ≥ 1 minute per 10k users.
- Global rule: "Only make one request at a time"; on HTTP 429, wait at least one minute.
- `User.tosViolation` (bool): "only appears if a user's account is marked for the violation of Lichess TOS". `User.disabled` (bool): "only appears if a user's account is closed". There is **no endpoint giving the mark or closure date**; only `createdAt` and `seenAt`.
- `GET /api/users/status` (≤100 ids) has no ToS/closed fields.

Empirical check on our Jan-2024 sample (2026-12-21), one anonymous request of 300 users → 200 OK:
- Fields seen: `tosViolation: true` on **8 / 281** open accounts (~2.8%), from players in our Jan-2024 blitz/rapid sample.
- **19 / 300 (6%) accounts were closed** (`disabled: true`) and return no `tosViolation`, perfs or dates. Closed accounts are a big blind spot: cheaters may close their accounts, or Lichess may close them, so their label is **unknown**, not negative.

## Label design implications
- `tosViolation` ≠ engine use. It also covers sandbagging, boosting and other ToS breaches. Kaladin's commit history suggests Lichess filters cheat users by mark date. We can't see mark dates.
- A marked player did not necessarily cheat in every game. Unmarked does not mean clean: there are undetected cheaters, and accounts sampled soon after creation may be marked later. Marks accumulate after the fact, so **older months give more complete labels**.
- `seenAt` (last seen) is the only time hint for a marked account. **To verify empirically:** whether marked accounts keep appearing in later rated dumps. If they stop, an account's last rated game in the dumps is a lower bound on its mark date, so games in the N weeks before it give a proxy for the "near the mark date" filter.
- Account age matters: Chess.com reports ~40% of closed cheaters are ≤2 weeks old ([chesscom-fair-play.md](chesscom-fair-play.md)). Keep account age at game time as a feature and stratify by it, rather than restricting negatives to old accounts only.
- **Tiers under discussion, do not build on them yet** (the "positive" tier is circular, see `docs/NEXT.md`): **positive** = `tosViolation` and the game shows elevated engine agreement for the player's rating; **weak positive** = `tosViolation`; **negative** = old, active, unmarked accounts with many games; **unknown** = closed accounts (excluded, or kept as unlabelled for PU learning).

## Can precomputed evals replace Stockfish? (measured 2026-12-21)
Script: `scripts/analysis/eval_db_coverage.py`. Lichess cloud-eval lookups for every position of 12 random Jan-2024 blitz/rapid games; the run stopped on HTTP 429 after 643 positions.

| Plies | Positions | In eval DB |
|---|---|---|
| 1–10 | 97 | 99% |
| 11–20 | 90 | 38% |
| 21–30 | 90 | 2% |
| 31–60 | 232 | 0% |
| 61+ | 134 | 4% |

Overall 21%, almost all of it in the opening. Openings are the least informative part for cheat detection (Regan skips turns 1–8), so **the eval DB can only serve as an opening cache; Stockfish is still needed from about move 10 onwards.**

Embedded `%eval` (script: `scripts/analysis/embedded_eval_share.py`): 221 / 2000 sample games (11.1%) carry evals. They're single-line (no multi-PV, so no top-k rank or Regan probabilities), and they're a **non-random subset**: games where someone requested computer analysis, or that Lichess analysed itself because they looked suspicious (measured in [lichess-irwin-kaladin.md](lichess-irwin-kaladin.md)). In our sample, rapid makes up 33% of those games vs 19% of the rest. Don't use them as a free shortcut for the whole dataset. Use them only as a cross-check of our own Stockfish values.
