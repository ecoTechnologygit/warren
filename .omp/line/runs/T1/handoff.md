# Handoff

- Landing rebase conflict was in `.gitignore`; resolve by preserving both additive ignore intents, not by choosing one side wholesale.
- Required ignore lines now present: `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `out/`, `.omp/line/state.db*`.
- `git check-ignore -v __pycache__/dummy.py foo.pyc .pytest_cache/cache out/report.md .omp/line/state.db-wal` showed each required path matched the corresponding `.gitignore` line.
- Focused unit gate after the resolution: `python3 -m unittest tests.test_company_research_line` -> `Ran 11 tests in 0.047s` / `OK`.
- Entry point remains `python3 -m src.company_research_line <name|domain|ticker|ir-url> --output <dir>`.
- Focus fixture remains `tests/fixtures/microsoft_2024.json`; smoke artifacts remain committed under `.omp/line/runs/T1/microsoft-smoke/`.
