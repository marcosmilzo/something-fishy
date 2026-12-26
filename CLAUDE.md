# something-fishy: instructions for Claude

Research project on detecting engine assistance in online chess. Python package: `fishy`.

## Where things are

- [docs/NEXT.md](docs/NEXT.md): current state, open questions, next steps. Read it when starting or resuming work, and update it before the session ends.
- [docs/DECISIONS.md](docs/DECISIONS.md): what the owner decided, and what waits for their yes. Read it before proposing or changing a direction.
- [docs/CODE-LOG.md](docs/CODE-LOG.md): every script, what it answers, where its result is. Look here before writing new code.
- [GLOSSARY.md](GLOSSARY.md): use these terms in docs, code and conversation. Update it when a term is agreed. Terms marked *(open)* are the owner's decision: settle them together before building on them.
- [docs/PLAN.md](docs/PLAN.md): the original plan, kept as history. Phase status lives in `README.md`.
- [docs/detector-design.md](docs/detector-design.md): the detector we are building, its rules, the missing pieces and their order. Read before working on any part of it.
- [docs/engine-pipeline.md](docs/engine-pipeline.md): read before touching engine analysis.
- [docs/literature/review.md](docs/literature/review.md): read before choosing features, labels, models or metrics.

## Rules

- **Scripts first.** All code that produces or checks something is a saved file before it runs: analyses, tests, benchmarks, API calls, reading a web page or PDF, one-off checks. Use `scripts/analysis/` (downloads in `scripts/download/`), a name that says what it answers, and a header with the question and the exact command. Inline code (`python -c`, heredocs) is only for editing files and listing them. The owner wants to come back to every number.
- **Record decisions apart.** When the owner decides something, write it in [docs/DECISIONS.md](docs/DECISIONS.md) in the same turn, with date and reason; other docs link to it. Your own proposals go under "Waiting for the owner" until they say yes. A changed decision gets a new line, and the old one is marked "replaced by".
- **Log the code.** Add each new file to [docs/CODE-LOG.md](docs/CODE-LOG.md) in the same change, with its question and where the result is. `tests/test_code_log.py` checks this.
- **Security check before use:** everything downloaded, by Claude or the owner, is checked for what it does before it runs. Results and how to: [docs/security.md](docs/security.md). Run other people's code through `scripts/locked_run.sh`.
- **Ask before downloading** a dataset. Give its size and the free disk space; prefer streaming or querying remotely.
- **Data, model weights and PDFs stay local.** They are gitignored; commit the script that recreates them. Papers go in `docs/literature/papers/`, listed in its README.
- **State where a number comes from:** measured here (name the script and sample size), quoted from a source (link it), or estimated.
- **Third-party code:** check the licence before copying. ChessForensics has none, so reimplement its ideas.

## Research guardrails

- A **marked account** is a noisy label, not proof of cheating. Word results accordingly.
- Split train and test data **by player**, so nobody appears in both.
- Report **recall** at 1% and 0.1% **false positive rate**; a false accusation is the costliest error.
- Keep labels independent of the features the detector uses.

## Gotchas

- Remove computers from every "honest" group: Lichess samples contain accounts titled `BOT`, broadcasts contain engine matches (ratings of 2900 and up).
- Lichess API: one request at a time; after an HTTP 429, wait at least a minute.
- Keep the project outside `~/Documents`: iCloud hides files in `.venv` there, and `import fishy` fails.
