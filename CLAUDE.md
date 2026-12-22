# something-fishy: instructions for Claude

Research project on detecting engine assistance in online chess. Python package: `fishy`.

## Where things are

- [docs/NEXT.md](docs/NEXT.md): current state, open questions, next steps. Read it when starting or resuming work, and update it before the session ends.
- [GLOSSARY.md](GLOSSARY.md): use these terms in docs, code and conversation. Update it when a term is agreed. Terms marked *(open)* are the owner's decision: settle them together before building on them.
- [docs/PLAN.md](docs/PLAN.md): the original plan, kept as history. Phase status lives in `README.md`.
- [docs/engine-pipeline.md](docs/engine-pipeline.md): read before touching engine analysis.
- [docs/literature/review.md](docs/literature/review.md): read before choosing features, labels, models or metrics.

## Rules

- **Scripts first.** Save every analysis, benchmark and API call as a script in `scripts/analysis/` (downloads in `scripts/download/`), then run the script. The owner wants every number reproducible.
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

- Lichess API: one request at a time; after an HTTP 429, wait at least a minute.
- Keep the project outside `~/Documents`: iCloud hides files in `.venv` there, and `import fishy` fails.
