# Line Graph Scout Plan

Slot policy: read-only scout slices do not consume builder slots.

All slices are read-only and may run in parallel as audit prompts; they are not builder tasks.

## graph-integrity

**Title:** Audit graph integrity

**Contract:** Read-only. Verify graph/source-of-truth consistency, node IDs, edge endpoints, generated views, and schema coverage. Do not edit files or consume a builder slot.

**Paths:**

- `.omp/line/graph/project-graph.json`
- `.omp/line/graph/schema.json`
- `.omp/line/runs/*/flow.json`

**Prompt:**

Audit the line project graph for dangling edges, duplicate IDs, missing generated views, schema drift, and inconsistent per-run flow links. Return evidence-backed findings only.

## implementation-coverage

**Title:** Audit implementation coverage

**Contract:** Read-only. Compare graph nodes and edges against source modules, tests, templates, schemas, and committed run artifacts. Do not edit files or consume a builder slot.

**Paths:**

- `src/`
- `tests/`
- `templates/`
- `schemas/`
- `.omp/line/runs/`

**Prompt:**

Check whether the graph backfill accounts for the current implementation, tests, templates, schemas, fixtures, and historical run artifacts. Report missing coverage with exact paths.

## docs-decisions

**Title:** Audit docs and decisions

**Contract:** Read-only. Compare project graph claims with README, docs, context, decisions, and task handoffs. Do not edit files or consume a builder slot.

**Paths:**

- `README.md`
- `docs/`
- `.omp/line/context/`
- `.omp/line/runs/*/{decision.md,handoff.md,task.md}`

**Prompt:**

Inspect whether documented commands, decisions, handoffs, and graph descriptions agree. Flag stale or contradictory documentation with source lines.

## test-gate

**Title:** Audit test and gate coverage

**Contract:** Read-only. Inspect focused tests and configured gates for graph behavior coverage. Do not edit files, run broad suites, or consume a builder slot.

**Paths:**

- `tests/test_line_project_graph.py`
- `tests/test_company_research_line.py`
- `.omp/line/config.json`
- `.omp/line/runs/*/gates.txt`

**Prompt:**

Evaluate whether tests and gates prove graph rebuild, validation, rendering, backfill, flow generation, dangling-edge rejection, and scout-plan generation. Return concrete gaps only.

## vision-drift

**Title:** Audit vision drift

**Contract:** Read-only. Compare graph and scout plan against the Warren vision and open improvements. Do not edit files or consume a builder slot.

**Paths:**

- `.omp/line/context/vision.md`
- `.omp/line/improvements/`
- `.omp/line/graph/project-graph.json`

**Prompt:**

Check whether the graph/scout prototype supports the stated company-research vision without distracting from provenance, official-source priority, and readable evidence layers.
