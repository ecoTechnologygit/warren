# Handoff

- Graph CLI is `python3 -m src.line_project_graph {rebuild,validate,render,diff,scout-plan}`; JSON source of truth is `.omp/line/graph/project-graph.json`.
- `validate --graph <path>` routes through `validate_file`; malformed JSON now has CLI regression coverage expecting non-zero exit and `invalid JSON` on stderr.
- `.omp/line/config.json` keeps `unit` as `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph` and adds `graph-validate` as `python3 -m src.line_project_graph validate`.
- Rework #2 regenerated `.omp/line/graph/project-graph.json`; it now records `gate:graph-validate`, the combined unit command, and updated `tests/test_line_project_graph.py` metadata.
- Focused test: `python3 -m unittest tests.test_line_project_graph` -> `Ran 9 tests in 0.249s` / `OK`.
- Gate evidence committed at `.omp/line/runs/T2/gates.txt`: `unit` -> `Ran 20 tests in 0.295s` / `OK`; `graph-validate` -> `graph validation passed`.
- Command smokes in gate evidence: `rebuild` -> `63 nodes and 129 edges`; `validate-smoke` -> `graph validation passed`; `render` -> rendered graph views; `scout-plan` -> `5 read-only parallel scout slices`.
