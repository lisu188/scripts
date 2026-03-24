# Repository Guidelines

## Project Structure & Module Organization
Most helpers live at the repository root; treat each script as a self-contained utility. Domain-specific experiments sit under `PyNeuro/`, `image_recognition/`, and `packages/` (packaged datasets or vendor code). Browser assets for the WebGL Tetris demo live in `tetris.html`, `tetris.js`, and `run_tetris.py`, which exposes a quick local server. All automated checks live in `tests/`, split into Python suites (`test_*.py`) and Node-based DOM tests (`test_tetris*.js`). Assets such as `frame.png` or JSON fixtures stay alongside the scripts that consume them—do not invent new top-level folders without consensus.

## Build, Test, and Development Commands
- `pytest -q` — run the Python suite against every helper module; execute from the repo root so relative imports resolve.
- `node --test tests/test_tetris.js` — verify gameplay logic that manipulates the shared `tetris.js`.
- `node --test tests/test_tetris_dom.js` — sanity-check DOM-specific behaviors before browser testing.
- `python run_tetris.py` — serve `tetris.html` at `http://localhost:8000` for manual verification.
Prefer virtualenvs or `pyenv` when adding dependencies, and ensure Node 18+ so the built-in test runner is available.

## Coding Style & Naming Conventions
Python scripts use 4-space indentation, snake_case filenames, and should be auto-formatted with `black`. JavaScript uses 2 spaces plus Prettier; keep browser globals tucked under an IIFE or module export for clarity. Reuse existing file names like `*_tags.py` for metadata editors and `test_<module>.py` for coverage. Keep functions narrowly scoped and documented inline instead of duplicating logic across scripts.

## Testing Guidelines
Add or update test cases under `tests/` whenever a script gains new behavior. Match existing patterns: `test_<module>.py` for Python, `test_<feature>.js` for Node DOM checks. Stretch coverage to include edge cases (empty inputs, malformed files) because many utilities touch user data. Always run `pytest -q` and both Node commands before opening a PR, and include sample logs if a test requires unusual environment variables.

## Commit & Pull Request Guidelines
Follow the existing history: short, imperative commit subjects (`Fix Tetris tests`, `test: ensure …`). Reference issues or tickets in the body when applicable. Each PR description should list the motivation, summarize major script changes, and quote the exact test commands you ran. Attach screenshots or terminal snippets for UI-affecting updates (e.g., Tetris rendering) and call out any manual steps reviewers must repeat.
