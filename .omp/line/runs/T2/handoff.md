# Handoff

- Graph CLI is `python3 -m src.line_project_graph {rebuild,validate,render,diff,scout-plan}`; JSON source of truth is `.omp/line/graph/project-graph.json`.
- `rebuild` also writes `.omp/line/graph/{project-graph.md,project-graph.mmd,schema.json,scout-plan.json,scout-plan.md}` and T1 flow files.
- T1 flow artifacts are `.omp/line/runs/T1/flow.{json,md,mmd}` with task -> plan -> implementation -> test -> smoke -> gate -> review -> decision -> handoff order.
- `.omp/line/config.json` now has both `unit` and `graph-validate` fast gates; the existing unit gate was preserved.
- Scout slices are read-only contracts only: graph-integrity, implementation-coverage, docs-decisions, test-gate, and vision-drift; they must not become builder tasks.
- Focused tests: `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph` -> `Ran 17 tests in 0.272s` / `OK`.
- Command smoke: `python3 -m src.line_project_graph rebuild` -> `63 nodes and 128 edges`; `validate` -> `graph validation passed`; `render` -> rendered graph views.
- Scout/diff smoke: `scout-plan` -> `5 read-only parallel scout slices`; `diff` -> `project graph is up to date`.
