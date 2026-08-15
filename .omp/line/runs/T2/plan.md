# T2 Rework #2 Plan

## Approach

- Keep the existing line project graph implementation intact and only address the two reviewer-blocking items.
- Add one focused CLI malformed-JSON regression test in `tests/test_line_project_graph.py` that exercises the `validate --graph` path through `validate_file` via `python3 -m src.line_project_graph --root <temp_repo> validate --graph <bad_path>`.
- Regenerate graph artifacts from the current head/config so the graph source and views include the configured `unit` and `graph-validate` gates.
- Produce committed gate evidence in `.omp/line/runs/T2/gates.txt` showing the configured gates from `.omp/line/config.json` passing:
  - `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`
  - `python3 -m src.line_project_graph validate`

## Files expected to touch

- `tests/test_line_project_graph.py`
- `.omp/line/graph/project-graph.json`
- `.omp/line/graph/project-graph.md`
- `.omp/line/graph/project-graph.mmd`
- `.omp/line/graph/schema.json` only if deterministic rebuild updates it
- `.omp/line/graph/scout-plan.json` / `.md` if scout plan regeneration updates them
- `.omp/line/runs/T1/flow.json` / `.md` / `.mmd` if deterministic rebuild/render updates them
- `.omp/line/runs/T2/plan.md`, `decision.md`, `handoff.md`, `gates.txt`

## Focused verification plan

- Run `python3 -m unittest tests.test_line_project_graph` after adding the focused malformed JSON test.
- Run the configured `unit` gate command exactly.
- Run graph commands needed to preserve original T2 criteria: `rebuild`, `validate`, `render`, and `scout-plan`.
- Record the configured gate command outputs in `.omp/line/runs/T2/gates.txt`.
