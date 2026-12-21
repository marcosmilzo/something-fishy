# Lichess data and labels

## Open database ([database.lichess.org](https://database.lichess.org/), read 2026-12-21)
- Monthly, non-cumulative `.pgn.zst` files, one per variant. Standard rated: ≈8.4B games, ≈2.67 TB (figures from a summarised part of the page).
- `%clk` clock annotations since April 2017. About 6% of games carry `%eval` (Stockfish, White's POV).
- Separate exports: a position evaluation DB (`lichess_db_eval.jsonl.zst`, ≈419M positions with multi-PV evals) and puzzles. The eval DB could **save engine time** by looking up common positions.
- Licence: CC0 stated for the eval and puzzle exports. The page doesn't clearly state a licence for the standard game dumps, so we need to check.
- **No cheating labels or mention of marked accounts.** One known issue: some players played themselves in rated games (June 2020; before March 2016).

## Account status (empirical check, 2026-12-21)
The API docs page (lichess.org/api) refuses automated fetches, so we tested the public endpoint directly:
- `POST https://lichess.org/api/users` with 300 comma-separated usernames (text/plain) → 200 OK, 300 objects. No rate-limit headers were returned. **We still need a documented limit and a polite request rate.**
- Fields seen: `tosViolation: true` on **8 / 281** open accounts (~2.8%), from players in our Jan-2024 blitz/rapid sample.
- **19 / 300 (6%) accounts were closed** (`disabled: true`) and return no `tosViolation`, perfs or dates. Closed accounts are a big blind spot: cheaters may close their accounts, or Lichess may close them, so their label is **unknown**, not negative.

## Label design implications
- `tosViolation` ≠ engine use. It also covers sandbagging, boosting and other ToS breaches. Kaladin's commit history suggests Lichess filters cheat users by mark date. We can't see mark dates.
- A marked player did not necessarily cheat in every game. Unmarked does not mean clean: there are undetected cheaters, and accounts sampled soon after creation may be marked later. Marks accumulate after the fact, so **older months give more complete labels**.
- Proposed tiers: **positive** = `tosViolation` and the game shows elevated engine agreement for the player's rating; **weak positive** = `tosViolation`; **negative** = old, active, unmarked accounts with many games; **unknown** = closed accounts (excluded, or kept as unlabelled for PU learning).
