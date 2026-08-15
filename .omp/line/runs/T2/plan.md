# T2 Plan

## Approach

- Tighten `src/line_project_graph.py::validate_graph` so it enforces the generated schema shape directly with standard-library checks: required `project` and `sourceOfTruth`, no unexpected properties, optional property types, and safe non-empty string validation for edge endpoints before dangling-edge membership checks.
- Add focused invalid-shape tests in `tests/test_line_project_graph.py` that exercise missing required fields, unexpected top-level/node/edge fields, optional field type errors, and malformed `from`/`to` values without raising `TypeError`.
- Update `.omp/line/config.json` so the existing `unit` gate still exists but runs both `tests.test_company_research_line` and `tests.test_line_project_graph`; keep the separate `graph-validate` gate command.
- Preserve the original T2 graph commands, generated graph artifacts, T1 flow artifacts, scout-plan output, and README command coverage.

## Expected files touched

- `src/line_project_graph.py`
- `tests/test_line_project_graph.py`
- `.omp/line/config.json`
- `.omp/line/runs/T2/{plan.md,decision.md,handoff.md}`
- Generated graph artifacts only if focused command verification rewrites them deterministically.

## Focused verification

- `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`
- `python3 -m src.line_project_graph rebuild`
- `python3 -m src.line_project_graph validate`
- `python3 -m src.line_project_graph render`
- `python3 -m src.line_project_graph scout-plan`
