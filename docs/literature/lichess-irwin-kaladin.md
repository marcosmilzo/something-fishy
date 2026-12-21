# Lichess: Irwin and Kaladin

Sources: [lichess-org/irwin](https://github.com/lichess-org/irwin), [lichess-org/kaladin](https://github.com/lichess-org/kaladin), [kaladin doc/lost_commits.txt](https://github.com/lichess-org/kaladin/blob/main/doc/lost_commits.txt). Read 2026-12-21.

## Irwin
- **What it is:** README: "the AI that learns cheating patterns, marks cheaters, and assists moderators". Successor to "cheatnet"; forked from clarkerubber/irwin.
- **Status:** README notice says it is no longer accepting PRs or issues and no further development is planned.
- **Inputs:** Stockfish analysis of a game's available PVs (default 4.5M nodes per position). There is no explicit feature list.
- **Model:** TensorFlow; default weight files `basicGame.h5`, `analysedGame.h5`. Architecture not documented in the README.
- **Labels / data / metrics:** not stated. The README says only to "analyse a few hundred players" to train.
- **Licence:** AGPL-3.0.

## Kaladin
- **What it is:** "Machine learning tool aimed at automating cheat detection on Lichess using insights". It uses aggregated per-player *insights* (Lichess's statistics pages), not per-move engine analysis.
- **Model:** "CNNs on Keras/TensorFlow" (README).
- **Inputs (indirect evidence only):** commit messages in `lost_commits.txt` mention material, movetime, blur, phase, result and time variance.
- **Labels (indirect):** commit messages mention "legit and cheat users collections" and filtering by "cheatmark date". So labels appear to be moderator marks, with games restricted relative to the mark date.
- **Data / metrics:** not public. Git history was expunged on open-sourcing "to ensure that user data was not made public".
- **Licence:** AGPL-3.0.

## Relevance to us
- Both rely on moderator marks as labels, the same signal we can get from the public API (`tosViolation`, see [lichess-data-and-labels.md](lichess-data-and-labels.md)).
- "Filter by cheatmark date" is the label-noise mitigation we planned. We can't see mark dates through the public API, so we need a proxy (e.g. last game played, or a rating trajectory break).
- Kaladin's input set points to cheap non-engine features: move time, time variance, and **blur** (window focus loss). Blur is not in the public dumps.
- Neither repo publishes metrics, so there is no numeric baseline to compare against. We'd have to re-implement them.
