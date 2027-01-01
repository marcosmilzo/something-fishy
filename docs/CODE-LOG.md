# Code log

Every script and module we wrote, what question it answers, and where its result is. **Look here before writing new code.**
`tests/test_code_log.py` fails if a file is missing. Each file's first lines give the exact command.

## The big tools and their status
| Tool | Role | Status (2026-12-25) |
|---|---|---|
| Stockfish | Strongest move and evaluation; every detector needs it | Working |
| lc0 | Planned as second engine | Installed; its strong network not added (it ran Maia-1 until 2026-12-26) |
| Allie, Maia-3 (older: Maia-2, Otter) | How likely a human of this rating plays a move | All working. Blitz: Allie is right up to 2399; from there it needs its correction layer, Maia-3 needs it everywhere. Maia-1 deleted |
| Lichess rules (step 1) | Flags single games | Our Python version works; no window-leaving data, so weaker than the original |
| Irwin (step 2), Kaladin (step 3) | Lichess's neural networks | Their code and weights are on disk; **never run**. Kaladin needs window-leaving data for 10 of 26 inputs |
| Strength Score reconstruction | Chess.com-like baseline | Rebuilt as our own formula; explains 73 to 74% of their published scores, 12 players (`docs/strength-score.md`) |
| Regan's method | Classic statistical baseline | Rebuilt from his papers in `baselines/regan.py`; his own code is not public |
| ChessForensics | Per-move evidence | Our own version from the paper's equations in `baselines/move_evidence.py`; their code has no licence and is not copied |

## Library (`src/fishy/`)
| File | What it does |
|---|---|
| `ingest/lichess_dump.py` | Streams and filters games from a monthly Lichess dump |
| `features/engine.py` | Stockfish numbers for each move |
| `features/human.py` | Maia-3 move probabilities for one position, locked in; Maia-1 for old tests |
| `features/otter.py` | Otter move probabilities, with clock and history |
| `models/correction.py` | Correction layer: makes a human model's chances hold for this rating and clock (`docs/correction-layer.md`) |
| `models/human_evidence.py` | Move evidence with a human model: chance with help against honest chance (`docs/human-evidence.md`) |
| `label/trusted.py` | Whom we trust as honest (`docs/correction-layer.md`) |
| `eval/patterns.py` | Corrections for looking at many patterns at once (`docs/patterns.md`) |
| `features/choices.py` | Engine values of the options a player had (shared by the next two) |
| `baselines/regan.py` | Regan's choice model, z-tests and performance rating |
| `baselines/move_evidence.py` | Evidence added up move by move (ChessForensics' method) |
| `baselines/lichess_rules.py` | Lichess's rule-based flags in Python (AGPL-3.0) |

## Tools and downloads
| File | What it does |
|---|---|
| `scripts/sample_lichess.py` | Takes a sample of games from a month (`--speeds`, `--n`) |
| `scripts/run_after.sh` | Runs a command when a running program has ended |
| `scripts/wait_until_idle.py` | From 19:00, says when the Mac is free for a long search, or that someone is using it and must be asked first |
| `scripts/position_facts.py` | Measured facts about one position (used by the chess-pro skill) |
| `scripts/download_maia.sh`, `scripts/download_otter.sh` | Model weights |
| `scripts/download/logos.sh` | The logos of Chess.com and Lichess for the film, with the rules for using them |
| `scripts/download/external_sources.py` | Outside repositories and datasets, with checksums |
| `scripts/download/lichess_anticheat.sh` | Irwin, Kaladin and Lichess's flagging code |
| `scripts/download/niemann_report.sh` | Niemann report and FIDE decision (PDF) |
| `scripts/download/niemann_games.py` | Niemann's games from Lichess's broadcast archive |
| `scripts/download/otb_master_games.py` | Honest masters' classical games, the comparison group |
| `scripts/download/regan_niemann.sh` | Ken Regan's screening scores for Niemann's events |

## Analyses (`scripts/analysis/`)
| Date | File | Question | Result |
|---|---|---|---|
| Dec 21 | `github_survey.py`, `fetch_readmes.py` (lists: `github_detection_repos.txt`, `github_followup_repos.txt`) | What exists on GitHub? | `docs/literature/` |
| Dec 21 | `find_analysed_datasets.py`, `fetch_hf_cards.py`, `inspect_hf_rows.py`, `hf_parquet_schema.py` | Are there datasets already analysed by an engine? | `docs/literature/` |
| Dec 21 | `external_sizes.py` | How big are the downloads, and is there room? | printed |
| Dec 21 | `account_status_check.py` | Which players in a sample are marked accounts? | `docs/literature/lichess-data-and-labels.md` |
| Dec 21 | `embedded_eval_share.py`, `eval_db_coverage.py` | Can we reuse Lichess's own evaluations? | `docs/literature/` |
| Dec 21 | `stockfish_speed.py`, `stockfish_settings_bench.py` | Which engine settings are fast and good enough? | `docs/literature/fast-tools.md` |
| Dec 22 | `chess_pro_test.py`, `chess_pro_prose_check.py` | Does the chess-pro skill give correct explanations? | `docs/chess-pro-test.md` |
| Dec 22 | `check_dump_frames.py` | Why were large samples cut short? | fixed in `lichess_dump.py` |
| Dec 22 | `otter_position16.py`, `human_models_by_clock.py`, `maia2_predict.py` | Otter against Maia-1 and Maia-2 | `docs/otter-test.md` |
| Dec 25 | `lichess_rules_on_sample.py` | How often do Lichess's rules flag ordinary games? Which games are already analysed? | `docs/literature/lichess-irwin-kaladin.md` |
| Dec 25 | `kaladin_inputs.py` | What does Kaladin look at? | `docs/literature/lichess-irwin-kaladin.md` |
| Dec 25 | `read_page.py` (list: `fair_play_pages.txt`), `read_pdf.py` | Read web pages and PDFs, keeping a dated copy | `data/analysis/pages/` |
| Dec 25 | `niemann_events_ocr.py` | Turn the events table (p. 52, an image) into data | `data/analysis/niemann/events.csv` |
| Dec 25 | `strength_score_fit.py` | What does the Strength Score measure? | `docs/chesscom-critique.md` |
| Dec 25 | `strength_vs_regan.py` | Do Chess.com and Regan agree on the same events? | `docs/chesscom-critique.md` |
| Dec 25 | `chesscom_critique_numbers.py` | How much selective cheating is visible? What does a small error rate mean at their size? | `docs/chesscom-critique.md` |
| Dec 25 | `hard_moves_by_clock.py`, `run_hard_moves.sh` | Does more time left help people find hard moves? How far do the human models underestimate people? | `docs/hard-moves-by-clock.md` |
| Dec 25 | `hard_moves_check.py` | Independent check of that result | `docs/hard-moves-by-clock.md` |
| Dec 25 | `niemann_games_sources.py` | Where can we get the moves of Niemann's 75 events, and how big are the files? | printed; Lichess's broadcast archive covers 2020 on |
| Dec 25 | `niemann_games_coverage.py` | Which of the 75 events do we have, which must be found by hand? | `docs/niemann-games.md` |
| Dec 25 | `read_page.py` (list: `llm_cheating_pages.txt`) | How did Lacy use a chat assistant? | `docs/literature/llm-assistance.md` |
| Dec 25 | `detector_positions.py` | Engine values for the two detectors | `data/analysis/detectors/` |
| Dec 25 | `detectors_test.py` | How well do our Regan and per-move evidence detectors work? | `docs/detectors-test.md` |
| Dec 25 | `chesscom_games_check.py` | Does Chess.com's games database have the missing events? | Unknown: 3,055 games listed, but its search may only be read by a person |
| Dec 25 | `detector_sets_check.py` | Are the ratings in the test sets believable? (found engines among the masters) | `docs/detectors-test.md` |
| Dec 25 | `hard_moves_bots.py` | Did bots distort the hard-moves result? | `docs/hard-moves-by-clock.md`: barely |
| Dec 25 | `argedrez_check.py` | May we download tournaments from argedrez.com.ar automatically? | No: by hand only |
| Dec 25 | `manual_games_check.py` | What is in the game files saved by hand? | printed |
| Dec 25 | `site_rules.py` | Does a site allow automated reading of a page? | printed |
| Dec 25 | `gigabase_files.py` | Which free database files could replace the search event by event? | Lumbra's Gigabase, `docs/niemann-games.md` |
| Dec 25 | `gigabase_player.py` | One player's games from Lumbra's Gigabase, read from the compressed files | `data/raw/manual/gigabase_*.pgn` |
| Dec 25 | `windsor_links.py`, `gigabase_windsor.py` | Are the games of the 2016 North American Youth in Windsor online or in Gigabase? | No: `docs/niemann-games.md` |
| Dec 25 | `best_move_stability.py` | Does the engine's best move stay the same at a small search budget? | `docs/detectors-test.md` |
| Dec 25 | `best_move_pass.py` | A deeper search for the best move only | `data/analysis/detectors/*_best_*.parquet` |
| Dec 25 | `~/.claude/skills/jobs/watch_jobs.py` (outside this repository) | What is running right now? Live view for all projects, opened with `/jobs` | on screen |
| Dec 25 | `strength_score_versions.py` | Which version of the Strength Score follows Chess.com's best on unseen events? | `docs/strength-score.md` |
| Dec 25 | `deep_values_pass.py` | What are the five best moves and the played move worth in a 300,000-node search? | `data/analysis/detectors/niemann_values_300000.parquet` |
| Dec 26 | `niemann_deep_compare.py` | Does the 300,000-node search bring us closer to Regan's and Chess.com's numbers for Niemann's events? | Yes, most for Regan's index (0.48 to 0.71), `docs/detectors-test.md` |
| Dec 26 | `chess_pro_maia3.py`, `scripts/maia3_position.py` | Can Maia-3 replace Maia-1 in the chess pro? Second file: Maia-3 for one position, run locked in | Yes: `docs/chess-pro-test.md` |
| Dec 26 | `deep_values_same.py` | Does the deep search give the same answers after its script changed (no more waiting between blocks)? | Yes: 60 of 60 Niemann positions identical, on screen |
| Dec 26 | `dated_pilot_games.py` | Prepares the pilot's 2,800 dated games for the models and the engine | `data/analysis/dated_pilot/games.parquet`, `positions.parquet`; `data/analysis/detectors/pilot.parquet` |
| Dec 26 | `dated_pilot_models.py` | What do Allie and Maia-3 expect in the pilot games? Saves in parts, continues after an interruption | `data/analysis/dated_pilot/allie/`, `maia3/` |
| Dec 26 | `dated_pilot_months.py` | Does Allie predict better in the months it was trained on? Reading fixed before the run | No difference that matters: `docs/correction-layer.md` |
| Dec 26 | `allie_blitz.py` | What does Allie expect in the honest blitz games? For its correction layer | `data/analysis/allie/blitz.parquet` |
| Dec 26 | `dated_pilot_change.py` | How much does an honest player change from month to month, and after how many helped games is a change seen? Reading fixed before the run | No clear monthly change; half of the moves helped is seen after about 10 games, a tenth never: `docs/between-games-plan.md` |
| Dec 26 | `nodes_enough.py` | Is a quick engine search enough for the pilot? | No: `data/analysis/dated_pilot/nodes_enough.txt` |
| Dec 26 | `deep_values_complete.py` | Is a finished deep search complete, with a usable value for every position? | on screen; see the result in `docs/NEXT.md` |
| Dec 25 | `human_difficulty.py` | How likely would a player of his rating find each move (Maia-1, Otter; Maia-2 through `maia2_predict.py`)? | `data/analysis/detectors/human/` |
| Dec 25 | `strength_score_hard_moves.py` | Does the Strength Score improve when hard moves earn more? | `docs/strength-score.md`: no |
| Dec 25 | `maia3_check.py` | How big is Maia-3, which licence, how is it used? | `data/analysis/pages/maia3-*` |
| Dec 25 | `scripts/download/maia3.sh` | Download of Maia-3 23M: weights (92 MB) and the authors' code | `models/maia3/` |
| Dec 25 | `maia3_predict.py` | Maia-3's chance for every move; `--check` compares it with the authors' engine | `docs/otter-test.md` |
| Dec 25 | `strength_score_formula.py` | What exactly is our Strength Score formula? With one event worked out | `docs/strength-score.md` |
| Dec 25 | `strength_score_detector.py` | Does the Strength Score catch artificial help online, also from cheaters who vary their moves? | `docs/strength-score.md`: only when compared with the position |
| Dec 26 | `chessfraud_size.py` | How big is ChessFraud, file by file? | real games 2.16 MB, synthetic 69 MB, model data 9.6 GB |
| Dec 26 | `scripts/download/chessfraud.py` | Download of the ChessFraud games, with checksum | `data/external/chessfraud/` |
| Dec 26 | `chessfraud_split.py` | Which ChessFraud players are locked for the final test? | `configs/chessfraud_split.json` |
| Dec 26 | `chessfraud_describe.py` | How did the ChessFraud volunteers use the engine (open players only)? | `docs/literature/chessfraud.md` |
| Dec 26 | `strength_score_missing.py` | What does "74% explained" mean, and what hides in the rest? | `docs/strength-score.md` |
| Dec 26 | `chessfraud_positions.py` | ChessFraud's decisions (open players) in the format of our engine passes | `data/analysis/detectors/chessfraud.parquet` |
| Dec 26 | `critical_score_look.py` | Does the critical moment score notice the moment after a blunder? | `docs/critical-moments.md`: mostly not |
| Dec 26 | `t1_match.py` | Can we reproduce Chess.com's best-move rate with settings we have? | `docs/strength-score.md`: 0.83, close to the limit |
| Dec 26 | `stockfish_2022_files.py` | Which Stockfish versions existed at the time of the report, and how big are they? | Stockfish 15 (April 2022): source 0.7 MB, network 26 MB |
| Dec 26 | `scripts/download/stockfish_2022.sh` | Download and build of Stockfish 15, with checksum | `data/external/stockfish15/` (deleted 2026-12-26, results kept) |
| Dec 26 | `position_history.py` | Which moves led to each decision? Input for the human models | `data/analysis/detectors/human/<set>_positions.parquet` |
| Dec 26 | `build_tables.py` | One table with every variable: moves, games, players | `data/tables/` |
| Dec 26 | `detectors_real.py` | Do our detectors work on real cheating? | `data/analysis/detectors/real_cheating.txt` |
| Dec 26 | `fails_enough.py` | Do players go wrong at hard moments as often as they should? | `data/analysis/fails_enough.txt` |
| Dec 26 | `scripts/download/lichess_accounts.py` | Public account details of our Lichess players: age, marks, titles, number of games | `data/external/lichess/accounts.parquet` |
| Dec 26 | `lichess_account_fields.py` | Which details does Lichess's list-of-users answer contain? | on screen: games per type, no total |
| Dec 26 | `trusted_players.py` | Whom can we trust as honest, and is that enough for the correction layer? | `docs/correction-layer.md`; `data/tables/trusted_players.parquet` |
| Dec 26 | `blitz_positions.py` | The honest blitz set for the correction layer | `data/analysis/detectors/blitz.parquet` |
| Dec 27 | `correction_blitz.py` | Does the correction layer make Allie and Maia-3 right for honest blitz players of every rating? | `docs/correction-layer.md`; `data/analysis/correction/blitz.txt`; layers in `models/correction/` |
| Dec 27 | `critical_corrected.py` | Do the corrected models improve "fails enough?" and the critical-moment test? (second one: `help_starts.py --stakes`) | No, but honest games come out fairer: `docs/correction-layer.md`; `data/analysis/correction/critical.txt` |
| Dec 27 | `strong_players_estimate.py` | How much to download for enough honest blitz players from 2400 up? | on screen; `docs/correction-layer.md` |
| Dec 27 | `scripts/download/strong_blitz.py` | One blitz game each of 480 more players from 2400 up (124 MB read, 1.5 MB kept) | `data/raw/strong_blitz/` |
| Dec 27 | `strong_positions.py` | Their trusted ones as a set for the correction layer (`correction_blitz.py --strong`, `allie_blitz.py --set strong`) | `data/analysis/detectors/strong.parquet` |
| Dec 27 | `human_evidence_test.py` | Does move evidence with human models beat our other scores? | Yes: `docs/human-evidence.md`; `data/analysis/human_evidence.txt` |
| Dec 27 | `dated_pilot_evidence.py` | Does move evidence notice hidden help over several games earlier than credit? `--helper person` or `real` for realistic help | Yes: `docs/between-games-plan.md`; `data/analysis/dated_pilot/evidence*.txt` |
| Dec 27 | `helper_realism.py` | Is our made-up help as easy to see as real help? | No, the first helper was far too easy: `data/analysis/helper_realism.txt` |
| Dec 27 | `selective_cheater.py`, `tests/test_selective_cheater.py` | Help on only 1 to 3 moves per game, at critical or random moments: what does it gain, do we notice it, and is a stronger honest player mistaken for it? Uses `dated_pilot_models.py maia3 --stronger 400` | `docs/critical-moments.md`; `data/analysis/selective/` |
| Dec 27 | `help_starts_shift.py` | Composite critical score, part 2: does help start more after the winning chance shifted, and does adding it to stakes predict help better? | `docs/critical-moments.md`; `data/analysis/help_starts_shift.txt` |
| Dec 27 | `shown_level_models.py`, `shown_level_run.sh` | What would Allie and Maia-3 expect if the player were 400 or 800 points stronger than his account? | `data/analysis/shown_level/` |
| Dec 27 | `style_match.py` | Do honest players have a stable playing style? Matches 28 players between two halves of ten months by their choices among equally good moves | `docs/playing-style.md`; `data/analysis/style/match.txt` |
| Dec 27 | `style_strong_look.py`, `style_strong.py`, `features/style.py`, `tests/test_style.py` | Do strong players have a lasting style, with 17 habits and more games? 24 masters, 15 online players | Too faint to use: `docs/playing-style.md`; `data/analysis/style/strong.txt` |
| Dec 27 | `style_strong_checks.py` | Is the trace of style really style, or rating and openings? | `data/analysis/style/strong_checks.txt` |
| Dec 27 | `suffer_sample.py`, `suffer_boards.py` | Critical score, part 3, a small sample: which move gives a human opponent the most ways to go wrong, and what does the engine work cost? | `docs/critical-moments.md`; `data/analysis/suffer/` |
| Dec 27 | `suffer_full.py`, `suffer_allie.py`, `suffer_full_run.sh`, `help_starts_suffer.py` | Critical score, part 3: does help start more often where it matters how he suffers, and does it add to stakes? | `docs/critical-moments.md`; `data/analysis/suffer/help_starts.txt` |
| Dec 27 | `help_starts_worse.py` | Does "stakes + choice" gain from how he suffers, or only from being worse? | Only from being worse: `data/analysis/suffer/help_starts_worse.txt` |
| Dec 27 | `models/player_score.py`, `tests/test_player_score.py`, `player_score_test.py` | One score per player from all his games: does it work, and do the order of moves and thinking time earn their place? | `docs/player-score.md`; `data/analysis/player_score/test.txt` |
| Dec 27 | `player_score_few_moves.py` | Does reading the moves in order cost anything when only one or two moves per game are helped, and is it different from 2400 up? | Not by the rule: `docs/player-score.md`; `data/analysis/player_score/few_moves_*.txt` |
| Dec 27 | `scripts/download/honest_set.py` | The larger honest set: 300 trusted players, 20 blitz games from each of 5 months, 100 players from 2400 up | `data/raw/honest_set/` |
| Dec 27 | `honest_set_nodes.py` | How small may the engine search be for the player score, and which positions can be skipped as decided? | No smaller search passes: 300,000 nodes stay; above 650 centipawns in the quick search a position can be skipped (28% of them, 0.4% of these are open). `data/analysis/honest_set/nodes.txt` |
| Dec 27 | `allie_many.py` | Does Allie give the same answers, faster, when it reads several games at once? | Not measured: the first try filled the memory. Not needed, one game at a time takes about 0.8 s when Allie runs alone |
| Dec 27 | `honest_set_run.py` | Engine, Allie and Maia-3 on the larger honest set, in rounds of 5 games per player | `data/analysis/honest_set/{engine,allie,maia3}/` |
| Dec 27 | `honest_set_test.py` | Do the 1% lines hold for real honest players, also from 2400 up, and is help still noticed? | After 15 games per player: not settled. Below 2400 the line holds with Allie, not with Maia-3; from 2400 up too few players ([player-score.md](player-score.md)). `data/analysis/honest_set/test_*.txt` |
| Dec 27 | `scripts/download/titled_tuesday_size.py` | How many Titled Tuesday games are there before and after Proctor, and how big would the download be? Reads only the list of events | `data/external/chesscom/titled_tuesday_events.json` |
| Dec 27 | `scripts/download/titled_tuesday_fetch_test.py` | Can the games of one Titled Tuesday be fetched per event, with clock times, and how big are they? Saves no games | printed; `docs/DECISIONS.md` |
| Dec 27 | `scripts/download/titled_tuesday.py` | All 69 Titled Tuesdays since Proctor became mandatory, with clocks (about 0.13 GB) | `data/raw/titled_tuesday/` |
| Dec 27 | `titled_tuesday_check.py` | Do Allie and Maia-3 fit strong Chess.com players, and which Lichess rating fits a Chess.com rating? About 500 players in five rating groups, the top one from 3200 up; every group judged alone; pass mark in the header. **No group passes**; clearly wrong from 3000 up | `docs/correction-layer.md`, `data/analysis/titled_tuesday/check.txt` |
| Dec 27 | `scripts/analysis/titled_tuesday_closed.py` | At which ratings and with which titles were Titled Tuesday accounts closed later? | `data/analysis/titled_tuesday/closed.txt` |
| Dec 27 | `scripts/download/titled_tuesday_closed_details.py` | What does Chess.com's public data say about why and when these accounts were closed? | `data/analysis/titled_tuesday/closed_details.txt` |
| Dec 27 | `scripts/download/titled_tuesday_closed_pages.py` | Does the public profile page of each closed account say only "closed", or closed for fair play? | `data/analysis/titled_tuesday/closed_pages.txt` |
| Dec 27 | `scripts/download/titled_tuesday_accounts.py` | Were any of the Titled Tuesday players' accounts closed later, and for fair play? | `data/external/chesscom/titled_tuesday_accounts.json` |
| Dec 28 | `honest_line.py` | Does a 1% line made from real honest players hold where the mixed one did not? | Yes, with both models; shown below 2400, holds so far above ([player-score.md](player-score.md)). `data/analysis/honest_set/line_*.txt` |
| Dec 28 | `src/fishy/eval/real_line.py`, `tests/test_real_line.py` | The line for a wanted false alarm rate from real players, with a smoothed end | used by `honest_line.py` |
| Dec 28 | `chesscom_supply.py` | How many Titled Tuesday players and games are still unused? | Plenty below 3200; from 3200 up no new players, only new games. Printed |
| Dec 28 | `titled_tuesday_correction.py` | Can a correction of its own make Allie and Maia-3 fit strong titled players in Titled Tuesday? | Yes up to 3199, both models in all four groups; from 3200 up not settled. `data/analysis/titled_tuesday/correction.txt` |
| Dec 28 | `scripts/download/chesscom_ordinary_size.py` | What would a set of ordinary Chess.com players need? Saves only counts | Country lists are a poor source: 20 of 165 players trusted, none from 2000 up ([chesscom-ordinary-plan.md](chesscom-ordinary-plan.md)). `data/analysis/chesscom_ordinary_size.txt` |
| Dec 28 | `scripts/download/chesscom_ready_sets.py` | Which ready-made sets of Chess.com games are there, and what do they hold? Reads descriptions only | One fits: 981,618 games of 2023 on Kaggle. `data/analysis/chesscom_ready_sets*.txt` |
| Dec 28 | `scripts/download/chesscom_kaggle.py` | The Kaggle set of Chess.com games from 2023 (578 MB) | `data/external/chesscom/kaggle_2023/` (kept as `games.parquet`, 402 MB) |
| Dec 28 | `chesscom_kaggle_count.py` | How many ordinary players with enough blitz games does it hold? | Plenty from 400 to 1999, few games from 2000 up ([chesscom-ordinary-plan.md](chesscom-ordinary-plan.md)). `data/analysis/chesscom_ordinary/count.txt` |
| Dec 28 | `scripts/download/chesscom_ordinary_accounts.py` | Which of these players can be trusted today, and which accounts did Chess.com close? | `data/analysis/chesscom_ordinary/accounts.json` |
| Dec 28 | `scripts/download/chesscom_newer_games.py` | Newer rated blitz games of trusted players: 2000 to 2399, with `--low` 400 to 1999 | `data/raw/chesscom_ordinary/` |
| Dec 28 | `chesscom_newer_count.py` | Are the newer games sound, and what are the players rated now? | 284 players, 6,471 games, no faults; many have improved, so few are left below 1200. `data/analysis/chesscom_ordinary/newer_count.txt` |
| Dec 28 | `chesscom_ordinary_ready.py` | How many ordinary players are left once a game must be a year after joining? | 31 to 43 per group below 2000, too few: a third of the trusted players appear in the set mostly with games of their first month. `data/analysis/chesscom_ordinary/ready.txt` |
| Dec 28 | `chesscom_ordinary_check.py` | Do Allie and Maia-3 fit ordinary Chess.com players in blitz? Pass mark fixed before the games were all here | 348 players, 1,044 games: both fit from 1200 to 2399, not below ([chesscom-ordinary-plan.md](chesscom-ordinary-plan.md)); `data/analysis/chesscom_ordinary/check.txt` |
| Dec 28 | `titled_tuesday_score.py` | Does our player score work on titled Chess.com players up to 3199? False alarms, and made-up help noticed; also with the Lichess line unchanged | Yes by the fixed reading, with both models: 3 and 4 of 240 above the own 1% line, 1 and 5 above the Lichess line, no group fails; help is noticed about as rarely as on Lichess. [player-score.md](player-score.md), `data/analysis/titled_tuesday_score/` |
| Dec 28 | `titled_tuesday_score_dry.py` | Does that script run through from files to report? Dry run on old games, digits hidden | Yes, both models. Prints only |
| Dec 29 | `line_overlap.py` | Are the honest players above the 1% line the same ones for Allie and Maia-3? | Largely: 2 shared of 3 and 4 (titled), 2 of 3 and 5 (Lichess), chance would give 0.05. Marked accounts: 81 with both, 85 and 93 alone. `data/analysis/titled_tuesday_score/overlap.txt` |
| Dec 29 | `both_models_cost.py` | How much made-up help is missed if both models must be above their line? | About half: 9.7% noticed against 18.2% with Allie alone (279 players). `data/analysis/honest_set/both_models.txt` |
| Dec 28 | `remaining_work_estimate.py` | How long will the Mac need for the remaining steps, going by our own past runs? | Prints only |
| Dec 28 | `finish_chain.sh` | Runs the remaining steps one after the other, with the ifs between them | One line per step on screen |
| Dec 28 | `chesscom_ordinary_score.py` | Does our score work on ordinary Chess.com players? Adds a correction only if the check needs one, judges only groups where both models fit | By the fixed rule only 400 to 1199 is judged; there the Lichess line holds so far (3 and 1 of 78). 1200 to 2399 misses the pass mark by little and is not judged. [chesscom-ordinary-plan.md](chesscom-ordinary-plan.md), `data/analysis/chesscom_ordinary_score/` |
| Dec 29 | `chesscom_middle_alarms.py` | How many honest ordinary Chess.com players from 1200 to 2399 does the score flag, although the models missed there by little? Added after that result, reading fixed before looking | Every group holds so far by the rule (7 with Allie, 1 with Maia-3 of 259), but all together Allie is above 1%. [chesscom-ordinary-plan.md](chesscom-ordinary-plan.md), `data/analysis/chesscom_ordinary_middle/` |
| Dec 28 | `chesscom_ordinary_score_dry.py` | Do all its ifs run through, and does its correction step give the known titled result? Titled games stand in | Yes: all branches run, and the four groups below 3200 pass with both models, as in `titled_tuesday_correction.py`. Not a new result for 3200 and up: players overlap there. Prints only |
| Dec 28 | `marked_accounts_count.py` | How many players of the marked accounts' file have enough blitz games? | `data/analysis/marked_count.txt` |
| Dec 28 | `scripts/download/marked_accounts_ask.py` | Which of them are the marked ones, and how old were their accounts? | 3,669 of 3,881 marked, 169 closed. `data/external/lichess/marked_2026-05.parquet` |
| Dec 28 | `marked_accounts_score.py` | How many marked accounts does our score notice? A noisy label | 42% (Allie) and 46% (Maia-3) of 200 above the 1% line: seen as a group; not a detection rate. [player-score.md](player-score.md), `data/analysis/marked_score/` |
| Dec 28 | `lc0_helper.py` | Is help from another kind of engine noticed as well as help from Stockfish? | Yes by the fixed reading: on average 4 (Allie) and 3 (Maia-3) points less, up to 13 less (120 players). `docs/player-score.md`, `data/analysis/lc0_helper/` |
| Dec 28 | `lc0_chain.sh` | Runs the lc0 test after all other jobs have ended | Done |
| Dec 28 | `marked_lc0_dry.py` | Do these two tests run through before their data are there? | Yes; Stockfish's own moves in lc0's place give a difference of 0. Prints only |
| Dec 28 | `rapid_look.py` | What do we already have for a check on rapid games? | 1,294 trusted players, engine values and Maia-3 done, only Allie missing. Prints only |
| Dec 28 | `rapid_check.py` | Do Allie and Maia-3 fit honest players in rapid? Uses the blitz chances if they fit, else a rapid correction | Yes, both in all four groups from 800 to 2399, each with a small rapid correction; from 2400 up too few players ([correction-layer.md](correction-layer.md)). `data/analysis/rapid/check.txt` |
| Dec 28 | `rapid_check_dry.py` | Does its report run through? Maia-3 stands in for Allie, digits hidden | Yes. Prints only |
| Dec 28 | `scripts/download/rapid_honest.py` | Rapid games of September to November 2026 from honest players the rapid correction did not learn from | 171 players, 4.8 MB; from 800 to 1199 only 21 of 50 found. `data/raw/rapid_honest/` |
| Dec 28 | `rapid_score.py` | Does our score work in rapid: false alarms on honest players, made-up help noticed? Reading fixed before computing | Yes by the fixed reading: false alarms hold, help noticed less than in blitz. [player-score.md](player-score.md), `data/analysis/rapid_score/` |
| Dec 28 | `rapid_score_dry.py` | Does its test run through? Old rapid games as invented accounts, digits hidden | Yes, with both models. Prints only |
| Dec 28 | `rapid_chain.sh` | Runs the rapid score test after the lc0 test | Done |
| Dec 28 | `chesscom_ordinary_replay.py` | Do all chosen games start from the normal position? | One of 1,044 did not and stopped the first run; 4 of 6,471 newer games are such, now left out. Prints only |
| Dec 27 | `shown_level_fill.py` | Which positions did the continued runs leave out? Reads them | One set, Maia-3 understated +400: 2,342 positions, filled |
| Dec 27 | `models/shown_level.py`, `tests/test_shown_level.py`, `shown_level.py` | Judged at the level he shows, not at his account's rating: are strong honest players left alone and selective cheaters still noticed? | `docs/critical-moments.md`; `data/analysis/shown_level/` |
| Dec 27 | `allie_speed.py` | Can Allie read games faster with the same answers? | Yes: on the processor, 0.5 instead of 1.1 s per game, answers within 0.003; two copies at once are slower than one |
| Dec 27 | `understated_rating.py` | Does the contrast leave real honest players alone who are 400 points stronger than their account? Uses `allie_blitz.py --lower 400` | `docs/critical-moments.md`; `data/analysis/understated/result.txt` |
| Dec 26 | `fails_vs_credit.py` | Does "fails enough?" add to our best detector, on the same games? | `docs/detectors-test.md`; `data/analysis/fails_vs_credit.txt` |
| Dec 26 | `first_pieces.sh` | Runs the three above when their inputs are ready | on screen |
| Dec 26 | `chessfraud_rotation.py` | Four fixed groups of open players, to find and check patterns in turn | `configs/chessfraud_rotation.json` |
| Dec 26 | `rotation_check.py` | How strict is confirming by turns? | `docs/patterns.md` |
| Dec 26 | `lucky_patterns.py` | How many patterns do we find by luck, and does the correction stop them? | `docs/patterns.md` |
| Dec 26 | `help_runs.py` | Does help come in runs, and does the opponent's reply change it? | `docs/detector-design.md`; `data/analysis/help_runs.txt` |
| Dec 26 | `search_queue.sh` | Runs the agreed deep searches one after another | the `*_values_300000*` files; `data/analysis/detectors/engine_2022.txt` |
| Dec 26 | `chessfraud_method.py` | How did the ChessFraud authors collect games and test detectors? Reads their public code | `docs/literature/chessfraud.md` |
| Dec 26 | `clock_data_look.py`, `think_time.py` | Does thinking time give away engine help, and does it add to our best detector? | `docs/thinking-time.md` |
| Dec 26 | `ipr_jump.py` | Does playing strength (Regan's IPR) jump when a player gets help? | `docs/strength-jump.md` |
| Dec 26 | `own_past.py` | Does comparing a player with his own past catch more help than comparing him with others? | `docs/strength-jump.md` |
| Dec 26 | `help_starts.py` | Does help start more often at critical moments, and do stronger players choose them better? | `docs/critical-moments.md` |
| Dec 26 | `allie_look.py` | What is Allie, and could we test it here? Licence, sizes, training games | `docs/literature/github-and-datasets.md` |
| Dec 26 | `scripts/download/allie.py` | Download of Allie 2.2: weights (736 MB, checksum) and the authors' code | `models/allie/` |
| Dec 26 | `scripts/locked_run.sh` | Runs other people's code without internet or personal files; `--test` shows that the lock holds | `docs/security.md` |
| Dec 26 | `pdf_active.py` | Two PDFs were flagged for scripts: are there any? | No, letters inside pictures: `docs/security.md` |
| Dec 26 | `chessfraud_games_look.py`, `schemas_look.py` | Can whole ChessFraud games be rebuilt with both clocks? Which columns do the tables have? | Yes, all 654; on screen |
| Dec 26 | `allie_predict.py` | Allie's chance for every move and expected thinking time; `--check` compares it with the authors' own answers | `data/analysis/allie/` |
| Dec 26 | `allie_compare.py` | Is Allie a better human model than Maia-3 for us? | `data/analysis/allie/compare.txt` |
| Dec 26 | `huggingface_chess.py`, `huggingface_cards.py` | Which tools on Hugging Face are like ours? | `docs/literature/github-and-datasets.md` |
| Dec 26 | `huggingface_files.py`, `maia4all_look.py` | How big is each file, and is there a lighter way to get Maia4All? | `docs/literature/github-and-datasets.md` |
| Dec 26 | `scripts/download/ponder_and_test_games.py` | Download of Maia-3 "ponder" and the test games of Allie's authors (204 MB) | `models/maia3-ponder/`, `data/external/allie-2.2-data/` |
| Dec 26 | `locked_maia_check.py` | Do Maia-3 and Maia-2 answer the same when locked in? | Yes, identical on 500 positions: `docs/security.md` |
| Dec 26 | `july_table.py`, `july_order_look.py` | The 80,000 Lichess positions of July 2026 as one table with clocks and published answers | `data/analysis/july/positions.parquet` |
| Dec 26 | `july_compare.py` | Where is Allie better than Maia-3, and where does the clock matter? | `docs/allie-test.md` |
| Dec 26 | `ponder_predict.py` | What is Maia-3 "ponder", and is it better? | `docs/allie-test.md` |
| Dec 26 | `lichess_test_games.py`, `allie_lichess.py`, `lichess_test_run.sh`, `lichess_test_compare.py` | Maia-3, ponder and Allie on fresh Lichess games of September 2026, all run here | `docs/allie-test.md`, `data/analysis/lichess_test/compare.txt` |
| Dec 26 | `think_time_allie.py`, `time_score.py` | Is thinking longer or shorter than Allie expects a sign of help? | `docs/thinking-time.md` |
| Dec 26 | `help_on_off.py` (with `fishy/eval/help_series.py`) | Does reading a game in order catch more help than adding up its moves? | `docs/help-on-off.md` |
| Dec 26 | `plan_continues_cases.py` | Does ChessFraud have enough cases to test "does the plan continue?" | No, 53: `docs/detector-design.md` |
| Dec 26 | `dated_games_estimate.py`, `lichess_games_limits.py` | Size and time of a set of dated Lichess games per player; Lichess's own speed limits | `docs/between-games-plan.md` |
| Dec 26 | `scripts/download/dated_pilot.py`, `dated_pilot_look.py` | Pilot of dated games: 30 trusted players, 10 blitz games from each of 10 months; are they complete? | `data/raw/dated_pilot/`, `docs/between-games-plan.md` |
| Dec 26 | `report_images.py`, `strength_score_dots.py` | What Strength Scores do the dot charts show, and how exactly can we read them? | `data/analysis/niemann/peer_scores.csv` |
| Dec 26 | `gigabase_peers.py`, `peer_events_look.py`, `match_peer_events.py` | Which tournament belongs to which dot? | `data/analysis/niemann/peer_events.csv`, `docs/strength-score.md` |
| Dec 26 | `peer_positions.py`, `peer_strength_test.py` | Does the formula fitted on Niemann reproduce the scores of 11 other players? | Yes, 73% explained: `docs/strength-score.md`, attempt 3 |
| Dec 26 | `scripts/pack_checked.sh` | Does a file packed as `.zst` unpack to exactly the same file? Removes the original only then | On screen; used for the marked accounts' games |
| Dec 26 | `strength_score_charts.py` | Whose Strength Scores does the Niemann report show? Reads the names in its charts | `docs/literature/niemann-report.md` |
| Dec 26 | `engine_overfit_check.py` | Did we tune the Strength Score to today's engine? | No: `docs/strength-score.md` |
| Dec 26 | `engine_2022_compare.py` | Does a Stockfish from 2022 come closer to Chess.com's numbers than today's? | No: 0.75 against 0.83, `docs/strength-score.md` |
| Dec 26 | `chessfraud_repo.py` | What do the ChessFraud authors publish next to the data? | `data/analysis/pages/chessfraud-repo.txt` |
| Dec 25 | `deep_values_size.py` | How many positions and hours would a deep search of each set take? | on screen: online 69,766, about 4 hours |

| Date | Script | Question | Result |
|---|---|---|---|
| Dec 29 | `models/verdict.py`, `judge_player.py`, `tests/test_verdict.py`, `freeze_detector.py` | The finished detector: one command from a player's games to one score and the number of honest players who scored higher, or cannot judge | `scripts/judge_player.py`; frozen numbers in `configs/frozen/`; [player-score.md](player-score.md) |
| Dec 29 | `frozen_detector_check.py` | Does the command give the same scores as the earlier tests? | Lichess and titled scores equal (200 and 240 players); ordinary players differ by 0.02 (median). `data/analysis/judge/check.txt` |
| Dec 29 | `judge_trial.sh` | Does the command run from a PGN file to an answer? | Yes: 25 games to a score and a count; the model chances equal the saved ones exactly |
| Dec 29 | `review_checks.py` | Peer review: is the count fair, and do the parts of the score earn their place? | The count was hard on short games (changed since); settings matter little. Made with the count of that afternoon. [peer-review.md](peer-review.md), `data/analysis/review/checks.txt` |
| Dec 29 | `review_audit.py` | Peer review: leakage, do the models fit the comparison players and newer months, does the engine repeat, what does game length do to the count? | No leakage, models fit; short games look more unusual. `data/analysis/review/audit.txt` |
| Dec 29 | `review_detection.py` | Peer review: what does the finished score notice, also when help has stopped? | 11% of helped accounts in the top 1% with 10 games, 21% with 25; stopped help 7 and 9%. `data/analysis/review/detection.txt` |
| Dec 29 | `documentary_data.py` | Which real moments and scores can the documentary show? Picked to illustrate, not a result | `data/analysis/documentary_data.json` |
| Dec 29 | `documentary_compute.py` | How much computing did the project take? | at least 800,321 deep searches, 240 billion positions; `data/analysis/documentary_compute.txt` |
| Dec 29 | `documentary_frames.py`, `documentary_frames.scenes.js` | The film's pictures of the story, from real data | part of `docs/post/documentary_film.html` |
| Dec 29 | `documentary_replay.py`, `documentary_replay.template.html` | Sample of the film's finale with three open players drawn at random: replay, our guess, what the program saw, reveal | `docs/post/documentary_replay.html`. An earlier version had a sign at odd moves: it came up in 44% of 204 helped and 7% of 312 honest games (`data/analysis/documentary_replay.txt`) |
| Dec 29 | `documentary_papers.py`, `documentary_papers.scenes.js` | How do Allie and Maia-3 work, and why did we need them? Visual for the film with real answers; Maia-3 asked at nine ratings, and which squares it looks at | part of `docs/post/documentary_film.html`. The fish styles we chose from are drawn in `docs/post/documentary_fish.html` |
| Dec 29 | `documentary_script_length.py` | How long is each part of the film's script when read aloud? | printed, at an assumed 140 words a minute ([script](post/documentary_script.md)) |
| Dec 29 | `documentary_score.py` | How close are our rebuilt Strength Scores to the published ones, tournament by tournament? For the slide | `data/analysis/documentary_score.json`; 74% and 73% explained, as in [strength-score.md](strength-score.md) |
| Dec 29 | `documentary_critical.py` | Which real positions show what a critical moment is? Picked, not a result | `data/analysis/documentary_critical.json`, shown in `docs/post/documentary_film.html` |
| Dec 30 | `documentary_film.py`, `documentary_film.template.html` | All pictures of the film in one page, in the order of the story: they wait for the speaker | `docs/post/documentary_film.html` |
| Dec 30 | `documentary_wrong.py` | Where was the program wrong in the final test? | Missed help: moves anybody plays. One honest set at the top because of 3 games of 19 ([player-score.md](player-score.md)) |
| Dec 30 | `documentary_wrong_facts.py` | Which few numbers does the film say about those mistakes? | Printed: 19 of 27 helped moves are most people's move; 40 of 49 honest moves the engine's first choice |
| Dec 30 | `documentary_videos.swift` | Can the film's slides be saved as video files, without a screen recording? | Works, one full HD file per slide. Not used: the owner keeps the animated slides |
| Dec 31 | `documentary_clips.browser.js` | Which videos have top players meeting or discussing engine help online, and at which second is each word said? Run by hand on an open YouTube page | the clips in `docs/post/documentary_intro.clips.js`, explained in `docs/post/documentary_intro.md` |
| Dec 31 | `documentary_voice_match.py` | Do two recordings of the same voice sound alike (tone, pitch, liveliness)? | Against New Recording 73, cleaned and equally loud: New Recording 20 (chapter 0b) has 9 dB more at 1-2 kHz, the older 30 has 4 |
| Dec 31 | `documentary_voice_join.py` | How do the cleaned recordings sound one after the other? | one file to listen to, `data/film/compare/New voice, 0a to Allie.m4a` |
| Jan 1 | `documentary_record.swift` | Can the clips be recorded from the screen with the Mac's own sound, for the owner's preview? Started by the owner | `documentary/video/` (local only) |
| Jan 1 | `documentary_record_check.py` | Does a screen recording have sound, and from when to when? | try 3 (`clips_3.mov`) has the sound of all the clips, 4.5 to 49.5 s; tries 1 and 2 are not usable |
| Jan 1 | `documentary_clips_edges.swift` | In the screen recording, where is the picture without the black bars, and when does it start and end? | `clips_3.mov`: 4.87 to 49.58 s, rows 189 to 2112 |
| Jan 1 | `documentary_pieces.sh` | How do the owner's three pieces on camera look and sound, each on its own? Uses `documentary_camera.swift`, now with settings for another day's light | `documentary/video/piece_1_opening.mp4` (8.2 s), `piece_2_end_of_chapter_11.mp4` (11.3 s), `piece_3_before_the_credits.mp4` (3.4 s); last take of each (local only). `closer` makes `closer_1` to `closer_3`: the person 35% bigger, in the opening 20%, so that all three match |
| Jan 1 | `documentary_face_match.swift` | Does the owner's face have the same size, place and colour in the three pieces? | before: eyes to chin 388 pixels in the opening against 344 and 348; after matching 349, and the eyes at the same height within 17 pixels |
| Jan 1 | `documentary_whole.sh`, `documentary_whole.swift` | What does the entire film look like as one Full HD video? Draws the title, chapters and credits picture by picture, and joins them with the owner's three pieces and the recorded clips | `documentary/video/something-fishy.mp4`, 17:21 after the owner's second list (local only, preview) |
| Jan 1 | `documentary_thumbnail.py` | What could the video's small picture on YouTube look like? | three drawings in `documentary/thumbnail` (local only); the owner chooses |
| Jan 1 | `history_rewrite.sh` | Can an address or a file be taken out of the whole history without changing anything else? | yes, done once; every other file, date, name and message of every commit compared, all the same |
| Jan 1 | `ideas_to_github.py` | Are all ideas of [ideas.md](ideas.md) open items on GitHub? | makes the missing ones, changes nothing else; for a new GitHub project, too |
| Jan 1 | `history_names.py` | Does any version in the GitHub history contain player names, keys or private details? | no keys, no list of accounts; what is left: [audit](audit-before-publishing.md) part 5; the full list in `data/analysis/history_names.tsv` (local only) |
| Jan 1 | `documentary_clips_blur.swift`, `documentary_clips_blur_check.py` | Can the clips be shown without the names of opponents, viewers and donors, and without "Cheater" next to a board? | 13 boxes in seven clips, `clips_blurred.mp4` (local only), used in the film; nothing else changed, sound the same |
| Jan 1 | `documentary_description_check.py` | Does the [video description](post/documentary_description.txt) fit YouTube and the film, and is the licence notice word for word right? | printed: yes, all three |
| Jan 1 | `documentary_try_that_simple.py` | How does "That is simple" (chapter 2) sound as "That simple"? | three short clips in `documentary/voice` (local only); the owner listens and decides |
| Jan 1 | `documentary_still.py`, `documentary_gray.swift` | The camera's autofocus zooms in and out: how much, and can it be undone? Measured on the wall and wardrobe, which do not move | size changed by 2.9, 2.3 and 1.5% in the three pieces; after undoing it 0.2% each, which is about the measuring noise. Blur while the lens searches stays |
| Jan 1 | `documentary_loudness.py` | Are the clips louder than the owner's voice, to the ear? | on average no (-19.6 against -19.1 LUFS), but they jumped from 15 dB below to 7 dB above; after the change always below, and the voice at -15 instead of -19 LUFS |
| Jan 1 | `documentary_clips_level.py` | Can the clips be as loud as the voice all the time? Turns them up and down slowly | `data/film/whole/clips_level.wav`, used when the film is joined |
| Jan 1 | `documentary_flicker.swift` | Which part of a video flickers? Written for the slide "One laptop", which the owner saw flicker | printed: 0.66 at worst before (big words rushing past), under 0.01 after, 0.03 in the fade at the start |
| Jan 1 | `documentary_whole_check.py` | Is every part of the joined film in its place, and equally loud? | all 19 parts within one picture (33 ms, the rounding of the printed times); voice -16.9 to -17.6 dB, clips -19.1 dB |
| Jan 1 | `documentary_clips_cut.swift` | Can the recording become a clean Full HD piece for the film? | `documentary/video/clips_ready.mp4`, 45.3 s (local only, preview: the creators' permission is still needed) |
| Jan 1 | `documentary_unused_voice.py` | Which voice recordings on this Mac are not used in the film? Deletes nothing | 28 of 72 in `documentary/voice` are used |
| Jan 1 | `documentary_cues.py`, `documentary_cues.json` | Which picture comes at which spoken word? All chapters of the final recordings; a picture runs at its own speed and waits for the next word | `documentary_cues.json`, put into the page by `documentary_film.py` |
| Jan 1 | `documentary_voice_even.py` | How far is each chapter's tone from the usual one? At most 3 dB changed, pitch untouched: the largest difference goes from 6.0 to 3.6 dB (1-2 kHz, chapter 13). Also takes out the sentences the owner no longer wants (`CUTS`) | printed; `docs/post/documentary_voice/*.m4a` (local only) |
| Jan 1 | `documentary_take.py` | Is this new recording good? The whole check in one command, about 12 s: words against the script, noise, levels, likeness to the best take, a cleaned copy | printed; cleaned copy in `data/film/voice_0a`, listening file in `data/film/compare` |
| Jan 1 | `documentary_voice_lower.swift` | Can a recording said with a higher voice be brought closer to the others (pitch and tone, same speed)? | New Recording 52: 166 Hz, lowered by 1 semitone 156, by 2 semitones 147 (45 has 148); words unchanged |
| Dec 31 | `documentary_voice_noise.py` | How much background noise is in a voice recording, and of what kind? | New Recording 70 against 24 (chapter 0a): speech stands 38 against 42 dB above the noise as recorded, 63 against 67 dB after cleaning |
| Dec 31 | `docs/post/documentary_clip_check.html` | Who is on screen at the second where a word is said? Several YouTube players side by side, stopped at their second | the faces of the burst in `documentary_intro.clips.js` |
| Dec 31 | `documentary_phone.swift` | How does the film look as one file, on a phone? Films our own pages and joins them with the voice; the YouTube clips are not in it, a card marks their place | `data/film/phone/` (only on this Mac), 4:21; `join small` stays under the 30 MB the phone takes |
| Dec 31 | `docs/post/documentary_intro.html`, `documentary_intro.clips.js` | How does the intro feel with the real clips? Plays them from YouTube's own player, nothing copied | open it through the `documentary-replay` server; cuts within about 0.1 s of plan |
| Dec 31 | `documentary/3 Intro.command` | How does the owner watch the intro with a double-click? Starts the local server if needed, opens the page | the browser |
| Dec 31 | `documentary_sync.py`, `documentary_sync_check.py`, `documentary_envelope.py` | Do the iPhone voice and the camera's video line up, does the finished test stay in step, and when does the voice speak? | first test: found from the clap and the speech, 0 ms apart in the result; `data/film/camera` (local) |
| Dec 31 | `documentary_voice.py` | Can the iPhone voice be made ready for the film without changing the speech? Rumble out, even loudness | `data/film/camera/voice_ready.m4a` (local) |
| Dec 31 | `documentary_stills.swift`, `documentary_cutout_test.swift` | What does the camera's picture look like, and which of macOS's ways to cut out a person is cleaner? | the person segmentation: cleanest hair, chair and room gone; `data/film/camera` (local) |
| Dec 31 | `documentary_camera.swift` | Can the owner stand in the film without the room behind? Cut out, put into the water, next to a slide | yes: `documentary/video/test_with_background_removed.mp4` (local) |
| Dec 31 | `documentary_noise.py`, `documentary_denoise.py`, `documentary_isolate.swift`, `documentary_moments.py`, `documentary_clean.py`, `documentary_clean_check.py` | Can the Leica's own noise be taken out of the voice? | yes, on one 11 s test: a gentle filter while there is speech, macOS's voice isolation between the words. The isolation alone swallowed the end of a word, the gentle filter alone left the noise before the first words. `documentary/video/test_2_without_camera_noise.mp4` (local) |
| Dec 31 | `documentary_water.py`, `documentary_camera.swift` (with `alone`), `documentary/4 Opening and intro.command` | How do the owner's opening and the streamers' clip look one after the other? | take 4 of the second recording, 12 s, the door's yellow light on the hair removed, over the film's moving water, voice in step; the clips follow at once (cuts within 0.1 s, Danny stops at second 3.27 of the video). `documentary_intro.html?opening`; the video itself stays local in `documentary/video/opening.mp4` |
| Dec 31 | `documentary_chapter_voice.py` | Is a chapter recorded without a camera clean, and where does each sentence start? | 0a (New Recording 23): 42.7 s, pauses match the script's lines; the ready file stays local (`documentary/voice/0a_ready.m4a`). It plays over the title in `documentary_intro.html?opening` (only that part: `?opening&title`) |
| Dec 31 | `documentary_voice_insert.py` | Can one part of a chapter be said again without recording the whole chapter? | Yes: chapter 2 is New Recording 51 with the Allie part from 53 and the last part from 54; all at -20 dB, joined inside the pauses, 95.3 s (local) |
| Dec 31 | `documentary_words.swift` | Which word is said at which second? (the Mac's own speech recognition, offline) | printed; times used in `docs/post/documentary_intro.html` |
| Dec 31 | `something_fishy_logo.swift` | What does the logo look like, for dark and light pages, as an icon and as GitHub's shared picture? | `docs/logo/` |
| Dec 30 | `documentary_layouts.py`, `documentary_layouts.template.html` | Four ways the film could look, with the same three contents | `docs/post/documentary_layouts.html` |
| Dec 29 | `count_by_moves_check.py` | Is the count fairer when honest players are taken over the same number of moves? | Yes, not perfectly: link between place and moves 0.15 instead of 0.48 (10 games), 0.24 instead of 0.45 (25). `data/analysis/review/count_by_moves.txt` |
| Dec 29 | `review_command_check.py` | Peer review: does the command run on Chess.com files and bad input? | It crashed on an unknown rating; fixed, all six cases now give an answer. `data/analysis/review/command.txt` |
| Dec 29 | `final_test.py` | The final test on the 17 locked ChessFraud players; reading fixed in its header | rehearsal on the open players done (AUC 88%, 0 of 17 honest and 11 of 11 helped sets in the top 1%); locked players not opened. `data/analysis/final_test/` |
| Dec 29 | `chessfraud_open_counts.py` | Helped and honest games of the open players | 654 games, 249 with help; 17 players have 10+ honest games, 11 have 10+ helped. Locked players not read |
| Dec 29 | `judge_trial_check.py` | Are the locked-in model chances of the trial the same as those saved earlier? | Identical (294 and 220 positions) |
| Dec 29 | `chessfraud_games_per_player.py` | Can the 10-game rule be met in the final test? | 28 of 32 open players have 10 games or more (fewest 4, median 18). Locked players not read |
| Dec 29 | `rapid_count.py` | Where do honest rapid players fall in the count against honest blitz players? | 1 of 169 above all 279; 14% have at most 28 above them. `data/analysis/rapid_score/count.txt` |

## Page (`docs/mockup/`)
`index.html`: is this the right shape for the page with the four tools? Mock-up, every number invented (2026-12-26).

## Tests (`tests/`)
`test_ingest.py`, `test_engines.py`, `test_otter.py`, `test_lichess_rules.py`, `test_detectors.py`, `test_code_log.py`, `test_wait_until_idle.py`, `test_patterns.py`, `test_tables.py`, `test_help_series.py`, `test_correction.py`, `test_human_evidence.py`, `test_player_score.py`, `test_style.py`, `test_verdict.py`. Run with `uv run pytest`.
