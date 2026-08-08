# Plan

- Confirm branch and current rebase state inside the T1 worktree.
- Rebase `line/T1` onto the current local `main` without touching the parent checkout.
- Resolve `.gitignore` conservatively if a conflict appears, preserving both the T1 Python/local artifact ignores and the main `.omp/line/state.db*` ignore.
- Verify `.gitignore` contains `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `out/`, and `.omp/line/state.db*`.
- Run focused git/read checks only; no product suites are needed because this is an ignore-file conflict resolution.
- Update `handoff.md` and `decision.md`, commit all changes, then prove the worktree is clean.
