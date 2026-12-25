---
name: jobs
description: Open the live view of this project's running scripts in the app's terminal panel.
disable-model-invocation: true
---

1. List the terminal tabs. If one titled **Running scripts** is busy, the view is already open: go to step 3 with its `tab_id`.
2. Run `uv run python scripts/watch_jobs.py` in the terminal panel, in the project's root folder. Reuse the **Running scripts** tab if it is free; otherwise open a new tab with that title.
3. Show the terminal pane on that tab. If another tab stays in front, link the tab so the owner can click it.
4. Read the tab once and answer in one or two lines: which script is running, how far it is, and the time left when its output lets you work it out. If nothing is running, say so.

Tools, loaded with ToolSearch when missing: `mcp__terminal__list_terminal_tabs`, `mcp__terminal__run_in_terminal`, `mcp__terminal__read_terminal`, `mcp__ccd_view__show_pane`.
Outside the desktop app, give the owner the command from step 2 to run in a terminal.
