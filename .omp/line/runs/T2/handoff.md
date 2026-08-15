# Handoff

- Graph CLI is `python3 -m src.line_project_graph {rebuild,validate,render,diff,scout-plan}`; JSON source of truth is `.omp/line/graph/project-graph.json`.
- `rebuild` also writes `.omp/line/graph/{project-graph.md,project-graph.mmd,schema.json,scout-plan.json,scout-plan.md}` and T1 flow files.
- T1 flow artifacts are `.omp/line/runs/T1/flow.{json,md,mmd}` with task -> plan -> implementation -> test -> smoke -> gate -> review -> decision -> handoff order.
- `.omp/line/config.json` keeps the `unit` fast gate and now runs `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`; `graph-validate` runs `python3 -m src.line_project_graph validate`.
- Validation rejects schema-shape drift: missing `project`/`sourceOfTruth`, unexpected top-level/node/edge keys, invalid optional field types, malformed edge endpoints, and dangling endpoints.
- Focused tests: `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph` -> `Ran 19 tests in 0.297s` / `OK`.
- Command smoke: `rebuild` -> `63 nodes and 129 edges`; `validate` -> `graph validation passed`; `render` -> rendered graph views; `scout-plan` -> `5 read-only parallel scout slices`.
- Diff smoke: `python3 -m src.line_project_graph diff` -> `project graph is up to date`.
