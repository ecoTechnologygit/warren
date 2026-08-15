# T2 Landing Rebase Resolution Plan

## Approach

- Rebase `line/T2` onto current `main` from inside the assigned T2 worktree only.
- Resolve the known `.omp/line/config.json` conflict conservatively by preserving:
  - `maxWorkers: 3`
  - scout `enabled: true` / `model: smol`
  - the combined `unit` gate command: `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`
  - the separate `graph-validate` gate command: `python3 -m src.line_project_graph validate`
  - any existing T2 graph-related gate/config fields already present
- Keep the approved graph implementation and artifacts unchanged unless the rebase itself requires deterministic regeneration.

## Files expected to touch

- `.omp/line/config.json`
- `.omp/line/runs/T2/plan.md`
- `.omp/line/runs/T2/decision.md`
- `.omp/line/runs/T2/handoff.md`
- `.omp/line/runs/T2/gates.txt`

## Focused verification plan

- Confirm the resolved config contains the requested unit and graph gates plus preserved worker/scout settings.
- Run the focused configured unit gate: `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`.
- Run the separate graph gate: `python3 -m src.line_project_graph validate`.
- Record focused command output in `.omp/line/runs/T2/gates.txt`.
- Commit all rebase-resolution artifacts and verify `git status --porcelain=v1 -b` is clean.
