# Handoff

- Rebased `line/T1` onto current `main`; no source/report conflict remained after replay.
- Conflict cause: generated Python bytecode under `src/__pycache__/` and `tests/__pycache__/` blocked replay of the original T1 commit because those paths had been tracked earlier in the branch history.
- Resolution: removed only the generated `.pyc` files from the worktree and continued the rebase; approved T1 commits replayed cleanly.
- Preserved main's valid `.omp/line/config.json` unit gate: `python3 -m unittest tests.test_company_research_line`.
- Entry point remains `python3 -m src.company_research_line <name|domain|ticker|ir-url> --output <dir>`.
- Focus fixture remains `tests/fixtures/microsoft_2024.json`; smoke artifacts remain committed under `.omp/line/runs/T1/microsoft-smoke/`.
- Focused verification after rebase: `python3 -m unittest tests.test_company_research_line` -> `Ran 11 tests in 0.041s` / `OK`.
- Final status after committing rebase artifacts: `git status --short --branch` -> `branch line/T1; staged 0, unstaged 0, untracked 0`.
