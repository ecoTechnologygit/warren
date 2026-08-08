# Plan

## Approach

- Fix review #2 at the source by making the valuation frame prose and its bracket citation/evidence drawer agree exactly.
- Preserve original T1 behavior and prior rework fixes: identity resolution, source/fact schemas, derived values, source gate, and readable evidence-backed report output.
- Add a focused report-output provenance test that treats section 9 top-level valuation prose as an observable contract: every named valuation input must be backed by a cited ID and present in the section evidence drawer.
- Refresh the committed Microsoft smoke artifacts after the focused tests pass so the checked-in report matches the renderer.

## Files to touch

- `src/company_research_line.py` — valuation-frame prose/citation/evidence IDs.
- `tests/test_company_research_line.py` — focused valuation prose provenance regression test.
- `.omp/line/runs/T1/microsoft-smoke/*` — refreshed smoke artifacts if output changes.
- `.omp/line/runs/T1/{plan.md,decision.md,handoff.md}` — required run artifacts updated for rework #2.

## Test plan

- Run the focused unit tests for the workflow only: `python3 -m unittest tests.test_company_research_line`.
- Run the CLI against the Microsoft fixture into `.omp/line/runs/T1/microsoft-smoke` to refresh committed smoke artifacts and prove output generation still works.
