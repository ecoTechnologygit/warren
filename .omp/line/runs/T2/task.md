# T2 — Add line project graph and scout prototype

status: building · branch: line/T2

## Goal

Implement a project-local prototype of the global `/line` project graph enhancement inside the Warren repo, because the editable Oh My Pi harness source is not present in this workspace. The implementation should model the intended global behavior: lazy graph backfill, per-run flow graphs, graph validation/rendering commands, and parallel graph scout prompt contracts.

## Acceptance criteria

- Adds a deterministic graph module with commands: `rebuild`, `validate`, `render`, `diff`, and `scout-plan`.
- Writes `.omp/line/graph/project-graph.json` as the machine-readable graph source of truth.
- Writes `.omp/line/graph/project-graph.md` as the human-readable graph view.
- Writes `.omp/line/graph/project-graph.mmd` as the Mermaid graph view.
- Writes `.omp/line/graph/schema.json` describing graph node and edge shapes.
- Backfills existing merged T1 line history from `.omp/line/runs/T1/`, context files, improvements, current source files, tests, templates, and schemas.
- Writes per-run flow artifacts for T1: `.omp/line/runs/T1/flow.json`, `.omp/line/runs/T1/flow.md`, and `.omp/line/runs/T1/flow.mmd`.
- Adds a graph validation gate entry to `.omp/line/config.json` without removing the existing unit gate.
- Adds focused tests that prove graph rebuild, validation, rendering, backfill, flow generation, dangling-edge rejection, and scout-plan generation.
- Defines read-only parallel scout slice prompts/contracts for graph-integrity, implementation-coverage, docs-decisions, test-gate, and vision-drift.
- Updates README with concise commands to rebuild, validate, render, inspect, and run the scout plan.

## Constraints

- Treat JSON graph as source of truth; Markdown and Mermaid are generated/readable views.
- Deterministic code writes graph artifacts; agents only audit via scout prompts.
- Do not modify hidden/global harness internals because they are unavailable in this repo.
- Keep implementation standard-library Python unless a dependency is already present.
- Preserve the existing company research workflow behavior and tests.
- Do not let scout artifacts consume builder slots; this task only defines prompts/contracts and deterministic planning output.

## Verification

- `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`
- `python3 -m src.line_project_graph rebuild`
- `python3 -m src.line_project_graph validate`
- `python3 -m src.line_project_graph render`
- `python3 -m src.line_project_graph scout-plan`
