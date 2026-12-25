# How Lichess handles cheating (read from its code, 2026-12-25)

Code: [lila](https://github.com/lichess-org/lila) (the site, Scala, commit `be9e03bad3b2`), [Irwin](https://github.com/lichess-org/irwin) (Python, `51f483fb1333`),
[Kaladin](https://github.com/lichess-org/kaladin) (Python, `c34fd8cdd5a4`). All AGPL-3.0. Fetch with `scripts/download/lichess_anticheat.sh`.
This replaces the note of 2026-12-21, which was based on the READMEs only.

Three independent detectors feed one decision: mark the account, report it to a human moderator, or do nothing.

## 0. Which games get analysed (`modules/mod/AssessApi.scala`)
Rated, non-correspondence games of 36 to 95 plies are sent to Stockfish when one of these holds, checked in this order:
- the winner was rated 250+ points lower;
- a player had even move times and no fast moves (variation under 0.47, or under 0.53 half of the time);
- a hold alert (suspected bot);
- then 70% of the remaining bullet games are dropped;
- a player left the browser window on 70%+ of the moves ("blurs");
- the winner recently gained 80+ rating points;
- the winner has under 40 games at that speed (75% of the time).

Blitz or slower games with a titled player are always analysed.

**This biases public data.** Measured on 20,000 rapid games of Nov 2025 (`scripts/analysis/lichess_rules_on_sample.py`), share of games
that already carry `%eval`:

| Games of 36 to 95 plies | Already analysed | 95% interval | n |
|---|---:|---|---:|
| Very even move times | 71% | 60–80% | 73 |
| Winner 250+ points lower | 54% | 40–68% | 46 |
| Neither | 21% | 20–22% | 13,214 |

So pre-analysed games over-represent suspicious play. We must analyse a random sample ourselves.

## 1. Per-game rules (`modules/evaluation`)
Eight yes/no flags per player and game:

| Flag | Rule | In public data? |
|---|---|---|
| High accuracy | average loss under 25 centipawns (bullet), 20 (blitz), 15 (rest) | yes, if analysed |
| Always ahead | never worse than −1.00 | yes, if analysed |
| High / moderate blurs | over 90% / 70% of moves, or 11 / 8 out of 12 in a row | **no** |
| Very even times | variation under 0.25, or under 0.14 over 14 moves | yes, whole seconds only |
| Fairly even times | variation under 0.40 | yes |
| No fast moves | at most 5% + 2 moves under 0.5 s | roughly |
| Hold alert | suspected bot | **no** |

A fixed table turns them into five verdicts. "Cheating" needs two signals of different kinds: accuracy + blurs, accuracy + very even times,
or blurs + very even times. Accuracy alone is at most "unclear". The verdict drops a step if the player did not win.

Over the last 100 assessed games, an untitled player is marked automatically with a weighted sum of 3+ "cheating" games (or 6+ including "likely") that
is also 8% (16%) of the games. Bullet and blitz count 1.25, rapid 1, classical 0.6; very even times count 1.6 times more.

## 2. Irwin (looks at moves)
- Up to 20 recent rated games from the last 6 months (15 of them already analysed, if available). Stockfish, 5 lines, 4.5M nodes per position by default.
- 13 numbers per move plus the piece type: move rank, how many moves were about as good, win chances, time against the player's average, distance to the next
  better and worse move, loss, number of legal moves, capture, and similar. First 60 moves.
- Convolution + LSTM network giving a score per move and per game. Trained weights are in the repo.
- The player's score is the average of their top 15% of games, capped at 62 if no game exceeds 80, and usually at 92.
- **Its "filtered" training keeps only cheaters' games that Irwin itself already scored high.** This is the circular label we want to avoid.
- No longer developed ("necessary changes to keep the lights on").

## 3. Kaladin (looks at habits)
- Needs about 1,000 moves of blitz or rapid within 6 months.
- 26 summary tables, all about **move time, time variation, blurs, opponent rating and rating gain**, split by game phase, material, piece, result and date.
- **The published models use no engine evaluation at all** (`use_eval = 0`; the input list is in `insights_location_dct.pkl`).
- 10 of the 26 tables involve blurs, which we cannot rebuild from public games.
- Training labels: accounts created July 2019 to June 2021. Cheaters are accounts marked "engine" by a moderator or system, using the 6 months **before the mark date**.
  Honest ones are open, recently active, and not marked as engine, boost or alt.
- Explains each decision with the three tables that mattered most (SHAP).

## 4. Safeguards
- Titled players are never marked automatically; they go to a moderator.
- No automatic mark if a moderator already removed one, or closed two automatic reports on that player.
- Irwin's and Kaladin's thresholds are live settings. The public default (101) means "off"; the real values are not public.
- No accuracy or false-positive figures are published.

## Python version
Irwin and Kaladin are already Python, though tied to old TensorFlow code and MongoDB. The per-game rules (section 1) were Scala; they are now in
`src/fishy/baselines/lichess_rules.py`, checked against Lichess's own 8 move-time test cases.
Because they derive from AGPL code, **that file and its test are AGPL-3.0**: anyone we distribute it to must get the source under the same terms.

Run on 6,838 player-games that had evaluations (Nov 2025 rapid): 96.6% not cheating, 3.0% unclear, 0.1% likely, 0.1% cheating.
Without blurs, the rules almost never fire on public data, so they are a weak baseline by construction. This is not a measure of how well Lichess does.

## What it means for us
1. **Marked accounts are partly the output of these systems.** A detector trained on them can end up learning Lichess's rules, especially about timing.
2. Combining different kinds of evidence is what Lichess trusts. Accuracy alone never marks anyone.
3. Timing habits deserve their own model next to engine agreement.
