# T2 Plan

## Approach

- Add a standard-library Python module `src/line_project_graph.py` exposing deterministic CLI commands: `rebuild`, `validate`, `render`, `diff`, and `scout-plan`.
- Model the graph source of truth as `.omp/line/graph/project-graph.json` with generated Markdown, Mermaid, and JSON Schema views.
- Backfill graph nodes and edges from existing T1 run artifacts, line context, improvements when present, current source files, tests, templates, schemas, docs, and README.
- Generate T1 per-run flow artifacts under `.omp/line/runs/T1/`.
- Add focused unit tests in `tests/test_line_project_graph.py` covering rebuild/render/validate/backfill/flow/dangling-edge rejection/scout-plan contracts while preserving company research tests.
- Update `.omp/line/config.json` with a graph validation gate without removing the unit gate.
- Update README with concise graph commands.

## Expected files touched

- `src/line_project_graph.py`
- `tests/test_line_project_graph.py`
- `.omp/line/config.json`
- `.omp/line/graph/{project-graph.json,project-graph.md,project-graph.mmd,schema.json}`
- `.omp/line/runs/T1/{flow.json,flow.md,flow.mmd}`
- `README.md`
- `.omp/line/runs/T2/{plan.md,decision.md,handoff.md}`

## Focused verification

- `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`
- `python3 -m src.line_project_graph rebuild`
- `python3 -m src.line_project_graph validate`
- `python3 -m src.line_project_graph render`
- `python3 -m src.line_project_graph scout-plan`
