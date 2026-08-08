# Plan

## Approach

- Fix reviewer item 1 at the source by changing the report template's free-cash-flow citation to the produced derived ID `D-FCF`.
- Add a focused report-integrity test that extracts every bracketed `F-*`, `D-*`, `C-*`, and `S-*` citation in `company_report.md` and proves it resolves to a produced fact/derived/synthesis/source record.
- Replace permissive identity substring confirmation with exact normalized matching for ticker, official domain, investor-relations URL, canonical name, and aliases; fuzzy/partial matches stay on the fixture identity but are marked ambiguous with notes.
- Move the rendered buyer/user/business-model prose into reviewed synthesis records, rephrase it to only claims supported by the fixture facts, and render those reviewed records instead of hardcoded prose.
- Refresh the committed Microsoft smoke artifacts after the focused tests pass.

## Files to touch

- `src/company_research_line.py` — exact identity matching, reviewed claim rendering, evidence support IDs.
- `templates/company-report.md` — `D-FCF` citation.
- `tests/fixtures/microsoft_2024.json` — typed synthesis records for products, buyer/customer evidence, user/operator evidence, and business-model evidence.
- `tests/test_company_research_line.py` — focused tests for partial identity inputs, report citation resolution, and rendered reviewed synthesis claims.
- `.omp/line/runs/T1/microsoft-smoke/*` — refreshed smoke report/artifacts if output changes.
- `.omp/line/runs/T1/{plan.md,decision.md,handoff.md}` — required run artifacts updated for rework.

## Test plan

- Run the focused unit tests for the workflow only: `python -m unittest tests.test_company_research_line`.
- Run the CLI against the Microsoft fixture into `.omp/line/runs/T1/microsoft-smoke` to refresh committed smoke artifacts and prove output generation still works.
