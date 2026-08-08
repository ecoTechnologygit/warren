# Plan

## Approach

- Inspect the current `line/T1` worktree and in-progress rebase state without touching the parent checkout.
- Rebase `line/T1` onto current `main`, resolving conflicts conservatively by preserving the approved T1 implementation and the valid line gate configuration now present on `main`.
- If conflicts touch behavior or committed artifacts, run the focused company research workflow test/fixture command that covers the preserved behavior.
- Update `handoff.md` with the conflict cause, resolution, and verification evidence.

## Files to touch

- `.omp/line/config.json` if the rebase conflict involves the line gate configuration.
- `.omp/line/runs/T1/{plan.md,decision.md,handoff.md}` for required run artifacts and rebase evidence.
- Only conflict-marked files, if any additional files are reported by git.

## Test plan

- Inspect conflict state with `git status --porcelain` and relevant git rebase metadata.
- Run the focused unit command already used by T1 if behavior files are touched: `python3 -m unittest tests.test_company_research_line`.
- Always verify final clean state with `git status --porcelain` and record `git log --oneline` for the rebase/conflict-resolution commit(s).
