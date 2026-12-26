# Repository Guidelines

Work autonomously within the requested scope. Parallelize independent investigations and verify assumptions against primary sources. Trace behavior from the real entry point to the code that owns it. Use the project’s vocabulary and keep changes local, preferably in one file. For bugs, replay the same save, seed, request, or input sequence in a regression test that fails before the fix and passes afterward. Profile before optimizing, compare identical workloads, and verify equivalent outputs. Keep documentation current and review the diff. Commit, push, and merge each small working increment into `origin/main` immediately without waiting for another prompt. Respect required checks, reviews, and branch protections. Report advisory or confirmed unrelated CI failures without delaying the merge. Resume from the merged commit and report exact commands, measured results, and remaining gaps.

## Project Structure & Module Organization
Most helpers live at the repository root; treat each script as a self-contained utility. Domain-specific experiments sit under `PyNeuro/` and `image_recognition/`. The image-recognition scripts use `image_recognition/paths.py` for configurable local data paths. Browser assets for the WebGL Tetris demo live in `tetris.html`, `tetris.js`, and `run_tetris.py`; the server binds to loopback only. All automated checks live in `tests/`, split into Python suites (`test_*.py`) and Node-based DOM tests (`test_tetris*.js`). Keep personal configuration and generated data outside version control.

## Build, Test, and Development Commands
- `pytest -q` — run the Python suite against every helper module; execute from the repo root so relative imports resolve.
- `node --test tests/test_tetris.js` — verify gameplay logic that manipulates the shared `tetris.js`.
- `node --test tests/test_tetris_dom.js` — sanity-check DOM-specific behaviors before browser testing.
- `python run_tetris.py` — serve `tetris.html` at `http://127.0.0.1:8000` for local manual verification.
Prefer virtualenvs or `pyenv` when adding dependencies, and ensure Node 18+ so the built-in test runner is available.

## Coding Style & Naming Conventions
Python scripts use 4-space indentation, snake_case filenames, and should be auto-formatted with `black`. JavaScript uses 2 spaces plus Prettier; keep browser globals tucked under an IIFE or module export for clarity. Reuse existing file names like `*_tags.py` for metadata editors and `test_<module>.py` for coverage. Keep functions narrowly scoped and documented inline instead of duplicating logic across scripts.

## Testing Guidelines
Add or update test cases under `tests/` whenever a script gains new behavior. Match existing patterns: `test_<module>.py` for Python, `test_<feature>.js` for Node DOM checks. Stretch coverage to include edge cases (empty inputs, malformed files) because many utilities touch user data. Test local configuration through temporary files and environment overrides. Never add real tokens, personal data, internal URLs, or machine-specific paths to fixtures. Always run `pytest -q` and both Node commands before opening a PR, and include sample logs if a test requires unusual environment variables.

## Commit & Pull Request Guidelines
Follow the existing history: short, imperative commit subjects (`Fix Tetris tests`, `test: ensure …`). Reference issues or tickets in the body when applicable. Each PR description should list the motivation, summarize major script changes, and quote the exact test commands you ran. Attach screenshots or terminal snippets for UI-affecting updates (e.g., Tetris rendering) and call out any manual steps reviewers must repeat.


## Public-release safety

`prepare_public_history.sh` is destructive by design. Never run it automatically or from a normal working clone. It requires a fresh mirror clone and explicit `CONFIRM_HISTORY_REWRITE=YES`; pushing rewritten refs additionally requires `PUSH_REWRITTEN_HISTORY=YES`. Review the script and its target repository before use. Do not make the repository public until all branches and tags have been sanitized and credentials have been rotated.
