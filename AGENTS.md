# Contributor Guidelines

- Use 4 spaces for indentation in Python scripts.
- JavaScript files should use 2 spaces for indentation.
- Format Python code with `black` before committing.
- Format JavaScript code with `prettier` before committing.
- When modifying code under this repository, run the unit tests before committing:
  - `pytest -q` runs the Python test suite.
  - `node --test tests/test_tetris.js` runs the Tetris unit tests.
- Ensure all tests pass and mention the results in the PR description.

