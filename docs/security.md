# Security check of what we download

**Rule (owner, 2026-12-26):** whatever is downloaded is checked for what it does before it is used. It holds in every project on this Mac (`~/.claude/CLAUDE.md`) and a hook enforces it: `~/.claude/hooks/download_guard.py`, switched on in `~/.claude/settings.json`.

## How it works
1. The hook notices downloads and records them as unchecked. Unchecked files can be read but not run; new packages (`pip`, `uv`, `npm`) are stopped too, and so is downloading and running in one go.
2. `check` reads every file without running it: internet use, other programs, passwords and keys, deleting, hidden code, model files that would run code when opened.
3. The code that would run is read, then approved with a summary. Serious findings need the owner's yes. A changed file counts as unchecked again.
4. Other people's code runs through `scripts/locked_run.sh`: no internet, no personal files, writing only into one folder.

**Our own scripts are not downloads.** Until 2026-12-28 the hook could record them by mistake while another project was downloading. The owner applied a small fix that day (new files that Git sees in a project no longer count, unless the download command names them; files that Git ignores still do), and the hook's existing tests all pass; this mix-up itself has no test yet. If it still happens: `download_guard.py own PATH`, which always asks the owner.

**What counts:** only what comes in from outside. Scripts written here are not checked, also when they download something; what they bring in is (owner, 2026-12-26). `own` takes a file of ours off the list if it got there by mistake, and always asks the owner.

**Limits:** it recognises the usual ways to download and run, only inside Claude's commands. What the owner downloads in a browser is not noticed by itself: `add` or `check` it. A clean check lowers the risk, it does not prove safety. Packages already installed in `.venv` before this date were not checked; `uv.lock` fixes their versions and checksums.

## Results, 2026-12-26: everything downloaded so far

| What | Result |
|---|---|
| Allie 2.2 | **Approved, only locked in.** The six files we use were read in full: arithmetic on the weights, no internet, no writing. The bot, chat and training code was not read and is not run |
| Maia-3, Maia-2 | **Approved.** Locked in like Allie since 2026-12-26, with identical answers (`locked_maia_check.py`). Maia-3's code only computes chances; the weight files of both call nothing but PyTorch's own number loaders |
| Maia-3 "ponder" | Was approved (weights only). **Deleted** on 2026-12-26 (owner's decision); a new download needs a new check |
| Test games of Allie's authors | Clean: every table holds only numbers |
| Otter | Plain numbers, no code |
| Maia-1 | Was plain numbers, no code. **Deleted** on 2026-12-26 (owner's decision) |
| The owner's files: PDFs, games from ChessTempo and Gigabase | Clean. Two PDFs were flagged at first: chance letters inside pictures (`pdf_active.py`). The two Gigabase archives cannot be read by the scan because they are packed, so they stay "not approved"; their contents were listed (one game file each) and the unpacked games are clean. They are a backup and nothing uses them |
| ChessFraud and Lichess tables, flagged games, Regan's file | Plain data |
| Code of ChessFraud, ChessForensics, the anti-cheat project, Irwin, Kaladin, Lila | **Blocked.** We only read it. Irwin contains a compiled Stockfish, Kaladin model files that load other code |
| lc0 0.32.1 (Homebrew) | **Approved by the owner on 2026-12-28, only locked in.** A compiled program, so what it does could not be read. The build recipe was read: official source; the network file's checksum equals the one in the recipe |
| Stockfish 15 | **Deleted** on 2026-12-26 (owner's decision); it was never approved. If it is downloaded again, it needs a new check |
